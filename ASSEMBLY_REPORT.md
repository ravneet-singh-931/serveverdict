# ServeVerdict assembly report

> Historical assembly record from 2026-12-26. Branch/no-push/prefix statements below describe assembly time, not the current repo. Current proof status is in the README proof index.

Branch: `assembly-v1`. No push was performed. All results below are from the final local assembly run; no GPU benchmark or real-server result is claimed.

## 1. Files created

Created-file manifest: **139 paths**, including this report; caches and generated dependency metadata are excluded.

**Part 1/3 — package and configuration files**

`configs/engines/ollama.yaml`, `configs/engines/vllm_base.yaml`, `configs/experiments/b10_system_comparison.yaml`, `configs/experiments/b11_oom_boundary.yaml`, `configs/experiments/b12_chunked_prefill.yaml`, `configs/experiments/b13_mixed_batching.yaml`, `configs/experiments/b15_json_overhead.yaml`, `configs/experiments/b16_lite_quality.yaml`, `configs/experiments/b17_cost_calculator.yaml`, `configs/experiments/b18_speculative_ngram.yaml`, `configs/experiments/b1_prefill_vs_decode.yaml`, `configs/experiments/b2_ttft_scaling.yaml`, `configs/experiments/b3_decode_cost.yaml`, `configs/experiments/b4_reasoning_overhead.yaml`, `configs/experiments/b5_concurrency_saturation.yaml`, `configs/experiments/b6_open_loop_poisson.yaml`, `configs/experiments/b8_prefix_cache_ab.yaml`, `configs/experiments/b9_ollama_quant.yaml`, `configs/models.yaml`, `configs/slo.yaml`, `configs/smoke.yaml`, `configs/workloads/agent_json.yaml`, `configs/workloads/chat_long_output.yaml`, `configs/workloads/classifier.yaml`, `configs/workloads/mixed.yaml`, `configs/workloads/rag_long_input.yaml`, `configs/workloads/rag_shared_prefix.yaml`

**Part 2 — prompt sources and sample item banks**

`prompts/README.md`, `prompts/mixed_seed.json`, `prompts/questions_chat.jsonl`, `prompts/questions_rag.jsonl`, `prompts/sources/README.md`, `prompts/sources/synthetic_kb_seed.md`, `prompts/tasks_agent_json.jsonl`, `prompts/tasks_classifier.jsonl`

**Parts 1/3 — root scaffold and CI**

`.github/workflows/ci.yml`, `.gitignore`, `ASSEMBLY_REPORT.md`, `LICENSE`, `README.md`, `pyproject.toml`, `requirements-dev.txt`, `requirements.txt`

**Parts 1/6C — documentation, notebooks, and result placeholders**

`docs/coverage_matrix.md`, `docs/decision_log.md`, `docs/failure_journal.md`, `docs/limitations.md`, `docs/methodology.md`, `docs/pack_conflicts.md`, `docs/runbook.md`, `docs/smoke_verification.md`, `docs/theory_map.md`, `notebooks/session_a_ollama_quant.ipynb`, `notebooks/session_b_vllm_core.ipynb`, `notebooks/session_c_vllm_configs.ipynb`, `notebooks/session_d_final.ipynb`, `results/manifests/.gitkeep`, `results/raw/.gitkeep`, `results/reports/.gitkeep`

**Parts 2/3/5 — prompt, server, and export helpers**

`scripts/build_prompts.py`, `scripts/export_results.py`, `scripts/serve_ollama.sh`, `scripts/serve_vllm.sh`, `scripts/smoke_server.py`

**Parts 3–6 — CI-safe tests**

`tests/__init__.py`, `tests/fakes.py`, `tests/helpers.py`, `tests/test_budget.py`, `tests/test_calculator_formulas.py`, `tests/test_calculators.py`, `tests/test_cli.py`, `tests/test_clients.py`, `tests/test_configs.py`, `tests/test_counter_deltas.py`, `tests/test_export.py`, `tests/test_gauge_sampling.py`, `tests/test_goodput.py`, `tests/test_mock_streaming.py`, `tests/test_open_loop.py`, `tests/test_output_len.py`, `tests/test_percentiles.py`, `tests/test_planner.py`, `tests/test_prompt_integrity.py`, `tests/test_prompting.py`, `tests/test_runner.py`, `tests/test_schemas.py`, `tests/test_simulators.py`, `tests/test_smoke_config.py`, `tests/test_stats.py`, `tests/test_timestamps.py`, `tests/test_verdict_rules.py`, `tests/test_workload_integrity.py`

**Parts 3–6 — installed `src` package**

