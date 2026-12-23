# Recorded results

Each folder holds what Patram returned, what each system decided, and the score. Nothing here needs a GPU to check.

| Folder | Test | Check it with |
|---|---|---|
| [`v4_fresh/`](v4_fresh/) | **Main result.** 480 synthetic pages, amount payable, v4 | `python scripts/reproduce.py` |
| [`v5_prospective/`](v5_prospective/) | Planned new test, 769 pages | `python scripts/v5/check_prospective.py` |
| [`fields20/`](fields20/) | 20 GST fields: 80 practice and 200 test invoices | `python scripts/fields/score.py results/fields20/test/reads.jsonl results/fields20/test/gold.jsonl` |
| [`indian/`](indian/) | Real Indian invoice photos, amounts only | `python scripts/indian/score.py results/indian/test.jsonl` |
| [`receipts_test/`](receipts_test/), [`receipts_dev/`](receipts_dev/) | Real CORD-v2 receipts | `python scripts/audit/recompute.py` |
| [`planted_notes/`](planted_notes/) | 24 harder planted notes | `python scripts/audit/recompute.py` |
| [`calibration_v4/`](calibration_v4/) | Pages used to fit the v4 threshold | `python scripts/reproduce.py` |
| [`v3_frozen/`](v3_frozen/), [`frozen_v2/`](frozen_v2/) | Earlier versions, kept unchanged | `python scripts/reproduce.py` |
| [`evaluation_audit/`](evaluation_audit/) | Subgroups and size of errors | [Evaluation audit](../docs/audits/EVALUATION_AUDIT.md) |
| [`gpu_folder_check/`](gpu_folder_check/) | The upload command on clean GPU machines | [Install guide](../docs/guides/INSTALL.md) |
| [`colab_notebook_check/`](colab_notebook_check/) | The Colab notebook, run on a Colab L4 | [What we ran](colab_notebook_check/README.md) |
| [`compute/`](compute/) | Every Modal GPU job, its time and cost | `python scripts/audit/compute.py` |

The folders keep their original names because the frozen file list refers to them by path.
