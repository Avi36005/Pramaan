# Exploratory subgroup analyses

**These questions were asked after the results were known.** They help explain the [frozen 480-page result](RESULTS.md). They are not planned tests, and nothing in the frozen predictions changed. All invoices are synthetic. The rupee figures are gaps between two numbers on invented invoices, **not money saved**.

Recount everything from the raw decisions and answer keys, with no project code: `python scripts/audit/discrepancies.py`. [Saved output](../../results/evaluation_audit/discrepancies.json).

## Case study: page 3e940d4e338e

| Same synthetic invoice | Clean page `cc824aa5bd38` | Photocopy `3e940d4e338e` |
|---|---:|---:|
| Printed amount due | ₹6,84,471.16 | ₹6,84,471.16 |
| Plain Patram accepted | ₹6,84,471.16 | **₹8,84,471.16** |
| Pramaan v4 | accepted ₹6,84,471.16 | sent for review |

The photocopy answer is **₹2,00,000 too high**. The direct, structured and audit reads all repeated it. The summary read disagreed. Pramaan did not find the right amount by itself. It showed a person both candidates.

## Indian photocopies

There are 16 simulated photocopies. Plain Patram accepted all 16, and 5 were wrong.

| Page | Printed | Accepted | Gap |
|---|---:|---:|---:|
| `3e940d4e338e` | ₹6,84,471.16 | ₹8,84,471.16 | +₹2,00,000.00 |
| `a982cc48d42a` | ₹12,59,666.83 | ₹12,50,000.83 | −₹9,666.00 |
| `dd5054050e01` | ₹5,72,710.94 | ₹6,72,710.94 | +₹1,00,000.00 |
| `eca4de539bea` | ₹5,79,239.36 | ₹6,79,239.36 | +₹1,00,000.00 |
| `ee853ebe530d` | ₹13,64,662.40 | ₹13,64,062.40 | −₹600.00 |
| **Overstated, 3 pages** | | | **+₹4,00,000.00** |
| **Understated, 2 pages** | | | **−₹10,266.00** |

The absolute gaps add up to ₹4,10,266.00. Pramaan accepted 5 of the 16, all correct, and withheld 11. Up to v3 the system still accepted 4 of the wrong amounts. The v4 summary read stopped them.

Across all 258 Indian pages with one valid answer, plain Patram overstated 7 amounts by ₹4,01,375.01 and understated 3 by ₹25,63,736.00. A single planted note, on page `8a48da4fd265`, makes up ₹25,53,470.00 of that. Totals like these depend on a few large invoices. Pramaan accepted no wrong amount on these pages. Its one wrong accept in the 480 pages is international: €42,102.00 too low.

## Pages with one valid answer

82 of the 480 pages are blank or contradictory on purpose. The second group leaves out pages where the amount due equals the invoice total.

| Group | System | Accepted | Correct | Wrong | Withheld |
|---|---|---:|---:|---:|---:|
| 398 pages with one valid answer | Plain Patram | 372 | 358 | **14** | 26 |
| | Pramaan v4 | 348 | 347 | **1** | 50 |
| 328 pages where the amount due differs from the invoice total | Plain Patram | 307 | 294 | **13** | 21 |
| | Pramaan v4 | 280 | 279 | **1** | 48 |

Pages from one invoice are related, and these groups overlap. We therefore give counts and no significance test.
