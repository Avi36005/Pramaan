# Plan: is Patram's own confidence enough?

Written on 25 December 2026, before Patram read any page for this test.

**Question.** Patram gives a probability to every token it writes. Could a simple cut-off on that number replace Pramaan's checks?

**What is not new.** The pages, answers and Pramaan's results were already known. Only the confidence values are new. Pramaan is not changed or run again here. This test compares it with one more baseline.

| | Practice pages, used to choose the cut-off | Test pages |
|---|---|---|
| Amount payable | 300 (the calibration pages of policy v4) | the 480 pages of the main test |
| 20 GST fields | 80 | 200 |

**Reading.** Same model revision, questions, page images and greedy decoding as plain Patram in the published tests. We store the probability of each token.

**Confidence of an answer.** Two versions: the lowest token probability in the value, and the average log probability of its tokens. For the amount, the value is the whole short answer. For a field, it is the text of that value in the JSON. A field whose text cannot be found gets confidence 0.

**Two comparisons**
1. **Same number accepted.** Take Patram's most confident answers until as many are accepted as Pramaan accepted (348 amounts, 3,054 fields). Count the wrong ones. Ties at the edge are counted as an average. This is generous to confidence, because the cut-off is placed with knowledge of the test pages.
2. **Cut-off chosen on practice pages.** The loosest cut-off with at most 1% wrong among accepted answers on practice pages, then used unchanged on the test pages.

Both versions are reported for both comparisons, whichever side they favour. If the new text differs from the stored text on any page, the number is reported, and the new text is scored for the confidence baseline.
