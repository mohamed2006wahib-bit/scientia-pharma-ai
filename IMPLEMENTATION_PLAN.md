# SCIENTIA AI implementation plan

1. Establish a Python 3.12 environment, inspect hardware and live data access, and document dependencies.
2. Implement traceable PubMed and ChEMBL retrieval with local dated caches.
3. Implement molecular cleaning, descriptors, scaffold splitting, training, evaluation, and screening.
4. Connect stages with bounded LangGraph orchestration and SQLite job persistence.
5. Expose the versioned FastAPI contract, run unit and live demonstration tests, and record actual results and limitations.

The MVP uses CPU models because the available Quadro M1200 has 4 GB VRAM. No LLM is required for numerical processing; optional Ollama support is deferred until the deterministic, evidence-linked pipeline works.
