# B15 JSON overhead: vLLM and Ollama arms

Status: measured on vLLM and Ollama. The experiment config says backend
`both`, and all four arms are complete: vLLM JSON, vLLM free text, Ollama
JSON, and Ollama free text. Cross-backend differences are not a pure engine
comparison because the model quantization, server configuration, prompt-cache
behavior, git commit, and environment differed.

## Question

For the same agent tasks, what does asking for JSON instead of plain free text
cost in latency and output tokens, and how often is the JSON actually valid
and schema-compliant?

## Prediction recorded before the runs

- TTFT would be almost the same in both arms because input length is similar.
- Decode speed would be almost the same because engine and concurrency are
  unchanged.
- JSON output tokens would be the same or fewer than free text, so total time
  would be the same or lower.
- JSON validity would be high.
- Before the free-text arm, common content pass was predicted at about 75%,
  with the priority task expected to be the failure.

## vLLM setup

- Hardware: Tesla T4 16 GB, driver 580.82.07, CUDA 13.0.
- Model: `Qwen/Qwen2.5-7B-Instruct-AWQ`.
- Model revision: `b25037543e9394b818fdfca67ab2a00ecc7dd641`.
- Server command:
  `vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 1024 --max-num-batched-tokens 2048 --max-num-seqs 4 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000`
- Git commit for both runs:
  `53a0c6809b012d064fefc4ec09b28ba64f8266d9`.
- Schedule: closed loop, concurrency 1, 5 warmup requests, 40 measured
  requests per arm, seed 42, temperature 0, max tokens 128.
- SLO version 0, agent_json row: TTFT at most 2 s, total at most 6 s, decode
  at least 15 tokens/s, error rate at most 0.01.
- The B3 server was reused. There was no restart and no cold-start
  measurement in B15.
- GPU temperature was 48 C before the arms and 50 C after. GPU memory used
  was 12519 MiB before and after.

## Shared method and vLLM arm order

The JSON arm used workload `agent_json`, template `agent_json`, and item bank
`prompts/tasks_agent_json.jsonl`. Its system instruction was: "Return only a
JSON object with the requested fields."

The free-text arm used workload `agent_freetext`, template `default`, and
item bank `prompts/tasks_agent_freetext.jsonl`. The four tasks keep the same
facts and requested fields. Only the output-format instruction changes to
plain text, not JSON. A parity test checks the shared facts and workload
settings.

Arm order was JSON first (`b15_vllm_json`, arm order index 0), then free text
(`b15_vllm_freetext`, arm order index 1), back to back on the same server.
Guided decoding was not used. This measures prompt-format effect, not
schema-constrained decoding.

## vLLM overall measurements

| Metric | JSON | Free text | Difference |
|---|---:|---:|---:|
| Measured requests | 40 | 40 | Same |
| OK requests | 40 | 40 | Same |
| Input tokens total | 2580 | 2690 | Free text +4.3% |
| Input tokens mean | 64.5 | 67.25 | Free text +2.75/request |
| Output tokens total | 1080 | 1010 | Free text -6.5% |
| Output tokens mean | 27.0 | 25.25 | Free text -1.75/request |
| TTFT mean | 0.113 s | 0.116 s | Free text +2.1% |
| TTFT p50 | 0.111 s | 0.110 s | About the same |
| TTFT p95 | 0.139 s | 0.148 s | Free text +6.8% |
| Total mean | 0.706 s | 0.669 s | Free text -5.2% |
| Total p50 | 0.677 s | 0.605 s | Free text -10.8% |
| Total p95 | 1.017 s | 1.122 s | Free text +10.3% |
| Decode TPS mean | 43.93 | 43.83 | About the same |
| Decode TPS p50 | 44.04 | 43.88 | About the same |
| Aggregate TPS | 38.26 | 37.74 | Free text -1.4% |
| Requests/s | 1.417 | 1.495 | Free text +5.5% |
| Error rate | 0 | 0 | Same |
| Goodput | 1.0 | 1.0 | Same |
| SLO pass | 40/40 | 40/40 | Same |

