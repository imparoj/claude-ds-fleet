---
name: cohort-retention
description: Analyze retention, churn, and time-to-event data. Use when the user asks about cohort retention, how many users come back, churn curves, subscription survival, lifetime, time to conversion or time to first purchase, Kaplan-Meier, censoring, or wants a retention table or curve from event or signup data. Builds cohort tables from raw events and survival curves that handle users who have not churned yet.
---

# Cohort retention and survival

Two different questions, two tools. Pick by the question.

**"What share of each signup cohort is still active N periods later?"** Use a cohort table.
`python scripts/retention.py cohort events.csv --user user_id --date event_date --period week --max 8`
The cohort is the period of first activity; period 0 is always 100%. Choose the period to match the product's natural cycle (daily for a game, weekly for a work tool, monthly for billing). Decide what counts as "active" before computing and state it: any event, or a core event.

**"How long do customers last, including those who have not churned yet?"** Use Kaplan-Meier, never a plain average of observed lifetimes (that throws away censored users and biases lifetime low).
`python scripts/retention.py km durations.csv --time days_active --event churned` where `churned` is 1 if the end was observed and 0 if the user is still active (censored). For group comparisons or covariates use `lifelines` or `statsmodels` (log-rank test, Cox regression).

## Pitfalls to check
- **Immature cohorts**: recent cohorts have fewer observable periods; an empty tail is not churn. Cut the table at the maturity of the youngest cohort you compare.
- **Survivorship in averages**: "average retention" across cohorts mixes mature and immature ones; compare the same period offset.
- **Resurrection**: users who leave and return. Say whether you use classic (active on day N) or rolling (active on or after day N) retention.
- **Mix change**: a retention improvement can be a shift to a better acquisition channel; split by channel before crediting a product change (hand off to `metric-investigation`).
- **Definition of churn** for subscriptions: use a grace window (for example 30 days without renewal), and say it.

Deliver the table or curve, the definitions, which cohorts are immature, and one finding stated as a comparison ("week-4 retention rose from 31% to 36% for cohorts after the onboarding change").
