# Troubleshooting

| Symptom | Check and action |
| --- | --- |
| Setup rejects Python | Run `python --version`; use Python 3.12 and `setup.ps1 -PythonExecutable <path>`. |
| Dependency installation fails DNS | Verify package-index connectivity, then rerun `setup.ps1`; do not substitute untested package versions silently. |
| Required model hash mismatch | Compare with `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`; restore from the verified release ZIP. Never load an untrusted joblib file. |
| `check_environment.ps1` says dataset missing | Restore `data/processed/CHEMBL220_ic50_v2.json` and `CHEMBL220_split_v2.json` or set `SCIENTIA_DATA_DIR`. |
| Port 8001 is in use | Set `SCIENTIA_API_PORT` to a free port and restart. |
| Offline research says no cached response | The release ZIP omits raw PubMed abstracts; use saved replay or fetch source data online with permission. |
| ADMET or docking unavailable | This is expected in the core ZIP. Install isolated optional dependencies and reproduce functional benchmarks; inspect `/api/v1/virtual-lab/capabilities`. |
| Vina source build fails Boost headers | Use the official precompiled v1.2.7 executable; set `SCIENTIA_VINA_EXECUTABLE` and rerun redocking validation. |
| LLM unavailable | Leave `SCIENTIA_OLLAMA_MODEL` empty or install and separately validate a local model. Deterministic fallback remains. |
| Result endpoint returns 409 | Poll job status until terminal. |
| Job says failed or interrupted | Inspect `/status` and `/execution-history`; fix the cause and submit a new job. No automatic resume is implemented. |
| Review POST returns 503 or 403 | Configure `SCIENTIA_REVIEW_TOKEN` on the server and send its value in `X-Review-Token` from a trusted backend. |

See `FINAL_AUDIT.md`, `KNOWN_LIMITATIONS.md`, and `INSTALLATION_GUIDE.md` before deployment. The local API has no general read authentication or distributed job queue.