`src/serveverdict/__init__.py`, `src/serveverdict/calculators/__init__.py`, `src/serveverdict/calculators/cost.py`, `src/serveverdict/calculators/gpu_selector.py`, `src/serveverdict/calculators/kv_cache.py`, `src/serveverdict/calculators/latency.py`, `src/serveverdict/calculators/model_size.py`, `src/serveverdict/cli.py`, `src/serveverdict/client/__init__.py`, `src/serveverdict/client/base.py`, `src/serveverdict/client/mock_client.py`, `src/serveverdict/client/ollama_client.py`, `src/serveverdict/client/vllm_client.py`, `src/serveverdict/env_capture.py`, `src/serveverdict/export_results.py`, `src/serveverdict/metrics/__init__.py`, `src/serveverdict/metrics/aggregate.py`, `src/serveverdict/metrics/engine_metrics.py`, `src/serveverdict/metrics/records.py`, `src/serveverdict/metrics/stats.py`, `src/serveverdict/prompting.py`, `src/serveverdict/quality/__init__.py`, `src/serveverdict/quality/checks.py`, `src/serveverdict/runner/__init__.py`, `src/serveverdict/runner/budget.py`, `src/serveverdict/runner/closed_loop.py`, `src/serveverdict/runner/core.py`, `src/serveverdict/runner/open_loop.py`, `src/serveverdict/runner/plan.py`, `src/serveverdict/runner/warmup.py`, `src/serveverdict/simulators/__init__.py`, `src/serveverdict/simulators/autoscaler.py`, `src/serveverdict/simulators/autoscaling_threshold.py`, `src/serveverdict/simulators/base.py`, `src/serveverdict/simulators/batching.py`, `src/serveverdict/simulators/continuous_batching.py`, `src/serveverdict/simulators/paged_kv.py`, `src/serveverdict/simulators/prefill_saturation.py`, `src/serveverdict/simulators/prefix_caching.py`, `src/serveverdict/simulators/quantization_impact.py`, `src/serveverdict/simulators/routing.py`, `src/serveverdict/simulators/slot_limiter.py`, `src/serveverdict/simulators/speculative.py`, `src/serveverdict/simulators/speculative_decoding_bound.py`, `src/serveverdict/verdict/__init__.py`, `src/serveverdict/verdict/report.py`, `src/serveverdict/verdict/rules.py`

The tokenizer-verified prefix files and `prompts/prefix_build_report.json` are intentionally not listed: they were not created. See sections 3, 6, and 7.

## 2. Fix list status with test names

All 13 root `ASSEMBLY_PROMPT.md` fixes are closed by the final CI-safe suite.

| # | Fix | Status | Closing test(s) |
|---|---|---|---|
| 1 | Raw-record semantics | Closed | `tests/test_runner.py::test_closed_loop_completion_and_warmup_separation`; `tests/test_open_loop.py::test_open_cell_raw_records_include_out_of_window_arrivals`; `tests/test_open_loop.py::test_open_loop_sheds_and_retains_raw_records` |
| 2 | Per-workload quality denominator | Closed | `tests/test_runner.py::test_finalize_run_computes_quality_per_workload`; `tests/test_runner.py::test_finalize_run_quality_denominator_is_not_shrunk` |
| 3 | `check_health()` contract | Closed | `tests/test_clients.py::test_vllm_check_health_uses_base_contract`; `tests/test_open_loop.py::test_rate_sweep_health_failure_aborts` |
| 4 | vLLM final usage with empty choices | Closed | `tests/test_clients.py::test_vllm_usage_chunk_with_empty_choices_emits_metadata` |
| 5 | Ollama `num_ctx` on real requests | Closed | `tests/test_clients.py::test_ollama_request_has_num_ctx_and_final_native_metadata` |
| 6 | Exact prompt rendering / unknown template failure | Closed | `tests/test_prompting.py::test_raw_renderer_preserves_prefix_and_input_byte_exactly`; `tests/test_prompting.py::test_known_templates_preserve_both_strings`; `tests/test_prompting.py::test_unknown_template_fails_closed` |
| 7 | Editable-install export import | Closed | `tests/test_export.py::test_installed_export_import_path_is_available`; `tests/test_cli.py::test_mock_dry_run_exports_a_valid_cell` |
| 8 | Export every rate-sweep cell | Closed | `tests/test_open_loop.py::test_rate_sweep_invokes_export_callback_for_every_cell`; `tests/test_open_loop.py::test_rate_sweep_exports_every_cell_with_real_artifacts` |
| 9 | Fail-closed corrupt/tampered `SYNC_INDEX.json` | Closed | `tests/test_export.py::test_export_fails_closed_on_corrupt_sync_index`; `tests/test_export.py::test_export_fails_closed_on_tampered_raw_record`; `tests/test_cli.py::test_main_export_returns_nonzero_for_corrupt_index` |
| 10 | Theoretical verdict expected effect | Closed | `tests/test_verdict_rules.py::test_prefill_verdict_expected_effect_stays_theoretical`; `tests/test_verdict_rules.py::test_inconclusive_data_quality_paths`; `tests/test_verdict_rules.py::test_no_rule_and_tie_priority` |
| 11 | Blended cost without hardcoded prices | Closed | `tests/test_calculator_formulas.py::test_blended_cost_uses_blended_throughput_not_weighted_unit_costs` |
| 12 | Part 3 KV signature | Closed | `tests/test_calculator_formulas.py::test_gpu_fit_and_positional_kv_signature`; `tests/test_simulators.py::test_prefix_caching_determinism_and_lru_eviction`; `tests/test_calculators.py::test_kv_cache_test_vector_qwen_7b` |
| 13 | Continuous-batching `max_queue_len=0` | Closed | `tests/test_simulators.py::test_continuous_batching_determinism_conservation_and_zero_queue`; `tests/test_simulators.py::test_continuous_batching_invalid_inputs` |

