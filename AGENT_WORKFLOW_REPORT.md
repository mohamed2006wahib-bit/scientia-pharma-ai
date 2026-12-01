# Phase 2 agent workflow report

`scientia/workflow_v2.py` is the API's LangGraph workflow. The Phase 1 graph is preserved in `scientia/workflow.py` for comparison.

## Routes

1. Retrieve disease-specific PubMed abstracts and resolve evidence-matched seed targets against real ChEMBL human single-protein records.
2. If fewer than five abstracts or no verified target mention exists, issue a targeted follow-up query, record the trigger and count newly retrieved PMIDs, and stop after the configured maximum iteration count.
3. Validate evidence-linked hypotheses; optionally run local citation-checked synthesis. Invalid LLM output falls back to explicitly labeled deterministic hypotheses.
4. Load the strict, versioned AChE IC50 dataset and model if available. Other targets return a partial research report with activity availability and no invented model predictions.
5. Screen known measured compounds separately from a structure-deduplicated exploratory ChEMBL library. Attach model/dataset versions, train/evaluation membership, similarity, empirical uncertainty envelope, and reliability warnings.
6. The critic checks evidence, model availability, and exploratory applicability. If over half the exploratory predictions are outside the similarity domain, it revises the screening assumption and reruns screening with only in-domain exploratory structures. Iterations and wall-clock budget are bounded.

## Observed conditional revision

The real Alzheimer’s run `026993db-2fa5-41c3-8b6e-a42d8bb66678` retrieved 20 PubMed abstracts and verified AChE plus two other human protein targets. In its initial 100 exploratory predictions, **61 were outside** the similarity domain. That measured condition triggered one recorded `unreliable_predictions → revise_screening` iteration. The revised result retained **57 exploratory** entries within the domain and 50 clearly labeled measured compounds. No extra evidence was claimed. The hypothesis assumptions were amended to say screening is restricted to the similarity domain.

Parkinson’s disease and type 2 diabetes each retrieved 20 abstracts and identified ChEMBL-verified human targets. Their selected targets were LRRK2 and GLP-1 receptor, respectively. No validated target-specific model is installed for either, so both jobs returned `partially_completed` with zero candidates. This is the intended scientific boundary.

## Remaining gaps

The target seed catalog is finite; co-mention does not establish causal therapeutic relevance. No automated contradiction extraction or in-flight job resumption is implemented. Runtime budget checks occur between graph nodes and do not interrupt a long external request already in progress.

## Phase 4 execution update

The active `scientia/workflow_v2.py` graph now includes planning, evidence validation, hypothesis verification, capability check, and controller review nodes. A separate Open Targets association lookup expands target discovery without lending newly discovered genes the AChE model. The critic inspects citation identifiers, hypothesis state, measurement versus prediction labeling, applicability domain, and limitations. Each node writes a durable event to `research_memory.sqlite3`. A completed Alzheimer’s run recorded 17 events and one screening revision; Parkinson’s and diabetes each recorded 14 events, abstained from unsupported QSAR, and returned partial reports. The three saved traces are in `outputs/phase4/`. The 600-second configured runtime limit is checked at graph boundaries; optional docking/ADMET work is skipped when remaining time is too short. A single blocking external call can still consume time until its own timeout.
