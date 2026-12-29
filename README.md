# ServeVerdict

**Given a workload and an engine config: what is the bottleneck, and what should you
change?** A single-GPU (Tesla T4) serving-audit lab with an honesty standard. Confidence
labels are **measured / simulated / theoretical / shakedown**. Formula and tokenizer
outputs use `theoretical` metadata and never promote a run label; "inconclusive" is a
valid verdict. Legacy pack vocabulary is documented in `docs/pack_conflicts.md`.

## Problem

LLM serving advice is mostly folklore. ServeVerdict runs controlled experiments against
real engines (vLLM, Ollama), records raw append-only evidence, and emits a **verdict
card**: bottleneck, evidence, recommendation, expected effect, confidence, caveats.

## Architecture

```
configs/ ──> planner ──> runner ──> client ──> engine (vLLM | Ollama)
                            │                      │
                            ▼                      ▼
                     raw records (append-only, sha256, SYNC_INDEX)
                            │
                 metrics/aggregate ──> summaries (labeled)
                            │
              verdict/rules ──> verdict card (never upgrades confidence)
calculators/*  (theoretical)   simulators/* (simulated, uncalibrated, separate)
```

Proof discipline: repeats/bootstrap reported where collected; single-run proofs are
labeled as single-run evidence and do not claim repeat or bootstrap support (D24).
Same-session A/B is the protocol target for new headline comparisons; completed
exceptions are disclosed in proof docs. Smoke gate per session (D26), failure
journal (D30), localhost only (D29), no LLM-as-judge anywhere (D7).

## Workloads

| workload | items | SLO `ttft_max_s` | SLO `total_max_s` | SLO `decode_tps_min` |
|---|---|---|---|---|
| classifier | 4 committed samples (60 target) | 1.0 | 2.0 | null |
| agent_json | 4 committed samples (40 target) | 2.0 | 6.0 | 15 |
| chat_long_output | 4 committed samples (30 target) | 2.0 | 20.0 | 15 |
| rag | 4 committed samples (60 target) | 5.0 | 15.0 | 15 |

`error_rate_max: 0.01` (`configs/slo.yaml`). The P0 target is 190 items; the committed
sample banks contain 16 items and are not represented as the completed 190-item dataset.
Deterministic quality checks use `quality_type`, `quality_params`, and `expected`. Mixed
workload seeded via `prompts/mixed_seed.json` (version 0, seed 4242, ratio_short 0.7).

## Experiments

Sixteen standalone B proofs are complete as documented. B7 is merged into
B8. B14 is not a separate experiment; cold start is manifest data, with
recorded files for B1, B2, B3, and B6. Most proofs are measured runs.
B10 is a measured reuse synthesis, B16-lite is a measured audit with no new
inference run, and B17 is a theoretical cost calculator on measured
throughput. Each linked doc records its setup, locks, caveats, and artifacts.

