# B18 N-Gram Speculative Decoding: Lookup 3 vs 5 vs Baseline

Date: 2026-12-28. Backend: vLLM on a Colab Tesla T4.
Repo HEAD before B18: `863ea55f3357a8b9b53eb56494214662794395ca`.

## Question

Does n-gram speculative decoding with prompt lookup 3 and 5 give a
speedup over baseline on `rag_long_input`?

Short answer: lookup 3 makes decode faster, but total time is only
slightly better because the workload is prefill-heavy. Lookup 3
service p50 was 8.899s vs baseline 8.993s (-1.04%), with decode p50
-31.22%. Lookup 5 service p50 was 9.017s (+0.27% vs baseline),
with decode p50 +9.57%. All three arms were 50/50 ok, with
identical output_text.

## Decision log

- The config contained only lookup 3 and 5. A baseline control arm
  was added for the speedup claim.
- Arm order was lookup3, lookup5, baseline. Baseline ran last; this
  is a caveat.
- `num_speculative_tokens=5` was fixed in both speculative arms.
  Only the prompt lookup window changed: 3 vs 5.
- `prompt_lookup_min` was set equal to `prompt_lookup_max` so the
  window stayed exact.
- A bundle was downloaded after each arm. GitHub push happened only
  at the end with the complete proof.
- The protocol was not changed after seeing the result. Lookup 5
  came out slower and is recorded as measured.

## Locks

- Model: `Qwen/Qwen2.5-7B-Instruct-AWQ` revision `b25037543e9394b818fdfca67ab2a00ecc7dd641`
- Backend: vLLM 0.36.0 from the server log, fresh server for each arm
- GPU: Tesla T4 15360 MiB, driver 580.82.07, CUDA 13.0, Google Colab
- Manifest pip_freeze_hash: `2c92b985badf97608efe56302601927a820c0bdf1094b956a1cfc48010ea0122`
- Workload: `rag_long_input`, closed loop, client concurrency 1
- Per arm: 50 measured, 10 warmup, timeout 120s, seed 42, repeat 0, temperature 0.0, max_tokens 128
- Engine: float16, AWQ, chunked prefill on, prefix caching off
- `max_model_len=4608`, `max_num_batched_tokens=2048`, `max_num_seqs=16`, `gpu_memory_utilization=0.90`, endpoint `http://127.0.0.1:8000`
- Workload item bank: `prompts/questions_rag.jsonl`; prefix: `prompts/rag_prefix_4k.txt`; input target 4150 tokens
- RAG SLO snapshot: TTFT max 5s, total max 15s, decode min 15 tok/s, error rate max 0.01
- Manifest `engine_config` is empty. Speculative settings were
  verified from the server command and server log.

## Method in each arm

1. Started a fresh vLLM server using the exact server command.
2. Polled health to verify readiness and ran smoke gates. Smoke
   passed in every arm.
3. Took a metrics-before snapshot, then ran 10 warmup and 50
   measured requests.
4. Took a metrics-after snapshot. The speculative delta therefore
   covers warmup plus measured, with smoke excluded.
5. Shut down the server, verified GPU memory at 0 MiB, and
   downloaded the bundle zip.
6. Verified zip size and sha256 on the laptop and audited records,
   summaries, manifests, logs, and metrics.

## Results

| Arm | n ok | TTFT p50/p95 s | Service p50/p95 s | Decode p50/p95 s | Decode TPS p50 | Aggregate TPS | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 50/50 | 8.622 / 8.679 | 8.993 / 9.204 | 0.372 / 0.566 | 29.75 | 1.370 | 12/50 |
| lookup3 | 50/50 | 8.630 / 8.690 | 8.899 / 9.147 | 0.256 / 0.500 | 38.07 | 1.380 | 12/50 |
| lookup5 | 50/50 | 8.631 / 8.695 | 9.017 / 9.288 | 0.408 / 0.635 | 25.61 | 1.363 | 12/50 |

In all three arms, input tokens totaled 204382, output tokens
totaled 617, error rate was 0, and timeout rate was 0. Goodput was
0.0 because TTFT p50 was above the RAG SLO of 5s.

## Baseline comparison

| Arm | TTFT p50 | Service p50 | Service p95 | Decode p50 | Decode TPS p50 | Aggregate TPS |
|---|---:|---:|---:|---:|---:|---:|
| lookup3 vs baseline | +0.10% | -1.04% | -0.62% | -31.22% | +27.96% | +0.68% |
| lookup5 vs baseline | +0.11% | +0.27% | +0.92% | +9.57% | -13.92% | -0.53% |

