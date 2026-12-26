**Part 6 — chunk 3 of 3: docs, runbook, failure journal, README, assembly prompt.** No new code. All numbers below are locked config values or labeled placeholders; zero measured numbers exist.

---

### File: `docs/runbook.md`

```markdown
# ServeVerdict Runbook

Operational runbook for GPU sessions. Source of truth for flags: `configs/engines/*.yaml`
and Part 3 patch. If this doc drifts from those, the configs win — fix the doc, log it.

## 0. Hard rules

- Append-only (D28). Never overwrite, edit, or delete anything under `results/`.
  A rerun gets a new `run_id` and `repeat_index`.
- Same-session, back-to-back A/B only (D1). No cross-session or cross-GPU comparisons.
- Every session opens with a smoke gate (D26) and every Ollama quant opens with a
  canary gate (D13). A failed gate = the dependent cells do not run.
- Every run carries exactly one confidence label. No label upgrades, ever.
- Blocks < 45 min. Export + SYNC_INDEX verify after every cell, not at end of session.
- Failures → `docs/failure_journal.md` (D30), entry written same day, with evidence paths.
- Localhost only (D29). No public endpoints, no tunneling.

## 1. Prerequisites

- Colab runtime with Tesla T4 (`nvidia-smi -L`). If not T4 → abort session, log.
- Repo at pinned commit; `git rev-parse HEAD` recorded.
- `pip install -e .` → `ruff check .` → `pytest -q` (CI-safe suite) all green before any GPU work.
- Day-1 pins filled in (D2): vLLM version, Ollama version, model revision SHAs,
  local Ollama tags. See TODO_VERIFY_DAY1 in decision log. Never use vLLM 0.9.2 / Ollama 0.9.x.
- `df -h` free space check; `results/` on a path synced off-VM (Colab disk is ephemeral).

## 2. Server launch (from Part 1/3; flag values per `configs/engines/`)

### vLLM (base, B1/B2/B3/B5)

```bash
python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen2.5-7B-Instruct-AWQ \
  --revision "$PINNED_QWEN_AWQ_REVISION" \
  --dtype float16 \
  --quantization awq \
  --enable-chunked-prefill \
  --max-num-batched-tokens 8192 \
  --max-model-len 9216 \
  --gpu-memory-utilization 0.90 \
  --port 8000
```

- Prefix caching: base config has it **off** (vLLM default or explicit negation per
  pinned version — record actual behavior in smoke manifest).
- B4 (P2) sweeps `--max-num-batched-tokens {512, 2048, 8192}`. That flag is the only
  per-arm change. Never claim chunked prefill "disabled" (D4).
- B8 arms: arm A = base (prefix caching off); arm B = same command plus
  `--enable-prefix-caching`. Fresh server process per arm (D21).
- Cold-start components (D27) are recorded at every server start.

### Ollama (B9)

```bash
OLLAMA_NUM_PARALLEL=1 ollama serve
ollama pull qwen2.5:7b-instruct-q4_K_M    # tag verified Day 1 (TODO_VERIFY_DAY1)
ollama pull qwen2.5:7b-instruct-q5_K_M
ollama pull qwen2.5:7b-instruct-q8_0
```

- `OLLAMA_NUM_PARALLEL=1` pinned for all B9 cells (D14).
- Per-request options (client-side, not server): `num_ctx=4534`, `num_predict=128`,
  `raw: true`, `stream: true` (D11, D13). Client must set `num_ctx` on real requests,
  not only on the canary.
- Ollama does not support `min_tokens` → forced-length cells are vLLM-only; the CLI
  blocks them on Ollama unless explicitly overridden (adds a caveat).

## 3. CLI gate reference

Commands: `smoke`, `canary`, `run`, `export`. Flag shapes below per Part 5 `cli.py`;
confirm with `serveverdict <cmd> --help` before first use. Drift → fix this doc.

## 4. Session A — Ollama (B9, B16-lite)

| Step | Action | Gate out |
|---|---|---|
| A0 | Preflight §1; `nvidia-smi -L`; record env via `env_capture` | not T4 → abort |
| A1 | `serveverdict smoke --backend ollama` → smoke manifest (D26) | fail → fix once, retry; second fail → abort session |
| A2 | `serveverdict canary --backend ollama --model <tag>` per quant: assert `prompt_eval_count ≥ 0.95 × N` with `num_ctx=4534` (D13) | fail → abort that quant, log FJ entry |
| A3 | B9 cells: 3 quants × 2 repeats × 50 requests. `serveverdict run --experiment b9_quant_sweep --cell <quant> --repeat <0|1>` | per-cell export + verify before next cell |
| A4 | B16-lite: n-gram speculative. Gate on D6 syntax verification against pinned vLLM. If unsupported → mark **blocked**, log, continue. | — |
| A5 | `serveverdict export` → verify SYNC_INDEX (all hashes OK); sync `results/` off-VM | corrupt index → stop, do not continue runs (fail closed) |
| A6 | Teardown server; journal entries; decision-log update | — |

Notes: B9 arm order and `arm_order_index` per Part 1 matrix. Ollama cells get
`token_source` from native counts (`prompt_eval_count`, `eval_count`) and native
durations; no engine metrics hook exists → no-metrics caveat attached, verdict
queueing evidence degraded by design.

## 5. Session B — vLLM P0 (B1, B2, B3, B5, B8)

| Step | Action | Gate out |
|---|---|---|
| B0 | Preflight §1; start vLLM base server (§2); wait healthy | — |
| B1 | `serveverdict smoke --backend vllm`: GPU name, versions, flags echo, `/metrics` counter names present (TODO_VERIFY_DAY1), localhost canary, revision pin | fail → abort session |
| B2 | B1: 4 workloads (classifier, agent_json, chat_long_output, rag) × conc 4 × 50 req | per-cell export + verify |
| B3 | B2: input sweep 512 / 2048 / 4096 / 8192 tokens, conc 1 | — |
| B4 | B3: output sweep 32 / 128 / 256 / 512 forced length (`min_tokens = max_tokens`, D16), conc 1. vLLM only. | compliance < 0.8 → TPS caveat (D17) |
| B5 | B5: conc 1→32 × 2 repeats × 60 req/cell. Mock-client dry run (D31) before any cell with conc ≥ 16 | contention (`client_queue_delay_s > 5% of service_total_s`) → invalidate cell, log, rerun lower |
| B6 | B8 prefix A/B: fresh server per arm, alternating arm order, 10 shared-prefix warmups, 60 measured, 3K prefix, conc 4, 2 repeats (D21) | stats per D24: ≥2 repeats, median, min–max, bootstrap 95% CI on delta; effect only if CI excludes 0, else **inconclusive** |
| B7 | Export + verify + off-VM sync | fail closed on corrupt index |
| B8 | Teardown; journal; decision log | — |

### Open-loop cells (where the matrix declares them) — stop conditions (D25)

- 150 s per rate, trim 15 s / 15 s; `max_requests = ceil(1.2 × rate × 150)`;
  `max_in_flight = 64`; timeout 120 s (excess = client_shed).
- Sweep 0.25 → 4 rps ascending. **Stop sweep** when goodput < 50% of offered.
- **Abort rate** if rolling 30 s timeout rate > 10%.
- Cell error rate > `error_rate_max` (0.01, `configs/slo.yaml`) → flag cell; do not
  reuse for verdict evidence.

## 6. Export & integrity (D28)

- `export` writes `records.raw.jsonl`, `warmup_records.raw.jsonl`, `manifest.json`,
  `summaries.json` per run; refuses to overwrite (FileExistsError = correct behavior).
- Updates `SYNC_INDEX.json` with SHA256 per artifact. Verify after every cell.
- Corrupt or unverifiable index → **fail closed**: stop running, investigate, journal.

## 7. Colab limits & contingency

- Assume ≤ 4 h usable per session; runtime may recycle without warning.
- Export + off-VM sync after every cell — the disk is ephemeral.
- Session resume: new smoke gate, new `run_id`s, continue from SYNC_INDEX. Never
  merge or compare across sessions (D1).
- GPU throttle / hardware change mid-session → abort, log, start new session.

## 8. Sessions C / D (P1/P2, cut first on time/GPU failure)

- C: B13, B15, B10. D: B18, B12, B4 + any reruns. Same gates, same append-only rules.
- Known blocker for C: `b13_mixed_batching.yaml` typo `quantization: "aww"` → `"awq"`
  (FJ-003). Fix before Session C.
```

---

### File: `docs/failure_journal.md`

```markdown
# ServeVerdict Failure Journal (D30)

One entry per failure or known risk. Evidence-linked. No entry without a real symptom;
no pre-filled outcomes. Status: open | resolved | blocked | wontfix.

## Schema

| field | content |
|---|---|
| id | FJ-NNN |
| date | real date of occurrence or discovery |
| area | module / experiment / infra |
| severity | blocker | major | minor |
| status | open | resolved | blocked | wontfix |
| symptom | what was observed |
| evidence | paths to raw records / logs / pack refs |
| root_cause | best current understanding (or "unknown") |
| resolution | what was done / what must be done |
| impact | what claims/cells are affected |

## Seed entries (known build-time issues and risks only)

### FJ-001 — resolved
- date: Day-1/2 build (pre-GPU) · area: packaging · severity: blocker
- symptom: `pip install -e .` failed; repo root had no README referenced by pyproject.
- root_cause: missing file in scaffold. resolution: Part 3 patch added README stub.
- impact: none remaining; install must stay green (assembly step re-verifies).

### FJ-002 — resolved
- date: Day-1/2 build · area: test config · severity: major
- symptom: async tests unstable without strict asyncio mode.
- resolution: pytest-asyncio pinned 0.23.6, `asyncio_mode = "strict"`. Do not bump
  without re-running full suite.

### FJ-003 — open
- date: found Day-2 review · area: configs · severity: blocker (Session C only)
- symptom: `configs/experiments/b13_mixed_batching.yaml` contains `quantization: "aww"`.
- resolution: must be `"awq"`; fix before Session C; never copy the typo into new files.

### FJ-004 — open (by design)
- area: Ollama backend · severity: major
- symptom: Ollama has no `min_tokens`; forced-length cells cannot run there.
- resolution: B3 is vLLM-only; CLI blocks forced-length Ollama cells unless explicitly
  overridden (adds caveat to every affected record).

### FJ-005 — open (by design)
- area: Ollama backend · severity: minor
- symptom: no engine metrics hook → no server-side queue gauges on Ollama.
- impact: queueing evidence degraded; verdict must not claim queueing bottleneck on
  Ollama runs; caveat attached.

### FJ-006 — open
- area: simulators/prefill_saturation · severity: blocker until assembly confirms
- symptom: an early draft contained invalid import
  `from serveverdict.runner.plan import _unused_placeholder`. Corrected version
  (imports `md1_wait_s` from `serveverdict.calculators.latency`) is the only valid file.
- resolution: assembly must ship corrected version only; `ruff check` will catch regression.

### FJ-007 — open
- area: Day-1 verification (TODO_VERIFY_DAY1) · severity: blocker for GPU start
- symptom: unverified: stable vLLM/Ollama versions; Qwen revision SHAs; local Ollama
  tags; n-gram speculative config syntax; vLLM `/metrics` counter names; whether pinned
  vLLM supports disabling chunked prefill.
- resolution: verify at Day-1 smoke; record in smoke manifest + decision log (D2, D26).

### FJ-008 — open
- area: cross-module drift · severity: major
- symptom: known drift items between chunks (raw_records semantics, per-workload quality
  rate, `check_health()` naming, vLLM final usage chunk, Ollama `num_ctx` on requests,
  export import path, sweep exports per cell, SYNC_INDEX fail-closed, blended cost
  formula, KV calculator signature, `max_queue_len=0`).
- resolution: ASSEMBLY_PROMPT.md fix list is the tracker; each item closed with a test.

### FJ-009 — placeholder (do not fill pre-measurement)
- area: simulator-vs-measured · severity: n/a
- rule: mismatch entries are created only after a measured run exists. Simulators are
  uncalibrated; a mismatch is expected and is a finding, not a bug, until quantified.
```

---

### File: `README.md`

```markdown
# ServeVerdict

**Given a workload and an engine config: what is the bottleneck, and what should you
change?** A single-GPU (Tesla T4) serving-audit lab with an honesty standard: every
number carries exactly one label — measured / calculated / simulated / explained /
derived — and "inconclusive" is a valid answer.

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
| classifier | 60 | 1.0 | 2.0 | null |
| agent_json | 40 | 2.0 | 6.0 | 15 |
| chat_long_output | 30 | 2.0 | 20.0 | 15 |
| rag | 60 | 5.0 | 15.0 | 15 |

`error_rate_max: 0.01` (`configs/slo.yaml`). 190 items total, deterministic quality
checks per item (`quality_type`, `quality_params`, `expected`). Mixed workload seeded
via `configs/workloads/mixed_seed.json` (version 0, seed 4242, ratio_short 0.7).

## Experiments

P0 (the product): **B1** workload probe (4 workloads, conc 4, ×50) · **B2** TTFT vs
input length (512/2k/4k/8k, conc 1) · **B3** output-length sweep (32/128/256/512
forced, conc 1, vLLM only) · **B5** concurrency sweep (1→32, 2 repeats, 60/cell) ·
**B8** prefix-caching A/B (fresh server per arm, 2 repeats, conc 4, 60 measured, 3K
prefix) · **B9** quantization sweep on Ollama (Q4_K_M / Q5_K_M / Q8_0, 2 repeats,
50/cell, `num_parallel=1`, `num_ctx=4534`, `num_predict=128`) · B16-lite (n-gram
speculative, gated on D6 syntax support) · B17 (per Part 1 matrix).
P1: B6, B13, B15, B10. P2: B11, B12, B18, B4. P1/P2 cut first on time/GPU failure.

## Measured results

> **No measured runs exist yet.** Tables populate after Sessions A/B per
> `docs/runbook.md`.

| experiment | cell | n | ttft p50/p95 | decode tps p50 | goodput | verdict |
|---|---|---|---|---|---|---|
| B1 | classifier | TBD | TBD | TBD | TBD | TBD |
| B1 | rag | TBD | TBD | TBD | TBD | TBD |
| B8 | prefix on/off Δ | TBD | TBD | — | TBD | TBD |
| B9 | q4_k_m / q5_k_m / q8_0 | TBD | TBD | TBD | TBD | TBD |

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
serveverdict smoke --backend vllm        # session gate (D26)
serveverdict canary --backend ollama ... # per-quant gate (D13)
serveverdict run --experiment b1 ...
serveverdict export                      # append-only + SYNC_INDEX verify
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
```

---

### File: `ASSEMBLY_PROMPT.md`

```markdown
# ServeVerdict — Coding-Agent Assembly Prompt

You are assembling the ServeVerdict repository from a locked build pack (Parts 1–6).
The pack is canonical for decisions; **actual assembled code is canonical for
interfaces**. Where a pack snippet and assembled code conflict, fix per the fix list
below and report the conflict. Do not redesign.

## Hard rules

- Never delete or rewrite main source files wholesale; patch minimally.
- No fake numbers, no fake claims, no placeholder "results". Measured tables stay TBD.
- Never upgrade a confidence label. `simulated`/`theoretical` stay as emitted.
- Append-only semantics in export are load-bearing; do not weaken them.
- Tests are written from the ACTUAL assembled code, not from pack snippets.
- All tests must be CI-safe: no GPU, no network, no localhost servers.

## Build order

1. Package scaffold + configs (Part 1): `pyproject.toml`, `serveverdict/__init__.py`
   and subpackage `__init__.py` files, `configs/**`, `data/item_bank/*.jsonl`,
   `scripts/build_prompts.py`, `.github/workflows/ci.yml`, `docs/decision_log.md`.
2. Metrics (Part 4 chunk 1): `serveverdict/metrics/records.py`
   (`MetricStatus`, `RequestRecord`, `Summary`, `RunManifest`), aggregation/percentiles,
   goodput, quality.
3. Runner (Part 3 + Part 4 chunk 2): planner, closed loop, open loop, rate sweep,
   budget/clock, identity (`RunIdentity`, `RunResult`).
4. Clients (Part 5 chunk 1): `serveverdict/client/base.py`
   (`BaseInferenceClient`, `InferenceRequest`), `serveverdict/prompting.py`,
   `serveverdict/client/vllm_client.py`, `serveverdict/client/ollama_client.py`.
5. CLI + export (Part 5 chunk 2): `serveverdict/cli.py` (commands: `smoke`, `canary`,
   `run`, `export`), `serveverdict/env_capture.py`, `scripts/export_results.py`.
6. Verdict (Part 6 chunk 1): `serveverdict/verdict/rules.py`, `serveverdict/verdict/report.py`.
7. Calculators (Part 6 chunk 1): `serveverdict/calculators/{latency,cost,gpu_selector}.py`
   plus Part 3 `serveverdict/calculators/kv_cache.py`.
8. Simulators (Part 6 chunk 2): `serveverdict/simulators/base.py` + the six simulators.
   `prefill_saturation.py` must be the corrected version importing `md1_wait_s` from
   `serveverdict.calculators.latency` (FJ-006).
9. Docs (Part 6 chunk 3): `docs/runbook.md`, `docs/failure_journal.md`, `README.md`.

Then, in this order:
```bash
pip install -e .        # must succeed before lint/tests
ruff check .
pytest -q
```

Pinned deps (unchanged): pyyaml 6.0.1, pydantic 2.6.4, httpx 0.27.0,
transformers 4.40.1, jsonschema 4.21.1, numpy 1.26.4, scipy 1.13.0, pandas 2.2.2,
tabulate 0.9.0; dev: pytest 8.1.1, pytest-asyncio 0.23.6 (`asyncio_mode = "strict"`),
pytest-cov 5.0.0, ruff 0.4.1.

## Fix list (each item closes with a test)

1. **raw_records semantics** — `RunResult.raw_records`: closed-loop = measured records;
   open-loop = ALL measured records while `records` = steady-window only.
2. **Per-workload quality rate** — aggregate `quality_pass_rate` per workload; missing
   denominator → `None`, and verdict treats missing denominator as an inconclusive input.
3. **`check_health()`** — client health method is `check_health()` everywhere; fix any
   `health()` call sites.
4. **vLLM final usage** — client must emit final `engine_metadata` with
   `input_tokens`, `output_tokens`, `token_source` even when the usage chunk has empty
   `choices`.
5. **Ollama `num_ctx`** — set on actual generation requests, not only the canary.
6. **Prompt exactness** — renderer preserves `prefix`/`input` byte-exactly; unknown
   `template_id` raises; chat template applied client-side exactly once; identical raw
   prompt string to both backends (parity: input tokens within 1 pre-B10).
7. **Export import path** — `cli.py` import of `export_run_artifacts` must work after
   `pip install -e .` (add an additive shim module if `scripts/` is not importable;
   do not delete `scripts/export_results.py`).
8. **Sweep exports every cell** — `run_rate_sweep` exports per-rate cell, not only at end.
9. **SYNC_INDEX fail-closed** — corrupt index → `verify_sync_index` returns errors and
   `export` exits nonzero; test with a tampered index.
10. **Verdict expected effect** — `expected_effect` labeled theoretical unless directly
    computed from measured summaries; no exceptions.
11. **Blended cost formula** — `blended_cost` uses user-supplied hourly cost and measured
    throughput only: `hourly / (blended_tokens_per_s * 3600) * 1e6`. No embedded prices.
12. **KV calculator signature** — `calculate_kv_cache_bytes(num_layers, num_kv_heads,
    head_dim, dtype)` positional; `prefix_caching` simulator calls it positionally.
13. **`max_queue_len=0` bug** — open-loop: determine actual behavior in assembled code;
    `0` must be either explicit "unbounded" or a rejected value, never silent weirdness.
    Fix + test.

## Deferred tests to write (from actual code)

- **Part 4 suite** (records, aggregation, goodput, quality): percentile linear method,
  ok-only filtering; goodput SLO logic incl. TPS-SLO-only-if `output_tokens ≥ 8`;
  SLO keys `ttft_max_s`, `total_max_s`, `decode_tps_min`; Summary `goodput` field name.
- **Runner**: closed-loop completion-order caveat — key assertions off `item_id`, never
  list position; warmup `t_enqueue` is real monotonic time, never 0.0; timeout is
  total-request; `output_len_hit` means `output_tokens == target`; mock-contention
  check returns `Optional[str]`; `steady_window_records(records, stats)` signature.
- **Simulators** (`tests/test_simulators.py`): determinism per seed for all six;
  invalid-input rejection (negative rates; ρ ≥ 1 flagged unstable; bits > 32;
  `target_utilization` outside (0,1); `prefill_tokens_per_step > max_num_batched_tokens`);
  label enforcement (`confidence_label == "simulated"` forced, non-empty assumptions);
  continuous-batching conservation (offered = completed + shed + unfinished);
  prefix LRU eviction correctness.
- **Clients**: mocked HTTP — vLLM usage-with-empty-choices chunk; Ollama final-chunk
  metadata; `token_source` values ∈ {`engine_api`, `mock`, `tokenizer_fallback`}.
- **Verdict**: pure-function rule tests incl. inconclusive paths (small n, severe
  caveats, low compliance, missing quality denominator); priority tie-break.
- **Export**: append-only refusal (FileExistsError), tampered index fails closed.

## Final report (required format)

1. Files created (full list, with owning part).
2. Fix list: item → status → commit/test that closes it.
3. Tests: collected / passed / failed; every failure with resolution.
4. `ruff check` output; `pip install -e .` confirmation.
5. Remaining risks + any pack conflicts found.
```

---

## Final Part 6 coordination locks

1. Docs reference only locked CLI commands (`smoke`, `canary`, `run`, `export`) and Part 1 paths; flag drift → fix the doc, never CLI semantics.
2. README measured tables stay **TBD** until measured runs exist; simulator content only in labeled simulated sections; verdict example is watermarked simulated.
3. Failure journal contains only real known issues; no fake dates/outcomes; new entries require evidence paths.
4. `ASSEMBLY_PROMPT.md` is the single source for build order + the 13-item fix list; agent reports deviations; no deleting main files; no confidence upgrades.
5. Server launch flags must equal `configs/engines/*.yaml`; only matrix-declared sweep variables change per arm (B4 `max_num_batched_tokens`; B8 prefix toggle, fresh server per arm per D21).
6. SYNC_INDEX corruption fails closed (nonzero exit), verified by an assembly test.
7. Docs introduce no new numbers — all values are locked config values or labeled placeholders.

## What you must do next

1. Reply **APPROVE** (or send corrections) to lock Part 6 chunk 3.
2. Hand the full pack (Parts 1–6) + `ASSEMBLY_PROMPT.md` to the coding agent; require the final report in the specified format.
3. Verify the agent report: `pip install -e .` green, `ruff` clean, all deferred tests written and passing, all 13 fixes closed with tests.
4. Only then start GPU work: Session A per `docs/runbook.md`, smoke gate first, export + verify after every cell.
