# B10 Ollama Q4_K_M warm prompt-cache vs vLLM AWQ prefix-cache-off: rag_long_input reuse synthesis

Date: 2026-12-28. Hardware: Colab Tesla T4.
Repo HEAD before B10: `c77808c19a83521cf6877d34d94b1d77d508b55b`.
Status: measured reuse synthesis, fresh same-session run nahi.

## Question

`rag_long_input`, concurrency 1 par Ollama Q4_K_M aur vLLM AWQ me system-level farak kya hai, jab Ollama shared prefix warm cache me hai aur vLLM prefix caching off hai?

Short answer: is exact setup me Ollama clear latency winner hai.
Ollama Q4 mean service p50 0.539s vs vLLM 8.993s, matlab vLLM service p50 16.68x hai.
TTFT p50 Ollama 0.104s vs vLLM 8.622s (82.71x).
vLLM decode TPS p50 +17.66% faster hai, lekin prefill/TTFT itna bada hai ki total result ulta ho jata hai.

## Decision log

- Fresh Colab run repeat nahi kiya gaya, kyunki B9 Q4 aur B18 baseline same workload, same item draw, exact input tokens aur exact output tokens par already measured the.
- Ollama arm ke liye Q4_K_M chuna gaya, kyunki B9 me Q4 speed/VRAM winner tha aur ye vLLM AWQ ke sabse close approx 4-bit comparison hai.
- Ollama ke dono Q4 repeats use hue. Headline Ollama value mean of 2 repeats hai, per-repeat rows bhi neeche hain.
- vLLM arm B18 baseline control hai, speculative arms B10 me use nahi hue.
- Per-arm JSON duplicate nahi kiye gaye, kyunki ye fresh B10 runs nahi hain. Source files ke sha256 manifest me lock hain.
- SLO version 0 unchanged rakha gaya. B10 se pehle koi SLO revision nahi hui.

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
| Version | 0.40.26 | 0.36.0 server log se |
| Model | `qwen2.5:7b-instruct-q4_K_M` | `Qwen/Qwen2.5-7B-Instruct-AWQ` |
| Quantization | Q4_K_M | AWQ, float16 |
| Cache | Prompt cache on, shared prefix warm | Prefix caching off |
| Context | `num_ctx=4534` | `max_model_len=4608` |
| Parallelism | `OLLAMA_NUM_PARALLEL=1` | `max_num_seqs=16`, client concurrency 1 |
| Prefill setting | Ollama native `/api/generate`, raw true | Chunked prefill on, `max_num_batched_tokens=2048` |
| Memory record | VRAM after run 4839 MiB | GPU util 0.90, KV cache 133120 tokens |

## Token aur EOS parity

| Check | Ollama Q4 per repeat | vLLM baseline | Difference |
|---|---:|---:|---:|
| Input tokens total | 204382 | 204382 | 0 |
| Output tokens total | 617 | 617 | 0 |
| Quality exact pass | 12/50 | 12/50 | 0 |
| Contains expected | 50/50 per repeat | 50/50 | 0 |

Unique output-text set dono taraf identical hai.
Item-output pairs bhi identical hain.
Finish reason exported summaries/manifests me nahi hai, isliye identical token stream claim nahi kiya gaya. EOS parity exact output token total, quality result aur output-text set se assess hui hai.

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
- Goodput Ollama 1.0, vLLM 0.0. vLLM total aur decode SLO ke andar hai, lekin TTFT p50 8.622s RAG TTFT SLO 5s se upar hai.

## Verdict

Is exact T4 setup me, jahan shared RAG prefix baar baar repeat hota hai, concurrency 1 hai, output short hai aur Ollama prompt cache warm hai, **Ollama Q4_K_M default choice hai**.
vLLM AWQ decode phase me faster hai, lekin prefix-cache-off prefill path total latency ko dominate karta hai. Isliye decode TPS dekh kar vLLM choose karna is workload par galat decision hoga.
Ye verdict cold unique prompts, high concurrency, prefix-cache-on vLLM, ya alag batched-token setting par apply nahi hota. Un cases me B5, B8 aur B12 ke measured results ke saath alag decision lena hoga.

## Caveats