| ID | Proof | Status | Headline / scope |
|---|---|---|---|
| B1 | [Prefill vs decode](docs/b1_prefill_vs_decode.md) + [label-fix addendum](docs/b1_classifier_label_fix.md) | measured | Short prompt and short answer reached 11.76 RPS; long answer was decode-bound at 0.311 RPS |
| B2 | [TTFT scaling](docs/b2_ttft_scaling.md) | measured | Input-length sweep, 50 measured and 5 warmup per cell |
| B3 | [Decode cost](docs/b3_decode_cost.md) | measured | Forced output-length sweep, 50 measured and 5 warmup per cell |
| B4 | [Reasoning overhead](docs/b4_reasoning_overhead.md) | measured | Direct vs reasoning template on the same chat bank, model, and server |
| B5 | [Concurrency sweep](docs/b5_concurrency.md) | measured | Above 4 concurrent users, vLLM clearly wins; Ollama queues above parallel 4 |
| B6 | [Open-loop Poisson](docs/b6_open_loop.md) | measured | 4k RAG with prefix cache off failed even at 0.25 RPS, goodput 0, timeout 17.6% |
| B8 | [Prefix cache A/B](docs/b8_prefix_cache.md) | measured | Shared-prefix TTFT fell from 3.1s to 0.106s with prefix cache on |
| B9 | [Ollama quantization](docs/b9_ollama_quant.md) | measured | Q4_K_M was fastest with lowest VRAM and equal contains quality |
| B10 | [System comparison](docs/b10_system_comparison.md) | measured reuse synthesis | Warm prompt-cache Ollama service p50 0.539s vs prefix-cache-off vLLM 8.993s; not a fresh same-session run |
| B11 | [OOM boundary](docs/b11_oom_boundary.md) | measured | No OOM in the grid; 120s timeout boundary came first, 133 ok and 317 timeout |
| B12 | [Chunked prefill](docs/b12_chunked_prefill.md) | measured | Batched-token budget 512 vs 2048 vs 8192, 50 measured per arm |
| B13 | [Mixed batching](docs/b13_mixed_batching.md) | measured | Small and long requests together, 100 measured at concurrency 8 |
| B15 | [JSON overhead](docs/b15_json_overhead.md) | measured | vLLM and Ollama JSON/free-text arms complete; cross-backend reading is not a pure engine comparison |
| B16-lite | [Quality audit](docs/b16_lite_quality.md) | measured audit | Checker is reproducible, but exact-match 72/300 is not a semantic quality headline |
| B17 | [Cost calculator](docs/b17_cost_calculator.md) | theoretical | Cost from B1 and B5 measured throughput; no GPU run |
| B18 | [Speculative n-gram](docs/b18_speculative_ngram.md) | measured | Lookup 3 made decode faster, total only slightly better because the workload is prefill-heavy |

## Measured results

Selected numeric cells are below. Full tables, settings, and caveats are in
the linked proof docs above. Preliminary shakedown measurements are recorded
in [docs/shakedown_2026-12-26_ollama_vs_vllm.md](docs/shakedown_2026-12-26_ollama_vs_vllm.md);
they do not populate this table.

| experiment | cell | n | ttft p50/p95 | decode tps p50 | goodput | verdict |
|---|---|---|---|---|---|---|
| B9 | q4_k_m | 100 (2x50) | 0.104 / 0.155 s | 25.29 | 1.0 | Fastest, 4839 MiB, contains 100/100 |
| B9 | q5_k_m | 100 (2x50) | 0.110 / 0.156 s | 22.43 | 1.0 | Decode -11.3% vs Q4, 5499 MiB, contains 100/100 |
| B9 | q8_0 | 100 (2x50) | 0.112 / 0.159 s | 19.73 | 1.0 | Decode -22.0% vs Q4, 7833 MiB, contains 100/100 |
| B10 | ollama q4_k_m reuse | 100 (2x50) | 0.104 / 0.155 s | 25.29 | 1.0 | Warm prompt-cache; service p50 0.539 s |
| B10 | vllm awq reuse | 50 | 8.622 / 8.679 s | 29.75 | 0.0 | Prefix-cache off; service p50 8.993 s |
| B11 | g0.85/0.92/0.96 x seq16/32/64 | 450 (9x50) | 63.301-71.906 / 84.231-92.887 s | 0.232 | 0.0 | No OOM; 133 ok, 317 timeout |
| B18 | baseline | 50 | 8.622 / 8.679 s | 29.75 | 0.0 | Control; service p50 8.993 s |
| B18 | lookup3 | 50 | 8.630 / 8.690 s | 38.07 | 0.0 | Decode TPS +28.0%, service -1.04% vs baseline |
| B18 | lookup5 | 50 | 8.631 / 8.695 s | 25.61 | 0.0 | Decode TPS -13.9%, service +0.27% vs baseline |

## Verdict card (measured example)

Generated from the B18 n-gram lookup3 measured summary, with the B18 baseline
arm supplied for quality-regression comparison:

```bash
serveverdict verdict \
  --summary docs/b18_ngram_lookup3_vllm_summary.json \
  --baseline docs/b18_baseline_vllm_summary.json \
  --title "B18 n-gram lookup3 vs baseline"
```

```markdown
# ServeVerdict Verdict Card: B18 n-gram lookup3 vs baseline

- **Bottleneck:** `prefill`
- **Confidence:** `measured`

## Evidence
- TTFT share of service time at p95 = 0.95 (> 0.50)

## Recommendation
Reduce prefill cost: shorten/trim prompt prefix, enable chunked prefill tuning (max_num_batched_tokens sweep per D4), or enable prefix caching for repeated prefixes.

## Expected Effect
[theoretical] Prefill reduction should lower TTFT proportionally to the prefill share; exact magnitude requires an A/B run.

## Caveats
- (none)
```

