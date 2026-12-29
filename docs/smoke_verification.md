# Smoke verification record

Assembly verification date: 2026-12-26 (local timezone).

> Current status note: this is the assembly-time static record. Later B proofs ran real vLLM/Ollama servers; see the README proof index. The TODO rows below describe assembly time and the still-unfilled smoke config field, not current proof completion.

This is a CI-safe static configuration check, not a GPU or server measurement.

| Check | Result |
|---|---|
| Base vLLM prefix-cache setting | `false` in `configs/engines/vllm_base.yaml`; no enable flag in the base launch command |
| B8 arm A | `enable_prefix_caching: false` |
| B8 arm B | `enable_prefix_caching: true` |
| A/B flag recorded for pinned-server verification | `--enable-prefix-caching` |
| Actual vLLM server default and flag behavior | `TODO_VERIFY_DAY1` — not run |
| Actual Ollama server behavior | `TODO_VERIFY_DAY1` — not run |

The assembly environment has no `vllm`, `ollama`, or `nvidia-smi` executable/module.
No real server was started and no network or GPU test was attempted. Therefore this
record does **not** claim that a particular vLLM version defaults to prefix caching
off, that the A/B flag is supported, or that either engine passed smoke. GPU sessions
remain blocked until those observations are recorded from the pinned environment.

The static assertions are covered by `tests/test_smoke_config.py`.
