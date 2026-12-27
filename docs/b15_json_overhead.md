# B15 JSON overhead: vLLM arm

Status: measured on vLLM. The experiment config says backend `both`, so the
Ollama JSON and Ollama free-text arms are still pending. This document does
not claim the full B15 matrix is complete.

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

## Setup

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

## Method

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

## Overall measurements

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

## Per-task measurements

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

## Validity and quality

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

## Interpretation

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

## Prediction audit

- TTFT about the same: correct at p50; mean was 2.1% higher for free text.
- Decode speed about the same: correct.
- JSON output tokens same or fewer: wrong overall. Free text used 1010
  output tokens versus 1080 for JSON.
- JSON validity high: correct for extractable parse at 100%, wrong for
  schema compliance at 25%.
- Free-text common content pass about 75%: correct number, wrong failing
  task. Task 004 failed, not task 003.

## Caveats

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
- Ollama arms are pending, so backend `both` is not complete.

## Pending rows

| Arm | Status |
|---|---|
| vLLM JSON | Done, `b15_vllm_json` |
| vLLM free text | Done, `b15_vllm_freetext` |
| Ollama JSON | Pending |
| Ollama free text | Pending |

## Artifacts

- `docs/b15_vllm_json_summary.json`
  SHA256 `4520e40e9f57947c62c48986c72c5139ffeead4b4b01ea8626399bfc0b3b327b`
- `docs/b15_vllm_json_manifest.json`
  SHA256 `a5404e8b9d53d1e6073e7f7730086211060cd554622cb6e658bc9986523272f5`
- `docs/b15_vllm_freetext_summary.json`
  SHA256 `411a67c5e5d68653d82c83af41b5da25f5d5e8be99b25db24ef40fd213a6c519`
- `docs/b15_vllm_freetext_manifest.json`
  SHA256 `9c9e77d1f39cff1fde3265fbaa989fc32411d7f49bb558b418cca37a64ca2b6c`

Export verification passed with `SYNC_INDEX verification passed`.
