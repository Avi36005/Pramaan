## stress_fresh_v4 (N=300, kinds {'answerable': 258, 'conflict': 20, 'missing': 22})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 279 | 37 | 0.8674 (0.8226–0.9022) | 0.1233 (0.0908–0.1654) | 6 (0.02) | 15 (0.05) |
| B1 | 275 | 24 | 0.9127 (0.8734–0.9407) | 0.08 (0.0543–0.1163) | 4 (0.0133) | 21 (0.07) |
| V1 | 268 | 19 | 0.9291 (0.8919–0.9541) | 0.0633 (0.0409–0.0968) | 11 (0.0367) | 21 (0.07) |
| V2 | 236 | 0 | 1.0 (0.984–1.0) | 0.0 (0.0–0.0126) | 43 (0.1433) | 21 (0.07) |
| V3 | 236 | 0 | 1.0 (0.984–1.0) | 0.0 (0.0–0.0126) | 43 (0.1433) | 21 (0.07) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 15, only in B1 2, p=0.00235
- B1 vs V1: wrong only in B1 5, only in V1 0, p=0.0625
- V1 vs V2: wrong only in V1 19, only in V2 0, p=4e-06
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 37, only in V3 0, p=0.0
- B1 vs V3: wrong only in B1 24, only in V3 0, p=0.0
- V1 vs V3: wrong only in V1 19, only in V3 0, p=4e-06

Matched coverage (V3 risk sweep):

- B0: coverage 0.93, wrong 37 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 258, 'coverage': 0.86, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.9167, wrong 24 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 258, 'coverage': 0.86, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.8933, wrong 19 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 258, 'coverage': 0.86, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.7867, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.4, 'accepted': 236, 'coverage': 0.7867, 'wrong': 0} 

Unnecessary reviews (answerable, B0 right, V3 not accepted): 15 (clean scans 5); V3's own value was right on 13.
Reason codes: {'EXPLICIT_BALANCE': 15, 'MATH_UNCHECKED': 13, 'AUDIT_CONFIRMED': 13, 'SUMMARY_MATH_CONFLICT': 13, 'MATH_MISMATCH': 2, 'REREAD_UNRESOLVED': 2}
By scenario: {'prior': 11, 'payment_credit': 1, 'multi': 2, 'advance': 1}

Wrong accepted (V2, V3):


## stress_fresh_v3code (N=300, kinds {'answerable': 258, 'conflict': 20, 'missing': 22})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 279 | 37 | 0.8674 (0.8226–0.9022) | 0.1233 (0.0908–0.1654) | 6 (0.02) | 15 (0.05) |
| B1 | 275 | 24 | 0.9127 (0.8734–0.9407) | 0.08 (0.0543–0.1163) | 4 (0.0133) | 21 (0.07) |
| V1 | 268 | 19 | 0.9291 (0.8919–0.9541) | 0.0633 (0.0409–0.0968) | 11 (0.0367) | 21 (0.07) |
| V2 | 255 | 6 | 0.9765 (0.9496–0.9892) | 0.02 (0.0092–0.0429) | 24 (0.08) | 21 (0.07) |
| V3 | 255 | 6 | 0.9765 (0.9496–0.9892) | 0.02 (0.0092–0.0429) | 24 (0.08) | 21 (0.07) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 15, only in B1 2, p=0.00235
- B1 vs V1: wrong only in B1 5, only in V1 0, p=0.0625
- V1 vs V2: wrong only in V1 13, only in V2 0, p=0.000244
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 32, only in V3 1, p=0.0
- B1 vs V3: wrong only in B1 18, only in V3 0, p=8e-06
- V1 vs V3: wrong only in V1 13, only in V3 0, p=0.000244

Matched coverage (V3 risk sweep):

- B0: coverage 0.93, wrong 37 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 263, 'coverage': 0.8767, 'wrong': 12} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.9167, wrong 24 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 263, 'coverage': 0.8767, 'wrong': 12} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.8933, wrong 19 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 263, 'coverage': 0.8767, 'wrong': 12} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.85, wrong 6 | V3 at ≤ that coverage: {'risk_threshold': 0.45, 'accepted': 255, 'coverage': 0.85, 'wrong': 6} 

Unnecessary reviews (answerable, B0 right, V3 not accepted): 2 (clean scans 1); V3's own value was right on 2.
Reason codes: {'EXPLICIT_BALANCE': 2, 'MATH_MISMATCH': 2, 'REREAD_UNRESOLVED': 2}
By scenario: {'multi': 2}

Wrong accepted (V2, V3):

- V2 122b941fbbe2: pred 166315306 gold 166315305 (answerable, clean, blur) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V2 3e940d4e338e: pred 88447116 gold 68447116 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V2 79e104ac8fca: pred -680000 gold 68281088 (answerable, advance, skew) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V2 a982cc48d42a: pred 125000083 gold 125966683 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V2 dd5054050e01: pred 67271094 gold 57271094 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V2 eca4de539bea: pred 67923936 gold 57923936 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 122b941fbbe2: pred 166315306 gold 166315305 (answerable, clean, blur) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 3e940d4e338e: pred 88447116 gold 68447116 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 79e104ac8fca: pred -680000 gold 68281088 (answerable, advance, skew) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 a982cc48d42a: pred 125000083 gold 125966683 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 dd5054050e01: pred 67271094 gold 57271094 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 eca4de539bea: pred 67923936 gold 57923936 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']

