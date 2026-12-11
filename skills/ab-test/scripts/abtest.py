#!/usr/bin/env python3
"""Stdlib-only A/B helpers: sample size and sample-ratio-mismatch check."""
import argparse, math
from statistics import NormalDist

N = NormalDist()

def n_prop(p, mde, alpha=0.05, power=0.8):
    """Per-arm n for a two-sided two-proportion test (normal approx, absolute mde)."""
    p2 = p + mde
    za, zb = N.inv_cdf(1 - alpha / 2), N.inv_cdf(power)
    pb = (p + p2) / 2
    num = (za * math.sqrt(2 * pb * (1 - pb)) + zb * math.sqrt(p * (1 - p) + p2 * (1 - p2))) ** 2
    return math.ceil(num / mde ** 2)

def n_mean(sd, mde, alpha=0.05, power=0.8):
    za, zb = N.inv_cdf(1 - alpha / 2), N.inv_cdf(power)
    return math.ceil(2 * ((za + zb) * sd / mde) ** 2)

def _gamma_q(a, x):
    """Regularized upper incomplete gamma Q(a, x)."""
    if x <= 0: return 1.0
    if x < a + 1:  # series for P
        s = t = 1.0 / a; n = a
        for _ in range(500):
            n += 1; t *= x / n; s += t
            if abs(t) < abs(s) * 1e-14: break
        return 1 - s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b = x + 1 - a; c = 1e300; d = 1 / b; h = d  # Lentz continued fraction
    for i in range(1, 500):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; h *= d * c
        if abs(d * c - 1) < 1e-14: break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h

def srm_p(counts, ratios=None):
    k, tot = len(counts), sum(counts)
    ratios = ratios or [1 / k] * k
    s = sum(ratios); ratios = [r / s for r in ratios]
    chi2 = sum((c - tot * r) ** 2 / (tot * r) for c, r in zip(counts, ratios))
    return chi2, _gamma_q((k - 1) / 2, chi2 / 2)

def selftest():
    assert n_prop(0.05, 0.01) == 8158  # 5% -> 6%, matches standard calculators (~8.1k)
    assert n_mean(12, 1.5) == 1005
    assert abs(srm_p([500, 500])[1] - 1.0) < 1e-9
    assert srm_p([50210, 49100])[1] < 0.001
    assert abs(_gamma_q(0.5, 3.841 / 2) - 0.05) < 1e-3  # chi2(1) 5% critical value
    print("ok")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("power")
    p.add_argument("--baseline", type=float); p.add_argument("--sd", type=float)
    p.add_argument("--mde", type=float, required=True)
    p.add_argument("--alpha", type=float, default=0.05); p.add_argument("--power", type=float, default=0.8)
    s = sub.add_parser("srm")
    s.add_argument("--counts", type=int, nargs="+", required=True)
    s.add_argument("--ratios", type=float, nargs="+")
    sub.add_parser("selftest")
    a = ap.parse_args()
    if a.cmd == "selftest": selftest()
    elif a.cmd == "power":
        if (a.baseline is None) == (a.sd is None): ap.error("give exactly one of --baseline, --sd")
        n = n_prop(a.baseline, a.mde, a.alpha, a.power) if a.baseline is not None else n_mean(a.sd, a.mde, a.alpha, a.power)
        print(f"n per arm: {n}  (total {2 * n})")
    else:
        chi2, pv = srm_p(a.counts, a.ratios)
        print(f"chi2={chi2:.2f} p={pv:.3g} -> {'SRM: do not trust results' if pv < 0.001 else 'no SRM detected'}")
