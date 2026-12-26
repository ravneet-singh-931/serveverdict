my chat ai replied this

Part 1 of 6 below — the full Brief v2.0. The entire message after this line is the brief; save it as one file.

# ServeVerdict — Brief v2.0 (Consolidated)

**Status:** Final consolidated brief. Supersedes v1 and v1.1. Where older text conflicts, this brief wins. No diff included.

**What v2.0 resolved (list only, for the record):**
- B7 merged into B8 (D5). B14 removed as a separate experiment; cold start is manifest data (D27).
- Old engine pins (vLLM 0.9.2, Ollama 0.9.x) rejected. Current stable versions are pinned after the Day 1 smoke test (D2).
- Chat long-output prompts reduced from 60 to 30 for P0. Total P0 items: 190.
- Prefix text is public-domain or synthetic only. No claim that Wikipedia text is licensing-safe.
- Per-request `engine_snapshot` dropped. Engine metrics are run-level counter deltas plus 1-second gauge samples (D20).
- Mock client and client-contention check added (D31). Shared prompting module `prompting.py` is the single template path used by both real clients (D12).

## 1. Simple summary in plain English

ServeVerdict is a small, honest lab that answers one question: **given a workload and a serving-engine config, what is the bottleneck, and what should you change?**

- **Input:** a workload (a kind of prompt traffic) plus an engine config.
- **Output:** a verdict card — bottleneck, evidence, recommendation, expected effect, confidence label, caveats.
- **Hardware:** one Tesla T4 GPU, 16GB VRAM, sm75, no BF16, no FP8.
- **Models:** Qwen/Qwen2.5-7B-Instruct-AWQ (primary), Qwen/Qwen2.5-3B-Instruct FP16 (fallback), plus Ollama local quant arms Q4_K_M, Q5_K_M, Q8_0 (3B equivalents as local fallback).
- **Purpose:** proof of work for LLMOps and AI engineering roles. It is not a chatbot, not a model-quality eval, and not an MCP product. MCP is post-proof only.

The proof is the honesty: every number carries a label for how we know it, raw records are kept, failures are kept, and "inconclusive" is a valid answer.

**Hard terms, one line each (used throughout this brief):**
- **TTFT** — time from request sent to first output token.
- **TPS** — tokens per second while generating output.
- **Prefill** — processing the input prompt before the first token can appear.
- **Decode** — generating output tokens one at a time after prefill.
- **Closed-loop** — the client keeps a fixed number of requests in flight; a new one starts when one finishes.
- **Open-loop** — the client sends requests on a fixed arrival schedule whether or not earlier ones finished.
- **Poisson arrivals** — random arrival times that average out to a target rate.
- **SLO** — service level objective; the numeric targets a workload must hit.
- **Goodput** — the share of offered requests that finish OK and meet SLO.
- **p50 / p95** — median / the value that 95% of results are at or below.
- **CI** — confidence interval; a range that likely contains the true value. An effect is called only if the CI on the delta excludes 0.
- **Bootstrap** — estimating a CI by resampling measured data with replacement.
- **KV cache** — GPU memory holding attention keys and values for each token in context.
- **Quantization** — storing model weights in fewer bits to save memory.
- **AWQ** — a 4-bit quantized weight format; on T4 it runs a slower dequant path, no Marlin (Marlin = a fast AWQ kernel this GPU cannot use).
- **EOS** — end-of-sequence token; generation stops when it appears.
- **Manifest** — a JSON file describing one run's environment and setup.
- **Shakedown** — a session on non-T4 hardware, used only for pipeline debugging, excluded from headline results.
- **Monotonic clock** — a clock that never jumps when system time changes; used for all durations.

## 2. Mission and proof standard

Every reported number must carry exactly one label:

| Label | Meaning |
|---|---|
| measured | From real run records. |
| calculated | Formula from known model or hardware facts. |
| simulated | Toy simulator output. |
| explained | Theory only. |
| derived | Computed from measured values but not directly observed (example: `server_wait_proxy`). |

