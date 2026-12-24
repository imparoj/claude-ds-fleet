---
name: segmentation
description: Segment customers, users or items with clustering, and check the segments are real and useful. Use when the user asks to cluster, segment, find groups or personas, run k-means, choose the number of clusters, or describe customer types from behavioral or demographic data. Covers feature choice and scaling, picking k by silhouette and stability, naming segments from profiles, and the checks that stop arbitrary partitions being sold as insight.
---

# Segmentation

Clustering always returns clusters. Your job is to show these ones are stable, distinct, and actionable.

1. **Purpose first**: what decision will segments drive (messaging, pricing, support tiers)? That picks the features. Behavioral features usually beat demographics for action.
2. **Prepare**: drop IDs, handle skew (log or rank transform for counts and money), scale features, remove or cap extreme outliers, and drop one of any pair correlated above ~0.9 so one concept does not get double weight. Mixed numeric and categorical data: use Gower distance with k-medoids, or one-hot with care.
3. **Choose k with two lenses**, not one: silhouette (are clusters separated?) and stability (do two fits on different 80% subsamples agree, measured by adjusted Rand index?). Prefer the smallest k with good stability; a high silhouette at an unstable k is noise. `references/recipe.py` implements both (single-threaded on purpose: in your own scikit-learn clustering code set `OMP_NUM_THREADS=1` or wrap fits in `threadpoolctl.threadpool_limits(1)` when the CPU is shared, or runs can slow by 50x or more) and plants known clusters to prove it recovers them.
4. **Profile**: per cluster, the share of users and each feature relative to the overall mean. Name segments by what distinguishes them, in plain words, and confirm each is large enough to act on.
5. **Validate outside the features**: do segments differ on an outcome you did not cluster on (retention, spend)? If not, they may be real structure but are not useful.
6. **Report limits**: segments are a lens, not natural kinds; say how often they should be refit and how new users get assigned.

If silhouette is below ~0.25 and stability is low, say the data does not contain clear clusters and offer a simple rule-based tiering instead.
