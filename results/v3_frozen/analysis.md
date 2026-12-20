## intl_heldout (N=180, kinds {'answerable': 140, 'conflict': 20, 'missing': 20})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 130 | 24 | 0.8154 (0.74–0.8727) | 0.1333 (0.0913–0.1907) | 38 (0.2111) | 12 (0.0667) |
| B1 | 151 | 19 | 0.8742 (0.8118–0.9179) | 0.1056 (0.0686–0.159) | 11 (0.0611) | 18 (0.1) |
| V1 | 147 | 19 | 0.8707 (0.8069–0.9157) | 0.1056 (0.0686–0.159) | 15 (0.0833) | 18 (0.1) |
| V2 | 108 | 1 | 0.9907 (0.9494–0.9984) | 0.0056 (0.001–0.0308) | 54 (0.3) | 18 (0.1) |
| V3 | 107 | 1 | 0.9907 (0.9489–0.9983) | 0.0056 (0.001–0.0308) | 55 (0.3056) | 18 (0.1) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 9, only in B1 4, p=0.266846
- B1 vs V1: wrong only in B1 0, only in V1 0, p=1.0
- V1 vs V2: wrong only in V1 18, only in V2 0, p=8e-06
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 23, only in V3 0, p=0.0
- B1 vs V3: wrong only in B1 18, only in V3 0, p=8e-06
- V1 vs V3: wrong only in V1 18, only in V3 0, p=8e-06

Matched coverage (V3 risk sweep):

- B0: coverage 0.7222, wrong 24 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 115, 'coverage': 0.6389, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.8389, wrong 19 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 115, 'coverage': 0.6389, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.8167, wrong 19 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 115, 'coverage': 0.6389, 'wrong': 4} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.6, wrong 1 | V3 at ≤ that coverage: {'risk_threshold': 0.6, 'accepted': 108, 'coverage': 0.6, 'wrong': 1} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.

Unnecessary reviews (answerable, B0 right, V3 not accepted): 22 (clean scans 12); V3's own value was right on 2.
Reason codes: {'EXPLICIT_BALANCE': 19, 'MATH_UNCHECKED': 18, 'AUDIT_CONFLICT': 17, 'REREAD_UNRESOLVED': 4, 'ADJUSTMENT_WITHOUT_BALANCE': 2, 'FIELD_MISSING': 1, 'MATH_MISMATCH': 1, 'ADJUSTMENT_UNRECONCILED': 1}
By scenario: {'multi': 6, 'prior': 13, 'advance': 2, 'paid_full': 1}

Wrong accepted (V2, V3):

- V2 i74720bb3f7d: pred 7711895 gold None (conflict, prior, conflict) ['EXPLICIT_BALANCE', 'MATH_MATCH']
- V3 i74720bb3f7d: pred 7711895 gold None (conflict, prior, conflict) ['EXPLICIT_BALANCE', 'MATH_MATCH']

## stress_test (N=300, kinds {'missing': 22, 'answerable': 258, 'conflict': 20})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 282 | 30 | 0.8936 (0.8522–0.9245) | 0.1 (0.0709–0.1392) | 5 (0.0167) | 13 (0.0433) |
| B1 | 275 | 23 | 0.9164 (0.8776–0.9436) | 0.0767 (0.0516–0.1124) | 5 (0.0167) | 20 (0.0667) |
| V1 | 272 | 20 | 0.9265 (0.8892–0.9519) | 0.0667 (0.0436–0.1007) | 8 (0.0267) | 20 (0.0667) |
| V2 | 254 | 2 | 0.9921 (0.9717–0.9978) | 0.0067 (0.0018–0.024) | 26 (0.0867) | 20 (0.0667) |
| V3 | 254 | 2 | 0.9921 (0.9717–0.9978) | 0.0067 (0.0018–0.024) | 26 (0.0867) | 20 (0.0667) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 10, only in B1 3, p=0.092285
- B1 vs V1: wrong only in B1 3, only in V1 0, p=0.25
- V1 vs V2: wrong only in V1 18, only in V2 0, p=8e-06
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 29, only in V3 1, p=0.0
- B1 vs V3: wrong only in B1 21, only in V3 0, p=1e-06
- V1 vs V3: wrong only in V1 18, only in V3 0, p=8e-06

Matched coverage (V3 risk sweep):

- B0: coverage 0.94, wrong 30 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 260, 'coverage': 0.8667, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.9167, wrong 23 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 260, 'coverage': 0.8667, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.9067, wrong 20 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 260, 'coverage': 0.8667, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.8467, wrong 2 | V3 at ≤ that coverage: {'risk_threshold': 0.4, 'accepted': 254, 'coverage': 0.8467, 'wrong': 2} 

