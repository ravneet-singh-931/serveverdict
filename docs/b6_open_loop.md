# B6 Open Loop Poisson

Date: 2026-12-27 UTC, Colab Tesla T4

## Setup

- vLLM: 0.36.0, Qwen/Qwen2.5-7B-Instruct-AWQ,
  revision b25037543e9394b818fdfca67ab2a00ecc7dd641,
  dtype float16, quantization awq, chunked prefill on,
  prefix cache off, max_model_len 4608,
  max_num_batched_tokens 2048, max_num_seqs 32,
  gpu_memory_utilization 0.90, seed 42.
- Workload: rag_long_input, actual input 4083 to 4098 tokens,
  natural output 7 to 18 tokens, max_tokens 128, temperature 0.
- SLO v0: TTFT max 5 sec, total max 15 sec, decode at least
  15 tok/s, error rate max 1 percent. The SLO was not revised.
- Planned rates: 0.25, 0.5, 1, 2, 4 rps. Each rate was planned
  for 150 sec with 15/15 sec trim.
- D25 stop rule: stop if goodput falls below 50 percent of
  offered load.
- Cold start: 170.0 sec from launch to health, including download,
  load, and compile. First small request TTFT was 0.111 sec.
  File: `docs/b6_cold_start.json`.

## Diagnostic first

| Test | Input tokens | Output tokens | TTFT sec | Total sec |
| --- | ---: | ---: | ---: | ---: |
| Single, first | 4087 | 18 | 8.978 | 9.464 |
| Single repeat 1 | 4087 | 18 | 7.976 | 8.461 |
| Single repeat 2 | 4083 | 11 | 7.901 | 8.195 |
| Single repeat 3 | 4098 | 7 | 8.020 | 8.195 |
| Conc 4, all four | 4083 to 4098 | 7 to 18 | 8.061 to 31.930 | about 32 |

Single-request capacity was about 0.12 req/s. At concurrency 4,
total capacity was still 0.125 req/s. Prefill ran serially, one
request after another, and batching gave no benefit on the long
prompt.

## Measurements, rate 0.25 as-config

The seed formula was 42:0.25, so actual offered load was 0.142 rps,
not the target 0.25. The steady window was 120 sec with 15/15 sec
trim. Warmup was set to 0 because the server was already warm from
diagnostic requests.

| Metric | Value |
| --- | ---: |
| Steady requests | 17 |
| OK | 14 |
| Timeout | 3 |
| Timeout rate | 17.6 percent |
| Offered rps | 0.142 |
| Accepted rps | 0.142 |
| Goodput | 0.0 |
| TTFT p50 sec | 67.019 |
| TTFT p95 sec | 78.579 |
| Service total p50 sec | 104.979 |
| Service total p95 sec | 117.718 |
| Decode tps p50 | 0.241 |
| Quality pass rate | 0.357 |
| Confidence label | measured |

There were 26 raw records in total: 23 OK and 3 timeout. TTFT rose
from 8.1 sec for the first request to 89.3 sec. After arrivals
stopped, it stayed between 62 and 73 sec. The queue kept filling
through the whole run and never emptied.

## Interpretation

Capacity was below even the lowest rate, so the system collapsed at
the first rate. Later rates were not run because of the stop rule.

The actual burden was prefill, not decode. Output was only 7 to 18
tokens, yet median total time reached 105 sec.

Decode speed was 34 tok/s alone and fell to 0.24 tok/s under load.
Long prefill work was starving decode, and chunked prefill in this
configuration did not prevent it.

The first request total was 75.5 sec, compared with 8.2 sec for the
same request alone. The queue was not the only problem; running
work also progressed intermittently.

## Caveats

- Because of the seed, actual offered load was 0.142 rps, not the
  target 0.25. Offered rps in the report is the correct value.
- The 3 timeout requests show input tokens from 3266 to 3269.
  That is an estimated count; actual server usage was not received.
  The remaining requests had actual input from 4083 to 4098 tokens.
- The mock run showed input 3270, which was also an estimated
  count.
- Quality used exact match. A correct sentence answer can fail if
  the checker expects one word. The 35.7 percent quality pass rate
  must be read with that strictness in mind.
- This is SLO v0 and it was not revised. Raw records are saved, so
  goodput can be recomputed if a new SLO is adopted.
- Prefix cache was off and every request had the same long prefix.
  With prefix cache on, the numbers would be completely different;
  B8 already showed a 96.47 percent TTFT drop. These B6 numbers are
  for prefix cache off.

## Verdict

On the T4 with the AWQ model, 4k RAG prompt, and prefix cache off,
even 0.25 rps is too much in this combination. Goodput was 0 and
timeout rate was 17.6 percent.

Either turn prefix cache on, shorten the prompt, use a larger GPU,
or keep rate below 0.12 req/s. Finding the knee would require a
separate exploratory run at lower rates with a separate label; it
must not be mixed with this result.
