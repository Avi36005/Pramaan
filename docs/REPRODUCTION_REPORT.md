<!-- Output of python scripts/reproduce.py in a fresh git clone of commit 005c10c, new Python 3.12 venv from requirements-cpu.lock, macOS arm64, 2026-12-20. Public Hyperbots page images were not downloaded, so their two page-digest checks do not appear (50 checks instead of 52). -->
# Pramaan reproduction report

Result: **ALL CHECKS PASSED** · 50/50 checks

Label: REPLAY of stored Patram 1.5 outputs + independent re-scoring. Not a fresh GPU run.

| Section | Check | Result | Detail |
|---|---|---|---|
| integrity | results/calibration_v4: 27 files match SHA256SUMS | PASS |  |
| integrity | results/frozen_v2: 56 files match SHA256SUMS | PASS |  |
| integrity | results/v3_frozen: 47 files match SHA256SUMS | PASS |  |
| integrity | results/v4_fresh: 47 files match SHA256SUMS | PASS |  |
| integrity | data/built/hb_calib: 100/100 page digests | PASS |  |
| integrity | data/built/hb_dev: 120/120 page digests | PASS |  |
| integrity | data/built/intl_calib: 120/120 page digests | PASS |  |
| integrity | data/built/intl_calib_rest: 8/8 page digests | PASS |  |
| integrity | data/built/intl_dev: 90/90 page digests | PASS |  |
| integrity | data/built/intl_fresh: 180/180 page digests | PASS |  |
| integrity | data/built/intl_fresh_rest: 16/16 page digests | PASS |  |
| integrity | data/built/intl_fresh_rest2: 2/2 page digests | PASS |  |
| integrity | data/built/intl_fresh_rest3: 1/1 page digests | PASS |  |
| integrity | data/built/intl_heldout: 180/180 page digests | PASS |  |
| integrity | data/built/starter_dev: 20/20 page digests | PASS |  |
| integrity | data/built/stress_calibration: 180/180 page digests | PASS |  |
| integrity | data/built/stress_calibration_rest: 24/24 page digests | PASS |  |
| integrity | data/built/stress_calibration_rest2: 4/4 page digests | PASS |  |
| integrity | data/built/stress_dev: 90/90 page digests | PASS |  |
| integrity | data/built/stress_fresh: 300/300 page digests | PASS |  |
| integrity | data/built/stress_fresh_rest: 48/48 page digests | PASS |  |
| integrity | data/built/stress_fresh_rest2: 10/10 page digests | PASS |  |
| integrity | data/built/stress_fresh_rest3: 2/2 page digests | PASS |  |
| integrity | data/built/stress_test: 300/300 page digests | PASS |  |
| policy | policies/policy-v4.json sha256 = 5a9296f5… | PASS | 5a9296f5e66a |
| policy | re-fit equals frozen on 12 fields (threshold 0.55, accepted 315) | PASS |  |
| replay | stress_fresh: 5/5 decision files byte-identical | PASS | 14s |
| replay | stress_fresh: raw reads byte-identical | PASS |  |
| replay | intl_fresh: 5/5 decision files byte-identical | PASS | 3s |
| replay | intl_fresh: raw reads byte-identical | PASS |  |
| scoring | v4_fresh/stress_fresh_v4: N=300 V3 accept 236 wrong 0 review 43 abstain 21 | PASS |  |
| scoring | v4_fresh/stress_fresh_v3code: N=300 V3 accept 255 wrong 6 review 24 abstain 21 | PASS |  |
| scoring | v4_fresh/intl_fresh_v4: N=180 V3 accept 112 wrong 1 review 48 abstain 20 | PASS |  |
| scoring | v4_fresh/intl_fresh_v3code: N=180 V3 accept 111 wrong 1 review 49 abstain 20 | PASS |  |
| scoring | v3_frozen/intl_heldout: N=180 V3 accept 107 wrong 1 review 55 abstain 18 | PASS |  |
| scoring | v3_frozen/stress_test: N=300 V3 accept 254 wrong 2 review 26 abstain 20 | PASS |  |
| scoring | v3_frozen/invoice_totals: N=100 V3 accept 100 wrong 0 review 0 abstain 0 | PASS |  |
| scoring | v3_frozen/invoice_extraction: N=200 V3 accept 193 wrong 0 review 7 abstain 0 | PASS |  |
| scoring | frozen_v2/stress_test: N=300 V3 accept 252 wrong 1 review 28 abstain 20 | PASS |  |
| scoring | frozen_v2/invoice_extraction: N=200 V3 accept 193 wrong 0 review 7 abstain 0 | PASS |  |
| scoring | frozen_v2/invoice_totals_v2: N=100 V3 accept 36 wrong 0 review 64 abstain 0 | PASS |  |
| scoring | frozen_v2/invoice_totals_v1: N=100 V3 accept 15 wrong 0 review 56 abstain 29 | PASS |  |
| headline | stress_fresh_v4 V3 (accept, wrong, review, abstain) = (236, 0, 43, 21) | PASS | (236, 0, 43, 21) |
| headline | stress_fresh_v3code V3 (accept, wrong, review, abstain) = (255, 6, 24, 21) | PASS | (255, 6, 24, 21) |
| headline | intl_fresh_v4 V3 (accept, wrong, review, abstain) = (112, 1, 48, 20) | PASS | (112, 1, 48, 20) |
| headline | intl_heldout V3 (accept, wrong, review, abstain) = (107, 1, 55, 18) | PASS | (107, 1, 55, 18) |
| headline | stress_test V3 (accept, wrong, review, abstain) = (252, 1, 28, 20) | PASS | (252, 1, 28, 20) |
| headline | stress_fresh v3-code -> v4 wrong accepts 6 vs 0, exact McNemar p=0.03125 | PASS |  |
| headline | stress_fresh v4 silent error 0/300, Wilson 95% CI upper 0.0126 | PASS |  |
| headline | intl_fresh v4 only wrong accept is the paid-in-full page id39f9340d35 (-42,102.00 vs 0) | PASS | ['id39f9340d35'] |