Additional audit fixes: CLI schedule canonicalization is covered by `tests/test_cli.py::test_cli_schedule_names_match_record_schema` and the mock dry-run; static prefix defaults and localhost launch checks are covered by `tests/test_smoke_config.py`.

## 3. Tests passed and failed count

- Final `pytest -q`: **144 passed, 0 failed, 1 skipped in 2.88s** (exit 0).
- The skip is `tests/test_prompt_integrity.py:265`: prefix artifacts not built yet (Day 1).
- Additional `python scripts/build_prompts.py check`: exit 1; all four sample banks and `mixed_seed.json` validated, but `prompts/prefix_build_report.json` is missing. This is a remaining artifact blocker, not a test failure hidden by the suite.

## 4. Ruff result

- Final `ruff check .`: **exit 0 — `All checks passed!`**.

## 5. Install result

- Final `pip install -e .`: **exit 0**; editable wheel built and `Successfully installed serveverdict-0.1.0`.

## 6. Remaining risks

- No GPU or real server was available (`vllm`, `ollama`, and `nvidia-smi` were absent). Actual prefix-cache defaults/flag support, engine versions, metric names, model revisions, and canary/server behavior remain `TODO_VERIFY_DAY1`; `docs/smoke_verification.md` records this explicitly.
- The five tokenizer-verified prefix files and build report are absent. Prefix-dependent RAG/B8 runs are blocked; the committed banks are 16 samples, not the 190-item P0 dataset.
- No measured benchmarks exist. README measured tables remain TBD; simulator output remains `simulated`, calculator/formula output remains `theoretical`, and verdict expected effects remain theoretical until an A/B rerun.
- GPU-only CLI paths, real vLLM metrics hooks, and real engine streaming were not exercised. Mock HTTP and mock end-to-end tests are contract checks, not server measurements.
- The B16/B18 naming conflict needs an owner decision; no experiment IDs were guessed or renumbered.
- A local commit was attempted but Git author identity is unset. No commit or push was created; the 139 assembled files are staged on `assembly-v1` for the user to commit after configuring an author identity.

## 7. Pack conflicts found

| Conflict | Assembly handling |
|---|---|
| Part 1/Part 3 legacy confidence values (`calculated`, `explained`, `derived`, `high/medium/low/inconclusive`) conflict with the root four-label rule. | Schemas/verdict code use only `measured`, `simulated`, `theoretical`, `shakedown`; legacy terms remain documented as conflicts. |
| Root correction names B16 speculative decoding, while Part 1 defines B16-lite as quality checks and B18 as vLLM n-gram speculative decoding; Part 6C draft also mislabels B16. | Owner decision (2026-12-26): keep B16-lite as quality checks and B18 as vLLM n-gram speculative decoding. Existing IDs are preserved; no experiment renumbering or Ollama speculative arm. |
| Embedded Part 6C draft assigns the queue-cap fix to open-loop; root correction assigns `max_queue_len=0` to continuous batching. | `continuous_batching.py` explicitly treats zero as unbounded and has regression coverage; open-loop shed behavior is separately tested. |
| Embedded Part 6C export snippet resets a corrupt index; root correction requires fail-closed behavior. | Export verifies before mutation and CLI export exits nonzero on corruption. |
| Embedded Part 6C draft permits upgrading expected effects from measured summaries; root/user constraint requires theoretical until A/B rerun. | All verdict expected effects are prefixed `[theoretical]`. |
| Part 1 lists four prefixes; Part 2 adds the B8 3K prefix, while Part 3 permits pre-Day-1 skips. | Builder targets all five files, but no unverified stub artifacts were committed; real-tokenizer build remains pending. |

The detailed conflict register is `docs/pack_conflicts.md`.