All 80 measured requests finished with reason `stop`, and token counts came
from the engine API.

## vLLM per-task measurements

Each task ran 10 times. At temperature 0, each task produced one unique
output per arm.

| Task | JSON in/out | JSON total p50 | Free in/out | Free total p50 | Reading |
|---|---:|---:|---:|---:|---|
| 001 order issue | 67/28 | 0.727 s | 68/16 | 0.456 s | Free text shorter |
| 002 severity | 58/18 | 0.477 s | 62/13 | 0.374 s | Free text shorter |
| 003 ticket priority | 67/22 | 0.592 s | 70/44 | 1.097 s | Free text twice as long |
| 004 refund action | 66/40 | 1.003 s | 69/28 | 0.730 s | Free text shorter |

The free-text p95 is higher because task 003 repeated the ticket sentence
after giving the priority. The median and mean are lower because the other
three free-text answers were shorter than their JSON answers.

## vLLM validity and quality

| Check | JSON | Free text | Meaning |
|---|---:|---:|---|
| Extractable JSON parse | 40/40 | Not applicable | Every JSON answer could be parsed after fence extraction |
| Strict unfenced JSON parse | 30/40 | Not applicable | Task 001 used a code fence |
| Built-in checker pass | 10/40 | 30/40 | Checkers differ, so this is not a direct quality comparison |
| Common content pass | 30/40 | 30/40 | Same field-content regex applied to both arms |

The JSON schema failures were not syntax failures:

- Task 002 returned valid JSON with severity `High`; the schema allows only
  lowercase `high`.
- Task 003 returned valid JSON with priority `pending`; the checker expects
  high, medium, or low.
- Task 004 returned valid JSON with action `Grant refund`; the schema allows
  only `refund`, `escalate`, or `reject`.

The allowed enum values and case were not stated in the prompts. Schema pass
therefore measures prompt underspecification as much as model behavior.

Common content pass was 75% in both arms, but the failing task differed.
JSON failed task 003 by giving `pending` instead of a priority. Free text
passed task 003 with priority `Medium`, but failed task 004 by saying
"Review the refund policy" with a generic reason instead of deciding the
refund action and using the given reason.

## vLLM interpretation

- There is no meaningful decode-speed overhead from JSON at concurrency 1.
  Decode TPS stayed around 43.9 in both arms.
- Latency difference came from output length, and output length was
  task-dependent. JSON syntax tokens made three answers longer than labelled
  free text. One free-text answer became much longer because it repeated the
  ticket.
- A JSON prompt produced parseable structure in every measured request, but
  only 25% schema compliance because allowed values were hidden from the
  model.
- Format changed model decisions, not only syntax. Task 003 and task 004
  show opposite content failures across arms.
- For an agent system, "return JSON" is not enough for schema compliance.
  The prompt must state allowed values and case, or the serving stack needs
  guided decoding, validation, and retry.

## vLLM prediction audit

- TTFT about the same: correct at p50; mean was 2.1% higher for free text.
- Decode speed about the same: correct.
- JSON output tokens same or fewer: wrong overall. Free text used 1010
  output tokens versus 1080 for JSON.
- JSON validity high: correct for extractable parse at 100%, wrong for
  schema compliance at 25%.
- Free-text common content pass about 75%: correct number, wrong failing
  task. Task 004 failed, not task 003.

## vLLM caveats

- Only 4 unique tasks were repeated 10 times each. The 40 requests are not
  40 independent tasks, and p50/p95 reflect four task clusters.
- Workload input target was 150 tokens, but actual mean input was 64.5
  tokens for JSON and 67.25 tokens for free text.
- Prompt and system wording differed by design. This is a prompt-format
  effect, not a pure syntax-only overhead measurement.
- Built-in quality checkers differ by arm. Common content pass is the fairer
  content comparison, and even that uses simple regex field checks.
