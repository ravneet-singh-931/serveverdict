# ServeVerdict decision log

## D-LOG: rag_prefix_3k.txt added (B8 support)
- Date: pre-GPU unknown (build-pack decision; generated file not yet built)
- Context: the Part 1 tree lists 512/2k/4k/8k prefixes; D21 requires a 3K shared prefix for B8.
- Change: `scripts/build_prompts.py` also targets `prompts/rag_prefix_3k.txt` (3072 tokens, tolerance ±50).
- Impact: prompt file list only. The file must be generated with the real tokenizer; no stub artifact is committed.

## D-LOG: assembly-v1 corrections
- Date: pre-GPU unknown (assembly record; no GPU session date claimed)
- Context: cross-part drafts contained known interface and documentation drift.
- Change: apply the root `ASSEMBLY_PROMPT.md` fix list; retain Part 1 paths with additive compatibility modules; correct B13 to `awq`; keep speculative decoding as vLLM B18; use B12 for the batched-token sweep.
- Impact: no measured result or confidence label is upgraded. Pack conflicts are listed in `docs/pack_conflicts.md` and the final assembly report.

## D-LOG: assembly-v1 CI verification
- Date: 2026-12-26
- Commands: `pip install -e .` succeeded; `ruff check .` reported `All checks passed!`; `pytest -q` reported `144 passed, 1 skipped` (0 failed).
- Additional check: `python scripts/build_prompts.py check` validated the sample banks/mixed seed but exited 1 because `prompts/prefix_build_report.json` is not built; this remains a blocked Day-1 artifact, not a measured result.
- Impact: CI interfaces are verified. No GPU, real-server, prefix-cache, or measured benchmark claim is made.

## D-LOG: B16/B18 owner decision
- Date: 2026-12-26
- Decision: Keep B16 as lite deterministic quality checks and B18 as vLLM n-gram speculative decoding. Do not renumber experiments.
- Impact: B16 remains quality-only; speculative decoding remains vLLM-only. The root wording is treated as a backend correction, not an experiment rename.

## Open Day-1 items

Engine/version pins, model and tokenizer revisions, local Ollama tags, n-gram speculative
syntax, vLLM metric names, and actual prefix-cache/chunked-prefill behavior remain
`TODO_VERIFY_DAY1`. Record observed values in a smoke manifest before GPU experiments.

## Current status note (2026-12-29)

- Prefix files and `prompts/prefix_build_report.json` are now committed; the assembly-time blocked note above is historical.
- Model/tokenizer revision fields in `configs/models.yaml` still contain `TODO_VERIFY_DAY1`, so config-level revision pinning remains unclaimed.
- Measured proof completion is tracked in the README proof index, not in this log.
