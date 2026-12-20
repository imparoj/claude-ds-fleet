#!/usr/bin/env python3
"""UserPromptSubmit hook: when a prompt clearly matches a ds-fleet skill, remind Claude to load it.
Claude often answers data science questions from memory and skips the skills; this nudges it. Local regex only,
no network, no logging. Set DS_FLEET_NO_ROUTE=1 to turn it off. Silent (no output) when nothing matches. python3 route.py --selftest"""
import json, os, re, sys

I = re.I
RULES = {
    "ab-test": r"(new|old) (flow|page|design|version|layout|variant).{0,100}(better|worse|really|win)|(half|50%|a (small )?fraction) of (our |the )?(users|visitors|traffic).{0,120}(better|worse|win|lift)|roll(ed)? out to (half|50%)|a/?b[- ]?test|split test|\bSRM\b|sample ratio|minimum detectable|\bMDE\b|statistical power|(is|are) (that|this|it|these) (statistically )?significant|control\b.{0,80}\bvariant|variant\b.{0,80}\bcontrol|experiment.{0,60}(lift|significan|p-?value|ship)",
    "causal-inference": r"roll(ed)? out .{0,80}(only|but not|nowhere else|just in)|(estimate|measure|figure out|quantify).{0,50}(lift|impact|effect|incremental)|how much (it|this|that|the \w+) (lifted|raised|increased|improved|reduced)|what.s the (true )?(impact|effect) of|difference.in.differences|\bdid\b.{0,3}\bestimat|synthetic control|regression discontinuity|instrumental variable|propensity (score|match)|\bcausal(ly)?\b|(no|without|not) (a )?randomi[sz]|counterfactual|did (the|our|this|that) .{0,50}(cause|raise|lower|increase|reduce|improve)",
    "ml-workflow": r"(accuracy|auc|f1|score).{0,60}(99|98|97)\s?%?|(tank|fail|drop|degrad)\w* in (prod|production)|works in (training|validation) but|overfit|random forest|xgboost|lightgbm|feature engineering|class imbalance|hyperparameter|leak(age|ing|y)?\b.{0,80}(model|feature|train|valid|auc|split)|(model|auc|valid\w*|accuracy).{0,80}leak|too good to be true|train.?test split|cross.?validat|(gradient.boost|xgboost|random forest|lightgbm).{0,80}(build|tune|overfit|baseline|auc)|\bauc\b.{0,20}0\.9[5-9]|(build|train|fit|develop|create|set up)\w*\b.{0,40}\b(model|classifier|regressor)|predict\w* (which|whether|who|if|how much)\b.{0,80}\bfrom\b|which (model|algorithm) (should|to)|(split|validat\w+) (strateg|scheme|properly)|(right|best|correct) way to (validate|split (and validate|(my|the|our) (data|train)))|(training|train) pipeline|positive rate|(baseline|logistic).{0,60}(tune|tuning)|(impute|imputing|scal(e|ing)|normali[sz]e|standardi[sz]e)\b.{0,50}\b(before|after)\b.{0,30}\bsplit|predict\w* (which|who|whether)\b.{0,60}\bwill\b|(logistic regression|gradient boosting|decision tree|\bsvm\b|neural net)\b.{0,60}\b(or|vs|versus|between)\b|\b(regression|classification|prediction) model\b|(same|duplicate|repeat)\w* (customers|users|patients|rows|entities).{0,60}\b(both|train|test|fold)|(labels?|positives?|fraud|defaults?)\b.{0,40}\bonly [\d.]+ ?%|only [\d.]+ ?% (of (my |the )?rows )?(are )?(positive|fraud|labels)|accuracy (mislead|is misleading)|\bsmote\b|\bhold-?out (set|score|auc|is)|\b(cv|validation) (score|auc|loss|error)\b|gradient boost|(encode|encoding)\b.{0,40}categorical|categorical.{0,40}\b(encode|encoding)|(tree|boosted) model|keep adding features|(impute|scal(e|ing)|normali[sz]e|standardi[sz]e)\w*\b.{0,60}\b(full|whole|entire|all (of )?the) (data|dataset)|(rows|samples)\b.{0,40}\b(train|training) (on|with)\b",
    "model-eval": r"predicted probabilit|true labels|reliable are (the|these|my) (probabilit|predictions|scores)|(approval|decision) cutoff|decision threshold|precision.recall|\broc\b|(model|classifier|fraud model|predictions?).{0,80}(any good|calibrat|threshold|precision|recall|\bauc\b)|calibration|reliability (curve|diagram)|\bECE\b|(pick|choose|set|where should).{0,30}(cutoff|threshold)|confusion matrix|\bpreds?\.csv",
    "forecasting": r"project\b.{0,60}(next|coming) ?\d* ?(month|week|quarter|year)s?|next \d+ (weeks|months|quarters|years)|projection|forecast|predict (the )?next (week|month|quarter|year)|time.series|seasonal(ity)?|\bARIMA\b|\bprophet\b|backtest",
    "data-profile": r"sanity.check .{0,60}(file|csv|data|export|sheet)|anything (weird|off|wrong)|before i (send|share|upload|load|use) .{0,60}\.(csv|xlsx|tsv|parquet)|\.(csv|xlsx|tsv|parquet)\b.{0,50}(weird|off\b|ok\b|okay)|(check|look over|audit|clean|validate|inspect|profile)\b.{0,60}\.(csv|tsv|xlsx|parquet)|\.(csv|tsv|xlsx)\b.{0,80}(clean|safe to|quality|wrong with|issues|problems)|data quality|is (this|my|the) data (clean|ok|okay|good|safe)",
    "metric-investigation": r"(fell|dropped|declined|tanked|dipped|plunged|cratered) (sharply|significantly|hard|by|in|last|this)|what.s driving|what is driving|what happened to .{0,40}(metric|conversion|revenue|signups|traffic|sales|orders)|why .{0,40}(down|lower)\b|why (did|has|have|is|are|was|were)\b.{0,80}(drop|fell|fall|spik|declin|decreas|increas|jump|chang|down|up)\b|(dropped|fell|spiked|declined|jumped|tanked) (by|from|\d)|mix shift|simpson|from [\d.]+ ?% to [\d.]+ ?%|week.over.week.{0,40}(drop|fell|dropped|decline)",
    "cohort-retention": r"(signed up|joined|registered|subscribed) in \w+.{0,100}(still|came back|return|active|using)|what (fraction|share|percent\w*) .{0,60}(still|return|come back)|lifetime value curve|how long (do|does) (users|customers) (stay|last)|\bretention\b|(?<!predict )(?<!predicts )(?<!predicting )\bchurn\b(?! model)|\bcohorts?\b|kaplan|survival (curve|analysis)|time to (convert|churn|event|first)|still (coming back|active)|come back after",
    "segmentation": r"natural group(ing)?s?|find group|group(ing)?s? (of )?(shoppers|customers|users|accounts)|target differently|\bsegment(s|ation)?\b.{0,60}(customer|user|account)|(customer|user)s?\b.{0,60}(segment|cluster|group(s)? (them )?(into)?)|k.?means|\bcluster(ing|s)?\b|\bpersonas?\b|group our customers",
    "notebook-to-report": r"clean (write.?up|report)|dead ends.{0,60}(rerun|report|write)|(rerun|re-run).{0,30}(notebook|analysis)|\.ipynb\b|jupyter notebook|(clean up|tidy|turn|convert).{0,30}(notebook|analysis) (into|to)? ?(a )?(report|something)|make (this|my) (notebook|analysis) reproducible",
    "stakeholder-readout": r"(brief|talking points|update|pitch|slides for)\b.{0,60}(cfo|ceo|vp|exec|board|leadership|director|manager)|(she|he|they).s not technical|not (very )?technical|(present|write up|write|explain|summari[sz]e)\b.{0,70}(results?|findings|analysis|test|experiment)\b.{0,70}(vp|exec|manager|stakeholder|leadership|non.?technical|board|ceo|cfo|director)|(vp|exec|stakeholder|manager|ceo)\b.{0,60}(hates?|doesn.t (like|get)|non.?technical)",
}
COMPILED = {k: re.compile(v, I) for k, v in RULES.items()}


