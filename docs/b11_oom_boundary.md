# B11 OOM boundary: gpu_memory_utilization x max_num_seqs

Date: 2026-12-28. Backend: vLLM on a Colab 【entity-Tesla¦canonical_name=Tesla】 T4.
Repo HEAD before B11: `b3a56cd5baf104ad226ae33c869dead96a4bac53`.

## Question

`gpu_memory_utilization` 0.85, 0.92, 0.96 aur `max_num_seqs` 16, 32, 64 ke 9-arm grid me OOM boundary kahan aati hai?

Short answer: is grid me OOM aaya hi nahi. Pehle 120s client timeout boundary aa gayi.
Total 450 measured requests me 133 ok, 317 timeout, 0 error. Warmup 90/90 ok.

## Decision log

- Arm 0 me 15 ok aur 35 timeout aaye.
- Teen options soche gaye: config same rakho, timeout badhao, ya concurrency ghatao.
- Option 1 chuna gaya: config same, koi deviation nahi.
- Reason: inconvenient result dekh kar protocol nahi badalna. Timeout before OOM bhi measured boundary hai.
- Har 3 arms ke baad bundle download hua. 【entity-GitHub¦canonical_name=GitHub】 push sirf end me complete proof ke saath.
- Operator ledger ki total line me 132 ok / 318 timeout galat likha tha. Records aur summaries se corrected total 133 ok / 317 timeout hai.

## Locks

- Model: `Qwen/Qwen2.5-7B-Instruct-AWQ` revision `b25037543e9394b818fdfca67ab2a00ecc7dd641`
- Backend: vLLM 0.36.0, har arm ke liye fresh server
- GPU: 【entity-Tesla¦canonical_name=Tesla】 T4 15360 MiB, driver 580.82.07, CUDA 13.0, Google Colab
- Torch ledger-recorded: 2.14.0+cu130
- Fresh Colab pip freeze sha256 ledger-recorded: `c8ab914246bbda367666a253b3f3ad515a3a8896d66e58ba33edab42933f4aae`
- Manifest pip_freeze_hash: `bbc817026656afb230f36fa3109ff35caeb4deaaf222754e759ecc450e59aff5`
- Workload: `rag_long_input`, closed loop, client concurrency 16
- Per arm: 50 measured, 10 warmup, timeout 120s, seed 42, repeat 0, temperature 0.0, max_tokens 128
- Engine: float16, AWQ, chunked prefill on, prefix caching off
- `max_model_len=4608`, `max_num_batched_tokens=2048`, endpoint `http://127.0.0.1:8000`
- Grid order safe to risky: 0.85 group, phir 0.92, phir 0.96; har group me seq 16, 32, 64
- Workload item bank: `prompts/questions_rag.jsonl`; prefix: `prompts/rag_prefix_4k.txt`; input target 4150 tokens
- RAG SLO snapshot: TTFT max 5s, total max 15s, decode min 15 tok/s, error rate max 0.01

## Method har arm me

1. Manifest me recorded exact command se fresh vLLM server start kiya.
2. Health aur models endpoint poll karke ready time record kiya.
3. Server log se available KV memory, KV tokens, maximum concurrency aur engine init time record kiya.
4. `serveverdict smoke` chalaya. Har arm me smoke pass hua.
5. Fixed settings ke saath measured run chalaya.
6. Server kill karke `nvidia-smi` se GPU memory 0 MiB verify ki.
7. Har arm ke manifest, records, warmup records, summaries aur server log bundle me rakhe.

## Startup results