- No fake production claims, no fake speedup claims, no fake savings claims.
- P0 experiments are the product. P1 and P2 are cut first if time or GPU sessions fail.
- Main proof: honest methodology, raw records, manifests, repeats, confidence intervals, failure journal, limitations.

## 3. Locked decisions table

| ID | Name | Locked rule |
|---|---|---|
| D1 | Same-session A/B | A/B comparisons run back-to-back, same session, same GPU. No cross-session or cross-GPU A/B claims. |
| D2 | Version pinning | Engine versions are current stable, pinned after Day 1 smoke test. Never use old pins vLLM 0.9.2 or Ollama 0.9.x. Verify via browsing if available; otherwise TODO_VERIFY_DAY1. |
| D3 | vLLM dtype | float16 on T4. |
| D4 | Chunked prefill probe | The chunked-prefill experiment is a `max_num_batched_tokens` sweep: 512 vs 2048 vs 8192. Do not claim chunked prefill is disabled unless the current version truly supports disabling it and the smoke test proves the flag exists. |
| D5 | Prefix cache merge | The prefix cache experiment merges old B7 into B8. |
| D6 | Speculative method | Speculative decoding uses the n-gram method, no draft model. Exact config syntax must be verified in the smoke test for the pinned version. If unsupported, mark blocked; do not improvise silently. |
| D7 | Deterministic quality | Quality checks are deterministic only: exact match, JSON schema, regex field checks, required terms. Plus a 20-output human spot-check. No LLM judge. |
| D8 | Seeded Poisson | Open-loop traffic uses seeded Poisson arrivals. |
| D9 | Minimum samples | Closed-loop cells use at least 50 measured requests unless the experiment spec says more. Open-loop steady window is at least 120 seconds per rate. |
| D10 | Token source | Token counts come from engine API fields. Tokenizer fallback must set `token_source` clearly. |
| D11 | Ollama native API | Ollama experiments use native `/api/generate` with `stream: true`, not the OpenAI-compatible endpoint, because native returns `prompt_eval_count`, `eval_count`, `load_duration`, `prompt_eval_duration`, `eval_duration`. |
| D12 | Shared prompting | Chat template is applied client-side once; the raw prompt string is sent to both backends. Ollama uses `raw: true`; vLLM uses the completions endpoint. Before B10, verify input token counts match within 1 token and stop/EOS behavior is the same. Do not claim identical token streams without this check. The shared module `prompting.py` implements this and is used by both clients. |
| D13 | Context canary | Ollama context canary is mandatory. Sanity prompt has tokenizer-verified length N. `num_ctx` = input_target + max_output + 256. Assert `prompt_eval_count` ≥ 0.95 × N. Fail means abort run. |
| D14 | Ollama parallelism | `OLLAMA_NUM_PARALLEL` is pinned per experiment. B9 uses 1 to isolate quantization. B10 matches the comparison arm as closely as possible and records the setting. |
| D15 | Determinism | Temperature 0, fixed seed, pinned model revision everywhere. |
| D16 | Forced length scope | Forced output length only where output length is the controlled variable. B3 uses `min_tokens` = `max_tokens` on vLLM. B4 (direct vs reasoning) uses a max cap only and measures natural output length. Do not force B4 length. |
| D17 | Output length compliance | Ollama arms set `num_predict` and record `output_tokens_target`, `output_len_hit`, `output_len_compliance`. If compliance is below 0.8, the report must add a TPS comparison caveat. |
| D18 | Timestamps | Monotonic clock for durations, wall clock for stamps. Fields: `t_enqueue`, `t_send`, `t_first_token`, `t_end`. `t_first_token` = first chunk with non-empty content; empty role chunks do not count. |
| D19 | Metric definitions | `client_queue_delay_s` = t_send − t_enqueue. `ttft_s` = t_first_token − t_send. `decode_s` = t_end − t_first_token. `service_total_s` = t_end − t_send. `user_total_s` = t_end − t_enqueue. Server queueing is not directly measured per request. `server_wait_proxy` = ttft_loaded − ttft_baseline_c1_same_session, labeled derived. |
| D20 | Engine metrics | vLLM counters are cumulative. Snapshot after warmup and at measured phase end; use per-label deltas only; store `metrics_pre` and `metrics_post` JSON. Gauges (KV usage, running requests, waiting requests) are sampled every 1 second during the measured phase; report peak and mean. |
| D21 | Prefix A/B protocol | Fresh server per arm, alternating arm order across repeats. Both arms get 10 warmup requests with shared prefix (phase warmup, excluded from aggregates). Metrics pre snapshot is after warmup. Measured phase: 60 requests with the same 3K prefix and seeded distinct variable parts. |
| D22 | TPS and percentiles | `decode_tps` = (output_tokens − 1) / decode_s; null if output_tokens < 2. `aggregate_tps` = sum of measured output_tokens / (max t_end − min t_send). Percentiles use linear interpolation, status ok only. Errors, timeouts, sheds counted separately. |
| D23 | Goodput | Goodput is per workload. Pass requires status ok, TTFT within SLO, total latency within SLO, and decode TPS within SLO only when output_tokens ≥ 8. Short-output workloads rely mainly on the total-latency SLO. Run goodput = passed / offered. Error rate above SLO max flags the run. |
| D24 | Repeats and CI | B8, B9, and B5 headline need at least 2 full repeats per arm with fresh server; 3 if budget allows. Report per-repeat stats, median, min-max range, and bootstrap 95% CI on the arm delta. Effect is called only if CI excludes 0; otherwise verdict is inconclusive. |
| D25 | Open-loop caps | Per rate: duration 150 s, trim first 15 and last 15 s, steady window 120 s. `max_requests` = ceil(1.2 × rate × 150). `max_in_flight` = 64. Request timeout 120 s. Excess arrivals are `client_shed`. Report `offered_rps` and `accepted_rps`. Abort the rate if rolling 30 s timeout rate > 10%. Abort the experiment if health check fails. Default sweep: 0.25, 0.5, 1, 2, 4 rps ascending. Stop when goodput < 50% of offered. |
| D26 | Smoke gate | Smoke test runs before every session's first experiment. Checks: GPU name, versions equal pins, required flags exist, metric names exist after a mini-run, local context canary passes, localhost binding, model revision match. Session is blocked until pass or a shakedown tag is set. Flag and metric names live in `configs/smoke.yaml`. |
| D27 | Cold start capture | Cold start is recorded at every server start, not as a separate B14 experiment. Fields: `model_download_s`, `launch_to_health_s`, `health_to_first_token_s`, `first_request_ttft_s`. Download time is separate from server launch time. |
| D28 | Append-only raw | Raw storage is append-only. Per run save: raw JSONL, manifest JSON, summary JSON, metrics_pre, metrics_post. After every block, copy to Drive and write sha256 per file into SYNC_INDEX.json, verified on write. Never edit raw JSONL after export; corrections go in new runs. |
| D29 | Localhost only | vLLM host 127.0.0.1; Ollama host 127.0.0.1:11434. No tunnels, no public server, no keys for self-hosted runs. |
| D30 | Failure journal | Failures are data. OOM, disconnect, throttle, flag rename, model unavailable, and session death go to `docs/failure_journal.md`, and to the decision log when a decision changes. |
| D31 | Client contention | Before any closed-loop cell with concurrency 16 or higher, verify the benchmark client itself is not the bottleneck: run a mock-client dry run at that concurrency. If `client_queue_delay_s` exceeds 5% of `service_total_s`, cap the experiment at a lower concurrency and log it in the decision log. |

