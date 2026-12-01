# Known limitations

- PubMed evidence is abstract-level. Configured aliases and ChEMBL metadata verify target identity, but abstract co-mentions do not establish causality, therapeutic direction, or clinical relevance. Automated contradiction analysis is not implemented.
- The local qwen3:4b adapter passed two live schema/citation checks after repair, a small functional sample. Its interpretations are not semantically fact-checked. Deterministic hypotheses remain the default. BGE-M3 hybrid retrieval is optional and was tested once; embeddings are cached, not maintained in a persistent vector index.
- ChEMBL IC50 rows with censored values, other units, or missing structures are excluded. Replicate values are combined by median; assay heterogeneity and publication bias remain.
- Phase 2 QSAR uses three-fold scaffold-group validation and a frozen 902-molecule new-scaffold holdout. Yet 176 holdout compounds have Morgan Tanimoto ≥0.9 to training compounds, including 71 fingerprint-identical pairs despite distinct canonical SMILES and scaffolds. This can inflate apparent generalization. Tree spread is uncalibrated; the CV residual envelope is empirical, and the 0.35 similarity cutoff is heuristic.
- The demonstration screens measured ChEMBL compounds and a separate structure-deduplicated exploratory library. The first 200 molecules from the ChEMBL molecule endpoint are reproducible but not target-directed. Absence of target activity in the retrieved ChEMBL data is not proof of global novelty or absence of measurements.
- Target discovery uses a finite, configurable seven-target seed catalog. Parkinson’s and type 2 diabetes discovery were tested, but neither has a validated target-specific QSAR model in this service. Open-domain gene/protein extraction remains unimplemented.
- Phase 2 ADMET screening used only descriptors and rules. Phase 3 adds bounded ADMET-AI predictions, while measured toxicity, pharmacokinetics, blood-brain barrier outcomes, safety, and efficacy remain unavailable.
- Phase 3 adds a bounded AChE docking demonstration. Structural alerts, PubChem enrichment, and full-text extraction remain unavailable.
- Job status persistence survives process restart, but in-flight jobs are not automatically resumed. The API runs long jobs in a process-local background task.

## Phase 3 update

- Training-only chemical-cluster CV on the selected Phase 2 model configuration yielded MAE 0.792 and R² 0.294, worse than the previously inspected scaffold holdout. Butina groups remain centroid-based, allowing 47 outer-fold validation compounds with maximum fit Tanimoto ≥0.9. The 0.35 applicability cutoff is heuristic, and 472 lower-similarity outer-fold compounds had MAE 0.981 and observed interval coverage 0.841.
- Separate split-conformal calibration reached pooled 0.891 coverage with mean full width 3.289 pIC50 in cluster CV. Distribution shift and grouped samples limit formal exchangeability guarantees. The deployed v2 model retains its historical CV envelope; Phase 3 fold-specific widths are not transferred to it.
- One-reference AChE/donepezil redocking passed a 2 Å pose recovery check, but this does not validate prospective docking score ranking. Vina uses a rigid receptor here; water and protonation choices remain simplified. Scores are not binding measurements.
- ADMET-AI 2.0.1 executed seven selected endpoint models on CPU. This was a functional run, not an independent measured ADMET accuracy test. Compound-specific applicability estimates are unavailable. Its v2 models were retrained relative to the published v1 paper, and classification outputs must not be read as calibrated human risk probabilities.
- Optional binaries and dependency directories are machine-specific. If absent, capability status becomes unavailable and the core workflow continues. The workflow only runs docking and ADMET for at most three in-domain exploratory AChE entries. Other entries explicitly say `skipped`.

## Phase 4 update

- Open Targets GraphQL adds a bounded top-five disease association lookup, but association scores do not validate causal therapeutic targets. The catalog still determines model-backed screening; newly discovered genes have no inherited QSAR model.
- PubMed quote matching checks provenance of abstract excerpts, not the truth of generated interpretations. Full-text links do not mean full-text content was read. Study classification and same-sentence target/negation cues are heuristic. The supplemental negative-result query is for review coverage, not proof that contradictions were found or excluded.
- The 36-case guardrail benchmark consists of synthetic validator fixtures. Only three live `qwen3:4b` outputs were tested; all passed excerpt checks, but this is too small to estimate scientific accuracy or general prompt-injection robustness. Interpretations require expert review. Local LLM mode remains disabled by default.
- Persistent memory is local SQLite. Read API routes have no authentication; review writes use a shared token only when configured. There is no distributed queue, automatic resume, encrypted database, or multi-user authorization model.
- The controller's budget is checked between graph nodes and optional modules. A running external request is bounded by its own timeout rather than preempted by the controller. One screening revision is permitted. Human review is recorded but no scientist has reviewed the Phase 4 scenario outputs.
- Parkinson’s and type 2 diabetes have evidence and targets but no validated target-specific model or prepared receptor. Their reports correctly contain zero screened candidates. No Phase 4 result constitutes measured efficacy, safety, or clinical guidance.

## Phase 5 release boundaries

- The core ZIP omits raw PubMed abstract caches and full abstract-bearing research reports because individual publication text may carry third-party rights. It includes actual reduced response excerpts and a saved-result replay. Offline recomputation requires an authorized complete cache; online retrieval requires network access.
- The core ZIP omits optional ADMET-AI model weights, Meeko installation, the Windows Vina executable, and machine-specific validation files. Availability is false until these components are installed and benchmarks reproduced on the receiving machine. The original workspace's optional successes do not establish portability of those modules.
- Windows 11 with Python 3.12 was tested. Linux setup is described but untested; no Linux docking claim is made.
- SQLite jobs and review memory are local, process-bound operational state. The API defaults to loopback and has no general read authentication, multi-user authorization, distributed queue, or automatic job recovery. The external backend must own those concerns.
- The source repository has no deployed frontend or Operations Research solver. `optimization_inputs` is a versioned data handoff; it is not an optimization decision.
