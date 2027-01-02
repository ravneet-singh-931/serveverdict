# B13 Mixed Batching: Small and Long Requests Together

Date: 2026-12-27, Colab Tesla T4, new account, fresh setup.

## Setup

- Experiment: b13_mixed_batching
- Workload: mixed
- Backend: vLLM
- Run ID: b13_mixed_vllm
- Git commit: d32eaff
- Model: Qwen/Qwen2.5-7B-Instruct-AWQ
- Revision: b25037543e9394b818fdfca67ab2a00ecc7dd641
- vLLM version: 0.36.0, recorded from install output. The manifest
  `software_versions` field only reports serveverdict 0.1.0; the
  vLLM version was not auto-captured.
- Torch: 2.14.0+cu130
- CUDA: 13.0
- Driver: 580.82.07

Server command:

```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision
b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16
--quantization awq --enable-chunked-prefill --disable-prefix-caching
--max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16
--gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000
```

Run: 100 measured requests, 5 warmup, concurrency 8, closed loop,
seed 42. Run wall time was 105.9s. Smoke gates passed first.

Setup note: the first server start became ready after model
download, but when cell output appeared stuck, pressing stop sent
SIGINT and the server shut down. The model cache had reached
5.2GB. Restart was done with setsid and the server became ready in
40.2s. The measured run used the restarted server.

## Workload shape

The mixed workload was designed as 70 percent short and 30 percent
long, with ratio_short 0.7 and seed file seed 4242. The short pool
contained classifier items with max_tokens 16. The long pool
contained a RAG item with a 2K prefix and max_tokens 128, and two
chat items with max_tokens 512.

The actual draw contained 66 classifier, 25 chat, and 9 RAG
requests. It was not exact 70/30 because the draw was seeded per
index.

The mixed workload `slo_key` was null, so total mixed goodput was
not evaluated. The summary contains goodput 0.0 with the caveat:
goodput not evaluated, no SLO row provided. Per-workload goodput
came from each workload SLO row.

## Summary on OK records

| Workload | n | n_ok | TTFT p50 | TTFT p95 | Total p50 | Total p95 | Decode tok/s p50 | Aggregate tok/s | Goodput | Quality |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier | 66 | 66 | 0.208s | 2.093s | 0.249s | 3.189s | 30.48 | 1.90 | 0.909 | 1.0 |
| chat_long_output | 25 | 18 | 0.217s | 0.467s | 20.066s | 26.686s | 23.04 | 111.95 | 0.360 | 1.0 |
| rag_long_input | 9 | 9 | 3.064s | 3.212s | 3.617s | 5.569s | 29.48 | 2.09 | 0.889 | 0.0 |
| mixed total | 100 | 93 | 0.224s | 3.063s | 0.379s | 21.661s | 27.10 | 110.80 | not evaluated | 0.903 |

Total input tokens were 22801. Output tokens in the summary were
8622. That output count covers OK records only; tokens from
truncated chat responses are not included.

## Records breakdown, total 100

Classifier: 66 OK, 66 stop, quality 66 pass. Output was 2 tokens
each. TTFT was above 1s for 4 requests and total was above 2s for
6 requests. The slowest three were early requests: r0006 total
3.293s, r0005 total 3.250s, and r0004 total 3.230s. All three had
TTFT above 2.5s.

RAG: 9 OK, 9 stop, quality 0 pass. Output was 17 tokens each.
TTFT was above 1s for all of them. The slowest was r0024 with
total 6.602s.

Chat: 18 OK stop and 7 truncated by length. Quality was 18 pass.
Output was min 438, median 474, and max 512 tokens. Total was
above 20s for 15 requests. The slowest actual chat was r0067 with
total 27.996s and was truncated, so it is outside the summary
stats. Summary total max 26.725s covers OK records only.

## Interpretation

Short requests did get stuck, and the evidence is clear.
Classifier total p50 was 0.249s but p95 was 3.189s. In B1,
classifier goodput was 1.0; here it was 0.909. 6 of 66 requests
fell outside the SLO because long chat requests held the GPU for a
long time.

