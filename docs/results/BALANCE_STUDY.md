# Exploratory balance reconciliation

Run `python scripts/track3/balance_study.py` from the installed project. This is a replay analysis only. Original v4 results and dashboard remain unchanged.

The candidate checks whether a printed prior balance explains a mismatch. It requires direct and structured reads to agree, a recognised balance label, consistent currency, one total, one adjustment and one payable. The sum must match exactly. No new reads were made.

| Set | Original accepts | Extra accepts | Extra source invoices | Added errors | Resulting coverage |
|---|---:|---:|---:|---:|---:|
| Stress calibration |139|11|7|0|83.33%|
| International calibration |82|3|2|0|70.83%|
| Stress replay |236|8|4|0|81.33%|
| International replay |112|0|0|0|62.22%|

The 300 stress pages now yield 244 accepts, 35 reviews and 21 abstentions in the simulation. The international paid-in-full error remains. Both replay sets were previously examined. These are exploratory measurements with correlated variants. Validate on new sources before changing the frozen policy.
