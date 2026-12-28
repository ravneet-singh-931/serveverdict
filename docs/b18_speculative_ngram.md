# B18 n-gram speculative decoding: lookup 3 vs 5 vs baseline

Date: 2026-12-28. Backend: vLLM on a Colab Tesla T4.
Repo HEAD before B18: `863ea55f3357a8b9b53eb56494214662794395ca`.

## Question

`rag_long_input` par n-gram speculative decoding, prompt lookup 3 aur 5, baseline se speedup deta hai kya?

Short answer: lookup 3 decode fast karta hai lekin total sirf thoda better hai, kyunki workload prefill-heavy hai.
Lookup 3 service p50 8.899s vs baseline 8.993s (-1.04%), decode p50 -31.22%.
Lookup 5 service p50 9.017s (+0.27% vs baseline), decode p50 +9.57%. Teeno arms 50/50 ok, output_text identical.

## Decision log

- Config me sirf lookup 3 aur 5 the. Speedup claim ke liye baseline control arm add kiya gaya.
- Arm order lookup3, lookup5, baseline rakha gaya. Baseline last chala, ye caveat hai.
- Dono speculative arms me `num_speculative_tokens=5` fixed tha. Sirf prompt lookup window badla: 3 vs 5.
- `prompt_lookup_min` ko `prompt_lookup_max` ke barabar set kiya gaya, taaki window exact rahe.
- Har arm ke baad bundle download hua. 【entity-GitHub¦canonical_name=GitHub】 push sirf end me complete proof ke saath.
- Result dekh kar protocol change nahi kiya gaya. Lookup 5 slower aaya, waisa hi record hai.

## Locks

- Model: `Qwen/Qwen2.5-7B-Instruct-AWQ` revision `b25037543e9394b818fdfca67ab2a00ecc7dd641`
- Backend: vLLM 0.36.0 server log se, har arm ke liye fresh server
- GPU: Tesla T4 15360 MiB, driver 580.82.07, CUDA 13.0, Google Colab
- Manifest pip_freeze_hash: `2c92b985badf97608efe56302601927a820c0bdf1094b956a1cfc48010ea0122`
- Workload: `rag_long_input`, closed loop, client concurrency 1
- Per arm: 50 measured, 10 warmup, timeout 120s, seed 42, repeat 0, temperature 0.0, max_tokens 128
- Engine: float16, AWQ, chunked prefill on, prefix caching off
- `max_model_len=4608`, `max_num_batched_tokens=2048`, `max_num_seqs=16`, `gpu_memory_utilization=0.90`, endpoint `http://127.0.0.1:8000`
- Workload item bank: `prompts/questions_rag.jsonl`; prefix: `prompts/rag_prefix_4k.txt`; input target 4150 tokens
- RAG SLO snapshot: TTFT max 5s, total max 15s, decode min 15 tok/s, error rate max 0.01
- Manifest `engine_config` empty hai. Speculative settings server command aur server log se verify hue.

## Method har arm me

1. Exact server command se fresh vLLM server start kiya.
2. Health poll karke ready verify kiya aur smoke gates chalaye. Har arm me smoke pass hua.
3. Metrics before snapshot liya, phir 10 warmup aur 50 measured requests chalaye.
4. Metrics after snapshot liya. Isliye speculative delta warmup plus measured hai, smoke excluded hai.
5. Server band karke GPU memory 0 MiB verify ki aur bundle zip download kiya.
6. Laptop par zip size aur sha256 verify karke records, summaries, manifests, logs aur metrics audit kiye.

## Results

| Arm | n ok | TTFT p50/p95 s | Service p50/p95 s | Decode p50/p95 s | Decode TPS p50 | Aggregate TPS | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 50/50 | 8.622 / 8.679 | 8.993 / 9.204 | 0.372 / 0.566 | 29.75 | 1.370 | 12/50 |
| lookup3 | 50/50 | 8.630 / 8.690 | 8.899 / 9.147 | 0.256 / 0.500 | 38.07 | 1.380 | 12/50 |
| lookup5 | 50/50 | 8.631 / 8.695 | 9.017 / 9.288 | 0.408 / 0.635 | 25.61 | 1.363 | 12/50 |

Teeno arms me input tokens total 204382, output tokens total 617, error rate 0, timeout rate 0.
Goodput 0.0 hai kyunki TTFT p50 RAG SLO 5s se upar hai.

## Baseline comparison

| Arm | TTFT p50 | Service p50 | Service p95 | Decode p50 | Decode TPS p50 | Aggregate TPS |
|---|---:|---:|---:|---:|---:|---:|
| lookup3 vs baseline | +0.10% | -1.04% | -0.62% | -31.22% | +27.96% | +0.68% |
| lookup5 vs baseline | +0.11% | +0.27% | +0.92% | +9.57% | -13.92% | -0.53% |

TTFT teeno me lagbhag same hai, kyunki speculative decoding prefill ko fast nahi karta.
Lookup 3 ka decode gain total me chhota dikhta hai kyunki service time ka bada hissa TTFT hai.
Lookup 5 me acceptance kam hai aur verification overhead decode ko slower kar deta hai.

