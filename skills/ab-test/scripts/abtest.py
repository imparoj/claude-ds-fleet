#!/usr/bin/env python3
"""Stdlib-only A/B helpers.

  abtest.py power --baseline 0.05 --mde 0.01      sample size per arm (proportion)
  abtest.py power --sd 12 --mde 1.5               sample size per arm (mean)
  abtest.py srm --counts 50210 49100              sample-ratio-mismatch check
  abtest.py prop --x1 500 --n1 10000 --x2 560 --n2 10000   difference in proportions
  abtest.py welch --m1 10 --s1 5 --n1 35 --m2 10.5 --s2 4 --n2 40
  abtest.py file data.csv --group arm --metric y [--pre y_pre] [--den sessions]
  abtest.py --selftest
"""
import argparse, csv, math, random, sys
from statistics import NormalDist, fmean, variance

N = NormalDist()


# ---------- sizing ----------
def _check_p(p, mde):
    if not (0 < p < 1) or mde == 0 or not (0 < p + mde < 1):
        raise ValueError(f"need 0 < baseline and baseline+mde < 1 and mde != 0 (got baseline={p}, mde={mde})")


def n_prop(p, mde, alpha=0.05, power=0.8):
    """Per-arm n, two-sided two-proportion z-test, absolute mde."""
    _check_p(p, mde)
    p2 = p + mde
    za, zb = N.inv_cdf(1 - alpha / 2), N.inv_cdf(power)
    pb = (p + p2) / 2
    num = (za * math.sqrt(2 * pb * (1 - pb)) + zb * math.sqrt(p * (1 - p) + p2 * (1 - p2))) ** 2
    return math.ceil(num / mde ** 2)


def n_mean(sd, mde, alpha=0.05, power=0.8):
    if sd <= 0 or mde == 0: raise ValueError("need sd > 0 and mde != 0")
    za, zb = N.inv_cdf(1 - alpha / 2), N.inv_cdf(power)
    return math.ceil(2 * ((za + zb) * sd / mde) ** 2)