Chat slowed the most. In B1, chat total p50 was 12.101s and decode
was 37.20 tok/s. Here, total p50 was 20.066s and decode was
23.04 tok/s. Goodput fell from 0.96 to 0.360. The GPU was shared
with other requests.

RAG TTFT p50 was 3.064s. This was the 2K-prefix item. B1 RAG was
in the 8K class with TTFT p50 17.072s, so no direct comparison was
made. RAG latency stayed within the SLO most of the time, with
goodput 0.889, but quality failed for 9 of 9 requests.

Total aggregate throughput was 110.80 output tok/s. B5 at
concurrency 8 reached 243.8 tok/s, but that used a small count
prompt. Here there were long prompts and a 474-token median chat
output, so throughput was lower. The workload was different, so
this is not a direct verdict on the engine.

## Prediction audit

1. TTFT would split into two parts, with a large gap between median
   and p95: correct. Total TTFT p50 was 0.224s and p95 was 3.063s.
2. Some short classifier requests would get stuck behind long
   requests: correct. Classifier total p95 was 3.189s and
   6 requests had total above 2s.
3. Throughput would be lower than B5 concurrency 8: correct.
   110.80 versus 243.8 tok/s, with the workload-difference caveat.

## Caveats

Summary stats were built on OK records. The 7 truncated chat
responses are outside the summary, so the actual slowest chat and
total output tokens are higher than the summary shows. Truncated
does not mean server error; the model stopped at the 512-token
limit and the answer remained incomplete.

This was one run with no repeat. The B13 config did not specify
repeats, so the numbers are measured from one run and there is no
CI.

The item pool was small: 4 classifier, 1 RAG, and 2 chat items
rotated through the run. This was not the full 190-item dataset.

RAG quality was 0. Despite good latency, the answers did not pass
the quality check.

The vLLM version was not auto-captured in the manifest; 0.36.0 is
recorded in this document from install output. Older B runs did not
record the vLLM version, so this caveat remains for cross-B
comparisons.

The server was accidentally shut down after becoming ready once
and was restarted. The measured run happened after restart, with
5 warmup requests.

## Artifacts and hashes, sha256

```text
6782a1a97dc29266251f88fcd98a0c70dc299a005951d231b60ffe11cce409fd  docs/b13_mixed_summary.json
a26457886df0a51e5a8ad85f98d2ac1e986a163f91a497c380e43c675590d03b  docs/b13_mixed_manifest.json
a4b2104b4c58268cdc2fdfe860349b0c0ff4a4e6a58cc5a273cea9855d27d22a  results/b13_mixed_vllm/records.raw.jsonl
9159c6f2d0b3220f4b2f4e98083b67c88be232346429ce7ad7933ddb05262ab9  results/b13_mixed_vllm/warmup_records.raw.jsonl
941a7aca08dc59c22e4adac800cabf1bb9ff647b90dfe77f4c7a3735ce8e5e37  results/SYNC_INDEX.json
698943456b0a94692a296c10e6e56a016d5c8beba8ba824437d403cafb8d977d  configs/experiments/b13_mixed_batching.yaml
9ce913d6379eeb27e2639ee562bf70675f7cb93ec5d9d31e12a32d255804460e  configs/workloads/mixed.yaml
```

Raw records are in the Colab results. Summary and manifest were
pushed in docs as proof. The pip freeze hash in the manifest is:

```text
9e19572bcd11457501c44ca93889684d3bf937f8a8a80a691d4052c01fc5311f
```

Project status at this point: 9 B experiments fully done once this
proof is pushed (B1, B2, B3, B4, B5, B6, B8, B13, B17), B15 half
done (vLLM arms only, Ollama arms pending), 6 pending (B9, B10,
B11, B12, B16, B18). B7 is merged into B8. B14 is the cold-start
manifest work. B10 is the final verdict and goes last, with any
SLO revision considered only before B10.