Unnecessary reviews (answerable, B0 right, V3 not accepted): 2 (clean scans 0); V3's own value was right on 0.
Reason codes: {'FIELD_MISSING': 1, 'DUPLICATE_CONFLICTING_TARGET': 1, 'REREAD_UNRESOLVED': 1}
By scenario: {'advance': 2}

Wrong accepted (V2, V3):

- V2 2f82a802fb29: pred 148003448 gold 149003448 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V2 d123580edce1: pred 38645700 gold 36645700 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 2f82a802fb29: pred 148003448 gold 149003448 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 d123580edce1: pred 38645700 gold 36645700 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']

## invoice_totals (N=100, kinds {'answerable': 100})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 91 | 0 | 1.0 (0.9595–1.0) | 0.0 (0.0–0.037) | 1 (0.01) | 8 (0.08) |
| B1 | 100 | 0 | 1.0 (0.963–1.0) | 0.0 (0.0–0.037) | 0 (0.0) | 0 (0.0) |
| V1 | 100 | 0 | 1.0 (0.963–1.0) | 0.0 (0.0–0.037) | 0 (0.0) | 0 (0.0) |
| V2 | 100 | 0 | 1.0 (0.963–1.0) | 0.0 (0.0–0.037) | 0 (0.0) | 0 (0.0) |
| V3 | 100 | 0 | 1.0 (0.963–1.0) | 0.0 (0.0–0.037) | 0 (0.0) | 0 (0.0) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 0, only in B1 0, p=1.0
- B1 vs V1: wrong only in B1 0, only in V1 0, p=1.0
- V1 vs V2: wrong only in V1 0, only in V2 0, p=1.0
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 0, only in V3 0, p=1.0
- B1 vs V3: wrong only in B1 0, only in V3 0, p=1.0
- V1 vs V3: wrong only in V1 0, only in V3 0, p=1.0

Matched coverage (V3 risk sweep):

- B0: coverage 0.91, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.3, 'accepted': 91, 'coverage': 0.91, 'wrong': 0} 
- B1: coverage 1.0, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.45, 'accepted': 100, 'coverage': 1.0, 'wrong': 0} 
- V1: coverage 1.0, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.45, 'accepted': 100, 'coverage': 1.0, 'wrong': 0} 
- V2: coverage 1.0, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.45, 'accepted': 100, 'coverage': 1.0, 'wrong': 0} 

Unnecessary reviews (answerable, B0 right, V3 not accepted): 0 (clean scans 0); V3's own value was right on 0.
Reason codes: {}
By scenario: {}

Wrong accepted (V2, V3):


## invoice_extraction (N=200, kinds {'answerable': 200})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 200 | 0 | 1.0 (0.9812–1.0) | 0.0 (0.0–0.0188) | 0 (0.0) | 0 (0.0) |
| B1 | 200 | 0 | 1.0 (0.9812–1.0) | 0.0 (0.0–0.0188) | 0 (0.0) | 0 (0.0) |
| V1 | 193 | 0 | 1.0 (0.9805–1.0) | 0.0 (0.0–0.0188) | 7 (0.035) | 0 (0.0) |
| V2 | 193 | 0 | 1.0 (0.9805–1.0) | 0.0 (0.0–0.0188) | 7 (0.035) | 0 (0.0) |
| V3 | 193 | 0 | 1.0 (0.9805–1.0) | 0.0 (0.0–0.0188) | 7 (0.035) | 0 (0.0) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 0, only in B1 0, p=1.0
- B1 vs V1: wrong only in B1 0, only in V1 0, p=1.0
- V1 vs V2: wrong only in V1 0, only in V2 0, p=1.0
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 0, only in V3 0, p=1.0
- B1 vs V3: wrong only in B1 0, only in V3 0, p=1.0
- V1 vs V3: wrong only in V1 0, only in V3 0, p=1.0

Matched coverage (V3 risk sweep):

- B0: coverage 1.0, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 200, 'coverage': 1.0, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 1.0, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 200, 'coverage': 1.0, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.965, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.1, 'accepted': 193, 'coverage': 0.965, 'wrong': 0} 
- V2: coverage 0.965, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.1, 'accepted': 193, 'coverage': 0.965, 'wrong': 0} 

Unnecessary reviews (answerable, B0 right, V3 not accepted): 7 (clean scans 7); V3's own value was right on 7.
Reason codes: {'EXPLICIT_TOTAL': 7, 'MATH_MISMATCH': 7, 'REREAD_UNRESOLVED': 7}
By scenario: {None: 7}

Wrong accepted (V2, V3):

