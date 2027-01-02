# B10 Ollama Q4_K_M Warm Prompt-Cache vs vLLM AWQ Prefix-Cache-Off: rag_long_input Reuse Synthesis

Date: 2026-12-28. Hardware: Colab Tesla T4.
Repo HEAD before B10: `c77808c19a83521cf6877d34d94b1d77d508b55b`.
Status: measured reuse synthesis, not a fresh same-session run.

## Question

On `rag_long_input` at concurrency 1, what is the system-level
difference between Ollama Q4_K_M and vLLM AWQ when the Ollama shared
prefix is in warm cache and vLLM prefix caching is off?

Short answer: in this exact setup, Ollama is the clear latency
winner. Ollama Q4 mean service p50 was 0.539s vs vLLM 8.993s,
meaning vLLM service p50 was 16.68x. TTFT p50 was Ollama 0.104s vs
vLLM 8.622s (82.71x). vLLM decode TPS p50 was +17.66% faster, but
prefill/TTFT was large enough to reverse the total result.

## Decision log

- A fresh Colab run was not repeated because B9 Q4 and B18 baseline
  were already measured on the same workload, same item draw, exact
  input tokens, and exact output tokens.
- Q4_K_M was chosen for the Ollama arm because Q4 was the B9
  speed/VRAM winner and is the closest approx 4-bit comparison to
  vLLM AWQ.
- Both Ollama Q4 repeats were used. The headline Ollama value is
  the mean of 2 repeats, with per-repeat rows also below.
- The vLLM arm is the B18 baseline control; speculative arms were
  not used in B10.
- Per-arm JSON files were not duplicated because these are not
  fresh B10 runs. Source file sha256 values are locked in the
  manifest.
- SLO version 0 was kept unchanged. No SLO revision happened before
  B10.

## Source arms

| Arm | Source | Date UTC | Warmup | Arm order | Measured |
|---|---|---|---:|---:|---:|
| Ollama Q4 repeat 0 | `b9_q4_k_m_repeat0` | 2026-12-27T17:31:22.595451+00:00 | 5 | 0 | 50 |
| Ollama Q4 repeat 1 | `b9_q4_k_m_repeat1` | 2026-12-27T17:41:29.399165+00:00 | 5 | 2 | 50 |
| vLLM AWQ baseline | `b18_baseline_vllm` | 2026-12-28T09:41:06.130689+00:00 | 10 | 2 | 50 |

## Common locks

- Workload: `rag_long_input`, prefix `prompts/rag_prefix_4k.txt`, item bank `prompts/questions_rag.jsonl`, template `rag`
- Closed loop, client concurrency 1, 50 measured per source arm, seed 42, temperature 0.0, max tokens 128
- Item draw per 50: rag-001 12, rag-002 13, rag-003 13, rag-004 12
- GPU: Tesla T4 15360 MiB, driver 580.82.07, CUDA 13.0, Google Colab
- RAG SLO v0: TTFT max 5s, total max 15s, decode min 15 tok/s, error rate max 0.01

## Different locks

| Setting | Ollama Q4_K_M | vLLM AWQ |
|---|---|---|
| Version | 0.40.26 | 0.36.0 from server log |
| Model | `qwen2.5:7b-instruct-q4_K_M` | `Qwen/Qwen2.5-7B-Instruct-AWQ` |
| Quantization | Q4_K_M | AWQ, float16 |
| Cache | Prompt cache on, shared prefix warm | Prefix caching off |
| Context | `num_ctx=4534` | `max_model_len=4608` |
| Parallelism | `OLLAMA_NUM_PARALLEL=1` | `max_num_seqs=16`, client concurrency 1 |
| Prefill setting | Ollama native `/api/generate`, raw true | Chunked prefill on, `max_num_batched_tokens=2048` |
| Memory record | VRAM after run 4839 MiB | GPU util 0.90, KV cache 133120 tokens |

## Token and EOS parity

