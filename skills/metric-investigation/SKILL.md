---
name: metric-investigation
description: Root-cause a metric that moved. Use when the user asks why a KPI dropped, spiked, flattened or diverged, why conversion, revenue, DAU or churn changed week over week, or whether a change is real or a mix shift between segments. Rules out data and definition problems first, then decomposes the change into rate effects and mix effects by segment, then tests hypotheses in order of cheapness.
---

# Why did the metric move?

Most "mysteries" are measurement problems or mix shifts, so test those before inventing a story.

1. **Is it real?** Compare the move to normal variation (same weekday, same period last year, run-to-run noise). A move inside the usual range is not an incident. Check for late-arriving data and incomplete latest periods.
2. **Did the definition or pipeline change?** Look for a step change at an exact timestamp, a deploy, a tracking change, a new bot filter, a timezone or currency fix, a dropped event. A cliff on one day across every segment is almost always instrumentation.
3. **Decompose by segment.** For a rate metric (orders per session, churn rate), split the change into a rate effect (the metric moved inside segments) and a mix effect (traffic moved between segments with different rates):
   `python scripts/decompose.py data.csv --segment country --period week --num orders --den sessions`
   The rows sum exactly to the total change. Run it on the dimensions that plausibly matter (channel, platform, country, new vs returning, product), and pick the cut that explains the most. Simpson's paradox lives here: every segment can improve while the total falls.
4. **Funnel and component split.** If the metric is a product of steps (visits x signup x activation), find the step that moved.
5. **Hypotheses, cheapest first.** Seasonality and holidays, releases and experiments (check the experiment log), marketing spend or channel changes, outages, pricing, competitors. For each, state what else would have to be true and check that.
6. **Report**: the size of the move, what explains it with percentages that sum to 100, what is still unexplained, confidence, and the next check. Say "unexplained residual" instead of forcing a story.

Segment cuts with tiny denominators are noise, so show counts next to every rate. A decomposition shows where a change happened, not why; the why needs a mechanism you can check.
