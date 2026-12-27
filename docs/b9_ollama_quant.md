# B9 Ollama quantization sweep: Q4_K_M vs Q5_K_M vs Q8_0

Date: 2026-12-27, Colab Tesla T4.
Experiment: b9_ollama_quant, workload rag_long_input, backend Ollama.
Status: measured, 3 quants x 2 repeats x 50 measured requests = 300/300 ok.
Git commit: 002fde1de4d48307e3db83ad4d04027c66d1aca4.
Ollama version: 0.40.26, server command `ollama serve`, endpoint
127.0.0.1:11434. Hardware: Tesla T4, 15360 MiB, driver 580.82.07,
CUDA 13.0. Pip freeze hash in every cell manifest:
bcb153b8858177d2d1c95296f2b52bc52e497fd1409cbf453d25da78e90a6a58.

## Question

Same Qwen2.5-7B-Instruct model ko Ollama par Q4_K_M, Q5_K_M aur Q8_0
quantization me chalane se decode speed, latency, VRAM aur answer quality
me kitna farak padta hai?

## Locks

- Workload: rag_long_input, prefix prompts/rag_prefix_4k.txt, item bank
  prompts/questions_rag.jsonl, template rag.
- Input har measured request me 4083-4098 tokens, har cell me total
  204382 input tokens. Item draw har cell me ek jaisa: rag-001 12,
  rag-002 13, rag-003 13, rag-004 12.
- Closed loop, concurrency 1, 5 warmup + 50 measured per cell, seed 42,
  temperature 0, max tokens / num_predict 128, num_ctx 4534.
- OLLAMA_NUM_PARALLEL 1, max loaded models 1. Har cell se pehle current
  model unload hua, phir target quant preload hua canary ke saath.
  Measured cells me --allow-shakedown use nahi hua. Dry-run mock tha aur
  shakedown headline numbers me included nahi hai.
- Arm order repeat 0: Q4 arm 0, Q5 arm 1, Q8 arm 2.
  Arm order repeat 1: Q8 arm 0, Q5 arm 1, Q4 arm 2.
- SLO version 0, rag row: TTFT max 5.0s, total max 15.0s, decode minimum
  15.0 tok/s, error rate max 0.01. Teeno quants teeno SLO numbers ke
  andar rahe aur error rate 0 raha.

Manifest gap: har cell manifest me git commit, seed, warmup, model id,
model revision, repeat index aur arm order index captured hai, lekin
engine_config empty hai. Isliye num_ctx, concurrency, Ollama version aur
VRAM-after operator ledger se record hai, manifest se auto-captured nahi.
dataset_hash aur tokenizer_revision bhi null hai.

## Models

| Quant | Model id | Size bytes | Digest | VRAM after run |
|---|---|---:|---|---:|
| Q4_K_M | qwen2.5:7b-instruct-q4_K_M | 4683087332 | 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e | 4839 MiB |
| Q5_K_M | qwen2.5:7b-instruct-q5_K_M | 5444845028 | a1040ddd2b499d1e4bbf451ec0e8720216e2585d985921a967a1d23d29a5e6ba | 5499 MiB |
| Q8_0 | qwen2.5:7b-instruct-q8_0 | 8098538978 | 2d9500c948416525a044cc51a47a1ef93deb045aebf2f61e8d6b3ac3a3cf2290 | 7833 MiB |

Har preload me ollama ps ne 100% GPU aur context 4534 dikhaya.

## Per-cell measurements

| Cell | OK | TTFT p50 | TTFT p95 | Service p50 | Service p95 | Decode TPS p50 | Aggregate TPS | RPS | Out tokens | Contains |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Q4 repeat 0 | 50/50 | 0.102s | 0.156s | 0.537s | 0.804s | 25.327 | 22.143 | 1.794 | 617 | 50/50 |
| Q5 repeat 0 | 50/50 | 0.105s | 0.158s | 0.593s | 0.923s | 22.655 | 19.840 | 1.577 | 629 | 50/50 |
| Q8 repeat 0 | 50/50 | 0.111s | 0.160s | 0.677s | 0.999s | 19.723 | 17.618 | 1.430 | 616 | 50/50 |
| Q8 repeat 1 | 50/50 | 0.114s | 0.159s | 0.689s | 0.995s | 19.728 | 17.513 | 1.422 | 616 | 50/50 |
| Q5 repeat 1 | 50/50 | 0.115s | 0.153s | 0.613s | 0.912s | 22.197 | 19.599 | 1.558 | 629 | 50/50 |
| Q4 repeat 1 | 50/50 | 0.106s | 0.154s | 0.541s | 0.832s | 25.250 | 21.892 | 1.774 | 617 | 50/50 |

Repeatability tight hai. Decode TPS p50 repeat farak: Q4 25.327 vs
25.250, Q5 22.655 vs 22.197, Q8 19.723 vs 19.728.

## Aggregate, mean of 2 repeats

| Quant | Decode TPS p50 | TTFT p50 | Service p50 | Service p95 | Aggregate TPS | RPS | VRAM after | Contains |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Q4_K_M | 25.289 | 0.104s | 0.539s | 0.818s | 22.018 | 1.784 | 4839 MiB | 100/100 |
| Q5_K_M | 22.426 | 0.110s | 0.603s | 0.917s | 19.719 | 1.568 | 5499 MiB | 100/100 |
| Q8_0 | 19.725 | 0.112s | 0.683s | 0.997s | 17.566 | 1.426 | 7833 MiB | 100/100 |