- Schema enum values and case were not given in the JSON prompts.
- One run per arm, JSON arm first, same reused server, no cold start.
- Concurrency was only 1. No batching or saturation conclusion follows.
- Engine metrics delta and gauge summaries were empty in both summaries.
- The Ollama arms were measured later and are documented below. They do
  not remove the cross-backend confounds listed in the Ollama caveats.

## Matrix status

| Arm | Status |
|---|---|
| vLLM JSON | Done, `b15_vllm_json` |
| vLLM free text | Done, `b15_vllm_freetext` |
| Ollama JSON | Done, `b15_ollama_json` |
| Ollama free text | Done, `b15_ollama_freetext` |

## vLLM artifacts

- `docs/b15_vllm_json_summary.json`
  SHA256 `4520e40e9f57947c62c48986c72c5139ffeead4b4b01ea8626399bfc0b3b327b`
- `docs/b15_vllm_json_manifest.json`
  SHA256 `a5404e8b9d53d1e6073e7f7730086211060cd554622cb6e658bc9986523272f5`
- `docs/b15_vllm_freetext_summary.json`
  SHA256 `411a67c5e5d68653d82c83af41b5da25f5d5e8be99b25db24ef40fd213a6c519`
- `docs/b15_vllm_freetext_manifest.json`
  SHA256 `9c9e77d1f39cff1fde3265fbaa989fc32411d7f49bb558b418cca37a64ca2b6c`

vLLM export verification passed with `SYNC_INDEX verification passed`.
## Ollama setup

- Date: 2026-12-27. Valid benchmark cell ran 15:16:48 to 15:18:34 UTC.
  JSON arm ran 15:16:49 to 15:17:32 UTC. Free-text arm ran 15:17:32 to
  15:18:32 UTC.
- Hardware: Tesla T4 16 GB, driver 580.82.07, CUDA 13.0, 2 vCPU Intel Xeon
  at 2.00 GHz.
- Model: `qwen2.5:7b-instruct-q4_K_M`.
- Model digest:
  `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`.
- Ollama version: `ollama version is 0.40.26`.
- Server command:
  `OLLAMA_NUM_PARALLEL=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve`.
- Git commit for both Ollama runs:
  `8993d2fb53baecd49d3262badc030840ada7ba95`.
- Pip freeze hash for both Ollama runs:
  `9e19572bcd11457501c44ca93889684d3bf937f8a8a80a691d4052c01fc5311f`.
- Schedule: closed loop, concurrency 1, 5 warmup requests, 40 measured
  requests per arm, seed 42, repeat index 0, temperature 0, max tokens 128,
  timeout 120 s, `num_ctx` 534.
- Arm order was JSON first (`b15_ollama_json`, arm order index 0), then free
  text (`b15_ollama_freetext`, arm order index 1), back to back on the same
  Ollama server. Guided decoding was not used.
- Before the arms, the only GPU compute process was Ollama `llama-server`
  using 4464 MiB. GPU memory used was 4467 MiB and temperature was 52 C.
  `ollama ps` showed the model at 100% GPU with context 534.
- After the arms, the model was still at 100% GPU. GPU memory used was
  4471 MiB and temperature was 69 C.
- Warm sanity before the arms returned 22 tokens in 0.568 s of eval time,
  about 38.8 tokens/s. Model load duration in sanity was about 1.2 ms
  because the model was already loaded.
- The manifest does not record `num_ctx`, concurrency, timeout, endpoint,
  or Ollama version. Those values are recorded here from the exact commands
  used. The manifest `engine_config` is empty, `dataset_hash` is null, and
  `tokenizer_revision` is null.
- The manifest `kernel_path_note` says "T4 AWQ slower dequant path; no
  Marlin". That note does not describe the Ollama GGUF `q4_K_M` model used
  here and should not be read as the Ollama kernel path.

## Ollama run history and excluded attempts

These attempts produced no B15 Ollama result artifacts and are excluded from
all measurements below:

