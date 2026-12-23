# Real Indian invoices: plan, written before Patram read any page (23 Dec 2026)
- Data: 169 grocery invoice photos (Kaggle, Surajit Sadhukhan, CC BY 4.0) and 134 pharmacy bills (Hugging Face, rajdeepsingh67/indian-pharmacy-invoices, f839f144, CC BY 4.0; original: dhruvasingh, Medical Bills Dataset, Kaggle).
- Every page is used. Pages were turned upright, and tax numbers, PAN, bank, phone, e-mail and QR codes covered, before leaving the Mac. Some harmless text is covered too.
- Answers: made by Claude from the original pages by LABEL_RULE.md, not by a second person yet. Owner spot-check pending. gold_v1.json sha256 e84a44c424fbb1f58fbddcb68682e42694dc9f7b95fe6919f2dad490cb4fef2b
- Split by invoice group (same invoice photographed twice stays together): {'test amount': 181, 'practice amount': 78, 'test missing': 28, 'practice missing': 16}. Suppliers repeat across parts. split_v1.json sha256 3a3a15252ea23ae34859500f9be1328ae1fae8437db0b09d406eba84d2e32aec
- System: published Pramaan, policy-v4, unchanged. Same Patram 1.5 revision 02bef1fe7f87, task payable_now, full precision, one Colab L4.
- Baseline: plain Patram, the direct answer, always accepted when it parses.
- Main score on the test part, once: pages accepted, wrong accepts, sent for review, no answer. A missing-amount page that is accepted counts as wrong. Test invoices counted once: 183 groups, reported as well.
- Rules may be changed only on the practice part. If they are, v4 stays in the table as the main result and the change is named separately.
- The result is published whether it is good or bad.

Added 23 Dec 2026, still before any Patram read: list of the 303 covered pages, final_sha.json sha256 fd5230ba06880faacbf2257596f1ddb285e46e88d31957b1bfb54748fc88c04d. Covers were checked so that no labelled amount is fully hidden (23 pages by eye, the rest by position).

Scorer fixed before any answer was looked at: score.py sha256 d62e1b770c172a571b166c6ae10c4dc34e95c147b63188eb47f8a413bcbc01e6

## Results (23 Dec 2026, 02:47 IST)
303 of 303 pages read, 0 failed batches. Hashes of scorer, answers, split and covered pages matched before scoring. Practice scored first; no rule, prompt or answer changed; test scored once (score_test.json sha256 9fb6ed5948bb4b9dc2f19cc9c3cd6506956d8593863b040131fbb675f1858ed2).
- Practice, 94 pages: plain Patram 69 accepted, 7 wrong. Pramaan v4 22 accepted, 2 wrong. Both wrong pages checked by eye; the answers were right, the reads wrong.
- Test, 209 pages: plain Patram 164 accepted, 14 wrong (91.5% right). Pramaan v4 48 accepted, 2 wrong (95.8%, 95% interval 86.0 to 98.8), 144 for review, 17 no answer. 30 pages held back because Patram's structured reply was unusable.
- Individual test pages have not been opened, so the 20-field system can still use them as an unseen test. The totals above are known, and that must be stated.
- Answers still not checked by a second person.

## Owner check (23 Dec 2026, about 09:55 IST), before Result B
The owner looked at the 20 invoices in CHECK_20.html (13 test, 7 practice) and confirmed all 20 answers. No answer changed. The other 283 answers have been checked by Claude only.

## Result B: the five-reading rule (23 Dec 2026, about 11:54 IST)
209 of 209 test photos read on one Colab L4; 2 of 627 replies failed and count as unreadable. Rule, scorer, answers and split matched their locked hashes. Scored once (score5_test.json sha256 e3fb4fd4f0c1cdbabc9137e0df3137d6202e06d157f71e6cecd5a9dda043302c).
- Plain Patram 164 accepted, 14 wrong. Pramaan v4 48 accepted, 2 wrong. Five readings 162 accepted, 1 wrong (99.4%, 95% interval 96.6 to 99.9), 28 for review, 19 no answer.
- Only plain Patram wrong: 13. Only five readings wrong: 0. Exact p = 0.0002.
- Before scoring, a second privacy check found details missed on 12 of the 303 covered photos. The photos used in the test were not changed.
