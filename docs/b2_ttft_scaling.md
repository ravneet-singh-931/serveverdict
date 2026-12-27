# B2 TTFT Scaling

Date: 2026-12-27

## Question

How does time to first token (TTFT) scale when the RAG input prefix grows
from 512 to 8K tokens, with concurrency fixed at 1 and prefix caching off?

## Setup

- Model: Qwen/Qwen2.5-7B-Instruct-AWQ
- Model revision: b25037543e9394b818fdfca67ab2a00ecc7dd641
- Backend: vLLM
- GPU: 【entity-Tesla¦canonical_name=Tesla】 T4
- Code commit: 876ce9f
- Workload: rag_long_input
- Schedule: closed loop
- Concurrency: 1
- Requests per cell: 50 measured, 5 warmup
- Seed: 42
- Max tokens: 32
- SLO: version 0, RAG row, TTFT max 5.0 s, total max 15.0 s,
  decode TPS minimum 15.0
- Server launch to health: 170.0 s, recorded in b2_cold_start.json.
  The model was already in cache, so this was not a first-ever cold start.
- Before the 8K cell, a precheck passed: server health 200, model and
  server flags matched, the 8K prefix file tokenized to 8150 tokens,
  GPU temperature was 52 C, and 108.99 GB disk was free.

Server command:

    vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 9216 --max-num-batched-tokens 8192 --max-num-seqs 4 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000

## Method

Four cells changed only the prefix file through the --prefix-file override.
The manifest for each cell records the prefix file used.

| Cell | Prefix file | Run ID |
| --- | --- | --- |
| prefix_512 | prompts/rag_prefix_512.txt | b2_prefix_512_asconfig |
| prefix_2k | prompts/rag_prefix_2k.txt | b2_prefix_2k_asconfig |
| prefix_4k | prompts/rag_prefix_4k.txt | b2_prefix_4k_asconfig |
| prefix_8k | prompts/rag_prefix_8k.txt | b2_prefix_8k_asconfig |

## Results

| Prefix | Wall s | OK | Input avg | Output avg | TTFT p50 s | TTFT p95 s | Total p50 s | Total p95 s | Decode tok/s p50 | Aggregate tok/s | RPS | Goodput | Quality |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 512 | 48.8 | 50/50 | 543.6 | 12.9 | 0.480 | 0.516 | 0.748 | 0.970 | 42.1 | 16.72 | 1.300 | 1.0 | 0.24 |
| 2K | 178.0 | 50/50 | 2066.6 | 13.8 | 2.856 | 2.914 | 3.158 | 3.407 | 36.9 | 4.34 | 0.314 | 1.0 | 0.24 |
| 4K | 480.9 | 50/50 | 4087.6 | 12.3 | 8.371 | 8.439 | 8.705 | 8.948 | 31.0 | 1.42 | 0.115 | 0.0 | 0.24 |
| 8K | 1500.5 | 50/50 | 8176.6 | 12.1 | 26.823 | 26.961 | 27.239 | 27.486 | 25.5 | 0.443 | 0.0367 | 0.0 | 0.24 |

## Scaling

| Step | Input multiple | TTFT multiple | TTFT cost per input token |
| --- | ---: | ---: | ---: |
| 512 | 1.00x | 1.00x | 0.88 ms |
| 512 to 2K | 3.80x | 5.95x | 1.38 ms |
| 2K to 4K | 1.98x | 2.93x | 2.05 ms |
| 4K to 8K | 2.00x | 3.20x | 3.28 ms |
| 512 to 8K | 15.04x | 55.84x | 0.88 to 3.28 ms |

TTFT share of median total time rose from 64.2 percent at 512 to
90.4 percent at 2K, 96.2 percent at 4K, and 98.5 percent at 8K.

Prediction audit: the first linear prediction was TTFT 0.8, 3.1, 6.2,
and 12.5 s. After the 2K cell, the revised prediction was 8.4 s for 4K
and 27 to 28 s for 8K. Actual TTFT was 0.480, 2.856, 8.371, and
26.823 s. The linear model failed at large inputs; the superlinear
model fitted from the first cells predicted 4K and 8K closely.

## Interpretation

TTFT scaling is superlinear on this T4 setup. Doubling input from 4K to
8K more than tripled TTFT. At 8K, almost all user-visible latency is
prefill wait before the first token.

Decode also slowed as input grew, from 42.1 tok/s at 512 to 25.5 tok/s
at 8K, consistent with reading a larger KV cache for each new token.
Aggregate throughput collapsed from 16.72 to 0.443 tok/s because each
request spent most of its life in prefill and produced only about
12 output tokens.

Goodput was 1.0 at 512 and 2K, then 0 at 4K and 8K. Under SLO v0 RAG
limits, 4K failed on TTFT alone: 8.371 s against a 5.0 s limit, while
total time and decode TPS still passed. At 8K, both TTFT and total
time failed.

## Caveats

- Single run per cell, no repeats. Treat exact values as one measured
  run on one Tesla T4, not as a universal constant.
- Engine metrics delta and gauge summaries were empty in every cell.
- Per-cell GPU temperature was not recorded. Only the pre-8K check
  recorded 52 C.
- Quality was 0.24 in every cell. The checker is strict exact match,
  so this should not be read as a pure semantic quality score.
- Output length was natural, averaging 12.1 to 13.8 tokens against a
  32 token cap.
- Prefix caching was off by design. This measures uncached prefill cost,
  not repeated-prefix serving cost. B8 covers prefix cache effect.
- Concurrency was 1, so queueing is not included. B5 and B6 cover
  concurrency and open-loop arrival effects.

## Artifacts

- docs/b2_ttft_scaling.md
- docs/b2_prefix_512_summary.json
- docs/b2_prefix_512_manifest.json
- docs/b2_prefix_2k_summary.json
- docs/b2_prefix_2k_manifest.json
- docs/b2_prefix_4k_summary.json
- docs/b2_prefix_4k_manifest.json
- docs/b2_prefix_8k_summary.json
- docs/b2_prefix_8k_manifest.json
- docs/b2_cold_start.json