- The first Ollama install attempt failed because `zstd` was missing. After
  installing `zstd`, Ollama could be installed and the model could be pulled.
- A later benchmark attempt ran while an old vLLM EngineCore process still
  held about 13842 MiB of GPU memory. Ollama offloaded 0 of 29 layers and
  ran mostly on CPU. That attempt was stopped after about 16 minutes. The
  JSON arm was incomplete, the free-text arm had not started, and no B15
  result files were saved from that attempt.
- After the old vLLM process was killed, GPU memory fell to about 283 MiB,
  Ollama was restarted, and the model loaded with 29 of 29 layers on GPU.
  `ollama ps` then showed 100% GPU.
- One corrected benchmark cell stopped before starting because its `pgrep`
  check matched its own bash command line containing the searched text.
  It exited with code 1 at 15:16:06 UTC and did not start the benchmark.
- The valid run replaced that check with an `nvidia-smi` GPU compute-process
  check. Before the valid arms, `results` contained only `.gitkeep` files,
  so no earlier B15 Ollama artifacts were mixed into the valid run.

## Ollama overall measurements

| Metric | JSON | Free text | Free text difference |
|---|---:|---:|---:|
| Measured requests | 40 | 40 | Same |
| OK requests | 40 | 40 | Same |
| Input tokens total | 2580 | 2690 | +4.3% |
| Input tokens mean | 64.5 | 67.25 | +2.75/request |
| Output tokens total | 1200 | 1630 | +35.8% |
| Output tokens mean | 30.0 | 40.75 | +10.75/request |
| TTFT p50 | 0.063 s | 0.063 s | -1.1% |
| TTFT p95 | 0.098 s | 0.101 s | +3.9% |
| TTFT max | 0.102 s | 0.114 s | +12.0% |
| Total p50 | 0.668 s | 1.363 s | +104.1% |
| Total p95 | 1.584 s | 1.881 s | +18.7% |
| Total max | 1.619 s | 1.907 s | +17.8% |
| Decode TPS p50 | 37.26 | 33.23 | -10.8% |
| Decode TPS p95 | 38.52 | 35.21 | -8.6% |
| Aggregate TPS | 35.16 | 32.10 | -8.7% |
| Requests/s | 1.172 | 0.788 | -32.8% |
| Error rate | 0 | 0 | Same |
| Timeout rate | 0 | 0 | Same |
| Shed rate | 0 | 0 | Same |
| Goodput | 1.0 | 1.0 | Same |
| Built-in quality pass | 20/40 | 40/40 | Checkers differ |

All 80 measured requests finished with reason `stop`, token counts came from
the engine API, and both arms passed the agent_json latency SLO row: TTFT at
most 2 s, total at most 6 s, decode at least 15 tokens/s, error rate at most
0.01. Client overhead was negligible: user total and service total p50
differed by about 32 microseconds in both arms.

## Ollama per-task measurements

Each task ran 10 times. At temperature 0, each task produced one unique
output per arm, so the 40 requests are four task clusters repeated 10 times,
not 40 independent tasks.

| Task | JSON in/out | JSON TTFT p50 | JSON total p50 | JSON decode TPS p50 | Free in/out | Free TTFT p50 | Free total p50 | Free decode TPS p50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 001 order issue | 67/24 | 60.94 ms | 0.693 s | 36.90 | 68/16 | 63.91 ms | 0.514 s | 33.78 |
| 002 severity | 58/18 | 61.80 ms | 0.524 s | 37.68 | 62/44 | 61.43 ms | 1.366 s | 33.00 |
| 003 ticket priority | 67/22 | 76.97 ms | 0.628 s | 37.52 | 70/44 | 62.88 ms | 1.363 s | 33.17 |
| 004 refund action | 66/56 | 66.20 ms | 1.560 s | 36.95 | 69/59 | 64.13 ms | 1.835 s | 33.16 |

