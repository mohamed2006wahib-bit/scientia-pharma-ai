# SCIENTIA AI v1.0.0-rc1

This release candidate packages the stable scientific HTTP subsystem, the preserved Phase 2 AChE model and processed ChEMBL data, Phase 4 research agents, exact core dependency versions, setup/check/start/test/demo scripts, generated OpenAPI and Postman files, integration documentation, saved result excerpts, and actual validation logs. It does not include the external backend, frontend, or OR engine.

The verified ZIP contains the files listed in `RELEASE_MANIFEST.json` plus the manifest itself. The current size and SHA-256 are recorded in `release/package_info.json` after sealing. The exact extracted archive passed setup, core replay, startup, HTTP model inference, and 42 core tests with six documented historical/optional skips.
The extracted core installation also completed fresh public-data Parkinson’s (partial, 20 records, zero candidates) and Alzheimer’s (completed, 20 records, 107 candidates, one revision) workflows with optional modules disabled. Those actual summaries are included in the final package.

Core research can return completed AChE reports and explicit partial reports for targets without validated models. Optional ADMET, Vina, and local Ollama require separate installation and local validation. The ZIP excludes raw PubMed abstract caches, full abstract-bearing results, optional package directories and binaries, SQLite state, and virtual environments. `run_demo.ps1` performs an honestly labeled saved-result replay offline; `-Mode recompute` needs authorized caches or online retrieval.

The release is **READY WITH DOCUMENTED LIMITATIONS** for integration into a trusted external backend, conditional on the receiving developer verifying installation and securing access. It is not validated for autonomous experimental or clinical decisions. See `FINAL_DELIVERY_REPORT.md`, `BACKEND_HANDOFF.md`, and `THIRD_PARTY_DATA.md`.

## Git handoff

The local release branch is `codex/release-v1.0.0-rc1`. No remote is configured and this task does not push or publish it. After obtaining an approved private repository URL and authorization to share, the receiving owner can run:

```powershell
git remote add origin <APPROVED_PRIVATE_REPOSITORY_URL>
git push -u origin codex/release-v1.0.0-rc1
```

Alternatively, transfer the verified ZIP and compare its SHA-256 with `release/package_info.json`. The ZIP contains required model/data files that are deliberately omitted from the ordinary Git add path only if the receiving repository chooses external artifact storage; the local release commit in this workspace includes them explicitly. Do not commit `.env`, SQLite state, raw abstract caches, or optional package installations.
