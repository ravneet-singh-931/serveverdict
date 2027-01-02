# B11 OOM Boundary: gpu_memory_utilization x max_num_seqs

Date: 2026-12-28. Backend: vLLM on a Colab 【entity-Tesla¦canonical_name=Tesla】 T4.
Repo HEAD before B11: `b3a56cd5baf104ad226ae33c869dead96a4bac53`.

## Question

Where does the OOM boundary appear in the 9-arm grid of
`gpu_memory_utilization` 0.85, 0.92, 0.96 and `max_num_seqs` 16, 32,
64?

Short answer: OOM did not occur in this grid. The 120s client
timeout boundary arrived first. Of 450 measured requests, 133 were
ok, 317 timed out, and 0 errored. Warmup was 90/90 ok.

## Decision log

- Arm 0 produced 15 ok and 35 timeout.
- Three options were considered: keep the config the same, increase
  the timeout, or reduce concurrency.
- Option 1 was chosen: same config, no deviation.
- Reason: do not change the protocol after seeing an inconvenient
  result. Timeout before OOM is also a measured boundary.
- A bundle was downloaded after every 3 arms. GitHub push happened
  only at the end with the complete proof.
- The operator ledger total line incorrectly said 132 ok / 318
  timeout. Records and summaries give the corrected total of 133 ok
  / 317 timeout.

## Locks

- Model: `Qwen/Qwen2.5-7B-Instruct-AWQ` revision `b25037543e9394b818fdfca67ab2a00ecc7dd641`
- Backend: vLLM 0.36.0, fresh server for each arm
- GPU: 【entity-Tesla¦canonical_name=Tesla】 T4 15360 MiB, driver 580.82.07, CUDA 13.0, Google Colab
- 【entity-Torch¦canonical_name=Torch】 ledger-recorded: 2.14.0+cu130
- Fresh Colab pip freeze sha256 ledger-recorded: `c8ab914246bbda367666a253b3f3ad515a3a8896d66e58ba33edab42933f4aae`
- Manifest pip_freeze_hash: `bbc817026656afb230f36fa3109ff35caeb4deaaf222754e759ecc450e59aff5`
- Workload: `rag_long_input`, closed loop, client concurrency 16
- Per arm: 50 measured, 10 warmup, timeout 120s, seed 42, repeat 0, temperature 0.0, max_tokens 128
- Engine: float16, AWQ, chunked prefill on, prefix caching off
- `max_model_len=4608`, `max_num_batched_tokens=2048`, endpoint `http://127.0.0.1:8000`
- Grid order safe to risky: 0.85 group, then 0.92, then 0.96; seq 16, 32, 64 in each group
- Workload item bank: `prompts/questions_rag.jsonl`; prefix: `prompts/rag_prefix_4k.txt`; input target 4150 tokens
- RAG SLO snapshot: TTFT max 5s, total max 15s, decode min 15 tok/s, error rate max 0.01

## Method in each arm

1. Started a fresh vLLM server using the exact command recorded in
   the manifest.
2. Polled health and models endpoints and recorded ready time.
3. Recorded available KV memory, KV tokens, maximum concurrency,
   and engine init time from the server log.
4. Ran `serveverdict smoke`. Smoke passed in every arm.
5. Ran the measured run with fixed settings.
6. Killed the server and verified GPU memory at 0 MiB with
   `nvidia-smi`.
7. Placed each arm manifest, records, warmup records, summaries,
   and server log in the bundle.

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

Arm 0 ready time includes the first model download in this Colab
runtime. Model loading was recorded as 5.28 GiB in every arm.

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

Latency percentiles cover completed requests only. Input and
output token totals also cover completed requests only.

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

- Of 317 timeouts, 236 received a first token and 81 did not.
- Exactly 9 timeouts in each arm received no first token.
- Send wave 0 (send time 0-120s): 94 ok, 116 timeout.
- Send wave 1 (send time 120-240s): 21 ok, 127 timeout.
- Send wave 2 (send time 240-360s): 18 ok, 74 timeout.
- Ok records input tokens: 4083-4098, `token_source=engine_api`.
- Timeout records input field: 3266-3279,
  `token_source=tokenizer_fallback`. In code this is a word count
  from `len(prompt.split())`, not a real tokenizer count.

| Item | n | Ok | Timeout | Quality pass |
|---|---:|---:|---:|---:|
| rag-001 | 108 | 16 | 92 | 0 |
| rag-002 | 117 | 38 | 79 | 0 |
| rag-003 | 117 | 23 | 94 | 0 |
| rag-004 | 108 | 56 | 52 | 56 |

## Quality

Quality was 56/133 completed requests passing. All passes were
`rag-004` `required_terms` checks. The remaining 77 completed
requests failed `exact_match`. In 77/77 of those, the expected
answer was present as a substring inside the normalized candidate,
but the answer was a full sentence. This is checker strictness.

## Interpretation

- Even at the highest tested setting, 0.96, the server started,
  smoke passed, and OOM did not occur. The OOM boundary is outside
  this grid or is not reached before timeout in this workload
  shape.
- At seq 16, KV tokens were 110592 at 0.85, 138240 at 0.92, and
  also 138240 at 0.96. From 0.85 to 0.92, the increase was +27648
  tokens at every seq value; from 0.92 to 0.96, it was flat.
- Inside each group, KV tokens fell by exactly 1024 when
  max_num_seqs moved from 16 to 32 and from 32 to 64. No reason is
  assumed here.
- Group completion: 45/150 ok at 0.85, 44/150 at 0.92, and 44/150
  at 0.96. More KV capacity did not increase completion.
- KV usage peak reached at most 30.5%. Logged running requests
  reached max 9 and waiting reached max 15.
- Prompt throughput median stayed at 408.6-408.7 tok/s in every
  arm. Evidence points to queueing and long-prompt prefill
  throughput as the boundary rather than KV capacity.
- Goodput was 0.0 in every arm because even completed requests
  stayed far behind the RAG SLO thresholds of TTFT 5s, total 15s,
  and decode 15 tok/s.

## Caveats

- No OOM boundary was reached. The observed boundary was the 120s client timeout.
- Latency percentiles are over completed requests only; timeout records are excluded.
- Client concurrency was 16 and logged running requests never exceeded 9, so max_num_seqs 32 and 64 did not bind.
- One repeat per arm; small ok-count differences between arms are not ranked.
- Timeout input_tokens are tokenizer_fallback word counts from len(prompt.split()), not engine token counts.
- Summary input and output token totals count completed requests only.
- Quality denominator is completed requests. Exact-match failures contain the expected answer inside a full sentence.
- Manifest engine_config is empty; grid values are recorded in server_command and the experiment config.
- Raw records and server logs are preserved in the three source bundles, not committed to GitHub.
- The operator ledger total line said 132 ok and 318 timeout; records and summaries prove 133 ok and 317 timeout.
- Smoke passed, but the smoke output kept showing a
  `TODO_VERIFY_DAY1` note about prefix-cache behavior.
- At seq 64 in the 0.92 and 0.96 groups, available KV GiB was
  recorded 0.24 GiB lower than at seq 32, while KV tokens fell by
  only 1024. No reason is assumed.
- Engine init was about 58s in the 0.85 group and 34-38s in later
  groups. No reason is assumed.

## Artifacts

Source bundles are kept in laptop Downloads. Raw records and server
logs were not committed to GitHub.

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

SHA256 values for generated files and source arm files are in the
aggregate manifest. The aggregate manifest does not include its
own hash.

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
