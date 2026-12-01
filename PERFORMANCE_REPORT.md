# Phase 5 measured performance

**Hardware and conditions:** Windows 11; Python 3.12.10; eight logical CPUs, approximately 15.85 GiB RAM, Quadro M1200 4 GiB. The Phase 5 scenario script used the clean pinned core venv, local dated caches with `SCIENTIA_OFFLINE=1`, and pre-existing locally validated optional ADMET/Vina installations. It reused saved per-molecule optional outputs where present. Timings are wall clock and rounded. The same process ran the three scenarios sequentially; peak working set is process cumulative, not per-scenario isolated.

| Scenario | Runtime | Peak process working set | Status |
| --- | ---: | ---: | --- |
| Alzheimer’s | 24.66 s | 246.68 MB | completed; 107 candidates |
| Parkinson’s | 0.27 s | 246.68 MB cumulative | partial; unsupported model |
| Type 2 diabetes | 0.22 s | 246.68 MB cumulative | partial; unsupported model |

The clean-core real HTTP test set `SCIENTIA_ENABLE_ADMET=0` and `SCIENTIA_ENABLE_DOCKING=0`. Server startup to first successful health response was 5.51 s. Health was 1.65 ms, capabilities 1.64 ms, research plan 2.20 ms, and one v2 screening request 1,521.2 ms in that run. A completed HTTP Alzheimer’s job yielded 20 papers and 107 candidates. Two concurrent Parkinson’s/diabetes POST submissions took 0.01 and 0.03 s; a concurrent health request took 2.23 ms; both jobs finished partial. This is a small functional concurrency check, not a load test or throughput guarantee. Full per-route latencies are in `outputs/phase5/http_integration.json`.

The local `qwen3:4b` Phase 4 evaluation recorded three live calls at 84.1, 57.7, and 30.7 s (mean 57.5 s), with the model disabled by default. The saved ADMET-AI benchmark recorded 0.36 s model inference for one molecule **excluding process startup**. Candidate docking records carry prior cached run times (33.39, 24.16, and 24.34 s); these were not repeated in Phase 5 and must not be compared directly to the 24.66 s cached workflow. No new cold optional-module benchmark was run.

From a separately extracted release with no original-workspace raw cache, fresh online Parkinson’s retrieval and partial reporting took 9.56 s; fresh online Alzheimer’s retrieval and model-backed reporting took 32.11 s with ADMET/docking disabled. These timings include public network calls and are not directly comparable to the source-workspace cached runs. The saved summaries identify both research IDs.
