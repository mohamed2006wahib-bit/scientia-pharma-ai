# SCIENTIA AI release architecture

SCIENTIA is a local FastAPI scientific research subsystem. The external backend calls HTTP and owns users, authentication, scheduling, frontend state, and any Operations Research decisions. SCIENTIA owns evidence retrieval, bounded computational research, model inference, provenance, and its local job/memory records. It does not choose experiments or provide clinical advice.

```mermaid
flowchart LR
    B[External backend] -->|HTTP JSON| A[FastAPI v1]
    A --> J[(SQLite job and research memory)]
    A --> G[LangGraph controller]
    G --> P[Planner]
    G --> E[PubMed retrieval and evidence validation]
    G --> T[ChEMBL target verification and Open Targets associations]
    G --> H[Hypothesis verification and critic]
    G --> Q[Versioned AChE QSAR and reliability]
    Q --> V[RDKit properties and virtual lab]
    V --> D[Optional Vina docking]
    V --> M[Optional isolated ADMET-AI]
    G --> R[Versioned JSON report and OR handoff data]
    R -->|HTTP JSON| B
    B --> O[External Operations Research engine]
    B --> F[External frontend]
```

The controller in `scientia/workflow_v2.py` runs planner, retrieval, evidence validation, target discovery, hypothesis verification, capability gate, dataset/model loading, screening, critic, one possible screening revision, and final reporting. `scientia/memory.py` stores ordered agent events and human review state in SQLite. `scientia/api.py` exposes jobs, reports, plans, memory, review, model metrics, screening, and the virtual lab. The optional Ollama adapter in `scientia/analysis.py` is disabled by default; verified excerpts are separate from unverified interpretations.

The model is `models/artifacts/CHEMBL220_v2.joblib`, with metadata JSON and processed ChEMBL data under `data/processed`. RDKit computes descriptors and similarity. Optional ADMET-AI runs in an isolated directory through `scripts/admet_worker.py`; optional docking uses a separately downloaded Vina executable, Meeko, and 4EY7 reference preparation. Both require saved local functional validation; absence is reported as unavailable. Open Targets top-five associations are discovery context and do not inherit AChE predictions.

Persistent paths are configurable through `SCIENTIA_DATA_DIR`, `SCIENTIA_MODEL_DIR`, `SCIENTIA_CACHE_DIR`, and `SCIENTIA_OUTPUT_DIR`. The core model and processed dataset ship with the release package. Raw PubMed caches and full scientific outputs with abstracts stay local because individual publication text can carry third-party copyright. The package includes actual, reduced output excerpts and a saved summary. See `INSTALLATION_GUIDE.md` and `RELEASE_NOTES.md`.
