---
name: stakeholder-readout
description: Write an analysis result up for a non-technical audience. Use when the user needs to present findings to a manager, exec, product or business partner, write an analysis summary, TL;DR, memo or slide narrative, explain a statistical result in plain language, or says "how do I explain this". Leads with the decision and recommendation, quantifies uncertainty plainly, and separates what is known from what is guessed.
---

# Stakeholder readout

The reader wants to know what to do and how sure you are. Methods are for the appendix.

**Structure** (keep to one page):
1. **Recommendation**: one sentence, with the action and the owner if known.
2. **Why**: the 2-3 numbers that carry it, each with a comparison (vs last period, vs control, vs target).
3. **Confidence**: say "high / medium / low" and why, in plain words. Translate intervals: "likely between +2% and +6%", not "p = 0.03".
4. **What could change this**: the main caveat and what would settle it.
5. **Next step and cost** of being wrong.
6. **Appendix**: method, data, checks, for those who ask.

**Rules**
- Replace jargon: "statistically significant" becomes "unlikely to be chance"; give the effect in the business unit (dollars, users, hours).
- Never report a number without its base (a 50% lift on 4 users).
- Do not hide a negative or null result; state it as a finding with its value ("we can rule out gains above 1%").
- Match length to the venue: Slack answer in 3 lines, memo in one page, deck in one claim per slide.
- If the evidence does not support a recommendation, say so and recommend the cheapest test that would.

See `references/example.md` for a before and after. Ask who the audience is and what decision is pending if either is unclear.
