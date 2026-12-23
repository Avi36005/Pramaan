# Commands

Run everything from the repository root.

| I want to | Command | GPU |
|---|---|---|
| **Check the main result** | `python scripts/reproduce.py` | No |
| Recount receipts and planted notes | `python scripts/audit/recompute.py` | No |
| Recount the planned new test | `python scripts/v5/check_prospective.py` | No |
| Score the 20 fields | `python scripts/fields/score.py READS GOLD` | No |
| Score the real Indian photos | `python scripts/indian/score.py results/indian/practice.jsonl` | No |
| **Try my own invoices, 20 fields and a report** | `python scripts/try_it.py path/to/invoices` | Yes |
| Run frozen v4 only on a folder | `python scripts/run_on_folder.py path/to/pages --backend cuda` | Yes |
| Serve the app with a local reader | `python scripts/serve_dashboard.py` | For uploads |

| Folder | Holds |
|---|---|
| `fields/` | Page maker, reader and scorer for the 20-field test |
| `indian/` | Scorer for the real photos |
| `receipts/` | Rules and scorer for real receipts |
| `attack/` | Planted-note pages and scorer |
| `v5/` | v5 rules, planned test and checks |
| `audit/` | Second, separately written scorer and the compute record |
| `track3/` | Paired comparison tables and charts |

The other scripts here build the datasets, reports and app, or analyse stored results. They stay in place because the frozen records name them.
