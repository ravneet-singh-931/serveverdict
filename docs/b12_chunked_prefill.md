# B12 Chunked Prefill: Batched-Token Budget 512 vs 2048 vs 8192

Date: 2026-12-27, Colab 【entity-Tesla¦canonical_name=Tesla】 T4.

## Setup

- Experiment: b12_chunked_prefill
- Workload: rag_long_input
- Backend: vLLM
- Run IDs: b12_bt512_vllm, b12_bt2048_vllm, b12_bt8192_vllm
- Git commit: 0db330f4f0f633842007578daf3f721fccda430a
- Model: Qwen/Qwen2.5-7B-Instruct-AWQ
- Revision: b25037543e9394b818fdfca67ab2a00ecc7dd641
- Tokenizer revision: the same
- vLLM version: 0.36.0, recorded from install and verify output.
  The manifest `software_versions` field only reports
  serveverdict 0.1.0; the vLLM version was not auto-captured.
- Python: 3.13.18
- 【entity-Torch¦canonical_name=torch】: 2.14.1+cu130 in the setup check
- CUDA: 13.0
- Driver: 580.82.07
- Pip freeze hash was the same in all three arms:
  9e19572bcd11457501c44ca93889684d3bf937f8a8a80a691d4052c01fc5311f.

Server command, with only max-num-batched-tokens changed per arm:

```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision
b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16
--quantization awq --enable-chunked-prefill --disable-prefix-caching
--max-model-len 4608 --max-num-batched-tokens {512|2048|8192}
--max-num-seqs 16 --gpu-memory-utilization 0.90 --seed 42
--host 127.0.0.1 --port 8000
```

Run per arm: 50 measured requests, 10 warmup, concurrency 4,
closed loop, timeout 120s, seed 42, repeat-index 0. Arm order was
512 = 0, 2048 = 1, 8192 = 2. Each arm used a fresh server and
smoke gates passed before the measured run.

## First attempt and why a clean rerun happened

In the first attempt, 512 and 2048 completed. For 512, wall was
500.2s, TTFT p50 22.632s, TTFT p95 26.891s, total p50 32.733s,
total p95 39.117s, total max 43.585s, aggregate 1.505 tok/s,
goodput 0, and quality 12/50. In that server history, the first
PID 16960 became ready in 104.1s, PID 17953 appeared later, the
first smoke failed during loading, and the retry smoke passed at
12:57:16.

For 2048, wall was 520.3s, TTFT p50 16.941s, TTFT p95 33.688s,
total p50 34.166s, total p95 52.746s, total max 59.846s,
aggregate 1.442 tok/s, goodput 0, and quality 12/50. Server
PID 21375 became ready in 86.0s and smoke passed at 13:09:55.

While running 8192, the Colab GPU limit was hit. The preservation
zip had not been downloaded and the old runtime disk was lost, so
the first attempt raw records, logs, and full summary/manifest
artifacts were not recovered. The main numbers and quality answers
survived in the chat record.

All three arms were therefore cleanly rerun on a second account
with the same 【entity-Tesla¦canonical_name=Tesla】 T4, same driver, Python, 【entity-torch¦canonical_name=torch】, vLLM 0.36.0,
and same pip freeze hash. The repo was freshly cloned at commit
0db330f. vLLM install took 181.9s with returncode 0, but dependency
conflict warnings appeared for some Colab packages:
ipython/jedi, google-adk/opentelemetry, numba-cuda/cuda-core,
cuml/cudf/numba, bigframes/setuptools, and
datasets/huggingface-hub. Verify passed: vLLM 0.36.0 imported, CLI
help ran, and the GPU was a 【entity-Tesla¦canonical_name=Tesla】 T4 at 41C with 0 MiB used.

The final proof numbers are from the rerun. The old numbers above
are only for history and repeatability checking. A zip was
downloaded after each rerun arm, and a combined zip was downloaded
at the end: b12_rerun_all_512_2048_8192.zip, 55141 bytes, sha256
ed8e67b72db9e665e3af8d53504373d5f8688db8c4e9f7496a3c5053e1b29187.

## Rerun server history

