# Limitations

- Measured GPU proofs exist and are indexed in the README proof index; this file lists limits, not completion status.
- Single-run proofs do not have repeat/bootstrap support. Read each B doc for run count, arms, and caveats before quoting an effect.
- B10 is a reuse synthesis across earlier arms, not a fresh same-session A/B. Its session/cache caveats are in `docs/b10_system_comparison.md`.
- Single GPU class (Tesla T4); results must not be generalized across GPUs or sessions.
- AWQ on T4 uses the slower dequantization path; Marlin is not assumed.
- Model/tokenizer revision fields in `configs/models.yaml` still contain `TODO_VERIFY_DAY1`; do not claim config-level revision pinning from those fields.
- `configs/smoke.yaml` still records `actual_server_behavior: TODO_VERIFY_DAY1`. Real server evidence lives in the B proof docs/manifests, not in the assembly-time smoke record.
- Committed prompt banks are 16 samples (4 per workload), not the completed 190-item P0 dataset. Prefix files and `prompts/prefix_build_report.json` are committed; run `python scripts/build_prompts.py check` to verify them.
- Ollama forced-length `min_tokens` is unsupported and has no engine-metrics hook.
- Raw local `results/` artifacts are gitignored. Committed proof docs, summaries, and manifests are the public evidence; `results/SYNC_INDEX.json` verifies local exports only.
- Simulators are uncalibrated hypothesis generators. The speculative bound assumes i.i.d. token acceptance, and the quantization bandwidth bound excludes compute and dequantization costs. Simulator and theoretical outputs remain labeled as such and are not measurements.
- Deterministic quality checks plus a 20-output human spot-check are the only quality protocol; the executed B16-lite human sample was B9-only because B1 raw outputs were unavailable. There is no LLM judge.