The total-time median difference is a task-cluster effect. JSON had three
shorter task clusters and one long cluster. Free text had one short cluster,
two medium clusters, and one long cluster. The median therefore landed on
different task types in the two arms.

## Ollama validity and quality

| Check | JSON | Free text | Meaning |
|---|---:|---:|---|
| Strict unfenced JSON parse | 40/40 | Not applicable | Every repeated JSON output parsed directly |
| Built-in checker pass | 20/40 | 40/40 | Checkers differ, so this is not a direct quality comparison |
| Common content pass | Not recomputed | Not recomputed | No common-content claim is made for Ollama |

The JSON failures were schema-value failures, not syntax failures:

- Task 001 passed the JSON schema check with `order_id` 58231 and issue
  "cracked screen".
- Task 002 returned valid JSON with severity `High`; the schema allows only
  lowercase `high`.
- Task 003 passed its regex field check with ticket_id 90211 and priority
  `medium`. Its output was also valid unfenced JSON.
- Task 004 returned valid JSON with action `Deny`; the schema allows only
  `refund`, `escalate`, or `reject`.

The allowed enum values and case were not stated in the prompts. Schema pass
therefore measures prompt underspecification as much as model behavior.

Free text passed all regex field checks, but that checker is looser than the
JSON schema checker. In task 003, the first line said "Ticket ID: 4471" and
the checker still passed because ticket 90211 appeared later in the repeated
ticket sentence. In task 004, the action was "Review and process the refund
request", not one of the schema enum decisions, and the regex checker still
passed because action and reason fields were present.

## Ollama interpretation

- There is no meaningful TTFT overhead from asking for JSON. TTFT p50 was
  63.34 ms for JSON and 62.64 ms for free text.
- Total latency was driven mainly by output length and task cluster. Free
  text produced 35.8% more output tokens overall, with task 002 and task 003
  each producing 44 output tokens versus 18 and 22 for JSON.
- Decode TPS p50 was higher for JSON in every task cluster. This should not
  be read as proof that JSON syntax makes decode faster. The JSON arm ran
  first, GPU temperature rose from 52 C before the arms to 69 C after them,
  output token mix differed, and vLLM showed almost identical decode TPS in
  both arms.
- A JSON prompt produced strict parseable JSON in every measured request,
  but only 50% built-in checker compliance because allowed values and case
  were hidden from the model.
- For an agent system, "return JSON" is not enough for schema compliance.
  The prompt must state allowed values and case, or the serving stack needs
  guided decoding, validation, and retry.

## Cross-backend reading

| Backend and arm | Output tokens | TTFT p50 | Total p50 | Total p95 | Decode TPS p50 | Requests/s | Built-in quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| vLLM JSON | 1080 | 0.111 s | 0.677 s | 1.017 s | 44.04 | 1.417 | 10/40 |
| vLLM free text | 1010 | 0.110 s | 0.605 s | 1.122 s | 43.88 | 1.495 | 30/40 |
| Ollama JSON | 1200 | 0.063 s | 0.668 s | 1.584 s | 37.26 | 1.172 | 20/40 |
| Ollama free text | 1630 | 0.063 s | 1.363 s | 1.881 s | 33.23 | 0.788 | 40/40 |

- The format effect on TTFT was negligible on both backends.
- The format effect on decode TPS was negligible on vLLM and positive for
  JSON on Ollama, with the Ollama confounds listed above.
- The format effect on total time changed direction by backend because
  output length changed by task and backend. vLLM free text produced fewer
  total output tokens than vLLM JSON. Ollama free text produced many more
  output tokens than Ollama JSON.
- Ollama TTFT p50 was about 43% lower than vLLM in both arms, while Ollama
  decode TPS p50 was lower. This is not a pure engine ranking: vLLM used
  AWQ weights with prefix caching disabled and max model length 1024, while
  Ollama used GGUF `q4_K_M` weights with `num_ctx` 534 and repeated-prompt
  cache behavior. Git commit and pip freeze hash also differed.
