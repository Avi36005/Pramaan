# 20-field test plan (written 23 Dec 2026, before any test page was read)
- Reader: official Patram 1.5, revision 02bef1fe, one L4, bfloat16, greedy, three reads per page. Prompts locked now (sha256): F_full.v1 fb0ad3ea..., F_top.v1 e96bcd81..., F_bottom.v1 df62fcbb...
- Test: 200 generated GST invoices, seed 9241, layouts L5 to L8, which practice never used. inputs.jsonl bc4dc8cced154d50..., gold.jsonl 01f54826844fa1d9... The answers never leave this Mac before scoring.
- Rules may still change, using the 80 practice pages and 94 real practice invoices only. The final rules are hashed in this file BEFORE the test reads are opened. Then the test is scored once with scripts/fields/score.py.
- Main numbers: wrong accepted fields per 1,000, accuracy of accepted fields, share of printed fields accepted. Also by field, by damage and three ablations. Same reads for plain Patram and Pramaan.
- Limits to state: pages are generated, by the same project; the damage types are shared with practice; not comparable field for field with other teams' sets.
- Real invoices: the 209 test pages will be read later. Totals of the older v4 test on them are known; no page has been opened.
Practice so far (80 pages): plain Patram 39 wrong of 1,343 accepted; Pramaan Fields 1 wrong of 1,086 (81.0% of printed); without the page-quality rule 1 wrong of 1,222 (91.2%).

## LOCKED 23 Dec 2026 05:39 IST, before any test field read was opened
eb6b3ca3bc7aa977f5b8c638d3583564134812e8629a07f29c962c2c2fa65808  fields.py
6967b5d1dc1ad737f4abb6c2b1021c232939080f04a7e649aa05448dd691e5e7  five_reads.py
feb1f8409e64601ed0328c37156f0f730bf1eaa12040d2551afb5f684790120b  money.py
a4aa01b77ec63ed3884194a7caa032f130157a90ec05d7a53b61b8f307194b64  score.py
263c4c5e991770b9362247ed5e8596c83ae6de902f1c1bf3c32832596afa5c9c  score5.py
- Dropped after practice: the page-quality rule (no extra mistake caught in 80 generated pages; about 55 values it blocked on 18 real practice photos were checked by eye, none misread; a few places of supply came from the supplier's state line). It stays as an ablation.
- Test A, generated: 200 pages, scored once with locked score.py.
- Test B, real photos, payable amount: the same 209 pages as the v4 test, scored once with locked score5.py. Primary system: "five readings" (3 of 5 agree, words must not disagree). It was picked from about 20 simple rules on 94 practice pages: 67 accepted, 1 wrong, against 69 and 7 for plain Patram. Test totals of plain Patram (164/14) and v4 (48/2) were already known when it was chosen; no test page or per-page result had been opened.

## Result A (23 Dec 2026, 08:50 IST) scored once with locked files, test_score.json sha256 00303685...bebe537d
200 pages, 4,000 fields, 3,322 printed. Plain Patram 3,329 accepted, 95 wrong (97.15%). Pramaan Fields 3,054 accepted, 2 wrong (99.94%), 91.9% of printed, 0.5 wrong per 1,000 fields (95% interval 0.0 to 1.25). Both wrong: a state name accepted as a PO number on a page with no PO number. Not fixed after scoring.
Ablations: no second reads 6 wrong; no printed checks 33 wrong; with the page-quality rule 1 wrong but 80.9% accepted.