def match(prompt):
    return [k for k, rx in COMPILED.items() if rx.search(prompt)]


def message(names):
    sk = ", ".join(f"ds-fleet:{n}" for n in names)
    return (f"ds-fleet routing note: this request looks like a match for {sk}. Call the Skill tool with it before answering, "
            "even if you could answer from memory: the skill carries validity checks and tested scripts. "
            "If the match is wrong (the question is only conceptual or about something else), ignore this note.")


def selftest():
    pos = {
        "ab-test": ["ok so our checkout test ran 3 weeks. control 12,030 users 601 orders, variant 11,950 users 668 orders. is that significant or am i fooling myself", "how many users do i need per arm to detect a lift in our A/B test", "the SRM looks off in this experiment"],
        "causal-inference": ["we launched free shipping in the midwest stores in march but not the south. no randomization. how do i figure out if it actually raised sales", "can I use difference-in-differences here"],
        "ml-workflow": ["my gradient boosted churn model gets 0.98 AUC on validation, seems way too good, what should i check", "I think there is leakage in my features", "i'm training a model to predict which support tickets escalate. what's the right way to split and validate", "build me a model that predicts churn from train.csv", "can I standardize features on the full dataset and then do the split?", "only 2% of my rows are positive. will accuracy mislead me", "the same patient shows up several times in my data. how do I cross validate"],
        "model-eval": ["I have a fraud model. preds.csv has y and score columns. is the model any good and where should i set the cutoff", "is my classifier calibrated"],
        "forecasting": ["need a forecast of weekly signups for next 12 weeks, I have 3 years of history in a csv", "does this series have seasonality"],
        "data-profile": ["can you look over orders.csv and tell me if it's safe to build a dashboard on it", "is this data clean"],
        "metric-investigation": ["conversion went from 3.8% to 3.2% last week, d.csv has country/week/orders/sessions. why", "why did signups drop last week"],
        "cohort-retention": ["I have a table of user_id and login dates. how many of each signup week's cohort is still coming back after 4 weeks", "plot a retention curve"],
        "segmentation": ["I want to group our customers into types based on purchase frequency, basket size and recency. how many groups should I use", "run k-means on these users"],
        "notebook-to-report": ["my analysis.ipynb is a mess of half-run cells, can you turn it into something my team can read and rerun"],
        "_heldout1": ["we shipped a new onboarding flow to half our users last month. 4,100 completed in the new flow vs 3,900 in the old, 10k each. is the new one really better?",
            "our new loyalty program rolled out to stores in Texas in june, nowhere else. what's the right way to estimate how much it lifted basket size?",
            "validation accuracy on my random forest is 99% but it tanks in production. where could i have gone wrong in how i set this up",
            "here are my predicted probabilities and true labels for loan default. how reliable are these probabilities and what approval cutoff makes sense",
            "can you project our monthly active users for the next 6 months from the last 4 years of monthly counts",
            "before i send sales_export.csv to finance, can you sanity check it for anything weird",
            "revenue per visitor fell sharply in week 12. orders, visitors by channel are in channels.csv. what's driving it",
            "of the people who signed up in january, what fraction were still using the app in march? i have signup and activity timestamps",
            "need to brief the CFO on why the churn analysis matters. she's not technical, give me the talking points"],
        "stakeholder-readout": ["i have to present the pricing test results to our VP tomorrow, she hates stats. help me write it up"],
    }
    for want, ps in pos.items():
        for p in ps: assert (want in match(p)) or want.startswith('_') and match(p), (want, p, match(p))
    neg = ["write a python function that merges two sorted lists", "what's the best way to split a monorepo", "how do I train for a marathon", "build a REST API in flask", "what's the difference between a left join and an inner join in sql", "fix the typo in my readme: 'recieve' should be 'receive'",
           "explain what a p-value is to my non-technical manager", "write a SQL query that counts orders per customer per month", "build a React component that shows a sortable table",
           "what is the capital of Australia and what's its population", "summarize the key ideas of the book Thinking Fast and Slow", "compute the mean and standard deviation of [4, 8, 15, 16, 23, 42]",
           "my kitchen sink has a leak under the cabinet", "how do I write a unit test for this function", "refactor this class to use dependency injection"]
    for p in neg: assert match(p) == [], (p, match(p))
    out = json.loads(run(json.dumps({"prompt": pos["ab-test"][0]})))
    assert "ds-fleet:ab-test" in out["hookSpecificOutput"]["additionalContext"] and run(json.dumps({"prompt": neg[0]})) == ""
    print("ok")


def run(raw):
    if os.environ.get("DS_FLEET_NO_ROUTE"): return ""
    try: prompt = json.loads(raw).get("prompt", "")
    except ValueError: return ""
    names = match(prompt)
    return json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": message(names)}}) if names else ""


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest()
    else:
        out = run(sys.stdin.read())
        if out: print(out)