- Built-in quality changed by backend because model decisions changed. For
  example, JSON task 003 gave priority `pending` on vLLM and `medium` on
  Ollama, while JSON task 004 gave action `Grant refund` on vLLM and `Deny`
  on Ollama.

## Ollama prediction audit

- TTFT about the same: correct. TTFT p50 differed by 0.70 ms.
- Decode speed about the same: wrong on Ollama. JSON decode TPS p50 was
  37.26 versus 33.23 for free text, with arm-order, temperature, token-mix,
  and runtime confounds.
- JSON output tokens same or fewer: correct overall on Ollama. JSON used
  1200 output tokens versus 1630 for free text, although task 001 JSON was
  longer than its free-text answer.
- JSON validity high: correct for strict parse at 100%, wrong for built-in
  schema and field compliance at 50%.

## Ollama and cross-backend caveats

- Only 4 unique tasks were repeated 10 times each. The 40 requests are not
  40 independent tasks, and p50/p95 reflect four task clusters.
- Workload input target was 150 tokens, but actual mean input was 64.5
  tokens for JSON and 67.25 tokens for free text.
- Prompt and system wording differed by design. This is a prompt-format
  effect, not a pure syntax-only overhead measurement.
- Built-in quality checkers differ by arm and, for JSON task 003, by checker
  type. Common content pass was not recomputed for Ollama.
- Schema enum values and case were not given in the JSON prompts.
- One run per arm, JSON arm first, same reused Ollama server, no cold-start
  measurement in the valid B15 arms.
- Concurrency was only 1. No batching or saturation conclusion follows.
- Ollama does not export Prometheus `/metrics` in this setup, so engine
  metrics delta and gauge summaries are empty and the summary caveat records
  that omission.
- Cross-backend comparison is confounded by AWQ versus GGUF `q4_K_M`
  weights, prefix-cache behavior, context length, server configuration, git
  commit, pip freeze hash, and run time.

## Ollama reproduction commands

Start the server:

    OLLAMA_NUM_PARALLEL=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve

Before measuring, verify that the GPU compute-process list contains only the
Ollama runner, run one sanity request, and verify that `ollama ps` shows
`qwen2.5:7b-instruct-q4_K_M` at 100% GPU with context 534. Then run:

    cd ~/serveverdict
    export PYTHONPATH="$PWD/src"
    export PYTHONUNBUFFERED=1
    MODEL_DIGEST=845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e

    python3 -m serveverdict.cli run \
      --experiment b15_json_overhead \
      --workload agent_json \
      --backend ollama \
      --endpoint http://127.0.0.1:11434 \
      --schedule closed \
      --requests 40 \
      --concurrency 1 \
      --warmup 5 \
      --timeout 120 \
      --seed 42 \
      --repeat-index 0 \
      --arm-order-index 0 \
      --model-id qwen2.5:7b-instruct-q4_K_M \
      --model-revision "$MODEL_DIGEST" \
      --num-ctx 534 \
      --max-tokens 128 \
      --run-id b15_ollama_json \
      --server-command "OLLAMA_NUM_PARALLEL=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve"

    python3 -m serveverdict.cli run \
      --experiment b15_json_overhead \
      --workload agent_freetext \
      --backend ollama \
      --endpoint http://127.0.0.1:11434 \
      --schedule closed \
      --requests 40 \
      --concurrency 1 \
      --warmup 5 \
      --timeout 120 \
      --seed 42 \
      --repeat-index 0 \
      --arm-order-index 1 \
      --model-id qwen2.5:7b-instruct-q4_K_M \
      --model-revision "$MODEL_DIGEST" \
      --num-ctx 534 \
      --max-tokens 128 \
      --run-id b15_ollama_freetext \
      --server-command "OLLAMA_NUM_PARALLEL=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve"

    python3 -m serveverdict.cli export --results-dir ./results

Ollama export verification passed with `SYNC_INDEX verification passed` and
export exit code 0.

## Ollama artifact inventory

Pushed to GitHub as the curated proof pack:

