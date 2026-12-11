"""Runnable recipes for the designs in SKILL.md. Needs numpy, pandas, scipy, statsmodels, scikit-learn.
`python recipes.py` simulates data with a KNOWN effect for each design and asserts it is recovered
(a recipe that cannot recover a planted effect is wrong). Copy the function you need."""
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression


def did(df, y="y", unit="unit", treated="treated", post="post"):
    """2x2 difference-in-differences, SEs clustered by unit. Returns (estimate, ci_low, ci_high)."""
    m = smf.ols(f"{y} ~ {treated}*{post}", df).fit(cov_type="cluster", cov_kwds={"groups": df[unit]})
    k = f"{treated}:{post}"; lo, hi = m.conf_int().loc[k]
    return m.params[k], lo, hi


def event_study(df, y="y", unit="unit", time="t", treated="treated", t0=0, ref=-1):
    """Leads and lags relative to the treatment date t0; leads (rel < 0) should be ~0 (pre-trend check)."""
    d = df.assign(rel=df[time] - t0); d = d[d.rel != ref]
    d["rel_s"] = d.rel.astype(int).astype(str).str.replace("-", "m")
    m = smf.ols(f"{y} ~ C(rel_s):{treated} + C(rel_s) + {treated}", d).fit(cov_type="cluster", cov_kwds={"groups": d[unit]})
    return m.params.filter(like=":" + treated).rename(lambda s: s.split("[")[1].split("]")[0] if "[" in s else s)


def synth_control(Y_pre_donors, y_pre_treated):
    """Non-negative donor weights summing to 1 that best match the treated pre-period. Y_pre_donors: (T_pre, J)."""
    J = Y_pre_donors.shape[1]
    r = minimize(lambda w: np.sum((y_pre_treated - Y_pre_donors @ w) ** 2), np.full(J, 1 / J), method="SLSQP",
                 bounds=[(0, 1)] * J, constraints={"type": "eq", "fun": lambda w: w.sum() - 1})
    return r.x


def rdd(df, y="y", x="x", cutoff=0.0, h=1.0):
    """Local-linear sharp RD with triangular kernel and bandwidth h. Re-run with h/2 and 2h as a sensitivity check."""
    d = df[(df[x] - cutoff).abs() < h].copy(); d["xc"] = d[x] - cutoff; d["above"] = (d.xc >= 0).astype(int)
    d["w"] = 1 - d.xc.abs() / h
    m = smf.wls(f"{y} ~ above + xc + above:xc", d, weights=d.w).fit(cov_type="HC1")
    lo, hi = m.conf_int().loc["above"]; return m.params["above"], lo, hi


def ipw_ate(X, t, y, trim=0.02):
    """Inverse-propensity ATE with overlap trimming. Check the propensity histogram and weighted balance too."""
    ps = LogisticRegression(max_iter=1000).fit(X, t).predict_proba(X)[:, 1]
    keep = (ps > trim) & (ps < 1 - trim); w = np.where(t == 1, 1 / ps, 1 / (1 - ps))[keep]
    t_, y_ = t[keep], y[keep]
    return np.sum(w * t_ * y_) / np.sum(w * t_) - np.sum(w * (1 - t_) * y_) / np.sum(w * (1 - t_)), (~keep).sum()


def iv_2sls(df, y, endog, instr, controls=()):
    """2SLS point estimate. For correct standard errors use linearmodels.iv.IV2SLS (this sandbox class is point-estimate grade)."""
    from statsmodels.sandbox.regression.gmm import IV2SLS
    exog = np.column_stack([np.ones(len(df))] + [df[c] for c in controls] + [df[endog]])
    inst = np.column_stack([np.ones(len(df))] + [df[c] for c in controls] + [df[instr]])
    return IV2SLS(df[y].values, exog, inst).fit().params[-1]


def _demo():
    rng = np.random.default_rng(0)
    # DiD: effect 2.0, parallel trends hold
    U, T = 200, 6; u = np.repeat(np.arange(U), T); t = np.tile(np.arange(T), U); tr = (u < 100).astype(int); post = (t >= 3).astype(int)
    y = 1 + 0.5 * t + 3 * tr + rng.normal(0, 1, U * T) + rng.normal(0, 1, U).repeat(T) + 2.0 * tr * post
    df = pd.DataFrame(dict(y=y, unit=u, t=t, treated=tr, post=post)); est, lo, hi = did(df)
    assert lo < 2.0 < hi and abs(est - 2) < 0.4, (est, lo, hi)
    es = event_study(df, t0=3); assert all(abs(v) < 0.6 for k, v in es.items() if k.startswith("m")), es   # leads ~ 0
    # Synthetic control: 15 donors with factor structure, true post gap 3.0
    Tn, J = 30, 15; f = rng.normal(0, 1, (Tn, 2)).cumsum(0); L = rng.normal(0, 1, (J + 1, 2))
    Y = f @ L.T + rng.normal(0, 0.1, (Tn, J + 1)); Y[:, 0] = f @ (0.5 * L[1] + 0.5 * L[2]) + rng.normal(0, .1, Tn); Y[20:, 0] += 3.0
    w = synth_control(Y[:20, 1:], Y[:20, 0]); gap = (Y[20:, 0] - Y[20:, 1:] @ w).mean(); assert abs(gap - 3) < 0.6, gap
    # RDD: jump 1.5 at 0
    x = rng.uniform(-2, 2, 4000); y = 0.8 * x + 1.5 * (x >= 0) + rng.normal(0, 1, 4000)
    est, lo, hi = rdd(pd.DataFrame(dict(x=x, y=y)), h=1.0); assert lo < 1.5 < hi, (est, lo, hi)
    # IPW: confounded by x, true ATE 1.0 (naive difference is biased)
    X = rng.normal(0, 1, (6000, 2)); p = 1 / (1 + np.exp(-(X[:, 0] + 0.5 * X[:, 1]))); t = (rng.random(6000) < p).astype(int)
    y = 1.0 * t + 2 * X[:, 0] + X[:, 1] + rng.normal(0, 1, 6000)
    naive = y[t == 1].mean() - y[t == 0].mean(); ate, dropped = ipw_ate(X, t, y)
    assert abs(naive - 1) > 1 and abs(ate - 1) < 0.25, (naive, ate)
    # IV: confounded treatment, instrument z, true effect 1.0 (OLS biased)
    z = rng.normal(0, 1, 6000); u_ = rng.normal(0, 1, 6000); d_ = 0.8 * z + u_ + rng.normal(0, 1, 6000); y = 1.0 * d_ + 2 * u_ + rng.normal(0, 1, 6000)
    d = pd.DataFrame(dict(y=y, d=d_, z=z)); ols = smf.ols("y ~ d", d).fit().params["d"]; iv = iv_2sls(d, "y", "d", "z")
    assert abs(ols - 1) > 0.4 and abs(iv - 1) < 0.15, (ols, iv)
    print("all recipes recovered their planted effects")


if __name__ == "__main__": _demo()