512: server PID 3407, ready in 180.2s. The model was downloaded
for the first time; model loading was 5.28 GiB and 72.41s.
Available KV cache memory was 6.73 GiB, GPU KV cache size was
123904 tokens, and maximum concurrency was 26.89x at 4608 tokens
per request. Engine init was 53.23s and compilation was 35.56s.
The chunked-prefill enabled line recorded
max_num_batched_tokens=512. Smoke passed at 13:45:27. Run wall was
500.2s. After the run, GPU was 75C, 0 percent, and 12559 MiB used.

2048: the old 512 server PID 3407 shut down in 2.0s, with GPU at
68C and 0 MiB. New PID 6984 became ready in 124.1s. Model loading
was 5.28 GiB and 24.10s. Available KV cache memory was 6.71 GiB,
GPU KV cache size was 123904 tokens, and maximum concurrency was
26.89x. Engine init was 59.19s and compilation was 35.44s. The
non-default args recorded chunked prefill true and
max_num_batched_tokens=2048. Smoke passed at 13:57:17. Run wall was
523.3s. After the run, GPU was 76C, 6 percent, and 12783 MiB used.

8192: the old 2048 server PID 6984 shut down in 2.0s, with GPU at
68C and 0 MiB. New PID 10367 became ready in 156.1s. Model loading
was 5.28 GiB and 15.97s. Available KV cache memory was 6.63 GiB,
GPU KV cache size was 121856 tokens, and maximum concurrency was
26.44x. Engine init was 100.74s and compilation was 35.37s. The
chunked-prefill enabled line recorded max_num_batched_tokens=8192.
Smoke passed at 14:10:01. Run wall was 511.2s. After the run, GPU
was 75C, 0 percent, and 13845 MiB used.

Manifest timestamps UTC: 512 = 2026-12-27T13:53:48.788864+00:00,
2048 = 2026-12-27T14:06:01.189725+00:00,
8192 = 2026-12-27T14:18:32.934562+00:00.

## Workload and SLO shape

Config `configs/experiments/b12_chunked_prefill.yaml` contains
sweep 512, 2048, 8192, concurrency 4, dtype float16, quantization
awq, chunked prefill true, max_model_len 4608, max_num_seqs 16,
gpu_memory_utilization 0.9, and prefix caching false.

Workload `configs/workloads/rag_long_input.yaml`: slo_key rag,
item_bank prompts/questions_rag.jsonl, prefix_file
prompts/rag_prefix_4k.txt, template rag, input_target_tokens 4150,
max_tokens 128, temperature 0.0, quality_required true.

Actual input in each arm totaled 204382 tokens, with min 4083,
median 4087, and max 4098. Output totaled 617 tokens, with min 7,
median 13, and max 18. The item draw was the same in each arm:
rag-001 12, rag-002 13, rag-003 13, rag-004 12. Prefix caching was
off, so the long shared prefix was prefilled again in every
request.

SLO version 0, rag row: TTFT max 5.0s, total max 15.0s, decode
minimum 15.0 tok/s, and error rate max 0.01. Error rate was 0 in
all three arms, but all 50 TTFT values in each arm went above 5s,
so goodput was 0.0 in all three.

## Summary

| Batched tokens | Wall | TTFT p50 | TTFT p95 | TTFT max | Total p50 | Total p95 | Total max | Decode p50 | Decode tok/s p50 | Aggregate tok/s | RPS | Goodput | Quality |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 512 | 500.2s | 22.692s | 26.944s | 32.853s | 32.794s | 34.673s | 49.633s | 9.603s | 1.035 | 1.502 | 0.122 | 0.0 | 0.24 |
| 2048 | 523.3s | 16.919s | 33.766s | 34.134s | 34.173s | 44.327s | 54.488s | 17.166s | 0.658 | 1.440 | 0.117 | 0.0 | 0.24 |
| 8192 | 511.2s | 16.585s | 32.766s | 32.822s | 33.337s | 58.311s | 58.474s | 16.978s | 0.846 | 1.475 | 0.120 | 0.0 | 0.24 |

Each arm had n_requests 50, n_ok 50, input_tokens_total 204382,
output_tokens_total 617, error_rate 0, timeout_rate 0, and
shed_rate 0. Confidence label was measured and summary caveats
were empty.

## Records breakdown

512: 50 measured, 10 warmup, 50 ok, 50 stop, quality 12 pass.
TTFT was above 5s for 50 requests and total was above 15s for 49.
The slowest were r0000 rag-003 with TTFT 32.853s and total
49.633s, r0004 rag-003 with TTFT 26.099s and total 42.961s, and
r0003 rag-001 with TTFT 24.613s and total 35.485s.

