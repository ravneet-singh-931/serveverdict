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

Proof discipline: repeats + bootstrap CIs (D24), smoke gate per session (D26),
failure journal (D30), localhost only (D29), no LLM-as-judge anywhere (D7).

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

P0 (the product): **B1** workload probe (4 workloads, conc 4, ×50) · **B2** TTFT vs
input length (512/2k/4k/8k, conc 1) · **B3** output-length sweep (32/128/256/512
forced, conc 1, vLLM only) · **B5** concurrency sweep (1→32, 2 repeats, 60/cell) ·
**B8** prefix-caching A/B (fresh server per arm, 2 repeats, conc 4, 60 measured, 3K
prefix) · **B9** quantization sweep on Ollama (Q4_K_M / Q5_K_M / Q8_0, 2 repeats,
50/cell, `num_parallel=1`, `num_ctx=4534`, `num_predict=128`) · **B16-lite** deterministic
quality audit + 20-record human spot-check on B9 outputs (B1 summary audit
only) · B17 (per Part 1 matrix). Speculative n-gram decoding is **B18 on
vLLM**, gated on D6 syntax support; it is not an Ollama experiment. The owner has
confirmed that B16-lite remains deterministic quality checks plus a human
spot-check and B18 remains the vLLM n-gram speculative-decoding experiment;
no experiment IDs were renumbered.
P1: B6, B13, B15, B10. P2: B11, B12, B18, B4. P1/P2 cut first on time/GPU failure.

## Measured results

> **B9 measured** on a Colab Tesla T4; see
> [docs/b9_ollama_quant.md](docs/b9_ollama_quant.md). **B16-lite quality audit**
> measured on B9 raw outputs plus B1 recorded summaries; see
> [docs/b16_lite_quality.md](docs/b16_lite_quality.md). **B11 OOM-boundary**
> grid measured on a Colab Tesla T4; see
> [docs/b11_oom_boundary.md](docs/b11_oom_boundary.md). **B18 n-gram speculative**
> measured on a Colab Tesla T4; see
> [docs/b18_speculative_ngram.md](docs/b18_speculative_ngram.md). **B10 system comparison**
> reuse synthesis from B9 Q4_K_M and B18 baseline; see
> [docs/b10_system_comparison.md](docs/b10_system_comparison.md). Other rows remain TBD
> until their measured runs are exported. Preliminary shakedown measurements
> from a Colab Tesla T4 session are recorded in
> [docs/shakedown_2026-12-26_ollama_vs_vllm.md](docs/shakedown_2026-12-26_ollama_vs_vllm.md);
> they do not populate the B experiment table below.

| experiment | cell | n | ttft p50/p95 | decode tps p50 | goodput | verdict |
|---|---|---|---|---|---|---|
| B1 | classifier | TBD | TBD | TBD | TBD | TBD |
| B1 | rag | TBD | TBD | TBD | TBD | TBD |
| B8 | prefix on/off Δ | TBD | TBD | — | TBD | TBD |
| B9 | q4_k_m | 100 (2x50) | 0.104 / 0.155 s | 25.29 | 1.0 | Fastest, 4839 MiB, contains 100/100 |
| B9 | q5_k_m | 100 (2x50) | 0.110 / 0.156 s | 22.43 | 1.0 | Decode -11.3% vs Q4, 5499 MiB, contains 100/100 |
| B9 | q8_0 | 100 (2x50) | 0.112 / 0.159 s | 19.73 | 1.0 | Decode -22.0% vs Q4, 7833 MiB, contains 100/100 |
| B11 | g0.85/0.92/0.96 x seq16/32/64 | 450 (9x50) | 63.301-71.906 / 84.231-92.887 s | 0.232 | 0.0 | No OOM; 133 ok, 317 timeout |
| B18 | baseline | 50 | 8.622 / 8.679 s | 29.75 | 0.0 | Control; service p50 8.993 s |
| B18 | lookup3 | 50 | 8.630 / 8.690 s | 38.07 | 0.0 | Decode TPS +28.0%, service -1.04% vs baseline |
| B18 | lookup5 | 50 | 8.631 / 8.695 s | 25.61 | 0.0 | Decode TPS -13.9%, service +0.27% vs baseline |
| B10 | ollama q4_k_m reuse | 100 (2x50) | 0.104 / 0.155 s | 25.29 | 1.0 | Warm prompt-cache; service p50 0.539 s |
| B10 | vllm awq reuse | 50 | 8.622 / 8.679 s | 29.75 | 0.0 | Prefix-cache off; service p50 8.993 s |

## Verdict card (SIMULATED EXAMPLE — not measured data)

> ⚠ Every value below is **simulated** (from `simulators/*`, uncalibrated). Shown only
> to illustrate output shape. Real cards are generated from measured summaries only.

```text
# Verdict — rag (SIMULATED EXAMPLE)
bottleneck: prefill
confidence: simulated
evidence:
  - ttft_p95 / service_p95 = 0.61 (simulated)
  - decode share of service p95 = 0.28 (simulated)
recommendation: reduce prompt tokens or enable prefix caching; re-run A/B.
expected_effect: theoretical — shorter prompts reduce TTFT roughly linearly in
  prefill-bound regime (M/D/1 approximation); must be confirmed by measured rerun.
caveats:
  - simulator is uncalibrated; do not quote magnitudes.
```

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

```bash
pip install -e .
serveverdict smoke --backend vllm --endpoint http://127.0.0.1:8000
serveverdict canary --backend ollama --endpoint http://127.0.0.1:11434 \
  --model-id qwen2.5:7b-instruct-q4_K_M --num-ctx 4534
# CI-safe mock dry run; real GPU cells use the full runbook commands.
serveverdict run --experiment ci_dry_run --workload classifier --backend mock \
  --dry-run --schedule closed --requests 1 --warmup 0 --concurrency 1 \
  --max-tokens 1 --run-id ci-dry-run
serveverdict export --results-dir ./results  # verify existing SYNC_INDEX
```

## Reproducibility

Pinned versions + model revision SHAs after Day-1 smoke (D2); temp 0, fixed seeds
(D15); token counts from engine APIs with `token_source` on every record (D10);
monotonic-clock timing definitions (D18/D19); ≥2 repeats, median + min–max +
bootstrap 95% CI on arm deltas, effect claimed only if CI excludes 0 (D24);
append-only raw records with SHA256 `SYNC_INDEX.json` (D28); environment capture
(GPU, VRAM, driver, CUDA, git SHA, pip-freeze hash, verbatim server command).

## Limitations

- Single GPU class (Tesla T4); same-session comparisons only (D1). Nothing here
  generalizes across GPUs.
- Colab runtime variability (throttling, ephemeral disk) — mitigated by gates, not eliminated.
- Ollama: `min_tokens` unsupported (forced-length cells are vLLM-only); no engine
  metrics hook (queueing evidence degraded).
- Simulators are **uncalibrated**; treated as hypothesis generators.
- Speculative-decoding bound assumes i.i.d. token acceptance; real acceptance is correlated.
- Quantization impact is a memory-bandwidth bound only — compute and dequant costs excluded.
- AWQ scale/overhead structure not modeled in weight-footprint estimates.
- Deterministic quality checks + 20-output human spot-check only (D7); no LLM judge.

## Roadmap

P1/P2 experiments (B6, B13, B15, B10, B11, B12, B18, B4) → calibrate simulators
against measured cells → additional GPU classes → additional engines.
