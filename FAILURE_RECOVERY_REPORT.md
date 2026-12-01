# Failure and recovery checks — Phase 4

The Phase 4 test suite checks the following observed behavior:

| Fault or boundary | Observed response |
| --- | --- |
| Missing retrieved evidence | Partial report or abstention with no invented molecular result |
| Corrupt offline cache | Explicit cache error instead of using invalid JSON |
| HTTP retrieval timeout | Error is propagated and recorded for the failed job |
| Ollama unavailable | Deterministic source-linked fallback with reason |
| Invalid citation, unsupported quote, instruction-like excerpt | Generated claim rejected |
| Process restart with nonterminal job | Job marked `interrupted` on API startup |
| Unsupported target-specific model | No QSAR candidates or docking result |
| Blank or excluded objective | HTTP 422 from plan/research validation |
| Review mutation without configured token | HTTP 503; review stays pending |

The 43-test regression suite passed in 11.78 seconds. A real loopback HTTP run completed an Alzheimer’s research job and exercised new and legacy routes; `outputs/phase4/http_integration.json` has status codes and counts. There is no automatic distributed recovery or retry queue. Operators must inspect failed/interrupted jobs and submit a new research request after resolving the cause.
