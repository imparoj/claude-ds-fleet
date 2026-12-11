"""Leakage-safe tabular template: preprocessing inside the pipeline, grouped CV, baseline first.
Needs numpy, pandas, scikit-learn. `python pipeline_template.py` runs on synthetic data and asserts the
pipeline beats the baseline and that a planted leak is exposed by the grouped split. Copy and adapt."""
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


def make_pipeline(num, cat):
    pre = ColumnTransformer([("num", SimpleImputer(strategy="median"), num),
                             ("cat", Pipeline([("i", SimpleImputer(strategy="most_frequent")), ("o", OneHotEncoder(handle_unknown="ignore"))]), cat)])
    return Pipeline([("pre", pre), ("model", HistGradientBoostingClassifier(random_state=0))])


def compare(df, target, groups, num, cat, metric="roc_auc", folds=5):
    """Baseline vs model with GroupKFold so one entity never sits on both sides of a split."""
    X, y, g = df[num + cat], df[target], df[groups]; cv = GroupKFold(n_splits=folds)
    base = cross_val_score(DummyClassifier(strategy="prior"), X[num].fillna(0), y, groups=g, cv=cv, scoring=metric)
    model = cross_val_score(make_pipeline(num, cat), X, y, groups=g, cv=cv, scoring=metric)
    return dict(baseline=(base.mean(), base.std()), model=(model.mean(), model.std()))


if __name__ == "__main__":
    rng = np.random.default_rng(0); n = 3000
    ent = rng.integers(0, 300, n); ent_eff = rng.normal(0, 1, 300)[ent]            # repeated entities
    x = rng.normal(0, 1, n); y = (x + 0.5 * ent_eff + rng.normal(0, 1, n) > 0).astype(int)
    df = pd.DataFrame(dict(x=x, c=rng.choice(list("abc"), n), ent=ent, y=y)); df.loc[::50, "x"] = np.nan
    r = compare(df, "y", "ent", ["x"], ["c"]); assert r["model"][0] > r["baseline"][0] + 0.1, r
    # An entity-id feature looks great under random CV but is useless under grouped CV: that gap is the leak signal.
    from sklearn.model_selection import KFold
    y2 = (2 * ent_eff + rng.normal(0, 0.5, n) > 0).astype(int)   # outcome driven by the entity itself
    X = df[["ent"]]; m = HistGradientBoostingClassifier(random_state=0)
    rand = cross_val_score(m, X, y2, cv=KFold(5, shuffle=True, random_state=0), scoring="roc_auc").mean()
    grp = cross_val_score(m, X, y2, groups=df.ent, cv=GroupKFold(5), scoring="roc_auc").mean()
    assert rand > grp + 0.1, (rand, grp)
    print(f"baseline {r['baseline'][0]:.3f}, model {r['model'][0]:.3f}; entity-id feature: random CV {rand:.3f} vs grouped CV {grp:.3f}")