| Arm | GPU util | Max seqs | Ready s | Available KV GiB | KV tokens | Max concurrency | Init engine s | Model load s | Smoke | GPU after |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0.85 | 16 | 180.3 | 5.99 | 110592 | 24.00x | 58.22 | 57.04 | pass | 0 MiB, 73C |
| 1 | 0.85 | 32 | 120.0 | 5.96 | 109568 | 23.78x | 58.08 | 20.89 | pass | 0 MiB, 72C |
| 2 | 0.85 | 64 | 115.0 | 5.95 | 108544 | 23.56x | 58.37 | 14.51 | pass | 0 MiB, 73C |
| 3 | 0.92 | 16 | 100.0 | 7.79 | 138240 | 30.00x | 34.24 | 20.85 | pass | 0 MiB, 73C |
| 4 | 0.92 | 32 | 95.0 | 7.77 | 137216 | 29.78x | 36.69 | 17.57 | pass | 0 MiB, 72C |
| 5 | 0.92 | 64 | 100.0 | 7.53 | 136192 | 29.56x | 36.94 | 20.74 | pass | 0 MiB, 73C |
| 6 | 0.96 | 16 | 90.0 | 8.37 | 138240 | 30.00x | 36.01 | 14.19 | pass | 0 MiB, 72C |
| 7 | 0.96 | 32 | 100.0 | 8.35 | 137216 | 29.78x | 34.83 | 22.28 | pass | 0 MiB, 72C |
| 8 | 0.96 | 64 | 95.0 | 8.11 | 136192 | 29.56x | 38.01 | 16.92 | pass | 0 MiB, 72C |

Arm 0 ready time me is Colab runtime ka first model download included hai. Model loading har arm me 5.28 GiB record hua.

## Measured results

| Arm | GPU util | Max seqs | Ledger run s | Ok | Timeout | TTFT p50/p95 s | Service p50/p95 s | Decode TPS p50 | Aggregate TPS | Quality | Goodput | Input tokens ok | Output tokens ok |
|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|---:|---:|---:|
| 0 | 0.85 | 16 | 481.8 | 15 | 35 | 69.265 / 89.442 | 97.770 / 116.164 | 0.232 | 0.430 | 6/15 | 0.0 | 61347 | 166 |
| 1 | 0.85 | 32 | 482.4 | 16 | 34 | 69.062 / 90.939 | 94.907 / 116.774 | 0.232 | 0.448 | 7/16 | 0.0 | 65445 | 173 |
| 2 | 0.85 | 64 | 482.1 | 14 | 36 | 64.838 / 87.267 | 89.978 / 115.024 | 0.232 | 0.406 | 5/14 | 0.0 | 57249 | 157 |
| 3 | 0.92 | 16 | 480.8 | 14 | 36 | 66.309 / 90.756 | 99.404 / 115.109 | 0.232 | 0.398 | 5/14 | 0.0 | 57245 | 154 |
| 4 | 0.92 | 32 | 481.2 | 14 | 36 | 70.612 / 89.403 | 94.176 / 115.283 | 0.232 | 0.383 | 6/14 | 0.0 | 57260 | 148 |
| 5 | 0.92 | 64 | 481.0 | 16 | 34 | 67.543 / 92.756 | 95.285 / 118.665 | 0.232 | 0.432 | 8/16 | 0.0 | 65460 | 167 |
| 6 | 0.96 | 16 | 481.3 | 15 | 35 | 63.301 / 92.887 | 95.187 / 118.809 | 0.232 | 0.414 | 7/15 | 0.0 | 61362 | 160 |
| 7 | 0.96 | 32 | 481.6 | 14 | 36 | 71.906 / 84.231 | 92.275 / 111.869 | 0.232 | 0.383 | 6/14 | 0.0 | 57260 | 148 |
| 8 | 0.96 | 64 | 481.1 | 15 | 35 | 69.314 / 89.395 | 97.830 / 115.397 | 0.232 | 0.412 | 6/15 | 0.0 | 61343 | 159 |

Latency percentiles sirf completed requests par hain. Input aur output token totals bhi sirf completed requests ke hain.

## Server log metrics