## 4. Methodology invariants

Always true, every experiment, every report:

1. Every number carries exactly one label (measured, calculated, simulated, explained, derived).
2. A/B comparisons are back-to-back, same session, same GPU (D1). Headline A/Bs use fresh server per arm and ≥2 repeats (D24).
3. Non-T4 sessions are tagged shakedown: pipeline debugging only, excluded from headline aggregates and verdicts.
4. Temperature 0, fixed seed, pinned model revision everywhere (D15).
5. Token counts come from engine API fields; `token_source` is always set (D10).
6. Raw records are append-only with sha256 verification in SYNC_INDEX.json (D28).
7. Localhost only (D29). Smoke gate before each session's first experiment (D26).
8. Every report notes: AWQ on T4 uses the slower dequant path, no Marlin.
9. FP8 KV cache is calculator and explained only. Never planned as a measured run on T4.
10. Quality checks are deterministic only, plus a 20-output human spot-check (D7).
11. Client-contention dry run before closed-loop cells at concurrency ≥ 16 (D31).
12. Failures are recorded as data (D30).

## 5. Repo structure

```text
serveverdict/
  README.md
  pyproject.toml
  requirements.txt
  requirements-dev.txt
  .github/workflows/ci.yml
  configs/slo.yaml
  configs/models.yaml
  configs/smoke.yaml
  configs/workloads/rag_long_input.yaml
  configs/workloads/chat_long_output.yaml
  configs/workloads/agent_json.yaml
  configs/workloads/classifier.yaml
  configs/workloads/rag_shared_prefix.yaml
  configs/workloads/mixed.yaml
  configs/experiments/   (one YAML per run-type experiment in the matrix)
  prompts/sources/       (public-domain or synthetic prefix source text, committed)
  prompts/rag_prefix_512.txt   (generated by build_prompts.py, tokenizer-verified)
  prompts/rag_prefix_2k.txt
  prompts/rag_prefix_4k.txt
  prompts/rag_prefix_8k.txt
  prompts/questions_rag.jsonl
  prompts/questions_chat.jsonl
  prompts/tasks_classifier.jsonl
  prompts/tasks_agent_json.jsonl
  prompts/mixed_seed.json
  src/serveverdict/__init__.py
  src/serveverdict/prompting.py
  src/serveverdict/env_capture.py
  src/serveverdict/cli.py
  src/serveverdict/client/__init__.py
  src/serveverdict/client/base.py
  src/serveverdict/client/vllm_client.py
  src/serveverdict/client/ollama_client.py
  src/serveverdict/client/mock_client.py
  src/serveverdict/runner/__init__.py
  src/serveverdict/runner/closed_loop.py
  src/serveverdict/runner/open_loop.py
  src/serveverdict/runner/warmup.py
  src/serveverdict/runner/budget.py
  src/serveverdict/metrics/__init__.py
  src/serveverdict/metrics/records.py
  src/serveverdict/metrics/aggregate.py
  src/serveverdict/metrics/engine_metrics.py
  src/serveverdict/metrics/stats.py
  src/serveverdict/quality/__init__.py
  src/serveverdict/quality/checks.py
  src/serveverdict/calculators/__init__.py
  src/serveverdict/calculators/kv_cache.py
  src/serveverdict/calculators/latency.py
  src/serveverdict/calculators/model_size.py
  src/serveverdict/calculators/gpu_selector.py
  src/serveverdict/calculators/cost.py
  src/serveverdict/simulators/__init__.py
  src/serveverdict/simulators/batching.py
  src/serveverdict/simulators/paged_kv.py
  src/serveverdict/simulators/slot_limiter.py
  src/serveverdict/simulators/autoscaler.py
  src/serveverdict/simulators/routing.py
  src/serveverdict/simulators/speculative.py
  src/serveverdict/verdict/__init__.py
  src/serveverdict/verdict/rules.py
  src/serveverdict/verdict/report.py
  notebooks/session_a_ollama_quant.ipynb
  notebooks/session_b_vllm_core.ipynb
  notebooks/session_c_vllm_configs.ipynb
  notebooks/session_d_final.ipynb
  results/raw/
  results/manifests/
  results/reports/
  tests/test_mock_streaming.py
  tests/test_percentiles.py
  tests/test_goodput.py
  tests/test_open_loop.py
  tests/test_budget.py
  tests/test_schemas.py
  tests/test_counter_deltas.py
  tests/test_gauge_sampling.py
  tests/test_timestamps.py
  tests/test_output_len.py
  tests/test_stats.py
  tests/test_smoke_config.py
  tests/test_prompt_integrity.py
  tests/test_calculators.py
  tests/test_verdict_rules.py
  tests/test_simulators.py
  tests/test_workload_integrity.py
  docs/methodology.md
  docs/limitations.md
  docs/theory_map.md
  docs/failure_journal.md
  docs/coverage_matrix.md
  docs/decision_log.md
  scripts/smoke_server.py
  scripts/build_prompts.py
  scripts/serve_vllm.sh
  scripts/serve_ollama.sh
  scripts/export_results.py
```

