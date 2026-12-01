# Final test and installation report — 2026-12-01

## Source workspace

The documented `setup.ps1 -VenvDir .venv_release_test` installed exact pinned core dependencies into a fresh Python 3.12 virtual environment. The first sandboxed attempt could not resolve the package index; the permitted network rerun succeeded. `scripts.check_release` verified the v2 model hash and processed dataset/split. The final expanded regression suite passed **48/48 in 13.11 seconds**; see `outputs/phase5/pytest_final.log`. Tests cover Phase 1–4 contracts and new release path, optional-disable, manifest/export, and OR input checks.

`run_demo.ps1 -Mode recompute` in the authorized original workspace executed all three offline cached scenarios: Alzheimer’s completed with 20 papers, 107 candidates, one revision, and 17 events; Parkinson’s and diabetes each returned partial reports with 20 papers and zero candidates. The model was not retrained. `scripts.verify_scientific_outputs` passed identifier, provenance/type, review, and unsupported-model assertions for all three; its scope excludes expert semantic appraisal.

The clean-core local HTTP run disabled optional ADMET and docking. It passed **26 request checks** across health, capabilities, OpenAPI, model list/metrics, plan, screening, virtual lab, research submit/status/results, hypotheses, candidates, history, memory, review, invalid input, and errors. One Alzheimer’s job completed with 20 papers and 107 candidates. Two simultaneous Parkinson’s/diabetes submissions returned 202 quickly and both ended partial; health stayed responsive. Details are in `outputs/phase5/http_integration.json`.

## Extracted preliminary release

The preliminary ZIP passed 129 per-file SHA-256 checks, was extracted to a separate directory, and `setup.ps1` installed a new venv there without using the original workspace’s `.deps` or optional environments. `check_environment.ps1` reported `ready_core: true`, the expected v2 model hash, and both optional modules unavailable. `run_demo.ps1` replayed the saved, actual result excerpts offline with an explicit no-recomputation label. The extracted suite returned **42 passed, 6 skipped in 20.21 seconds**. Skips are historical abstract-bearing fixtures, raw caches, and optional benchmark files deliberately excluded from the redistributable. Logs are `outputs/phase5/setup_extracted.log` and `outputs/phase5/pytest_extracted.log`.

The extracted `start.ps1` launched on loopback port 8019. Real HTTP requests returned 200 for health, virtual-lab capabilities, OpenAPI, model metrics, research plan, and v2 screening; the screening response contained a prediction. With `SCIENTIA_OFFLINE=1` and no redistributed PubMed cache, a submitted research job returned 202 then moved to `failed`, and early `/results` returned 409. This is the expected explicit missing-cache boundary; no evidence or predictions were fabricated. The saved replay is the documented offline demonstration. See `outputs/phase5/extracted_api.json`.

The package test does not establish Linux portability, public Internet security, or optional module validity on a new machine. Those are documented limitations rather than passed tests.

## Exact final ZIP confirmation

The final `SCIENTIA-AI-v1.0.0-rc1.zip` was separately extracted and `setup.ps1` installed its pinned dependencies into a new venv. `check_environment.ps1` reported `ready_core: true`; `run_demo.ps1` replayed saved results; `run_tests.ps1` returned **42 passed, 6 intentional skips in 19.67 seconds**. `start.ps1` launched on port 8020, and live HTTP health, model metrics, research plan, and v2 screening all returned 200. A prediction was present; optional ADMET and docking were unavailable as expected. Logs are `outputs/phase5/setup_final_zip.log`, `pytest_final_zip.log`, and `final_zip_http.json`.

With fresh public retrieval enabled and no original-workspace cache, the extracted package then completed a Parkinson’s partial research report in 9.56 seconds (20 papers, zero candidates) and an Alzheimer’s model-backed report in 32.11 seconds (20 papers, 107 candidates, one revision). ADMET and docking were disabled and reported skipped in the Alzheimer’s run. These were new executions; the summaries are `outputs/phase5/extracted_online_parkinsons.json` and `extracted_online_alzheimers.json`. They establish clean-install research completion on this Windows machine, while the offline ZIP remains limited to saved replay until an authorized cache is added.

The sealed 136-file release ZIP was reverified after adding these summaries. A file-by-file comparison found all runtime, test, model, data, dependency, and startup files unchanged from the separately installed extraction; only the release builder script changed to include the new aggregate summaries.