2048: 50 measured, 10 warmup, 50 ok, 50 stop, quality 12 pass.
TTFT was above 5s for 50 requests and total was above 15s for 49.
The slowest were r0000 rag-003 with TTFT 34.134s and total
54.488s, r0003 rag-001 with TTFT 25.494s and total 51.227s, and
r0035 rag-001 with TTFT 25.421s and total 45.450s.

8192: 50 measured, 10 warmup, 50 ok, 50 stop, quality 12 pass.
TTFT was above 5s for 50 requests and total was above 15s for 45.
The slowest were r0000 rag-003 with TTFT 32.822s and total
58.474s, r0028 rag-003 with TTFT 16.379s and total 58.355s, and
r0040 rag-003 with TTFT 16.356s and total 58.335s.

## Quality

Answers were exactly the same in all three arms. Changing the
budget did not change answer quality.

| Item | Question | Expected / check | Answer every time | Pass |
| --- | --- | --- | --- | ---: |
| rag-001 | In what year was Meridian Controls founded? | exact_match 2011 | Meridian Controls was founded in 2011. | 0/12 |
| rag-002 | In which city is Meridian Controls headquartered? | exact_match dortmund | Meridian Controls is headquartered in Dortmund, Germany. | 0/13 |
| rag-003 | What is the name of Meridian Controls' main product line? | exact_match vectra | The main product line of Meridian Controls is the Vectra family of sensor hubs. | 0/13 |
| rag-004 | According to the context, what does an amber status LED on a Vectra hub mean? Answer with a short phrase. | required_terms firmware + update, expected null | Firmware update in progress. | 12/12 |

The first three answers contained the correct fact but failed
exact_match because they were full sentences. Rag-004 was not
exact_match; it used a required-terms check, so expected was null
and the answer passed correctly. Total quality was 12/50 = 0.24 in
each arm.

## Interpretation

A larger budget improved median TTFT: 22.692s at 512, 16.919s at
2048, and 16.585s at 8192. From 512 to 8192, median TTFT fell by
about 27 percent, but the benefit after 2048 was very small.

The tail moved in the opposite direction and became worse. TTFT
p95 was 26.944s at 512, 33.766s at 2048, and 32.766s at 8192.
Total p95 was 34.673s at 512, 44.327s at 2048, and 58.311s at
8192. Total max was also lowest at 512 with 49.633s and highest at
8192 with 58.474s.

512 was also best on total p50 and throughput: total p50 32.794s
and aggregate 1.502 tok/s. At 8192, total p50 was 33.337s and
aggregate was 1.475 tok/s. At 2048, total p50 was 34.173s and
aggregate was 1.440 tok/s, behind the other two.

In simple terms, the small 512 budget split work into smaller
pieces and gave requests a more equal chance, so the tail stayed
under control. A larger budget moved some requests through prefill
faster, improving median TTFT, but other requests stayed stuck
longer and decode also ran later. For this workload, Tesla T4, and
concurrency 4, 512 was the most balanced setting.

Still, no arm was close to the SLO. Every TTFT was far above the
5s SLO and goodput was 0. Changing only the batched-token budget
does not fix 4K-token RAG prefill overload. The real problem was
repeated prefill of the long prefix in every request, the total
prefill load at concurrency 4, and the limit of the T4.

Rerun numbers came close to the first attempt. The 512 wall was
500.2s both times and the median stayed about the same. The 2048
median also stayed about the same, while the rerun tail came out
somewhat better than the first attempt. The pattern repeated: a
larger budget improved median TTFT and worsened tail and total.

## Prediction audit

1. A larger budget would reduce median TTFT: correct, from
   22.692s to 16.585s.
2. A larger budget would also improve total and throughput: wrong.
   512 was best on total p50, total p95, total max, and aggregate.
3. Tail could become worse at 8192: correct. Total p95 was
   58.311s and total max was 58.474s, the worst of the three.
4. Goodput would remain 0: correct. All TTFT values went above the
   5s SLO.
5. Answers would remain the same: correct. All three arms had
   exactly the same answers and quality 0.24.

## Caveats

This was one clean rerun set, with one run per arm. There was no
repeat and no CI. Arm order was fixed at 512, 2048, 8192, so order
and warm-GPU effects were not measured separately. GPU temperature
after the runs was recorded as 75C, 76C, and 75C.

