# Local LLM validation report — 2026-12-01

Installed models inspected: `qwen3:4b` (2.5 GB on disk; 3.2 GB loaded in the earlier Ollama process) and `bge-m3:latest` (1.2 GB on disk). Hardware: Quadro M1200, 4 GiB VRAM, 15.85 GiB RAM. No model was downloaded for Phase 2.

The Phase 1 adapter used arbitrary JSON mode and a verbose prompt. One run timed out at 120 seconds; another produced truncated malformed JSON after 137 seconds. The first Phase 2 strict quote-copying schema completed but its quotes did not match the supplied abstract excerpts, so both attempts were rejected. These are recorded failures, not accepted scientific analyses.

The revised adapter uses Ollama's documented JSON Schema `format` option, `think=false`, a 240-token output cap, a compact evidence prompt, Pydantic validation, at most two attempts, and a 90-second timeout per attempt. It validates PMID membership. The displayed evidence statement is taken deterministically from the retrieved abstract; the model's separate `interpretation` field remains unverified. Formatting repair only strips complete Markdown JSON fences. Truncated or invalid JSON is retried, never filled in with invented content.

Three live validation invocations of the repaired adapter succeeded (**3/3**, a small functional check, not a reliability estimate). They took 77.84, 20.94, and 76.75 seconds, each returning two citation-verified items. The third run followed an added instruction to treat abstracts as untrusted data. Its actual response is saved in `outputs/llm_validation.json`. A separate integrated Alzheimer run returned one citation-validated item with hybrid BGE retrieval. The model's scientific interpretation has not been independently fact-checked, and the production service leaves `SCIENTIA_OLLAMA_MODEL` unset by default.

Official Ollama documentation for structured output: https://github.com/ollama/ollama/blob/main/docs/api.md .
