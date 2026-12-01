# Persistent research memory — Phase 4

`scientia/memory.py` stores sessions and ordered node events in local `research_memory.sqlite3`. A session records its research ID, objective, creation/update time, status, result path, model and dataset versions, and review status. Each event records node and iteration, timestamp, input/output references, decision, validation status, error, elapsed time, and a JSON payload. Evidence and hypothesis node snapshots preserve the material used for decisions. Session comparison warns when current model or dataset versions differ from a prior run.

The three scenario executions recorded 17 Alzheimer’s events, 14 Parkinson’s events, and 14 diabetes events. An additional real HTTP Alzheimer’s execution recorded 17 events. All four remained `pending` human review. The API exposes `/api/v1/research-history`, `/{id}/execution-history`, `/{id}/memory`, and `/{id}/review`. On startup, a nonterminal job is marked `interrupted`; it is not automatically resumed. Tests verify isolation of sessions, version mismatch detection, review update behavior, and restart interruption.

The SQLite file is a local operational artifact. It does not implement cross-host synchronization, encrypted storage, access control for read endpoints, or automatic retries. Configure and protect the review token before allowing review writes in a deployed environment.
