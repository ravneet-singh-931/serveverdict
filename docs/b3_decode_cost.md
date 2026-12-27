# B3 Decode Cost

Date: 2026-12-27

## Question

How does total latency scale when forced output length grows from 32 to
512 tokens, with the classifier input, concurrency 1, and prefix
caching off held fixed?

## Setup

- Model: Qwen/Qwen2.5-7B-Instruct-AWQ
- Model revision: b25037543e9394b818fdfca67ab2a00ecc7dd641
- Backend: vLLM
- GPU: Tesla T4
- Code commit: f987f38
- Workload: classifier
- Schedule: closed loop
- Concurrency: 1
- Requests per cell: 50 measured, 5 warmup
- Seed: 42
- Force length: min_tokens equals max_tokens in every cell
- SLO: version 0, classifier row, TTFT max 1.0 s, total max 2.0 s,
  no decode TPS minimum
- Server launch to health: 125.0 s, recorded in b3_cold_start.json.
  The model was already in cache, so this was not a first-ever cold start.
- Precheck passed before the sweep: server health 200, model and server
  flags matched, GPU temperature 47 C, and 108.97 GB disk was free.
- GPU temperature before and after each cell: 32 output 47 to 58 C,
  128 output 51 to 71 C, 256 output 51 to 77 C, 512 output 71 to 76 C.
- Before the sweep, a manifest bug was found and fixed in commit
  f987f38. The manifest now records effective max_tokens, min_tokens,
  force_length, output_tokens_target, and output length compliance.

Server command:

    vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 1024 --max-num-batched-tokens 2048 --max-num-seqs 4 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000

## Method

Four cells changed only forced output length. Input was the same
classifier item bank in every cell, averaging 39.1 input tokens.

| Cell | Min tokens | Max tokens | Run ID |
| --- | ---: | ---: | --- |
| output_32 | 32 | 32 | b3_output_32_asconfig |
| output_128 | 128 | 128 | b3_output_128_asconfig |
| output_256 | 256 | 256 | b3_output_256_asconfig |
| output_512 | 512 | 512 | b3_output_512_asconfig |

## Results

| Output | Wall s | OK | Input avg | Output avg | TTFT p50 s | TTFT p95 s | Total p50 s | Total p95 s | Decode p50 s | Decode tok/s p50 | Aggregate tok/s | RPS | Goodput | Quality | Compliance |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 49.5 | 50/50 | 39.1 | 32.0 | 0.084 | 0.127 | 0.785 | 0.823 | 0.700 | 44.3 | 40.36 | 1.261 | 1.0 | 0.0 | 1.0 |
| 128 | 177.6 | 50/50 | 39.1 | 128.0 | 0.083 | 0.124 | 3.169 | 3.260 | 3.073 | 41.3 | 40.47 | 0.316 | 0.0 | 0.0 | 1.0 |
| 256 | 357.4 | 50/50 | 39.1 | 256.0 | 0.087 | 0.133 | 6.474 | 6.805 | 6.376 | 40.0 | 39.58 | 0.155 | 0.0 | 0.0 | 1.0 |
| 512 | 743.0 | 50/50 | 39.1 | 512.0 | 0.088 | 0.139 | 13.360 | 13.427 | 13.258 | 38.5 | 38.32 | 0.075 | 0.0 | 0.0 | 1.0 |

## Scaling

| Output | Output multiple vs 32 | Total multiple vs 32 | Decode multiple vs 32 | Decode tok/s p50 | Decode share of total p50 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 1.00x | 1.00x | 1.00x | 44.3 | 89.1 percent |
| 128 | 4.00x | 4.04x | 4.39x | 41.3 | 97.0 percent |
| 256 | 8.00x | 8.25x | 9.11x | 40.0 | 98.5 percent |
| 512 | 16.00x | 17.01x | 18.94x | 38.5 | 99.2 percent |

Prediction audit: the first prediction was total 0.85, 3.15, 6.25, and
12.5 s, with goodput 1.0, 0, 0, and 0. Actual total p50 was 0.785,
3.169, 6.474, and 13.360 s, with the same goodput pattern. TTFT p50
stayed inside the predicted 0.08 to 0.15 s range. Decode speed was
predicted at 39 to 43 tok/s; actual decode p50 was 44.3, 41.3, 40.0,
and 38.5 tok/s, so the short cell was faster than predicted and the
long cell was slower.

## Interpretation

TTFT did not grow with output length. TTFT p50 stayed between 0.083
and 0.088 s because the input was fixed and the first token does not
wait for the rest of the answer.

Total latency is decode cost. At 512 output tokens, decode was 99.2
percent of median total time. Output grew 16x from 32 to 512, while
total time grew 17.01x and decode time grew 18.94x. The extra growth
came from decode speed falling from 44.3 to 38.5 tok/s as the KV cache
grew during generation.

Aggregate throughput stayed close to flat, 40.36 tok/s at 32 output
and 38.32 tok/s at 512 output, because concurrency was 1 and almost
all time was decode. Request throughput collapsed from 1.261 RPS to
0.075 RPS because each request occupied the single slot far longer.

Goodput was 1.0 only at 32 output. At 128 output, TTFT still passed
the 1.0 s classifier limit, but total time was 3.169 s against a 2.0 s
limit, so goodput was 0. The exact output length where the classifier
SLO breaks is between 32 and 128 tokens; that threshold was not
measured in this sweep. For a classifier-style workload, output must
be capped tightly or moved to a different SLO row. Streaming improves
time to first token, but it does not fix total completion time.

## Caveats

- Single run per cell, no repeats. Treat exact values as one measured
  run on one Tesla T4, not as a universal constant.
- Engine metrics delta and gauge summaries were empty in every cell.
- GPU temperature was recorded before and after each cell, not during
  each request.
- Quality was 0.0 in every cell and must not be read as semantic model
  quality. The classifier prompt does not list the allowed labels,
  expected labels are short values such as billing, technical, and
  general, and the checker is strict exact match. Forced output length
  also makes exact match to a short label impossible at 32 tokens and
  above. The prompt and quality check need fixing before B4 and B10.
- Input averaged 39.1 tokens against an 80 token input target.
- Forced length is artificial. Natural stopping would usually end a
  classifier answer far earlier.
- Prefix caching was off by design. B8 covers prefix cache effect.
- Concurrency was 1, so queueing is not included. B5 and B6 cover
  concurrency and open-loop arrival effects.
- Schedule, concurrency, and cell name are recorded in this doc and in
  run IDs, but they are not separate manifest fields yet.

## Artifacts

- docs/b3_decode_cost.md
- docs/b3_output_32_summary.json
- docs/b3_output_32_manifest.json
- docs/b3_output_128_summary.json
- docs/b3_output_128_manifest.json
- docs/b3_output_256_summary.json
- docs/b3_output_256_manifest.json
- docs/b3_output_512_summary.json
- docs/b3_output_512_manifest.json
- docs/b3_cold_start.json
