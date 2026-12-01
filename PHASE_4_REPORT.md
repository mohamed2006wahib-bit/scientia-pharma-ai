# Phase 4 delivery report — 2026-12-01

## Scope and preservation

Phase 4 adds bounded research planning, evidence checks, target association discovery, hypothesis verification, persistent memory, a scientific critic, and human review state to the existing LangGraph workflow. Phase 1–3 routes and the deployed Phase 2 AChE model remain available. The Phase 2 `CHEMBL220_v2.joblib` SHA-256 is `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`, matching `baselines/phase2`. Phase 3 source and benchmark summaries were archived under `baselines/phase3` before Phase 4 edits. No model retraining was performed.

## Actual three-scenario execution

All three runs used dated cached PubMed, ChEMBL, and Open Targets responses with `SCIENTIA_OFFLINE=1`. The queries were originally fetched online. These are computational research demonstrations, not biological or clinical validation. Full JSON results, node traces, and a summary are in `outputs/phase4/`.

| Scenario | Status | PubMed records | Catalog targets | Open Targets associations | Hypothesis state | Candidates | Revision | Agent events | Runtime |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Alzheimer’s | completed | 20 | 3 | 5 | 1 computationally evaluated; 2 evidence supported | 107 | 1 | 17 | 24.61 s |
| Parkinson’s | partially completed | 20 | 4 | 5 | 4 evidence supported | 0 | 0 | 14 | 0.26 s |
| Type 2 diabetes | partially completed | 20 | 2 | 5 | 2 evidence supported | 0 | 0 | 14 | 0.23 s |

The two subsecond runs followed Alzheimer’s in the same process with warm caches; they are not cold-start benchmarks. Peak process working set was 248.7 MB across the run. All three critic decisions were `passed_with_limitations` and all review states remain `pending`. The Alzheimer’s run executed the Phase 3 QSAR, reliability, descriptor, ADMET-AI, and Vina pathways on their existing bounded scope. Parkinson’s and diabetes have no validated target-specific QSAR or receptor in this service; molecular ranking, ADMET for candidates, and docking correctly abstained. Open Targets associations were reported separately and were not treated as screened targets.

## Evidence, agents, and memory

The planner records questions, required data, queries, capability checks, a 600-second budget, stopping conditions, and missing information. PubMed metadata, duplicate IDs, retrieval time, abstract/full-text-link level, and verbatim abstract excerpts are checked. A supplementary negative-result query is recorded for each scenario; it does not prove an absence of contradictory literature. The workflow records validation and errors per node in SQLite, plus version references, output path, and human-review state. An in-flight job found at API startup is marked `interrupted` rather than silently appearing active. The controller allows one existing screening revision and stops unsupported molecular evaluation. The critic separates model predictions from measurements and requires limitations in the final result.

## Local LLM evaluation

The optional `qwen3:4b` adapter remains disabled by default. Thirty-six synthetic guardrail cases passed 36/36, plus four deterministic boundary checks; the validator rejected 30/30 intentionally unsupported cases. In three actual local Ollama calls, two ordinary and one with an injected instruction in an abstract, all three returned structurally valid, PMID-linked, verbatim excerpts. Mean latency was 57.5 seconds. These three calls do **not** establish scientific interpretation accuracy or prompt-injection robustness at scale. Each generated interpretation is marked `requires_human_review`. See `LLM_EVALUATION_REPORT.md` and `outputs/phase4/llm_evaluation.json`.

## Verification

- Regression suite: **43 passed in 11.78 seconds**, `outputs/phase4/pytest_phase4.log`.
- Real loopback HTTP run: health, capabilities, plan, POST/poll/results, history, memory, review state, hypotheses, candidates, and research history passed. Blank objective returned 422; review submission without a configured token returned 503; preserved v2 screening returned 200. See `outputs/phase4/http_integration.json`.
- Failure tests cover corrupt offline cache, unavailable Ollama fallback, missing evidence, retrieval timeout, interrupted job, invalid quote/citation, and instruction-like source text. See `tests/test_phase4.py` and `FAILURE_RECOVERY_REPORT.md`.

## Readiness for Phase 5

The software foundation is ready for a bounded next phase: it produces reproducible, inspectable computational reports and abstains when target-specific models are absent. It is **not** ready for autonomous experimental selection or clinical use. Priority gaps are expert review of interpretations and hypotheses, independent measured validation for newly discovered targets, broader LLM evaluation, and operational controls for multi-user deployment. Exact limitations are in `KNOWN_LIMITATIONS.md`.
