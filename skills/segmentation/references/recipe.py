"""Clustering with validation: scale, choose k by silhouette AND stability, profile clusters.
Needs numpy, pandas, scikit-learn. `python recipe.py` plants 3 clusters and asserts they are found and stable."""
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits  # ships with scikit-learn


def choose_k(X, ks=range(2, 9), seeds=5):
    """Return {k: (silhouette, stability)}; stability = mean ARI between fits on two random 80% halves, scored on all rows."""
    Z = StandardScaler().fit_transform(X); rng = np.random.default_rng(0); out = {}
    # One thread: default OpenMP threads thrash on shared or capped CPUs (3 s became >200 s under load); the data is small.
    with threadpool_limits(1):
        return _scan(Z, rng, ks, seeds)


def _scan(Z, rng, ks, seeds):
    out = {}
    for k in ks:
        lab = KMeans(k, n_init=10, random_state=0).fit_predict(Z); aris = []
        for _ in range(seeds):
            a = KMeans(k, n_init=5, random_state=int(rng.integers(1e6))).fit(Z[rng.random(len(Z)) < 0.8])
            b = KMeans(k, n_init=5, random_state=int(rng.integers(1e6))).fit(Z[rng.random(len(Z)) < 0.8])
            aris.append(adjusted_rand_score(a.predict(Z), b.predict(Z)))
        out[k] = (silhouette_score(Z, lab), float(np.mean(aris)))
    return out


def profile(df, labels):
    """Per-cluster size and feature means relative to the overall mean (z-like), the table you show stakeholders."""
    d = df.assign(cluster=labels); g = d.groupby("cluster"); z = (g.mean() - df.mean()) / df.std()
    z.insert(0, "share", g.size() / len(d)); return z.round(2)


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    X = np.vstack([rng.normal(m, 0.6, (300, 3)) for m in ([0, 0, 0], [4, 0, 2], [0, 4, 4])])
    s = choose_k(X); best = max(s, key=lambda k: s[k][0])
    assert best == 3 and s[3][1] > 0.9, s
    lab = KMeans(3, n_init=10, random_state=0).fit_predict(StandardScaler().fit_transform(X))
    assert profile(pd.DataFrame(X, columns=list("abc")), lab).shape == (3, 4)
    print({k: tuple(round(v, 2) for v in t) for k, t in s.items()})
