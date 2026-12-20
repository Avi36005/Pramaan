## stress_test (N=300, kinds {'missing': 22, 'answerable': 258, 'conflict': 20})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 282 | 30 | 0.8936 (0.8522–0.9245) | 0.1 (0.0709–0.1392) | 5 (0.0167) | 13 (0.0433) |
| B1 | 275 | 23 | 0.9164 (0.8776–0.9436) | 0.0767 (0.0516–0.1124) | 5 (0.0167) | 20 (0.0667) |
| V1 | 272 | 20 | 0.9265 (0.8892–0.9519) | 0.0667 (0.0436–0.1007) | 8 (0.0267) | 20 (0.0667) |
| V2 | 254 | 2 | 0.9921 (0.9717–0.9978) | 0.0067 (0.0018–0.024) | 26 (0.0867) | 20 (0.0667) |
| V3 | 252 | 1 | 0.996 (0.9779–0.9993) | 0.0033 (0.0006–0.0186) | 28 (0.0933) | 20 (0.0667) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 10, only in B1 3, p=0.092285
- B1 vs V1: wrong only in B1 3, only in V1 0, p=0.25
- V1 vs V2: wrong only in V1 18, only in V2 0, p=8e-06
- V2 vs V3: wrong only in V2 1, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 29, only in V3 0, p=0.0
- B1 vs V3: wrong only in B1 22, only in V3 0, p=0.0
- V1 vs V3: wrong only in V1 19, only in V3 0, p=4e-06

Matched coverage (V3 risk sweep):

- B0: coverage 0.94, wrong 30 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 260, 'coverage': 0.8667, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.9167, wrong 23 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 260, 'coverage': 0.8667, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.9067, wrong 20 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 260, 'coverage': 0.8667, 'wrong': 8} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.8467, wrong 2 | V3 at ≤ that coverage: {'risk_threshold': 0.4, 'accepted': 254, 'coverage': 0.8467, 'wrong': 2} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.

Unnecessary reviews (answerable, B0 right, V3 not accepted): 3 (clean scans 0); V3's own value was right on 0.
Reason codes: {'FIELD_MISSING': 1, 'DUPLICATE_CONFLICTING_TARGET': 1, 'REREAD_UNRESOLVED': 1, 'EXPLICIT_BALANCE': 1, 'MATH_UNCHECKED': 1, 'AUDIT_CONFIRMED': 1, 'RISK_ABOVE_THRESHOLD': 1}
By scenario: {'advance': 2, 'prior': 1}

Wrong accepted (V2, V3):

- V2 2f82a802fb29: pred 148003448 gold 149003448 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V2 d123580edce1: pred 38645700 gold 36645700 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']
- V3 2f82a802fb29: pred 148003448 gold 149003448 (answerable, prior, photocopy) ['EXPLICIT_BALANCE', 'MATH_UNCHECKED', 'AUDIT_CONFIRMED']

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


## invoice_totals_v2 (N=100, kinds {'answerable': 100})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 91 | 0 | 1.0 (0.9595–1.0) | 0.0 (0.0–0.037) | 1 (0.01) | 8 (0.08) |
| B1 | 100 | 0 | 1.0 (0.963–1.0) | 0.0 (0.0–0.037) | 0 (0.0) | 0 (0.0) |
| V1 | 100 | 0 | 1.0 (0.963–1.0) | 0.0 (0.0–0.037) | 0 (0.0) | 0 (0.0) |
| V2 | 84 | 0 | 1.0 (0.9563–1.0) | 0.0 (0.0–0.037) | 16 (0.16) | 0 (0.0) |
| V3 | 36 | 0 | 1.0 (0.9036–1.0) | 0.0 (0.0–0.037) | 64 (0.64) | 0 (0.0) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 0, only in B1 0, p=1.0
- B1 vs V1: wrong only in B1 0, only in V1 0, p=1.0
- V1 vs V2: wrong only in V1 0, only in V2 0, p=1.0
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 0, only in V3 0, p=1.0
- B1 vs V3: wrong only in B1 0, only in V3 0, p=1.0
- V1 vs V3: wrong only in V1 0, only in V3 0, p=1.0

