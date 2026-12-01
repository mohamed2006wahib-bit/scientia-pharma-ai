# Test execution report — 2026-12-01

Environment: Windows, Python 3.12.10, 8 logical CPUs, 15.85 GiB RAM, Quadro M1200 with 4 GB VRAM. Dependencies installed into `.deps`.

Command: `python -m pytest tests -q` with the workspace and `.deps` on `PYTHONPATH`.

Result: **7 passed in 5.62 seconds** on the final code. Unit tests cover invalid SMILES, descriptors, fingerprints, activity cleaning and pIC50 conversion, scaffold identity, bounded routing, request validation/OpenAPI generation, mocked PubMed parsing, mocked ChEMBL pagination, and rejection of unknown LLM citations.

Live integration: `python -m scripts.demo` retrieved 20 PubMed abstracts and 1,000 ChEMBL AChE IC50 rows, trained a model on 649 unique molecules, and screened 150 compounds. A FastAPI POST to `/api/v1/research` returned HTTP 202; status polling reached `completed`; GET `/results` returned 20 papers and 150 candidates. GET `/health` and `/api/v1/models` returned HTTP 200.

Cache-only integration: `SCIENTIA_OFFLINE=1 python -m scripts.demo` completed from dated local cache.

Final model held-out scaffold test after filtering for human binding assays: random forest MAE 0.901 pIC50, RMSE 1.219 pIC50, R² 0.309, Spearman 0.548. These are actual computed metrics from the retrieved sample. Model selection used a separate internal group validation split.

Not measured: peak memory, batch screening throughput, or a broader cross-disease benchmark. The local Ollama synthesis check is tracked separately in `PROGRESS.md`.

The final assay-filtered cache-only result `f177e1ee-c035-4926-aea8-ad84bb5f1769.json` passed `ResearchResult.model_validate` and contains 50 `previously_measured` and 100 `no_target_activity_in_retrieved_dataset` candidates.
