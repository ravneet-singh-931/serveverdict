# B1 Prefill vs Decode

Date: 2026-12-27 UTC, Colab Tesla T4

## Setup

- vLLM: 0.36.0, Qwen/Qwen2.5-7B-Instruct-AWQ,
  revision b25037543e9394b818fdfca67ab2a00ecc7dd641,
  dtype float16, quantization awq, chunked prefill on,
  prefix cache off, max_model_len 4608,
  max_num_batched_tokens 2048, max_num_seqs 16,
  gpu_memory_utilization 0.90, server seed 42.
- Each cell: 50 requests, concurrency 4, warmup 10 sequential,
  seed 42, temperature 0.
- SLO v0, with revision planned before B10.
- Server restart from launch to health: 135.0 sec. The model was
  already in cache.
- File: `docs/b1_cold_start.json`.

## Measurements

| Workload | Ok | Input avg | Output avg | TTFT p50 | TTFT p95 | Total p50 | Total p95 | Decode tok/s p50 | Aggregate tok/s | RPS | Goodput | Quality |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier | 50/50 | 39.1 | 3.2 | 0.231 | 0.280 | 0.333 | 0.397 | 22.9 | 38.1 | 11.76 | 1.0 | 0 |
| agent_json | 50/50 | 64.4 | 26.7 | 0.229 | 0.376 | 0.853 | 1.406 | 38.5 | 113.3 | 4.24 | 1.0 | 0.24 |
| chat_long_output | 48/50 | 48.3 | 407.5 | 0.167 | 0.295 | 12.101 | 13.169 | 37.2 | 132.0 | 0.311 | 0.96 | 1.0 |
| rag_long_input | 50/50 | 4087.6 | 12.3 | 17.072 | 25.599 | 34.457 | 51.524 | 0.65 | 1.43 | 0.116 | 0 | 0.24 |

Chat cell wall time was 258.5 sec including warmup. RAG cell wall
time was 520.4 sec including warmup. Confidence label: measured.

## Interpretation

On small prompts, prefill time was not visible. Classifier and
agent TTFT were nearly the same, 0.231 and 0.229 sec, even though
input lengths were 39 and 64 tokens. This was fixed system
overhead.

Chat was decode-heavy. TTFT was the lowest at 0.167 sec, total time
was 12.101 sec, and decode time alone was 11.878 sec. Prefill was
effectively free; decode was expensive.

RAG was prefill-heavy and starved decode. The answer was only 12.3
tokens, yet total time was 34.457 sec and decode speed fell to
0.65 tok/s, compared with 37.2 tok/s in chat.

The GPU and model were the same; only the workload changed, and RPS
fell from 11.76 to 0.116, a difference of about 100 times.
Aggregate throughput was 132.0 tok/s in chat and 1.43 tok/s in RAG.

The RAG estimate was written before the run: TTFT median about
20 sec, total about 32 sec, RPS about 0.12, and goodput 0. Actual
values were 17.07 sec, 34.46 sec, 0.116 RPS, and 0. The estimate
was mostly correct.

## Caveats

- Each cell ran only once, with no repeat. This is a measured
  baseline from one run, not a claim of final truth.
- Engine metrics came back empty; `engine_metrics_delta` is empty.
- Input lengths were below target: classifier target 80, actual
  39.1; agent target 150, actual 64.4; chat target 100, actual
  48.3. This document reports the actual numbers.
- Chat had 2 truncated responses that stopped at the 512-token
  limit with finish reason `length`, not an error. That is why OK
  was 48 and error rate was 0.
- The item bank was small, so the same questions repeated. A chat
  output of 333 tokens appeared thirteen times.
- The quality checker used strict exact match. Classifier quality
  was 0, agent 0.24, RAG 0.24, and chat 1.0. Being fast is not the
  same as being correct.
- In RAG, prefix cache was off and every request had the same long
  prefix. Prefix-cache-on numbers are in B8, with a 96.47 percent
  TTFT drop. These B1 numbers are for prefix cache off.
- This used SLO v0. RAG goodput was 0 because the TTFT limit was
  5 sec and the total limit was 15 sec, while actual values were
  17.07 and 34.46 sec.

## Verdict

Identify the workload first, then choose the engine. With a small
prompt and small answer, this setup ran comfortably and reached
11.76 RPS. With a long answer, count the decode cost; the result
was 0.311 RPS. With a long prompt and prefix cache off, this setup
will not work; the result was 0.116 RPS and goodput 0. Either turn
prefix cache on, shorten the prompt, or use a larger GPU.