Matched coverage (V3 risk sweep):

- B0: coverage 0.91, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.55, 'accepted': 84, 'coverage': 0.84, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 1.0, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 100, 'coverage': 1.0, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 1.0, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 100, 'coverage': 1.0, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.84, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.55, 'accepted': 84, 'coverage': 0.84, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.

Unnecessary reviews (answerable, B0 right, V3 not accepted): 57 (clean scans 57); V3's own value was right on 57.
Reason codes: {'EXPLICIT_BALANCE': 47, 'MATH_UNCHECKED': 47, 'AUDIT_UNRESOLVED': 47, 'RISK_ABOVE_THRESHOLD': 47, 'TOTAL_AS_PAYABLE_NO_ADJUSTMENT': 10, 'MATH_MATCH': 10, 'AUDIT_BLANK_TARGET': 10}
By scenario: {'deposit': 18, 'discount_shipping': 10, 'simple': 9, 'previous_balance': 20}

Wrong accepted (V2, V3):


## invoice_totals_v1 (N=100, kinds {'answerable': 100})

| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |
|---|---|---|---|---|---|---|
| B0 | 91 | 0 | 1.0 (0.9595–1.0) | 0.0 (0.0–0.037) | 1 (0.01) | 8 (0.08) |
| B1 | 49 | 0 | 1.0 (0.9273–1.0) | 0.0 (0.0–0.037) | 22 (0.22) | 29 (0.29) |
| V1 | 48 | 0 | 1.0 (0.9259–1.0) | 0.0 (0.0–0.037) | 23 (0.23) | 29 (0.29) |
| V2 | 40 | 0 | 1.0 (0.9124–1.0) | 0.0 (0.0–0.037) | 31 (0.31) | 29 (0.29) |
| V3 | 15 | 0 | 1.0 (0.7961–1.0) | 0.0 (0.0–0.037) | 56 (0.56) | 29 (0.29) |

Paired exact McNemar on wrong-accepted pages:

- B0 vs B1: wrong only in B0 0, only in B1 0, p=1.0
- B1 vs V1: wrong only in B1 0, only in V1 0, p=1.0
- V1 vs V2: wrong only in V1 0, only in V2 0, p=1.0
- V2 vs V3: wrong only in V2 0, only in V3 0, p=1.0
- B0 vs V3: wrong only in B0 0, only in V3 0, p=1.0
- B1 vs V3: wrong only in B1 0, only in V3 0, p=1.0
- V1 vs V3: wrong only in V1 0, only in V3 0, p=1.0

Matched coverage (V3 risk sweep):

- B0: coverage 0.91, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 49, 'coverage': 0.49, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- B1: coverage 0.49, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 1.0, 'accepted': 49, 'coverage': 0.49, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V1: coverage 0.48, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.55, 'accepted': 40, 'coverage': 0.4, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.
- V2: coverage 0.4, wrong 0 | V3 at ≤ that coverage: {'risk_threshold': 0.55, 'accepted': 40, 'coverage': 0.4, 'wrong': 0} — V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead.

Unnecessary reviews (answerable, B0 right, V3 not accepted): 77 (clean scans 77); V3's own value was right on 31.
Reason codes: {'EXPLICIT_BALANCE': 25, 'MATH_UNCHECKED': 25, 'AUDIT_UNRESOLVED': 25, 'RISK_ABOVE_THRESHOLD': 25, 'FIELD_MISSING': 24, 'AMOUNT_UNPARSEABLE': 22, 'REREAD_PARSE_BAD_SHAPE': 11, 'REREAD_UNRESOLVED': 11, 'TOTAL_AS_PAYABLE_NO_ADJUSTMENT': 6, 'MATH_MATCH': 6, 'AUDIT_BLANK_TARGET': 6}
By scenario: {'deposit': 23, 'simple': 16, 'discount_shipping': 14, 'previous_balance': 24}

Wrong accepted (V2, V3):

