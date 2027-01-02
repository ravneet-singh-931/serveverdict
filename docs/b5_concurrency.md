# B5 Concurrency Sweep

Date: 2026-12-26 UTC, Colab Tesla T4

## Setup

- vLLM: Qwen/Qwen2.5-7B-Instruct-AWQ, context 9216,
  max_num_seqs 32, prefix cache on. The prompt start was unique for
  every request.
- Ollama: qwen2.5:7b-instruct-q4_K_M, context 4096, parallel 4,
  100 percent GPU.
- Output: 128 tokens per request, repeats 3, temperature 0,
  seed 42, top_p 1, penalty 1.
- Prompt: small count prompt with a unique request ID.

## Measurements, median of 3 repeats

| Engine | Conc | Wall sec | Aggregate tok/s | TTFT median sec | TTFT p95 sec | Per request tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vLLM | 1 | 3.895 | 32.9 | 0.106 | 0.106 | 32.9 |
| vLLM | 2 | 3.746 | 68.3 | 0.169 | 0.185 | 34.2 |
| vLLM | 4 | 3.757 | 136.3 | 0.319 | 0.323 | 34.1 |
| vLLM | 8 | 4.200 | 243.8 | 0.501 | 0.504 | 30.5 |
| vLLM | 16 | 5.877 | 348.5 | 0.942 | 0.945 | 21.8 |
| vLLM | 32 | 7.820 | 523.8 | 1.727 | 1.733 | 16.4 |
| Ollama | 1 | 5.211 | 24.6 | 0.099 | 0.099 | 24.6 |
| Ollama | 2 | 6.293 | 40.7 | 0.172 | 0.173 | 20.3 |
| Ollama | 4 | 8.104 | 63.2 | 0.367 | 0.368 | 15.8 |
| Ollama | 8 | 17.390 | 58.9 | 4.519 | 8.732 | 7.4 |
| Ollama | 16 | 34.349 | 59.6 | 12.501 | 25.505 | 3.7 |
| Ollama | 32 | 66.427 | 61.7 | 29.090 | 58.466 | 1.9 |

## Interpretation

vLLM wall time stayed nearly the same from concurrency 1 to 4,
showing the benefit of batching. vLLM aggregate throughput kept
rising through concurrency 32, so saturation had not yet been
reached. vLLM per-request speed fell to 16.4 tok/s at concurrency
32, so each user became slower.

Ollama aggregate throughput stayed flat after concurrency 4, clearly
showing saturation of its 4 slots. Ollama concurrency 8 ran in two
waves and concurrency 32 ran in eight waves, with queueing visible
in TTFT.

At concurrency 32, vLLM aggregate throughput was 8.5 times Ollama
aggregate throughput.

## Caveats

- Quantization differed, AWQ versus Q4_K_M, so this is not a pure
  engine comparison.
- Context length differed: vLLM 9216 and Ollama 4096.
- The prompt was small. Numbers will change with a long RAG prompt.
- The GPU was in a warm temperature band. Temperature was recorded
  for every block in the raw JSON.

## Verdict

With 1 or 2 users, both engines work and vLLM is slightly
faster. With more than 4 simultaneous users, vLLM clearly wins.
Above Ollama parallel 4, requests queue and speed does not increase.