| Check | Ollama Q4 per repeat | vLLM baseline | Difference |
|---|---:|---:|---:|
| Input tokens total | 204382 | 204382 | 0 |
| Output tokens total | 617 | 617 | 0 |
| Quality exact pass | 12/50 | 12/50 | 0 |
| Contains expected | 50/50 per repeat | 50/50 | 0 |

The unique output-text set was identical on both sides.
Item-output pairs were also identical.
Finish reason is not in the exported summaries/manifests, so no
identical token stream claim was made. EOS parity was assessed from
exact output token total, quality result, and output-text set.

## Results

| Arm | n ok | TTFT p50/p95 s | Service p50/p95 s | Decode p50 s | Decode TPS p50 | Aggregate TPS | RPS | Goodput |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ollama Q4 repeat 0 | 50/50 | 0.102 / 0.156 | 0.537 / 0.804 | 0.421 | 25.33 | 22.14 | 1.794 | 1.0 |
| Ollama Q4 repeat 1 | 50/50 | 0.106 / 0.154 | 0.541 / 0.832 | 0.435 | 25.25 | 21.89 | 1.774 | 1.0 |
| Ollama Q4 mean | 100/100 | 0.104 / 0.155 | 0.539 / 0.818 | 0.428 | 25.29 | 22.02 | 1.784 | 1.0 |
| vLLM AWQ baseline | 50/50 | 8.622 / 8.679 | 8.993 / 9.204 | 0.372 | 29.75 | 1.37 | 0.111 | 0.0 |

## Comparison

- TTFT p50: vLLM +8171.10% vs Ollama mean, ratio 82.71x.
- Service p50: vLLM +1568.13% vs Ollama mean, ratio 16.68x.
- Decode p50 time: vLLM -13.04% vs Ollama mean.
- Decode TPS p50: vLLM +17.66% vs Ollama mean.
- Aggregate TPS: Ollama +1506.70% vs vLLM, ratio 16.07x.
- RPS ratio Ollama/vLLM: 16.07x.
- Goodput was Ollama 1.0 and vLLM 0.0. vLLM total and decode were
  inside the SLO, but TTFT p50 8.622s was above the RAG TTFT SLO
  of 5s.

## Verdict

In this exact T4 setup, where the shared RAG prefix repeats again
and again, concurrency is 1, output is short, and Ollama prompt
cache is warm, **Ollama Q4_K_M is the default choice**.
vLLM AWQ is faster in the decode phase, but the prefix-cache-off
prefill path dominates total latency. Choosing vLLM by looking at
decode TPS would therefore be the wrong decision on this workload.
This verdict does not apply to cold unique prompts, high
concurrency, prefix-cache-on vLLM, or a different batched-token
setting. Those cases need a separate decision with the measured
B5, B8, and B12 results.

## Caveats

- This is not a fresh same-session B10 run. The Ollama arm was
  reused from the two measured B9 Q4_K_M repeats and the vLLM arm
  from the measured B18 baseline arm.
- The title caveat is the actual comparison: Ollama prompt cache
  was on and the shared RAG prefix was warm, while vLLM prefix
  caching was off. Do not treat the TTFT and service difference as
  a universal engine ranking.
- Ollama measured TTFT is warm-prefix TTFT. Q4 first warmup TTFT
  was 3.799s in repeat 0 and 3.681s in repeat 1; measured p50 was
  about 0.104s.
- Sessions and dates differ: Ollama 2026-12-27, vLLM 2026-12-28.
  Both used Colab Tesla T4 with the same driver and CUDA, but pip
  freeze hash and git commit differ.
- Warmup differs: Ollama 5 per repeat, vLLM 10. Arm order also
  differs: Ollama Q4 arm 0 and 2, vLLM baseline arm 2.
- Quantization format is not identical: Ollama Q4_K_M vs vLLM AWQ.
  Both are approx 4-bit class, but kernel and dequant paths differ.