| Arm | Prompt TPS median/max | Generation TPS median | KV usage peak % | Running max | Waiting max | OOM/traceback/preempt/abort counts |
|---:|---|---:|---:|---:|---:|---|
| 0 | 408.7 / 818.4 | 1.00 | 29.9 | 9 | 14 | 0/0/0/0 |
| 1 | 408.7 / 818.5 | 1.00 | 28.2 | 8 | 15 | 0/0/0/0 |
| 2 | 408.7 / 818.0 | 0.95 | 30.5 | 9 | 15 | 0/0/0/0 |
| 3 | 408.7 / 818.1 | 1.00 | 22.4 | 8 | 15 | 0/0/0/0 |
| 4 | 408.7 / 818.0 | 0.90 | 21.0 | 8 | 15 | 0/0/0/0 |
| 5 | 408.6 / 818.5 | 0.90 | 24.2 | 8 | 14 | 0/0/0/0 |
| 6 | 408.7 / 818.0 | 0.90 | 22.4 | 8 | 14 | 0/0/0/0 |
| 7 | 408.7 / 818.1 | 1.00 | 21.1 | 8 | 15 | 0/0/0/0 |
| 8 | 408.6 / 818.5 | 1.00 | 21.3 | 8 | 14 | 0/0/0/0 |

## Records breakdown

- Timeout 317 me se 236 ko first token mila, 81 ko nahi mila.
- Har arm me exactly 9 timeouts ko first token nahi mila.
- Send wave 0 (send time 0-120s): 94 ok, 116 timeout.
- Send wave 1 (send time 120-240s): 21 ok, 127 timeout.
- Send wave 2 (send time 240-360s): 18 ok, 74 timeout.
- Ok records input tokens: 4083-4098, `token_source=engine_api`.
- Timeout records input field: 3266-3279, `token_source=tokenizer_fallback`. Code ye `len(prompt.split())` se word count hai, real tokenizer count nahi.

| Item | n | Ok | Timeout | Quality pass |
|---|---:|---:|---:|---:|
| rag-001 | 108 | 16 | 92 | 0 |
| rag-002 | 117 | 38 | 79 | 0 |
| rag-003 | 117 | 23 | 94 | 0 |
| rag-004 | 108 | 56 | 52 | 56 |

## Quality

Quality 56/133 completed requests pass. Saare pass `rag-004` ke `required_terms` checks hain.
Baaki 77 completed requests `exact_match` fail hain. Unme se 77/77 normalized candidates ke andar expected answer substring ke roop me maujud hai, lekin answer full sentence me hai. Ye checker strictness hai.

## Interpretation

- Highest tested setting 0.96 par bhi server start hua, smoke pass hua, OOM nahi aaya. OOM boundary is grid ke bahar hai ya is workload shape me timeout se pehle reach nahi hoti.
- KV tokens seq 16 par 0.85 me 110592, 0.92 me 138240, 0.96 me bhi 138240 rahe. 0.85 se 0.92 tak har seq value par +27648 tokens, 0.92 se 0.96 tak flat.
- Har group ke andar max_num_seqs 16 se 32 aur 32 se 64 jaane par KV tokens exactly 1024 kam hue. Reason yahan assume nahi kiya gaya.
- Group completion: 0.85 me 45/150 ok, 0.92 me 44/150, 0.96 me 44/150. Zyada KV capacity se completion nahi badha.
- KV usage peak sabse zyada 30.5% raha. Logged running requests max 9 aur waiting max 15 rahe.
- Prompt throughput median har arm me 408.6-408.7 tok/s raha. Evidence KV capacity ke bajaye queueing aur long-prompt prefill throughput boundary ki taraf ishara karta hai.
- Goodput har arm me 0.0 hai kyunki completed requests bhi RAG SLO ke TTFT 5s, total 15s aur decode 15 tok/s thresholds se bahut peeche rahe.

## Caveats

