# Research workflow and boundaries

```mermaid
flowchart TD
    A[HTTP research request] --> B[Validate benign objective and create job]
    B --> C[Plan questions, evidence needs, capability budget]
    C --> D[Retrieve PubMed and validate metadata/cache provenance]
    D --> E{Enough evidence?}
    E -- No --> F[One bounded evidence revision or partial report]
    E -- Yes --> G[Verify catalog targets; query Open Targets associations]
    G --> H[Generate source-linked hypotheses]
    H --> I[Verify evidence, assumptions, contradiction cues]
    I --> J{Validated target-specific model?}
    J -- No --> K[Abstain from molecular screening]
    J -- Yes: AChE --> L[Load versioned ChEMBL dataset and model]
    L --> M[Screen known and exploratory compounds]
    M --> N{Reliability critic requests revision?}
    N -- Yes, once --> O[Restrict exploratory set to applicability domain]
    O --> P[Bounded virtual laboratory]
    N -- No --> P
    P --> Q[Scientific critic and explicit limitations]
    F --> Q
    K --> Q
    Q --> R[Save JSON, agent trace, SQLite memory]
    R --> S[Human review pending; external backend polls and displays]
```

The workflow checks a 600-second default budget at graph boundaries and caps iterations and optional scientific work. External calls have their own timeouts. It cannot preempt an already-running subprocess; a process restart marks active jobs interrupted. Job output may be `completed`, `partially_completed`, `failed`, or `interrupted`. A partial report is a real report with unavailable molecular values, not a substitute model.

Each trace event records research ID, agent, timestamps, status, input/output references, validation, decision, error, runtime, and iteration. PubMed abstracts are the evidence scope; a full-text link does not mean full-text review. ChEMBL IC50 is an experimental database value when present; QSAR pIC50, ADMET endpoint values, and Vina scores are computational predictions; RDKit descriptors are calculated; property filters and rankings are heuristics. The external Operations Research component must respect these types, uncertainty, and applicability-domain warnings.