- Ye fresh same-session B10 run nahi hai. Ollama arm B9 Q4_K_M ke do measured repeats se aur vLLM arm B18 baseline measured arm se reuse hua hai.
- Title caveat asal comparison hai: Ollama prompt cache on aur shared RAG prefix warm tha, vLLM prefix caching off tha. Isliye TTFT aur service farak ko universal engine ranking mat samjho.
- Ollama measured TTFT warm-prefix TTFT hai. Q4 first warmup TTFT repeat 0 me 3.799s aur repeat 1 me 3.681s tha; measured p50 lagbhag 0.104s hai.
- Sessions aur dates alag hain: Ollama 2026-12-27, vLLM 2026-12-28. Dono Colab Tesla T4, same driver aur CUDA, lekin pip freeze hash aur git commit alag hain.
- Warmup alag hai: Ollama 5 per repeat, vLLM 10. Arm order bhi alag hai: Ollama Q4 arm 0 aur 2, vLLM baseline arm 2.
- Quantization format identical nahi hai: Ollama Q4_K_M vs vLLM AWQ. Dono approx 4-bit class hain, lekin kernel aur dequant path alag hain.
- Context setting alag hai: Ollama num_ctx 4534, vLLM max_model_len 4608. Input token total phir bhi exact same 204382 per 50 hai.
- vLLM max_num_batched_tokens 2048 aur chunked prefill on tha. B12 batched-token effect alag se cover karta hai; B10 verdict is exact setting par hai.
- Concurrency sirf 1 hai. Parallel serving, queueing aur saturation par verdict badal sakta hai; B5/B6/B11 us scope ko cover karte hain.
- Workload me sirf 4 RAG items cycle hue aur outputs short hain, average 12.34 tokens per request. Decode-heavy ya cold unique-prompt workload par result alag ho sakta hai.
- Quality exact-match checker strict hai: dono taraf 12/50 pass. Contains check aur output-text identity zyada useful parity signal hai, lekin ye deep quality eval nahi hai.
- Finish reason exported summaries/manifests me nahi hai. EOS parity exact output tokens, quality aur output-text set se assess hui hai; identical token stream claim nahi kiya gaya.
- VRAM numbers directly comparable nahi hain: Ollama VRAM after run 4839 MiB recorded hai, vLLM gpu_memory_utilization 0.90 aur KV cache 133120 tokens recorded hai.
- Manifest engine_config dono source arms me empty hai. Engine settings B9/B18 docs, config, server command aur server log ledger se lock hue hain.
- SLO version 0 unchanged hai. B10 se pehle koi SLO revision nahi ki gayi.

## Source files

| File | SHA256 |
|---|---|
| `configs/experiments/b10_system_comparison.yaml` | `8b6f8b8593aa9c4fe5936fcc6b92f88a7b3cff108a99063b2735f7747d2d1a32` |
| `docs/b9_ollama_quant.md` | `0722e6231d6f72fc4ad7351e47ea78ae0544d3f418ee0c5ca6a7c524960551b9` |
| `docs/b9_q4_k_m_repeat0_summary.json` | `5e85f2f9e9e18dd953b9b2b237d23b6a3cb87d7fc8270e4569a1a8f58aee6703` |
| `docs/b9_q4_k_m_repeat0_manifest.json` | `ed039e83c6e976a2c83f0d0f5a32962f46106638918ef7701f822d0b436fafa8` |
| `docs/b9_q4_k_m_repeat1_summary.json` | `18adaa1d28384c76bcdf6160b7e4701279c102140f7ccbc0269b4fd8b72033df` |
| `docs/b9_q4_k_m_repeat1_manifest.json` | `a966cc7592f388f32a51d3cb4985d80903fa0d35d5796f95e044537ae032ffe5` |
| `docs/b16_lite_quality.md` | `22c4a9ce014cc52861915e6d3fefb045a3b3609dad48b90cde8adbc7c9292da0` |
| `docs/b16_lite_quality_summary.json` | `4380ab26455ccee7e99eb59639b1adcde410ecd7ea8a5e3e46e03bcd7642cfe7` |
| `docs/b16_lite_quality_manifest.json` | `22725019f18c61adc77a7d8a8f73571a4a6f7bb467017abb7fafbfd70abb6943` |
| `docs/b18_speculative_ngram.md` | `2ca5ac7f39d6aeb308a633b5f3845f824e2b8e318a907c5019d68a0f1e40a2a1` |
| `docs/b18_speculative_ngram_summary.json` | `20afec57737a504b2857fe3ae53f5d79a16770e7450fc619983eec2f34ff974c` |
| `docs/b18_speculative_ngram_manifest.json` | `bd696776dc918375c5b1ee0d60cf4236edd11f90b58e9efad5108677a9f0a526` |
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