TTFT stayed about the same in all three because speculative
decoding does not make prefill faster. The lookup 3 decode gain
looks small in total time because a large part of service time is
TTFT. In lookup 5, acceptance was low and verification overhead
made decode slower.

## Speculative metrics

Scope: warmup plus measured, smoke excluded.

| Arm | Drafts | Draft tokens | Accepted | Acceptance | Accepted/draft | Accepted per position | KV cache tokens |
|---|---:|---:|---:|---:|---:|---|---:|
| lookup3 | 410 | 2050 | 274 | 13.37% | 0.668 | 122, 46, 46, 30, 30 | 119808 |
| lookup5 | 550 | 2750 | 134 | 4.87% | 0.244 | 46, 30, 30, 14, 14 | 126976 |
| baseline | 0 | 0 | 0 | - | - | - | 133120 |

Both speculative arms produced the warning:
`max_num_scheduled_tokens is set to 2048 based on the speculative decoding settings`.

## Quality and output identity

The measured `output_text` sequence sha256 was the same in all
three arms:
`f3cf4740cd3d553abd4bcc853f51d1652ddb4b3d7eb09266a7509b43c1316c69`.
That means n-gram did not change the answer; it changed only decode
speed. Quality pass was 12/50 in each arm. The exact-match checker
is strict: correct full-sentence answers failed against
single-token expected values.

| Count per arm | Item | Checker | Output |
|---:|---|---|---|
| 13 | rag-003 | fail | The main product line of Meridian Controls is the Vectra family of sensor hubs. |
| 13 | rag-002 | fail | Meridian Controls is headquartered in Dortmund, Germany. |
| 12 | rag-004 | pass | Firmware update in progress. |
| 12 | rag-001 | fail | Meridian Controls was founded in 2011. |

## Caveats

- This was a single repeat with no CI. Do not treat small
  total-time differences as a strong claim.
- Arm order was lookup3, lookup5, baseline. Baseline ran last, so
  an order effect is not ruled out.
- KV cache tokens differed by arm: lookup3 119808, lookup5
  126976, baseline 133120, even though gpu_memory_utilization was
  0.90 in all three.
- Both speculative arms produced the vLLM warning:
  max_num_scheduled_tokens is set to 2048 based on speculative
  decoding settings. max_num_batched_tokens was kept fixed at 2048.
- The speculative metrics delta includes both warmup and measured.
  Smoke happened before metrics_before, so smoke is excluded.
- Manifest engine_config is empty. Speculative settings were
  verified from the manifest server_command and server log.
- The config file contained only lookup 3/5, concurrency 1, and
  n_requests 50. Baseline arm, num_speculative_tokens 5,
  prompt_lookup_min, max_num_seqs 16, gpu_memory_utilization 0.90,
  warmup 10, timeout 120s, and seed 42 are operator locks. The
  config file was not changed.
- The workload is prefill-heavy: TTFT p50 was about 8.63s and
  output averaged 12.34 tokens per request. The result could
  differ on a decode-heavy workload.
- The quality checker is exact-match strict. Output_text was
  identical in all three arms, so quality difference was zero, but
  pass rate was only 0.24.
- Goodput was 0.0 because the RAG SLO TTFT max is 5s and measured
  TTFT p50 was above 8.62s in all three arms.
- Raw records, warmup records, server logs, run logs, and metrics
  are in the bundles. GitHub contains this doc, aggregate
  summary/manifest, and per-arm summary/manifest exports.

## Source bundles

| File | Bytes | SHA256 |
|---|---:|---|
| b18_ngram_lookup3_bundle.zip | 32858 | `3de6f0c705e8b8766b28dad320956134d744df432dd050777ac0cab17085d92a` |
| b18_ngram_lookup5_bundle.zip | 32990 | `174157c7a7f3a81b70e22e135df441a2822644452d81e66871bd4f409dc1de2e` |
| b18_baseline_bundle.zip | 30493 | `53bb1373cb4bb1ccf5e90f658785874c3b7553b1cd9a38f6826c03ec4dfdcbce` |

Raw records, warmup records, server logs, run logs, and metrics are
in these bundles. GitHub exports are this doc, aggregate
summary/manifest, and per-arm summary/manifest JSON.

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