# ---------- special functions ----------
def _gamma_q(a, x):
    """Regularized upper incomplete gamma Q(a, x)."""
    if x <= 0: return 1.0
    if x < a + 1:
        s = t = 1.0 / a; n = a
        for _ in range(500):
            n += 1; t *= x / n; s += t
            if abs(t) < abs(s) * 1e-14: break
        return 1 - s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b = x + 1 - a; c = 1e300; d = 1 / b; h = d
    for i in range(1, 500):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; h *= d * c
        if abs(d * c - 1) < 1e-14: break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def _betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b) (continued fraction, Numerical Recipes)."""
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x > (a + 1) / (a + b + 2): return 1 - _betainc(b, a, 1 - x)
    tiny = 1e-300; c = 1.0; d = 1 - (a + b) * x / (a + 1); d = tiny if abs(d) < tiny else d; d = 1 / d; h = d
    for m in range(1, 500):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + num * d; d = tiny if abs(d) < tiny else d
            c = 1 + num / c; c = tiny if abs(c) < tiny else c
            d = 1 / d; h *= d * c
        if abs(d * c - 1) < 1e-14: break
    return math.exp(lbeta) * h / a


def t_cdf(t, df):
    x = df / (df + t * t)
    p = 0.5 * _betainc(df / 2, 0.5, x)
    return 1 - p if t > 0 else p


def t_ppf(q, df):
    lo, hi = -1e3, 1e3
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < q else (lo, mid)
    return (lo + hi) / 2


# ---------- tests ----------
def srm_p(counts, ratios=None):
    k, tot = len(counts), sum(counts)
    ratios = ratios or [1 / k] * k
    s = sum(ratios); ratios = [r / s for r in ratios]
    chi2 = sum((c - tot * r) ** 2 / (tot * r) for c, r in zip(counts, ratios))
    return chi2, _gamma_q((k - 1) / 2, chi2 / 2)


def prop_test(x1, n1, x2, n2, alpha=0.05):
    """Arm 2 minus arm 1. Wald CI (unpooled), z-test p-value (pooled)."""
    if not (0 <= x1 <= n1 and 0 <= x2 <= n2 and n1 > 0 and n2 > 0): raise ValueError("need 0 <= x <= n, n > 0")
    p1, p2 = x1 / n1, x2 / n2; d = p2 - p1
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    pp = (x1 + x2) / (n1 + n2); sep = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    z = N.inv_cdf(1 - alpha / 2)
    pval = 1.0 if sep == 0 else 2 * (1 - N.cdf(abs(d) / sep))
    return dict(diff=d, lo=d - z * se, hi=d + z * se, p=pval, rel=d / p1 if p1 else float("nan"))


def welch(m1, s1, n1, m2, s2, n2, alpha=0.05):
    """Arm 2 minus arm 1 from summary stats."""
    if min(n1, n2) < 2: raise ValueError("need n >= 2 per arm")
    v1, v2 = s1 ** 2 / n1, s2 ** 2 / n2
    se = math.sqrt(v1 + v2); d = m2 - m1
    if se == 0: raise ValueError("zero variance in both arms")
    df = (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))
    t = d / se; tc = t_ppf(1 - alpha / 2, df)
    return dict(diff=d, lo=d - tc * se, hi=d + tc * se, p=2 * (1 - t_cdf(abs(t), df)), df=df, rel=d / m1 if m1 else float("nan"))


def ratio_test(num1, den1, num2, den2, alpha=0.05):
    """Ratio-of-means metric per arm, delta-method variance. Inputs are per-unit lists."""
    def arm(num, den):
        n = len(num); mn, md = fmean(num), fmean(den); r = mn / md
        cov = sum((a - mn) * (b - md) for a, b in zip(num, den)) / (n - 1)
        var = (variance(num) - 2 * r * cov + r * r * variance(den)) / (n * md * md)
        return r, var
    r1, v1 = arm(num1, den1); r2, v2 = arm(num2, den2)
    se = math.sqrt(v1 + v2); d = r2 - r1; z = N.inv_cdf(1 - alpha / 2)
    return dict(diff=d, lo=d - z * se, hi=d + z * se, p=2 * (1 - N.cdf(abs(d) / se)), control=r1, treatment=r2)


def cuped(y, pre, arm):
    """Variance-reduced outcome; theta pooled across arms. Returns adjusted y, theta, variance reduction."""
    mp, my = fmean(pre), fmean(y); n = len(y)
    cov = sum((a - mp) * (b - my) for a, b in zip(pre, y)) / (n - 1)
    th = cov / variance(pre)
    adj = [yi - th * (pi - mp) for yi, pi in zip(y, pre)]
    return adj, th, 1 - variance(adj) / variance(y)


def analyze_file(path, group, metric, pre=None, den=None, alpha=0.05):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8-sig")))
    arms = sorted({r[group] for r in rows})
    if len(arms) != 2: raise ValueError(f"{group} must have exactly 2 values, found {arms}")
    ctrl, trt = arms
    col = lambda name, arm: [float(r[name]) for r in rows if r[group] == arm and r[name].strip() != ""]
    y = {a: col(metric, a) for a in arms}
    out = [f"control={ctrl} (n={len(y[ctrl])})  treatment={trt} (n={len(y[trt])})"]
    if den:
        d = {a: col(den, a) for a in arms}
        r = ratio_test(y[ctrl], d[ctrl], y[trt], d[trt], alpha)
        out.append(f"ratio {metric}/{den}: control={r['control']:.5g} treatment={r['treatment']:.5g} diff={r['diff']:.5g} CI[{r['lo']:.5g}, {r['hi']:.5g}] p={r['p']:.3g} (delta method)")
        return "\n".join(out)
    vals = y
    if pre:
        allr = [r for r in rows if r[metric].strip() != "" and r[pre].strip() != ""]
        adj, th, vr = cuped([float(r[metric]) for r in allr], [float(r[pre]) for r in allr], None)
        vals = {a: [v for v, r in zip(adj, allr) if r[group] == a] for a in arms}
        out.append(f"CUPED on {pre}: theta={th:.4g}, variance reduction={vr:.1%}")
    s = lambda a: (fmean(vals[a]), math.sqrt(variance(vals[a])), len(vals[a]))
    w = welch(*s(ctrl), *s(trt), alpha=alpha)
    out.append(f"{metric}: diff={w['diff']:.5g} ({w['rel']:+.2%} rel) CI[{w['lo']:.5g}, {w['hi']:.5g}] p={w['p']:.3g} (Welch, df={w['df']:.1f})")
    return "\n".join(out)


# ---------- self-test: expected values come from scipy / statsmodels, not from this file ----------
def selftest():
    assert n_prop(0.05, 0.01) == 8158           # scipy: power at n=8158 is 0.80014; at 8157 it is just under
    assert n_mean(12, 1.5) == 1005
    for bad in [(0.995, 0.01), (0.05, 0), (0, 0.01)]:
        try: n_prop(*bad); raise SystemExit(f"no error for {bad}")
        except ValueError: pass
    assert abs(srm_p([500, 500])[1] - 1.0) < 1e-9
    assert srm_p([50210, 49100])[1] < 0.001
    assert abs(_gamma_q(0.5, 3.841459 / 2) - 0.05) < 1e-5   # chi2(1) 5% critical value
    r = prop_test(500, 10000, 560, 10000)       # scipy/numpy reference values
    assert abs(r["diff"] - 0.006) < 1e-12 and abs(r["lo"] + 0.000209220) < 1e-6 and abs(r["hi"] - 0.012209220) < 1e-6
    assert abs(r["p"] - 0.0582578) < 1e-6
    w = welch(10.0, 5, 35, 10.5, 4, 40)         # scipy.stats.ttest_ind_from_stats: p=0.637326, df=64.9778
    assert abs(w["p"] - 0.6373261) < 1e-6 and abs(w["df"] - 64.977802) < 1e-4
    assert abs(w["lo"] + 1.608187) < 1e-5 and abs(w["hi"] - 2.608187) < 1e-5
    # ratio with denominator 1 must reduce to a plain difference in means
    rng = random.Random(1); a = [rng.gauss(10, 3) for _ in range(300)]; b = [rng.gauss(10.5, 3) for _ in range(300)]
    ones = [1.0] * 300; rt = ratio_test(a, ones, b, ones)
    assert abs(rt["diff"] - (fmean(b) - fmean(a))) < 1e-9
    assert abs((rt["hi"] - rt["lo"]) / 2 - N.inv_cdf(0.975) * math.sqrt(variance(a) / 300 + variance(b) / 300)) < 1e-9
    # CUPED: outcome driven by the pre-period metric should lose most of its variance
    pre = [rng.gauss(50, 10) for _ in range(500)]; y = [2 * p + rng.gauss(0, 2) for p in pre]
    adj, th, vr = cuped(y, pre, None)
    assert abs(th - 2) < 0.1 and vr > 0.9, (th, vr)
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] in (["--selftest"], ["selftest"]): selftest(); sys.exit()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("power")
    p.add_argument("--baseline", type=float); p.add_argument("--sd", type=float)
    p.add_argument("--mde", type=float, required=True)
    p.add_argument("--alpha", type=float, default=0.05); p.add_argument("--power", type=float, default=0.8)
    s = sub.add_parser("srm"); s.add_argument("--counts", type=int, nargs="+", required=True); s.add_argument("--ratios", type=float, nargs="+")
    q = sub.add_parser("prop")
    for k in ("x1", "n1", "x2", "n2"): q.add_argument("--" + k, type=int, required=True)
    q.add_argument("--alpha", type=float, default=0.05)
    w = sub.add_parser("welch")
    for k in ("m1", "s1", "m2", "s2"): w.add_argument("--" + k, type=float, required=True)
    for k in ("n1", "n2"): w.add_argument("--" + k, type=int, required=True)
    w.add_argument("--alpha", type=float, default=0.05)
    f = sub.add_parser("file"); f.add_argument("path"); f.add_argument("--group", required=True); f.add_argument("--metric", required=True)
    f.add_argument("--pre"); f.add_argument("--den"); f.add_argument("--alpha", type=float, default=0.05)
    a = ap.parse_args()
    try:
        if a.cmd == "power":
            if (a.baseline is None) == (a.sd is None): ap.error("give exactly one of --baseline, --sd")
            n = n_prop(a.baseline, a.mde, a.alpha, a.power) if a.baseline is not None else n_mean(a.sd, a.mde, a.alpha, a.power)
            print(f"n per arm: {n}  (total {2 * n})")
        elif a.cmd == "srm":
            chi2, pv = srm_p(a.counts, a.ratios)
            print(f"chi2={chi2:.2f} p={pv:.3g} -> {'SRM: do not trust results' if pv < 0.001 else 'no SRM detected'}")
        elif a.cmd == "prop":
            r = prop_test(a.x1, a.n1, a.x2, a.n2, a.alpha)
            print(f"diff={r['diff']:+.5f} ({r['rel']:+.2%} rel) CI[{r['lo']:+.5f}, {r['hi']:+.5f}] p={r['p']:.3g}")
        elif a.cmd == "welch":
            r = welch(a.m1, a.s1, a.n1, a.m2, a.s2, a.n2, a.alpha)
            print(f"diff={r['diff']:+.5g} ({r['rel']:+.2%} rel) CI[{r['lo']:+.5g}, {r['hi']:+.5g}] p={r['p']:.3g} df={r['df']:.1f}")
        else:
            print(analyze_file(a.path, a.group, a.metric, a.pre, a.den, a.alpha))
    except (ValueError, KeyError) as e:
        sys.exit(f"error: {e}")