## 6. Schemas

**RequestRecord** fields:
`record_version, run_id, request_id, experiment_id, backend, model_id, model_revision, gpu_name, hardware_class, workload, phase, schedule, repeat_index, arm_order_index, t_enqueue, t_send, t_first_token, t_end, client_queue_delay_s, ttft_s, decode_s, service_total_s, user_total_s, input_tokens, output_tokens, output_tokens_target, output_len_hit, min_tokens, max_tokens, token_source, decode_tps, finish_reason, status, error, quality, engine_native`

- Status values: `ok, timeout, error, truncated, client_shed`.
- `truncated` means finish_reason length when max_tokens was not the intent.
- No per-request `engine_snapshot`. Engine metrics are run-level deltas plus gauge samples (D20).

**RunManifest** fields:
`run_id, experiment_id, timestamp_utc, git_commit, hardware_class, gpu name, vram_total_mb, driver, cuda, software versions, pip_freeze_hash, smoke_ref, engine_config verbatim, workload_config, slo_version, slo_snapshot, n_requests, warmup, seed, repeat_index, arm_order_index, cold_start, metrics_pre_ref, metrics_post_ref, output_len_compliance, kernel_path_note, notes`

**Summary** fields:
`run_id, experiment_id, backend, workload, ttft p50/p95/max, service_total p50/p95/max, user_total p50/p95/max, decode_tps p50/p95, aggregate_tps, rps, offered_rps, accepted_rps, goodput, error_rate, timeout_rate, shed_rate, cache_hit_rate, engine_metrics_delta, gauge_peak, gauge_mean, quality_pass_rate, confidence_label, caveats`