## Speculative metrics

Scope: warmup plus measured, smoke excluded.

| Arm | Drafts | Draft tokens | Accepted | Acceptance | Accepted/draft | Accepted per position | KV cache tokens |
|---|---:|---:|---:|---:|---:|---|---:|
| lookup3 | 410 | 2050 | 274 | 13.37% | 0.668 | 122, 46, 46, 30, 30 | 119808 |
| lookup5 | 550 | 2750 | 134 | 4.87% | 0.244 | 46, 30, 30, 14, 14 | 126976 |
| baseline | 0 | 0 | 0 | - | - | - | 133120 |

Dono speculative arms me warning aayi: `max_num_scheduled_tokens is set to 2048 based on the speculative decoding settings`.

## Quality aur output identity

Teeno arms ke measured `output_text` sequence ka sha256 ek hi hai: `f3cf4740cd3d553abd4bcc853f51d1652ddb4b3d7eb09266a7509b43c1316c69`.
Matlab n-gram ne answer change nahi kiya, sirf decode speed change ki.
Quality pass har arm me 12/50 hai. Exact-match checker strict hai: sahi full-sentence answers single-token expected se fail hue.

| Count per arm | Item | Checker | Output |
|---:|---|---|---|
| 13 | rag-003 | fail | The main product line of Meridian Controls is the Vectra family of sensor hubs. |
| 13 | rag-002 | fail | Meridian Controls is headquartered in Dortmund, Germany. |
| 12 | rag-004 | pass | Firmware update in progress. |
| 12 | rag-001 | fail | Meridian Controls was founded in 2011. |

## Caveats

- Single repeat hai, CI nahi hai. Chhote total-time differences ko strong claim mat samjho.
- Arm order lookup3, lookup5, baseline tha. Baseline last chala, order effect rule out nahi hota.
- KV cache tokens arms me alag mile: lookup3 119808, lookup5 126976, baseline 133120, jabki gpu_memory_utilization teeno me 0.90 tha.
- Dono speculative arms me vLLM warning aayi: max_num_scheduled_tokens is set to 2048 based on speculative decoding settings. max_num_batched_tokens 2048 fixed rakha gaya.
- Speculative metrics delta warmup plus measured dono include karta hai. Smoke metrics_before se pehle tha, isliye smoke excluded hai.
- Manifest engine_config empty hai. Speculative settings manifest server_command aur server log se verify hue.
- Config file me sirf lookup 3/5, concurrency 1 aur n_requests 50 the. Baseline arm, num_speculative_tokens 5, prompt_lookup_min, max_num_seqs 16, gpu_memory_utilization 0.90, warmup 10, timeout 120s aur seed 42 operator locks hain. Config file change nahi ki gayi.
- Workload prefill-heavy hai: TTFT p50 lagbhag 8.63s aur output average 12.34 tokens per request. Decode-heavy workload par result alag ho sakta hai.
- Quality checker exact-match strict hai. Teeno arms ke output_text identical hain, isliye quality difference zero hai lekin pass rate sirf 0.24 hai.
- Goodput 0.0 hai kyunki RAG SLO TTFT max 5s hai aur measured TTFT p50 teeno arms me 8.62s se upar hai.
- Raw records, warmup records, server logs, run logs aur metrics bundles me hain. 【entity-GitHub¦canonical_name=GitHub】 par doc, aggregate summary/manifest aur per-arm summary/manifest exports hain.

## Source bundles

| File | Bytes | SHA256 |
|---|---:|---|
| b18_ngram_lookup3_bundle.zip | 32858 | `3de6f0c705e8b8766b28dad320956134d744df432dd050777ac0cab17085d92a` |
| b18_ngram_lookup5_bundle.zip | 32990 | `174157c7a7f3a81b70e22e135df441a2822644452d81e66871bd4f409dc1de2e` |
| b18_baseline_bundle.zip | 30493 | `53bb1373cb4bb1ccf5e90f658785874c3b7553b1cd9a38f6826c03ec4dfdcbce` |

Raw records, warmup records, server logs, run logs aur metrics in bundles me hain.
GitHub exports: ye doc, aggregate summary/manifest aur per-arm summary/manifest JSON.

## Server commands

Arm 0 (lookup3, run `b18_ngram_lookup3_vllm`, manifest timestamp `2026-12-28T09:15:34.470022+00:00`):
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000 --speculative-config '{"method":"ngram","num_speculative_tokens":5,"prompt_lookup_max":3,"prompt_lookup_min":3}'
```

Arm 1 (lookup5, run `b18_ngram_lookup5_vllm`, manifest timestamp `2026-12-28T09:27:54.311746+00:00`):
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000 --speculative-config '{"method":"ngram","num_speculative_tokens":5,"prompt_lookup_max":5,"prompt_lookup_min":5}'
```

Arm 2 (baseline, run `b18_baseline_vllm`, manifest timestamp `2026-12-28T09:41:06.130689+00:00`):
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000
```
