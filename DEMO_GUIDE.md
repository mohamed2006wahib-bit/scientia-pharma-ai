# Offline hackathon demonstration

The release ZIP contains a **saved-result replay** built from actual Phase 5 runs. It is explicitly labeled and does not rerun the scientific workflow. It omits PubMed abstract text because publication rights vary. No network or optional scientific module is required after installing the core Python dependencies.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\run_demo.ps1
.\start.ps1
```

Show `examples/phase5_scenario_summary.json` and `examples/api_response_excerpt.json`. Explain: Alzheimer’s completed with 20 records, 107 model-backed screening entries, and one revision; Parkinson’s and diabetes produced partial reports with no fabricated QSAR candidates. All three remain pending human review. Demonstrate `/health`, `/api/v1/capabilities`, `/api/v1/research-plan`, and `/docs` through the running API.

For a **real offline recomputation** in the original authorized workspace with complete dated PubMed/ChEMBL/Open Targets caches, run `./run_demo.ps1 -Mode recompute`. This writes new `outputs/phase5` reports and traces. The clean release ZIP deliberately excludes raw PubMed cache records and full abstract-bearing results; recomputation there requires acquiring an authorized cache or fetching fresh public data online first. Never describe replay as a new computation. An absent cache causes an explicit error rather than fabricated evidence.