- Context setting differs: Ollama num_ctx 4534, vLLM max_model_len
    4608. Input token total was still exactly the same at 204382 per
  50.
- vLLM max_num_batched_tokens was 2048 with chunked prefill on.
  B12 covers the batched-token effect separately; the B10 verdict
  is for this exact setting.
- Concurrency is only 1. The verdict can change under parallel
  serving, queueing, and saturation; B5/B6/B11 cover that scope.
- The workload cycles only 4 RAG items and outputs are short,
  averaging 12.34 tokens per request. The result can differ on a
  decode-heavy or cold unique-prompt workload.
- The quality exact-match checker is strict: 12/50 passed on both
  sides. Contains check and output-text identity are the more
  useful parity signals, but this is not a deep quality eval.
- Finish reason is not in the exported summaries/manifests. EOS
  parity was assessed from exact output tokens, quality, and
  output-text set; no identical token stream claim was made.
- VRAM numbers are not directly comparable: Ollama VRAM after run
  was recorded as 4839 MiB, while vLLM gpu_memory_utilization 0.90
  and KV cache 133120 tokens were recorded.
- Manifest engine_config is empty in both source arms. Engine
  settings were locked from B9/B18 docs, config, server command,
  and server log ledger.
- SLO version 0 is unchanged. No SLO revision was made before B10.

## Source files

| File | SHA256 |
|---|---|
| `configs/experiments/b10_system_comparison.yaml` | `8b6f8b8593aa9c4fe5936fcc6b92f88a7b3cff108a99063b2735f7747d2d1a32` |
| `docs/b9_ollama_quant.md` | `aa4ece5538ae69605e75dc3185e7e0d9048a493bb6cff73819b220dd45848400` |
| `docs/b9_q4_k_m_repeat0_summary.json` | `5e85f2f9e9e18dd953b9b2b237d23b6a3cb87d7fc8270e4569a1a8f58aee6703` |
| `docs/b9_q4_k_m_repeat0_manifest.json` | `ed039e83c6e976a2c83f0d0f5a32962f46106638918ef7701f822d0b436fafa8` |
| `docs/b9_q4_k_m_repeat1_summary.json` | `18adaa1d28384c76bcdf6160b7e4701279c102140f7ccbc0269b4fd8b72033df` |
| `docs/b9_q4_k_m_repeat1_manifest.json` | `a966cc7592f388f32a51d3cb4985d80903fa0d35d5796f95e044537ae032ffe5` |
| `docs/b16_lite_quality.md` | `5c9a4ccf48ba30bd0135dac975543f2892d1c3175a9c9cb891226fdfbe3ca419` |
| `docs/b16_lite_quality_summary.json` | `4380ab26455ccee7e99eb59639b1adcde410ecd7ea8a5e3e46e03bcd7642cfe7` |
| `docs/b16_lite_quality_manifest.json` | `7b28ae3c955f8c0f185746a8819c24793256e863438dad87a7775cc8e1962286` |
| `docs/b18_speculative_ngram.md` | `d4b37cb2490ef284d978fd55c99c31008fe9777093a6d6ca8ce13744d9b730b5` |
| `docs/b18_speculative_ngram_summary.json` | `34963ad09372308e4ea4c3ea17444f67eff00233cd8f06ae42474a1d778f5445` |
| `docs/b18_speculative_ngram_manifest.json` | `78dcce88179296261050ff063b71cdce6a2431f431654b917b47198f4e04e78d` |
| `docs/b18_baseline_vllm_summary.json` | `03ad80adff546024177cdb215157c90017aa0107eb1a22f8932e01816e343083` |
| `docs/b18_baseline_vllm_manifest.json` | `b1e8d67954a5dc6786323c3cca1d46a23003b9e163be34ce6301477a4f5fddee` |

## Server commands

Ollama:
```text
OLLAMA_NUM_PARALLEL=1 ollama serve
# per-request: raw=true, stream=true, num_ctx=4534, num_predict=128
```

vLLM:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000
```