KV cache size in the 8192 arm was 121856 tokens, compared with
123904 tokens at 512 and 2048. The difference was small but is
recorded. The 512 startup also included model download, but that
was before the measured run and there were 10 warmup requests.

The item pool contained only 4 RAG questions, repeated through the
run. Quality was very sensitive to exact_match format: full-sentence
answers with the correct fact failed. Do not treat the quality
number as proof that the model had the facts wrong.

Prefix caching was off. That was the B12 design so the
batched-token budget effect could be seen separately, but in an
actual shared-prefix RAG workload with prefix cache on, numbers
could be very different. The result applies only to the Tesla T4,
this model, 4K RAG input, and concurrency 4.

The vLLM version was not auto-captured in the manifest; 0.36.0 is
recorded in this document from install and verify output.
Dependency conflict warnings appeared in the rerun setup, but the
pip freeze hash was the same as the first attempt and the same in
all three arms.

Raw records, warmup records, and server logs are preserved on the
laptop in the combined zip. Summary and manifest were pushed in
docs as proof. Raw records were not pushed to GitHub.

## Artifacts and hashes, sha256

```text
157b3a92eff442cf850d2fe6fd4e8c4d3fbbcdf17a7a5ade92c784d699342360  docs/b12_bt512_summary.json
0b9169ef978d1f1a4da2eadb22815568b3f6295b054093843eae08e7c36073be  docs/b12_bt512_manifest.json
5368f17d7e9096a05598b565b500a109d4e306d125bd495097499500001245e8  docs/b12_bt2048_summary.json
d83a3349b19a491bbce39ac4337f081d92d0e177fd4964e0a188a5eb1f7dcae2  docs/b12_bt2048_manifest.json
98ed75272f100b406e638b2801da677881b03e842e9101e8c31a4343f6844ebe  docs/b12_bt8192_summary.json
db7044a7e49b8bc176403cebbf4d935626dc17beb43024744af7c108e34399d4  docs/b12_bt8192_manifest.json
fa8c8f73bd6f98fb1af48e07eb16ec7969e2d7ab5874f2b9a69513989df27f58  results/b12_bt512_vllm/records.raw.jsonl
fd450f389ef9648279aaa3e69257552b1f8a5fa3c020698a7d9aa90ad3a28fc2  results/b12_bt512_vllm/warmup_records.raw.jsonl
08afc81d2e18141f8e7ceaaed1cb948721ba5675534bfa533625fb15da90d435  results/b12_bt2048_vllm/records.raw.jsonl
1dd1985192add26f83dda1682587650664378ca5af089eb01991e2760e329c07  results/b12_bt2048_vllm/warmup_records.raw.jsonl
4d5eab7c45463f6bc68b1cae76cc46b1c2c617bffe62c61086447e8f3d4ec0d5  results/b12_bt8192_vllm/records.raw.jsonl
cedfcacf6491b792886f36afc8d46a199fb16711076914d6e9de43458fccfe18  results/b12_bt8192_vllm/warmup_records.raw.jsonl
0fad09fc466adf16a1d3de93971b1cea37144fc7d7441cac980cade3f4b1ca0b  logs/vllm_b12_rerun_bt512.log
60e1b1487b34bb688b9bdbdedef8e5b07cb0c6cadae8867a6188e67fe9aeb71d  logs/vllm_b12_rerun_bt2048.log
52f8a7c69d796139bf87183ff6445e97fda47d6a16176874d75e2d97772394a8  logs/vllm_b12_rerun_bt8192.log
776d0ac797ea21ff35b6868d50bbbdbd5c1e3cd12fad5506bb02bdc8b34f1bf0  configs/experiments/b12_chunked_prefill.yaml
b0008361f61a713e74b765973c19f2fafda9d4094ed400030008e9645137eb07  configs/workloads/rag_long_input.yaml
ed8e67b72db9e665e3af8d53504373d5f8688db8c4e9f7496a3c5053e1b29187  b12_rerun_all_512_2048_8192.zip
```

Project status at this point: 10 B experiments fully done once this
proof is pushed (B1, B2, B3, B4, B5, B6, B8, B12, B13, B17), B15 half
done (vLLM arms only, Ollama arms pending), 5 pending (B9, B10,
B11, B16, B18). B7 is merged into B8. B14 is the cold-start
manifest work. B10 is the final verdict and goes last, with any
SLO revision considered only before B10.