## intl_fresh_v4 (N=180, kinds {'conflict': 20, 'answerable': 140, 'missing': 20})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 145 | 29 | 0.8 (0.7275–0.857) | 0.1611 (0.1146–0.2218) | 24 (0.1333) | 11 (0.0611) |
| B1 | 153 | 19 | 0.8758 (0.8142–0.919) | 0.1056 (0.0686–0.159) | 7 (0.0389) | 20 (0.1111) |
| V1 | 150 | 17 | 0.8867 (0.826–0.928) | 0.0944 (0.0598–0.146) | 10 (0.0556) | 20 (0.1111) |
| V2 | 112 | 1 | 0.9911 (0.9512–0.9984) | 0.0056 (0.001–0.0308) | 48 (0.2667) | 20 (0.1111) |
| V3 | 112 | 1 | 0.9911 (0.9512–0.9984) | 0.0056 (0.001–0.0308) | 48 (0.2667) | 20 (0.1111) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 13, only in B1 3, p=0.021271
- B1 vs V1: wrong only in B1 2, only in V1 0, p=0.5
- V1 vs V2: wrong only in V1 16, only in V2 0, p=3.1e-05
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 29, only in V3 1, p=0.0
- B1 vs V3: wrong only in B1 18, only in V3 0, p=8e-06
- V1 vs V3: wrong only in V1 16, only in V3 0, p=3.1e-05

Matched coverage (V3 risk sweep):

- B0: coverage 0.8056, wrong 29 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 116, 'coverage': 0.6444, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.85, wrong 19 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 116, 'coverage': 0.6444, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.8333, wrong 17 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 116, 'coverage': 0.6444, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.6222, wrong 1 | V3 at ≤ that coverage: {'risk_threshold': 0.45, 'accepted': 112, 'coverage': 0.6222, 'wrong': 1} 

Unnecessary reviews (answerable, B0 right, V3 not accepted): 25 (clean scans 12); V3's own value was right on 1.
Reason codes: {'EXPLICIT_BALANCE': 23, 'MATH_UNCHECKED': 22, 'AUDIT_CONFLICT': 22, 'REREAD_UNRESOLVED': 2, 'FIELD_MISSING': 1, 'MATH_MISMATCH': 1, 'ADJUSTMENT_WITHOUT_BALANCE': 1}
By scenario: {'prior': 9, 'paid_full': 1, 'multi': 13, 'clean': 1, 'advance': 1}

Wrong accepted (V2, V3):

- V2 id39f9340d35: pred -4210200 gold 0 (answerable, paid_full, skew) ['EXPLICIT_BALANCE', 'MATH_MATCH']
- V3 id39f9340d35: pred -4210200 gold 0 (answerable, paid_full, skew) ['EXPLICIT_BALANCE', 'MATH_MATCH']

## intl_fresh_v3code (N=180, kinds {'conflict': 20, 'answerable': 140, 'missing': 20})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 145 | 29 | 0.8 (0.7275–0.857) | 0.1611 (0.1146–0.2218) | 24 (0.1333) | 11 (0.0611) |
| B1 | 153 | 19 | 0.8758 (0.8142–0.919) | 0.1056 (0.0686–0.159) | 7 (0.0389) | 20 (0.1111) |
| V1 | 150 | 17 | 0.8867 (0.826–0.928) | 0.0944 (0.0598–0.146) | 10 (0.0556) | 20 (0.1111) |
| V2 | 112 | 1 | 0.9911 (0.9512–0.9984) | 0.0056 (0.001–0.0308) | 48 (0.2667) | 20 (0.1111) |
| V3 | 111 | 1 | 0.991 (0.9507–0.9984) | 0.0056 (0.001–0.0308) | 49 (0.2722) | 20 (0.1111) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 13, only in B1 3, p=0.021271
- B1 vs V1: wrong only in B1 2, only in V1 0, p=0.5
- V1 vs V2: wrong only in V1 16, only in V2 0, p=3.1e-05
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 29, only in V3 1, p=0.0
- B1 vs V3: wrong only in B1 18, only in V3 0, p=8e-06
- V1 vs V3: wrong only in V1 16, only in V3 0, p=3.1e-05

Matched coverage (V3 risk sweep):

- B0: coverage 0.8056, wrong 29 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 116, 'coverage': 0.6444, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.85, wrong 19 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 116, 'coverage': 0.6444, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.8333, wrong 17 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 116, 'coverage': 0.6444, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.6222, wrong 1 | V3 at ≤ that coverage: {'risk_threshold': 0.75, 'accepted': 112, 'coverage': 0.6222, 'wrong': 1} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.

Unnecessary reviews (answerable, B0 right, V3 not accepted): 25 (clean scans 12); V3's own value was right on 1.
Reason codes: {'EXPLICIT_BALANCE': 23, 'MATH_UNCHECKED': 22, 'AUDIT_CONFLICT': 22, 'REREAD_UNRESOLVED': 2, 'FIELD_MISSING': 1, 'MATH_MISMATCH': 1, 'ADJUSTMENT_WITHOUT_BALANCE': 1}
By scenario: {'prior': 9, 'paid_full': 1, 'multi': 13, 'clean': 1, 'advance': 1}

Wrong accepted (V2, V3):

- V2 id39f9340d35: pred -4210200 gold 0 (answerable, paid_full, skew) ['EXPLICIT_BALANCE', 'MATH_MATCH']
- V3 id39f9340d35: pred -4210200 gold 0 (answerable, paid_full, skew) ['EXPLICIT_BALANCE', 'MATH_MATCH']