**VerdictCard** fields:
`case, bottleneck, evidence, recommendation, expected_effect, confidence, caveats, source_runs`

- Expected effect must cite measured experiment IDs, or be labeled calculated, simulated, or explained.

## 7. Configs

**configs/slo.yaml** — version 0, revised exactly once after B5, with a decision log entry. Initial SLO:

| Workload | ttft_max_s | total_max_s | decode_tps_min |
|---|---|---|---|
| classifier | 1.0 | 2.0 | null |
| agent_json | 2.0 | 6.0 | 15 |
| chat_long_output | 2.0 | 20.0 | 15 |
| rag | 5.0 | 15.0 | 15 |

Global: `error_rate_max: 0.01`.

**configs/models.yaml** — primary Qwen/Qwen2.5-7B-Instruct-AWQ, fallback Qwen/Qwen2.5-3B-Instruct FP16, local quant arms qwen2.5 7B instruct Q4_K_M / Q5_K_M / Q8_0 (3B equivalents as local fallback). Fields: revision TODO_VERIFY_DAY1, local tags TODO_VERIFY_DAY1, tokenizer revision TODO_VERIFY_DAY1.

**configs/smoke.yaml** — required flags, required metric names (TODO_VERIFY_DAY1 against the pinned version), health endpoints, canary settings, localhost checks.