- No OOM boundary was reached. The observed boundary was the 120s client timeout.
- Latency percentiles are over completed requests only; timeout records are excluded.
- Client concurrency was 16 and logged running requests never exceeded 9, so max_num_seqs 32 and 64 did not bind.
- One repeat per arm; small ok-count differences between arms are not ranked.
- Timeout input_tokens are tokenizer_fallback word counts from len(prompt.split()), not engine token counts.
- Summary input and output token totals count completed requests only.
- Quality denominator is completed requests. Exact-match failures contain the expected answer inside a full sentence.
- Manifest engine_config is empty; grid values are recorded in server_command and the experiment config.
- Raw records and server logs are preserved in the three source bundles, not committed to 【entity-GitHub¦canonical_name=GitHub】.
- The operator ledger total line said 132 ok and 318 timeout; records and summaries prove 133 ok and 317 timeout.
- Smoke pass hua, lekin smoke output me prefix-cache behavior par `TODO_VERIFY_DAY1` note aata raha.
- Available KV GiB seq 64 par 0.92 aur 0.96 groups me seq 32 se 0.24 GiB kam record hua, jabki KV tokens sirf 1024 kam hue. Reason assume nahi kiya gaya.
- Engine init 0.85 group me lagbhag 58s aur baad ke groups me 34-38s raha. Reason assume nahi kiya gaya.

## Artifacts

Source bundles laptop Downloads me rakhe hain. Raw records aur server logs GitHub par commit nahi hue.

| Bundle | Bytes | Files | SHA256 |
|---|---:|---:|---|
| b11_bundle_g085.zip | 57848 | 16 | `8c65f2d6f4c7b5a32c3ad3a1b005f5c73af618d57e1f17b6606a58a74c99096e` |
| b11_bundle_g092.zip | 57749 | 16 | `4b9df47809b35cbf647968837ab646489f21aa159b01cad8aeb1c98d31ecae3e` |
| b11_bundle_g096.zip | 58222 | 16 | `2a96fa797b7d344096af78a2223ca80607f84b7482a857374041670f4f4e551d` |

Generated proof files:

- `docs/b11_oom_boundary.md`
- `docs/b11_oom_boundary_summary.json`
- `docs/b11_oom_boundary_manifest.json`
- `docs/b11_g085_s16_vllm_summary.json`
- `docs/b11_g085_s16_vllm_manifest.json`
- `docs/b11_g085_s32_vllm_summary.json`
- `docs/b11_g085_s32_vllm_manifest.json`
- `docs/b11_g085_s64_vllm_summary.json`
- `docs/b11_g085_s64_vllm_manifest.json`
- `docs/b11_g092_s16_vllm_summary.json`
- `docs/b11_g092_s16_vllm_manifest.json`
- `docs/b11_g092_s32_vllm_summary.json`
- `docs/b11_g092_s32_vllm_manifest.json`
- `docs/b11_g092_s64_vllm_summary.json`
- `docs/b11_g092_s64_vllm_manifest.json`
- `docs/b11_g096_s16_vllm_summary.json`
- `docs/b11_g096_s16_vllm_manifest.json`
- `docs/b11_g096_s32_vllm_summary.json`
- `docs/b11_g096_s32_vllm_manifest.json`
- `docs/b11_g096_s64_vllm_summary.json`
- `docs/b11_g096_s64_vllm_manifest.json`

Generated files aur source arm files ke SHA256 aggregate manifest me hain. Aggregate manifest apna khud ka hash include nahi karta.

## Exact server commands

Arm 0:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16 --gpu-memory-utilization 0.85 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 1:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 32 --gpu-memory-utilization 0.85 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 2:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 64 --gpu-memory-utilization 0.85 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 3:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16 --gpu-memory-utilization 0.92 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 4:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 32 --gpu-memory-utilization 0.92 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 5:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 64 --gpu-memory-utilization 0.92 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 6:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16 --gpu-memory-utilization 0.96 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 7:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 32 --gpu-memory-utilization 0.96 --seed 42 --host 127.0.0.1 --port 8000
```

Arm 8:
```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 64 --gpu-memory-utilization 0.96 --seed 42 --host 127.0.0.1 --port 8000
```
