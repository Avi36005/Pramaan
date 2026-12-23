# Local release audit · 20 December 2026

> Dated record. The owner later approved publication: the repository and demo are public as of 22 December 2026. The text below describes the state on 20 December.

**Disposition: recorded demo and CPU replay verified. Publication, deployment and submission withheld.** No new model inference or account operations were required for these checks. The frozen v4 policy, model prompts, inference code, datasets and scored results were preserved. Nine retry manifests now use portable links to the same checked page bytes.

## Evidence map

| Criterion | Evidence | Status |
|---|---|---|
| Evaluation quality | [Lineage and intervals](RESEARCH.md), [paired transition matrices](../results/TRACK3.md), [readability procedure](RESEARCH.md#readability) | 13 primary splits, nine retry subsets, 120 intervals and 84 paired tests checked. Independent human transcription pending. |
| Results | [Clean replay](CLEAN_REPLAY.md), [public results](../results/RESULTS.md), [grouped statistics](research-audit.json) | All 12 runs re-scored. Stress and international are different populations. Aggregate accuracy would hide the remaining error. |
| Patram use | [Reader](../../src/pramaan/readers/patram.py), [pipeline](../../src/pramaan/pipeline.py), [snapshot hashes](../FROZEN.sha256) | 1,664 headline reads matched the recorded passes. The v3 path used 1,348 shared reads. A2 hashes verified from the prompt and each raw record because the frozen registry omits A2. |
| Problem and impact | [Technical note](../WRITEUP.pdf), [field-test plan](../guides/FIELD_TEST.md) | Evidence concerns synthetic pages only. No production accuracy, savings or payment action claimed. |
| Demo and documentation | [Install](../guides/INSTALL.md), [storyboard](../submission/VIDEO_SCRIPT.md), [submission draft](../submission/HACKEREARTH.md) | Two A4 pages checked visually. The 175-second script is ready. No recorded video, hosted demo or published repository verified. |

## Repeatable checks

A clean local clone at `1637f21` and an empty Python 3.12.12 environment used 58 CPU pins from the lock. The installation used a temporary wheelhouse rebuilt from locally cached distributions after verifying their RECORD digests. No package-index availability claim is made. The evaluation process used a blank home directory, no inherited credentials and offline Hub mode. Node 26.7.0 and npm 11.19.0 built the React application from the lockfile. Later standalone packaging and documentation did not change the evaluated engine.

| Command | Exit | Observation |
|---|---:|---|
| `python -m pip install -r requirements-cpu.lock -e .` and `python -m pip check` | 0 | Fresh environment, no dependency errors |
| `python scripts/reproduce.py` | 0 | 51/51 in 14.91 s, both raw files and all ten decision files byte-identical |
| `python -m pytest -q -rs` | 0 | 214 passed, two private-kit skips. Full workspace 216 passed. Deprecation warnings from image libraries. |
| `(cd scripts/track3 && python -B -m unittest -v)` | 0 | Five tests, including invalid inputs and overwrite refusal |
| `python -B scripts/track3/export.py runs/test-comparison` | 0 | All 480 IDs matched. Both reports, charts, call summaries and page transitions matched the saved copies. |
| `python scripts/research_audit.py` | 0 | JSON exactly matched the checked-in audit |
| `python scripts/build_dashboard_data.py`, `npm --prefix dashboard ci --offline`, `npm --prefix dashboard run build` | 0 | Cached npm packages, 480 cases, 12 runs, approximately 20 MB of demo data |
| `python scripts/check_dashboard.py --single-process` | 0 | Chromium, eight views at widths 390, 768, 1024 and 1440. No horizontal overflow or external requests. |
| `python scripts/pack_demo.py Pramaan.html` | 0 | Opened directly in offline Chromium. Invoice loaded, the negative answer was visible and both charts rendered. |
| Missing-read negative test | 1 | A temporary raw copy without the first B0 record raised a missing-read error for 012c1816ba5c. No fallback. |
| CUDA evaluation and single-folder CLI | 3 | Help returned 0. Both execution paths stopped before inference because torch was absent. The folder CLI later ran on a clean L4 container on 22 December ([record](../../results/gpu_folder_check/)). |

The integrity stage digests gold files and refitting reads calibration labels. During a separate full replay, a Python audit hook rejected any opening of gold.jsonl inside predict. Both prediction passes completed before scoring. This checks current code paths, without independently witnessing the historical inference jobs.

For the missing-read check use a disposable directory. These commands leave the archive intact.

```sh
scratch=$(mktemp -d)
tail -n +2 results/v4_fresh/v4-stress_fresh/decisions_v4/raw.jsonl > "$scratch/raw.jsonl"
python evaluate.py --config configs/v4_fresh.yaml --replay "$scratch" --limit 1 --out "$scratch/check"
```

For genuine local execution, see the [GPU procedure](../guides/INSTALL.md#fresh-inference). Both reader paths share the input schema, raw records and five decision files. A single new synthetic page belongs in a directory by itself. It has no ground truth in the application.

## Demo rehearsal

The first six cases cover an accepted prior balance, a caught photocopy error, a false review, a blank target, the paid-in-full error and a saved crop. The browser check exercised reveal, change, clear-on-review, random selection, filtering, zoom, threshold reset and disabled uploads. An isolated browser context used direct in-process HTTP routing because the local sandbox disallowed binding a listening socket. A running CUDA server and its end-to-end upload remain unverified.

Three screenshot candidates are the [3D entry page](../screenshots/workspace/home_1440.png), [decision reveal](../screenshots/workspace/reveal_1440.png) and [evaluation comparison](../screenshots/workspace/results_1440.png). The [mobile view](../screenshots/workspace/home_390.png) is an alternative. Use the workspace screenshot directory for this release.

## Before distribution

- Preserve the original Git history privately. It contains an older author email and obsolete machine-specific symlink targets. The current source snapshot omits Git metadata and uses relative links. Pattern checks found no obvious tokens, private keys, local absolute paths, database files or model weights in the current tree. Pattern checks cannot guarantee that every sensitive value is absent.
- Keep the private audit bundle, local logs, blind keys and historical snapshots out of any distribution. Confirm licences and attributions, including starter materials. Inspect the frozen technical limitations before publishing claims.
- Full-tree Ruff reports 74 findings, including 60 in existing files and 14 in the supplied comparison helper and tests. New and edited release Python tools pass targeted lint. Frozen code and the supplied helper were left intact.
- Complete independent human review and the separately authorised GPU validation if needed. Record and time the video. Verify the current event deadline, terms and track selection before submission. No live account, billing or event checks were part of the local handoff.
- Keep repository and demo destinations separate. Publishing, uploading or changing repository visibility requires a later owner decision.