**configs/workloads/** — one YAML per workload: rag_long_input, chat_long_output, agent_json, classifier, rag_shared_prefix, mixed.

**configs/experiments/** — one YAML per run-type experiment in the matrix.

## 8. Prompt dataset spec

P0 dataset is kept small because outreach and building run in parallel.

| Set | Count (P0) |
|---|---|
| RAG questions | 60 |
| Chat long-output prompts | 30 (reduced from 60) |
| Classifier tasks | 60 |
| Agent JSON tasks | 40 |
| **Total** | **190** |

- Prefixes: `rag_prefix_512`, `rag_prefix_2k`, `rag_prefix_4k`, `rag_prefix_8k`.
- Prefix text must be public-domain or synthetic. Do not claim Wikipedia has no licensing issues.
- Prefixes are built to target ±50 tokens, verified with the model tokenizer at build time.
- Every JSONL item: `id`, `input`, `expected`, quality type, quality params.
- Quality types: `exact_match`, `json_schema`, `required_terms`, `regex_fields`.
- Mixed workload seed file defines a 70% short / 30% long ratio.
- Build pack split: Part 2 delivers `build_prompts.py`, the prefix source plan, the tokenizer verification step, sample JSONL items (at least 3 per workload, all four quality types represented), and `tests/test_prompt_integrity.py`. The plan to expand the samples into the full 190-item dataset is Part 6. The full dataset is not generated in Part 2.

## 9. Experiment matrix and kill order

| ID | Priority | Backend / Session | Design |
|---|---|---|---|
| B1 | P0 | vLLM, Session B | 4 workloads, closed-loop concurrency 4, prefill-heavy vs decode-heavy. |
| B2 | P0 | vLLM, Session B | Input 512, 2K, 4K, 8K; TTFT scaling. |
| B3 | P0 | vLLM, Session B | Output 32, 128, 256, 512, forced length; decode cost. |
| B5 | P0 | vLLM, Session B | Concurrency 1, 2, 4, 8, 16, 32; saturation curve; headline repeats. |
| B8 | P0 | vLLM, Session B | Prefix cache on vs off, same session, repeats, CI. |
| B9 | P0 | Ollama, Session A | Q4_K_M, Q5_K_M, Q8_0; TPS, VRAM, quality, repeats, CI. |
| B16-lite | P0 | both | Deterministic quality checks on B1 and B9 outputs, plus 20-sample human spot-check. |
| B17 | P0 | calculator | Cost and breakeven from measured throughput only after measured throughput exists. Before that, formula only. |
| B6 | P1 | vLLM | Open-loop Poisson sweep, goodput drop. |
| B13 | P1 | vLLM | Mixed short plus long; continuous batching effect. |
| B15 | P1 | both | Free text vs JSON output overhead and validity. |
| B10 | P1 | both | Ollama vs vLLM system comparison; caveat in title; token and EOS check mandatory (D12). |
| B11 | P2 | vLLM | max_num_seqs and gpu_memory_utilization sweep toward the OOM edge, safely. |
| B12 | P2 | vLLM | max_num_batched_tokens 512, 2048, 8192. |
| B18 | P2 | vLLM | n-gram speculative 3 vs 5 tokens, if supported (D6). |
| B4 | P2 | vLLM | Direct vs reasoning-style; natural extra-token cost vs quality. |

- B14 is removed as a separate experiment. Cold start is manifest data (D27).
- Kill order: P2 first, then P1 in reverse order. P0 is protected.
- Locked reading of the kill order: when a tier must be cut, cut its items in reverse listed order — P2 as B4, B18, B12, B11; then P1 as B10, B15, B13, B6.

## 10. Session plan

**Block standard (every experiment block):**
1. Markdown header: experiment ID, hypothesis, config, expected duration.
2. Env capture, smoke check, start server, health poll.
3. Sanity request with raw output and token counts.
4. Warmup, run, immediate export, quick-look chart, kill server.

- Blocks stay under 45 minutes where possible.
- **Session A:** B9 and B16-lite validation.
- **Session B:** B1, B2, B3, B5, B8; plus B6 only if time.
- **Session C:** B13, B15, B10, B11.
- **Session D:** B18, B12, B4; rerun best and worst configs; final clean pack.
- Models may re-download per session. Results persist to Drive and git where size allows.

## 11. Verdict rules

| Rule | Trigger |
|---|---|
| prefill | TTFT share of service total above 0.5, and TTFT grows strongly with input tokens. |
| decode | Output tokens dominate total time; TTFT small and flat. |
| queueing | server_wait_proxy p95 is large versus baseline TTFT; labeled derived. |
| kv_capacity | Throughput plateaus, KV gauge peak above 85%, waiting requests present. |
| cache_opportunity | Prefix-off TTFT much higher than prefix-on: delta above 30% and CI excludes 0. |
| quality_regression | Faster arm quality pass rate below baseline by more than 2 percentage points. |
| inconclusive | CI includes 0, repeats disagree, compliance low, or a data quality flag is present. |

All thresholds live in one dict and are unit-tested.

## 12. Calculators and simulators

**Calculators (pure functions, unit-tested, assumptions written clearly):**
- `kv_cache.py` — test vector (calculated): Qwen2.5-7B, 28 layers, 4 KV heads, head_dim 128, fp16 → 57344 bytes per token; 8 concurrent × 4K context → 1.75 GiB.
- `model_size.py` — 7.62B params FP16 ≈ 14.19 GiB (calculated). Quant sizes compared with observed local disk sizes after measurement (TODO_MEASURE until then).
- `latency.py`, `cost.py`, `gpu_selector.py` — pure functions, unit-tested, assumptions written clearly. B17 cost/breakeven uses measured throughput only once it exists; formula-only before.

**Simulators (labeled simulated, deterministic, seeded):**
- `batching.py` — continuous batching throughput at least static on mixed lengths in the simulator scenario.
- `paged_kv.py` — paged waste below contiguous waste in the simulator scenario.
- `speculative.py` — speedup as a function of draft speed and acceptance rate; sanity bounded; cross-check B18 only if B18 runs.
- `autoscaler.py`, `routing.py`, `slot_limiter.py` — deterministic seeded scenarios.

## 13. Tests

CI has no GPU. Coverage:

- Mock streaming with empty first chunk (D18).
- Percentiles, ok-only.
- Goodput short-output rule (D23).
- Open-loop Poisson seed and caps (D8, D25).
- Budget caps.
- Schema round-trip and bad status rejection.
- Counter deltas (D20).
- Gauge sampling summary (D20).
- Timestamps and the decode − 1 formula (D18, D22).
- Output length compliance (D17).
- Stats: seeded CI (D24).
- Smoke config parsing with fake help output (D26).
- Prompt integrity token targets.
- Calculators, verdict rules, simulators.
- Workload YAML loading.
- Client-contention dry run per D31.

## 14. Non-goals

Multi-GPU, tensor parallelism, custom kernels, applying quantization yourself, 70B+ models, measured production cluster autoscaling claims, measured LoRA serving claims, measured disaggregated prefill/decode claims, fine-tuning, LLM judge evals, MCP integration before proof, cross-session or cross-GPU A/B claims.

## 15. Build order

- **Days 1–2:** repo scaffold, configs, schemas, mock client, prompt dataset P0, CI, KV and model-size calculators, smoke script skeleton.
- **Days 3–4:** closed and open-loop runners, budget caps, aggregate, goodput, quality checks, stats, dry run B1 against mock.
- **Day 5:** Session A.
- **Day 6:** Session B.
- **Day 7:** verdict rules and report generator; P0 verdict v1, labeled clearly.
- **Day 8:** Session C.
- **Day 9:** Session D.
- **Day 10:** remaining simulators, calculators, B17 writeup.
- **Day 11:** coverage matrix, methodology, limitations, failure journal cleanup, tests green.
- **Day 12:** final case study, 90-second demo script, outreach pack.

Outreach runs in parallel. Do not expand P1 or P2 before P0 proof exists.

## 16. Definition of done

- All P0 experiments measured with raw records, manifests, summaries, confidence labels.
- At least 3 verdict reports: RAG, quantization, engine or config.
- Coverage matrix maps every Section 2 topic to measured, calculated, simulated, or explained, with artifact link.
- CI green. Calculators, simulators, rules unit-tested.
- README has headline measured table: model, GPU, config, TTFT, TPS, p95, goodput, quality, caveats.
- Limitations honest about T4, AWQ path, session limits, single-GPU scope.
- Failure journal has at least 5 real entries or clearly says fewer occurred.
- Smoke manifest exists per session. SYNC_INDEX verified. B8 and B9 report CI or inconclusive.

## 17. Day 1 verification checklist

| # | Item | Artifact | If not verifiable |
|---|---|---|---|
| 1 | Current stable vLLM version identified (browsing or local install). | Pinned in configs + requirements. | TODO_VERIFY_DAY1. |
| 2 | Current stable Ollama version identified. | Pinned in configs. | TODO_VERIFY_DAY1. |
| 3 | Qwen/Qwen2.5-7B-Instruct-AWQ repo exists; revision SHA captured. | configs/models.yaml. | TODO_VERIFY_DAY1. |
| 4 | Qwen/Qwen2.5-3B-Instruct fallback repo and revision captured. | configs/models.yaml. | TODO_VERIFY_DAY1. |
| 5 | Local Ollama tag names confirmed for Q4_K_M / Q5_K_M / Q8_0 arms. | configs/models.yaml. | TODO_VERIFY_DAY1. |
| 6 | Tokenizer revision captured. | configs/models.yaml. | TODO_VERIFY_DAY1. |
| 7 | vLLM flags exist for the pinned version: dtype float16 on T4, max_num_batched_tokens, max_num_seqs, gpu_memory_utilization; n-gram speculative syntax per D6. | configs/smoke.yaml; D6 result logged (blocked if unsupported). | TODO_VERIFY_DAY1. |
| 8 | vLLM metric names exist after a mini-run. | configs/smoke.yaml. | TODO_VERIFY_DAY1. |
| 9 | Ollama native API fields present after a mini-run: prompt_eval_count, eval_count, load_duration, prompt_eval_duration, eval_duration. | Smoke record. | Needs a session; stays open until Session A smoke. |
| 10 | Context canary settings configured (D13). | configs/smoke.yaml. | — |
| 11 | Localhost binding checks (D29). | Smoke record. | — |
| 12 | GPU name check: T4 expected; non-T4 → shakedown tag. | Smoke record. | — |
| 13 | pip freeze hash captured. | RunManifest field. | — |
| 14 | KV and model-size calculator test vectors pass (57344 B/token; 1.75 GiB; 14.19 GiB — all calculated). | CI green. | — |
| 15 | SLO v0 written. | configs/slo.yaml, version 0. | — |
| 16 | Prefix build + tokenizer verification runs, target ±50 tokens. | prompts/ files. | — |
| 17 | CI runs the test suite with no GPU. | Green workflow run. | — |

## 18. Open questions log

Only real open items:

1. Current stable versions of vLLM and Ollama (needs browsing or a local install check; else TODO_VERIFY_DAY1).
2. Exact Ollama library tag names for the three local quant arms.
3. n-gram speculative decoding config syntax for the pinned vLLM version; B18 stays blocked if unsupported (D6).
4. Whether the pinned vLLM version supports disabling chunked prefill (affects D4 claim wording only; the experiment remains the max_num_batched_tokens sweep).
5. vLLM /metrics counter and gauge names for the pinned version → configs/smoke.yaml entries.
6. OLLAMA_NUM_PARALLEL behavior and memory interaction for B10 arm matching (D14).
7. GPU budget: 2 vs 3 repeats for B8, B9, B5 (D24).
8. Whether 7B AWQ loads and runs acceptably on T4 at the intended settings; fallback to 3B per spec if not.
9. Result of the pre-B10 token-count and EOS parity check (D12): input tokens within 1, same stop behavior.

---

*End of Brief v2.0.*

Reply NEXT for the next part.