- `docs/b15_json_overhead.md`: this document. It records the question,
  prediction, setup, method, excluded attempts, valid run, measurements,
  quality failures, interpretation, caveats, reproduction commands, and file
  inventory.
- `docs/b15_ollama_json_summary.json`: exact copy of
  `results/b15_ollama_json/summaries.json`.
  SHA256 `fdc568428789384a6df56634c1029a1dd5b2940323d83d9c59f6bb92046167c5`
- `docs/b15_ollama_json_manifest.json`: exact copy of
  `results/b15_ollama_json/manifest.json`.
  SHA256 `463147c1ca4bc63b49ce7d2f740b871cc1c21eb20a20e821c858f207f96c4b5f`
- `docs/b15_ollama_freetext_summary.json`: exact copy of
  `results/b15_ollama_freetext/summaries.json`.
  SHA256 `6ec8e47240478b3f1a745b6eb179d1d2c9eae513d528b33212a8791f83d141eb`
- `docs/b15_ollama_freetext_manifest.json`: exact copy of
  `results/b15_ollama_freetext/manifest.json`.
  SHA256 `37f215db9ab3493e55e2e2cb5e39d1a7ccc90f9f898f15508d672f1066f9a5b6`

Already tracked and unchanged by the Ollama proof commit:

- `configs/experiments/b15_json_overhead.yaml`: experiment definition,
  backend `both`, concurrency 1, 40 requests, and the vLLM engine config.
- `configs/workloads/agent_json.yaml`: JSON workload definition.
- `configs/workloads/agent_freetext.yaml`: free-text workload definition.
- `prompts/tasks_agent_json.jsonl`: JSON task item bank.
- `prompts/tasks_agent_freetext.jsonl`: free-text task item bank.
- The four vLLM summary and manifest artifacts listed above.

Not pushed to GitHub, retained in the raw archive:

- `results/b15_ollama_json/records.raw.jsonl`: 40 measured JSON records.
  SHA256 `a53b59caaadf81d85b170330ccf25a4595409ae0217a7787c6f4418c80f4b05c`
- `results/b15_ollama_json/warmup_records.raw.jsonl`: 5 JSON warmup records.
  SHA256 `6a48e2e65ffd4ca06a7ab911919e1d06784fa9a8265fe209237a0b78eb97c927`
- `results/b15_ollama_freetext/records.raw.jsonl`: 40 measured free-text
  records.
  SHA256 `6c0a8e6c65c7356ca094c5d3bd6a760e8b532158985ad400d37bb1a8fcaa9510`
- `results/b15_ollama_freetext/warmup_records.raw.jsonl`: 5 free-text
  warmup records.
  SHA256 `217e5fd8f99fc3191dba7e8dbecfd7f8ad3e44e7666c61b5edc2837db966be85`
- `results/SYNC_INDEX.json`: export sync index verified by the export step.
  SHA256 `d6f33eb2385d8e481ade03633bfa3190981b44867c7027daa5bc67972d74678e`
- `b15_ollama_json_gpu.log`: live HTTP log for the valid JSON arm.
  SHA256 `b378e224f64ea60f202a6c798ff311eb7bc6b85f2739155e23e52a291c926a5b`
- `b15_ollama_freetext_gpu.log`: live HTTP log for the valid free-text arm.
  SHA256 `5cc762b5c8d19f824bc97de21cc63b141afddac83d72af8dd68e3ec652cad151`

Raw results are not pushed because `.gitignore` ignores `results/*` and
`SYNC_INDEX.json`, matching the vLLM B15 proof pack. Their hashes above let
the retained raw archive be verified against this document.

## Final B15 status

| Arm | Status | Run id |
|---|---|---|
| vLLM JSON | Done | `b15_vllm_json` |
| vLLM free text | Done | `b15_vllm_freetext` |
| Ollama JSON | Done | `b15_ollama_json` |
| Ollama free text | Done | `b15_ollama_freetext` |
