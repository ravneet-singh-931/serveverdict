# Limitations

- No measured GPU runs exist in this assembly. README measured tables remain TBD.
- The target is one Tesla T4; results must not be generalized across GPUs or sessions.
- AWQ on T4 uses the slower dequantization path; Marlin is not assumed.
- Engine versions, model revisions, local Ollama tags, speculative syntax, and metric
  names remain `TODO_VERIFY_DAY1` until the Day-1 smoke test records actual behavior.
- The committed prompt banks are samples (four per workload), not the completed 190-item
  P0 dataset. Prefix files require a real tokenizer build; stub-built artifacts are invalid.
- Ollama forced-length `min_tokens` is unsupported and has no engine-metrics hook.
- Simulators are uncalibrated hypothesis generators. Speculative bounds assume i.i.d.
  acceptance; quantization bandwidth ratios exclude compute and dequantization costs.
- Deterministic quality checks plus a 20-output human spot-check are the only quality
  protocol; there is no LLM judge.
- Export integrity depends on preserving the index and referenced raw artifacts.
