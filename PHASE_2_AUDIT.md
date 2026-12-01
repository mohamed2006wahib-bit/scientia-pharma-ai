# Phase 2 audit — 2026-12-01

## Reproduced baseline

The existing implementation was inspected before edits. `python -m pytest tests -q` passed **7 tests in 5.42 seconds**. `SCIENTIA_OFFLINE=1 python -m scripts.demo` reproduced 20 PubMed abstracts, 1,000 ChEMBL AChE IC50 rows, 886 accepted exact nM measurements, 648 unique molecules, and 267 scaffolds. The reproduced random forest scaffold holdout was 472 train / 176 test, MAE 0.9007 pIC50, RMSE 1.2192, R² 0.30945, Spearman 0.54831. These match the Phase 1 report within rounding.

The Phase 1 model, metrics, cleaned data, and final research JSON were copied to `baselines/phase1/` before modification. The four files have SHA-256 hashes available with `Get-FileHash baselines/phase1/*`. The baseline result was also regenerated at `outputs/4ebb7872-8e6a-4337-aacb-9451eab22216.json`.

Hardware: Python 3.12.10, 8 logical CPUs, 15.85 GiB RAM, NVIDIA Quadro M1200 with 4 GiB VRAM. CPU tree models and compact local LLM prompts are appropriate; deep models are outside this machine's practical MVP budget.

## Findings

1. **Retrieval ceiling and pagination defect:** `SCIENTIA_ACTIVITY_LIMIT` defaults to 1,000 although the cached ChEMBL page reports 10,079 AChE IC50 rows. The first attempted expansion returned 12,000 rows but only 1,020 distinct activity IDs: HTTPX `params={}` stripped query parameters from next-page URLs and replayed the default endpoint. The raw file was replaced only after fixing `params=None` preservation and requiring unique IDs; the corrected fetch returned exactly 10,079 unique activity IDs. Two erroneous default-page cache files were moved to `data/cache/quarantine/`; an offline recheck still returned 10,079 distinct IDs. This invalidates any unguarded prior claim of expanded data.
2. **Quality filtering:** Exact nM IC50, target ID, human organism, and binding assay type are filtered. ChEMBL confidence score, assay metadata, relation variants, and measurement spread are not fully assessed. Median consolidation masks conflicting replicate or inter-assay measurements.
3. **Leakage:** Canonical SMILES deduplication occurs before split and scaffold groups are disjoint. However the exploratory library is filtered by ChEMBL ID only, so a different ID or salt form can duplicate a training molecule. No near-duplicate similarity audit or explicit training/test membership is reported.
4. **Evaluation:** The Phase 1 test set has been viewed and used to motivate Phase 2, so it must not be treated as a fresh untouched final test. One internal group split selected among two tree models and a dummy. No group cross-validation, representation comparison, or activity/similarity slice analysis is present.
5. **Uncertainty:** Tree spread is uncalibrated; the fixed 0.35 similarity cutoff has no empirical coverage study. The API does label both appropriately, but predictions need a stronger reliability layer.
6. **Evidence:** PubMed metadata is real and abstract-level. Target discovery is a hardcoded Alzheimer-focused list; abstract mentions are not causal validation. TF-IDF ranks three whole-abstract snippets, with no chunk-level provenance or hybrid retrieval.
7. **LLM:** `qwen3:4b` and `bge-m3:latest` are installed locally. The prior qwen3:4b attempt timed out at 120 seconds with a larger prompt; a smaller 400-token JSON attempt took 137 seconds and returned truncated malformed JSON. Current output handling has no strict schema, bounded retry, or format-only repair. The default deterministic fallback is correctly labeled as non-LLM.
8. **Workflow:** LangGraph runs a mostly fixed chain. It retries only if papers or target mentions are absent, after dataset retrieval and modeling have already run. It does not react to data quality, prediction reliability, conflicting evidence, or invalid LLM output. No meaningful Phase 1 iteration was observed.
9. **Integration:** The FastAPI v1 endpoints and result fields are present. Phase 2 additions must be optional, backward-compatible fields. In-flight jobs are not resumable after process restart.
10. **Unimplemented:** No persistent vector index, cross-disease target resolution, calibrated uncertainty, measured ADMET, docking, or full text. The current exploratory ChEMBL library is a reproducible slice, not target-directed.

## Baseline comparison rule

The Phase 1 holdout is a historical benchmark. Expanded-data results will be shown separately. A new, versioned scaffold holdout must be fixed before model selection; no feature or parameter choice may use that final set.
