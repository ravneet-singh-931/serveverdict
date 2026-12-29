# ServeVerdict Runbook

Operational runbook for GPU sessions. Source of truth for flags: `configs/engines/*.yaml`
and Part 3 patch. If this doc drifts from those, the configs win — fix the doc, log it.

## 0. Hard rules

- Append-only (D28). Never overwrite, edit, or delete anything under `results/`.
  A rerun gets a new `run_id` and `repeat_index`.
- Same-session, back-to-back A/B only (D1). No cross-session or cross-GPU comparisons. Completed-proof exceptions, if any, must be disclosed in the proof doc; this rule remains the target for new runs.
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
  --host 127.0.0.1 \
  --port 8000
```

- Prefix caching: base config has it **off** (vLLM default or explicit negation per
  pinned version — record actual behavior in smoke manifest).
- B12 (P2) sweeps `--max-num-batched-tokens {512, 2048, 8192}`. That flag is the only
  per-arm change. B4 is the separate direct-vs-reasoning experiment and does not force
  output length. Never claim chunked prefill "disabled" (D4).
- B8 arms: arm A = base (prefix caching off); arm B = same command plus
  `--enable-prefix-caching`. Fresh server process per arm (D21).
- Cold-start components (D27) are recorded at every server start.

### Ollama (B9)

```bash
OLLAMA_NUM_PARALLEL=1 ollama serve
ollama pull qwen2.5:7b-instruct-q4_K_M    # tag recorded in configs/models.yaml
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

Commands are exactly `smoke`, `canary`, `run`, and `export`. `run` requires both
`--experiment` and `--workload`; `export` verifies an existing index (the `run` and
sweep paths write each cell). Confirm with `serveverdict <cmd> --help`; drift → fix
this doc, not the CLI semantics.

```bash
serveverdict smoke --backend vllm --endpoint http://127.0.0.1:8000
serveverdict canary --backend ollama --endpoint http://127.0.0.1:11434 \
  --model-id qwen2.5:7b-instruct-q4_K_M --num-ctx 4534
serveverdict run --experiment b9_ollama_quant --workload rag_long_input \
  --backend ollama --schedule closed --cell q4_k_m --repeat 0 \
  --requests 50 --warmup 5 --max-tokens 128 --num-ctx 4534 \
  --run-id b9-q4-repeat0
serveverdict export --results-dir ./results
```

`--model` is accepted as an alias for `--model-id`; `--repeat-index` is the
canonical repeat flag, while `--repeat` is retained as an alias. Use one run ID per
cell and never reuse an exported run directory.

## 4. Session A — Ollama (B9, B16-lite)

| Step | Action | Gate out |
|---|---|---|
| A0 | Preflight §1; `nvidia-smi -L`; record env via `env_capture` | not T4 → abort |
| A1 | `serveverdict smoke --backend ollama --endpoint http://127.0.0.1:11434` → static smoke result; record the session smoke manifest from the pinned environment (D26) | fail → fix once, retry; second fail → abort session |
| A2 | `serveverdict canary --backend ollama --endpoint http://127.0.0.1:11434 --model-id <tag> --num-ctx 4534` per quant: assert `prompt_eval_count ≥ 0.95 × N` (D13) | fail → abort that quant, log FJ entry |
| A3 | B9 cells: 3 quants × 2 repeats × 50 requests. `serveverdict run --experiment b9_ollama_quant --workload rag_long_input --backend ollama --schedule closed --cell <quant> --repeat <0|1> --requests 50 --warmup 5 --max-tokens 128 --num-ctx 4534 --run-id <cell-id>` | per-cell export + verify before next cell |
| A4 | B16-lite: deterministic quality checks and the 20-output human spot-check only. Speculative n-gram decoding is B18 on vLLM, not an Ollama Session A cell. | — |

Owner decision (2026-12-26): B16-lite remains deterministic quality checks, and B18
remains the vLLM n-gram speculative-decoding experiment. No experiment IDs are
renumbered, and no speculative-decoding cell is assigned to Ollama; see
`docs/pack_conflicts.md`.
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
| B1 | `serveverdict smoke --backend vllm --endpoint http://127.0.0.1:8000`: static config + GPU/health gates; record pinned versions, flag support, `/metrics` names, and revision in the session smoke manifest before experiments | fail → abort session |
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

- `run` and each sweep cell write `records.raw.jsonl`, optional
  `warmup_records.raw.jsonl`, `manifest.json`, and `summaries.json`; they refuse to
  overwrite an existing run directory (`FileExistsError` = correct behavior).
- Each write updates `SYNC_INDEX.json` with SHA256 per artifact. `serveverdict export`
  verifies the existing index after every cell; it does not rewrite raw records.
- Corrupt or unverifiable index → **fail closed**: stop running, investigate, journal.

## 7. Colab limits & contingency

- Assume ≤ 4 h usable per session; runtime may recycle without warning.
- Export + off-VM sync after every cell — the disk is ephemeral.
- Session resume: new smoke gate, new `run_id`s, continue from SYNC_INDEX. Never
  merge or compare across sessions (D1).
- GPU throttle / hardware change mid-session → abort, log, start new session.

## 8. Sessions C / D (P1/P2, cut first on time/GPU failure)

- C: B13, B15, B10. D: B18, B12, B4 + any reruns. Same gates, same append-only rules.
- Assembly correction applied: `b13_mixed_batching.yaml` uses `quantization: "awq"`.
  The pack's `"aww"` draft typo is not shipped (FJ-003).