Vs Q4:

- Q5_K_M: decode -11.32%, service p50 +11.92%, TTFT p50 +5.42%,
  aggregate TPS -10.44%, RPS -12.15%, VRAM +660 MiB.
- Q8_0: decode -22.00%, service p50 +26.70%, TTFT p50 +7.76%,
  aggregate TPS -20.22%, RPS -20.09%, VRAM +2994 MiB.

## Quality

Recorded quality_pass_rate har cell me 0.24 hai, matlab 12/50. Ye
exact-match scorer artifact hai. Answers full sentence me aaye, isliye
expected short answer se exact match mostly fail hua.

Contains-expected check har cell me 50/50 aur har quant me 100/100 hai.
Expected terms: rag-001 me 2011, rag-002 me dortmund, rag-003 me vectra,
rag-004 me firmware + update.

Unique outputs, dono repeats mila ke:

- Q4_K_M: "The main product line of Meridian Controls is the Vectra
  family of sensor hubs." x26, "Meridian Controls is headquartered in
  Dortmund, Germany." x26, "Firmware update in progress." x24,
  "Meridian Controls was founded in 2011." x24.
- Q5_K_M: same pehle, dusre aur chauthe answers, firmware answer
  "Firmware update is in progress." x24.
- Q8_0: "Meridian Controls' main product line is the Vectra family of
  sensor hubs." x26, headquarters answer same x26,
  "A firmware update is in progress." x24, founded answer same x24.

Is workload par quality farak sirf wording ka hai, fact ka nahi. Ye
contains check simple hai, isliye isse general quality equivalence claim
nahi banta. B16 ko raw records aur output_text chahiye honge, isliye raw
records bundle me rakhe gaye hain.

## Warmup aur TTFT caveat

Pehla warmup TTFT har cell me bada tha: Q4 r0 3.799s, Q5 r0 3.879s,
Q8 r0 3.625s, Q8 r1 3.579s, Q5 r1 3.767s, Q4 r1 3.681s. Uske baad
warmup TTFT lagbhag 0.09-0.16s ho gaya.

Prompt cache on raha, shared RAG prefix cache me raha. Isliye measured
TTFT warm-prefix TTFT hai, cold prefill TTFT nahi. TTFT farak chhota hai
kyunki bada shared prefix dobara prefill nahi ho raha tha. Decode aur
service farak hi asal quant farak hai is setup me.

Preload notes: Q8 repeat 0 preload 55.475s laga, load 36.554s aur
prompt eval 18.667s, first-compile type kharcha dikha. Q8 repeat 1
preload 31.790s, prompt eval 0.279s. Q5 repeat 1 preload 18.443s.
Q4 repeat 1 preload 18.265s.

## Verdict

Is T4, Ollama, concurrency 1, rag_long_input setup me Q4_K_M clear
winner hai: sabse fast decode, sabse kam VRAM, aur contains quality
Q5/Q8 ke barabar. Q5_K_M beech me hai lekin is workload par quality gain
nahi dikha, sirf 11.32% decode cost aur 660 MiB extra VRAM dikha.
Q8_0 sabse mehenga hai: 22.00% decode cost aur 2994 MiB extra VRAM,
bina measured quality gain ke.

Recommendation: local Ollama serving ke liye default Q4_K_M rakho jab tak
koi alag quality-sensitive workload Q5 ya Q8 ka fayda measured proof ke
saath na dikhaye.

## Limitations

- Concurrency 1 only. Parallel serving me ranking badal sakti hai.
- Ek hi workload, chaar RAG questions cycling, short outputs 7-18 tokens.
- Warm-prefix TTFT hai, cold prefill alag experiment chahiye.
- Quality check contains-expected hai, deep quality eval nahi.
- Tesla T4 only. Dusre GPU par dequant aur memory bandwidth farak
  ranking badal sakta hai.
- Ollama engine metrics export nahi karta, isliye engine_metrics_delta
  empty hai.

## Artifacts

Aggregate summary: docs/b9_ollama_quant_summary.json.
Aggregate manifest: docs/b9_ollama_quant_manifest.json.
Per-cell exports: docs/b9_q4_k_m_repeat0_summary.json,
docs/b9_q4_k_m_repeat0_manifest.json, docs/b9_q5_k_m_repeat0_summary.json,
docs/b9_q5_k_m_repeat0_manifest.json, docs/b9_q8_0_repeat0_summary.json,
docs/b9_q8_0_repeat0_manifest.json, docs/b9_q8_0_repeat1_summary.json,
docs/b9_q8_0_repeat1_manifest.json, docs/b9_q5_k_m_repeat1_summary.json,
docs/b9_q5_k_m_repeat1_manifest.json, docs/b9_q4_k_m_repeat1_summary.json,
docs/b9_q4_k_m_repeat1_manifest.json.

Raw records, warmup records, summaries aur manifests results/<run_id>/
me hain aur Colab bundle me jayenge. Unke sha256 hashes aggregate
manifest me recorded hain.