Reading: lookup3 improved decode, but the verdict is still `prefill` because
TTFT is 95% of p95 service time. `measured` confidence refers to the evidence;
the expected effect stays theoretical until an A/B rerun. Quality pass rate was
0.24 in both arms, so the baseline comparison shows no regression against the
baseline, not good absolute quality.

Bottleneck categories: prefill · decode · queueing · kv_capacity · cache_opportunity ·
quality_regression · inconclusive.

## Calculators (label: theoretical)

- `latency`: M/M/1 and M/D/1 wait, utilization, Little's Law. ρ ≥ 1 returns
  `unstable` with message, never a number.
- `cost`: cost per 1M input/output/blended tokens from **user-supplied** hourly cost
  and measured throughput. No prices are embedded anywhere.
- `gpu_selector`: VRAM fit check (weights + KV estimate + headroom, `fits` bool).
  No GPU ranking, no price claims.

## Simulators (label: simulated — separate from measured results)

`continuous_batching` · `prefill_saturation` · `prefix_caching` ·
`speculative_decoding_bound` · `quantization_impact` · `autoscaling_threshold`.
Every simulator takes a seed (deterministic), emits an explicit assumptions list, and
is **uncalibrated**: outputs are for hypothesis generation, never headline numbers.
Simulator results never feed the verdict engine and never appear in measured tables.

## Quick start

> Fresh-clone path: the mock dry-run needs no GPU/server. `export` verifies `results/SYNC_INDEX.json`, so run the dry-run first; local `results/` artifacts are gitignored. Smoke/canary commands need the matching local server already running.

```bash
pip install -e .
# CI-safe mock dry run; real GPU cells use the full runbook commands.
serveverdict run --experiment ci_dry_run --workload classifier --backend mock \
  --dry-run --schedule closed --requests 1 --warmup 0 --concurrency 1 \
  --max-tokens 1 --run-id ci-dry-run
serveverdict export --results-dir ./results  # verify existing SYNC_INDEX
# Generate a measured verdict card from committed B18 summaries.
serveverdict verdict --summary docs/b18_ngram_lookup3_vllm_summary.json \
  --baseline docs/b18_baseline_vllm_summary.json \
  --title "B18 n-gram lookup3 vs baseline"
# Real-server gates; start the matching server first (see docs/runbook.md).
serveverdict smoke --backend vllm --endpoint http://127.0.0.1:8000
serveverdict canary --backend ollama --endpoint http://127.0.0.1:11434 \
  --model-id qwen2.5:7b-instruct-q4_K_M --num-ctx 4534
```

## Reproducibility

Run manifests record the engine, model, GPU, VRAM, driver, CUDA, git SHA,
pip-freeze hash, and server command. Model and tokenizer revisions are still
unpinned in config, so revision-level reproducibility is not claimed
yet.

Measured runs use temperature 0 and seed 42. Token counts come from the engine
API when available; fallback counts are labeled in `token_source` on every
record. Timing uses a monotonic clock. Repeats and bootstrap intervals are
reported only where collected, and single-run proofs say so. Raw run
directories are append-only and verified against SHA256 hashes in
`SYNC_INDEX.json`.

## Limitations

- Single GPU class (Tesla T4); same-session A/B is the protocol target (D1), with
  completed exceptions disclosed in proof docs. Nothing here generalizes across GPUs.
- Colab runtime variability (throttling, ephemeral disk) — mitigated by gates, not eliminated.
- Ollama: `min_tokens` unsupported (forced-length cells are vLLM-only); no engine
  metrics hook (queueing evidence degraded).
- Simulators are **uncalibrated**; treated as hypothesis generators.
- Speculative-decoding bound assumes i.i.d. token acceptance; real acceptance is correlated.
- Quantization impact is a memory-bandwidth bound only — compute and dequant costs excluded.
- AWQ scale/overhead structure not modeled in weight-footprint estimates.
- Deterministic quality checks + 20-output human spot-check only (D7); no LLM judge.

## Roadmap

Calibrate simulators against the measured cells, then add GPU classes
and additional engines.
