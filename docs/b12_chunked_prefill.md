# B12 Chunked prefill: batched-token budget 512 vs 2048 vs 8192

Date: 2026-12-27, Colab Tesla T4.
Experiment: b12_chunked_prefill, workload rag_long_input, backend vLLM.
Run ids: b12_bt512_vllm, b12_bt2048_vllm, b12_bt8192_vllm.
Git commit: 0db330f4f0f633842007578daf3f721fccda430a.
Model: Qwen/Qwen2.5-7B-Instruct-AWQ, revision
b25037543e9394b818fdfca67ab2a00ecc7dd641. Tokenizer revision bhi wahi.
vLLM version 0.36.0, install aur verify output se record hai. Manifest ka
software_versions sirf serveverdict 0.1.0 bolta hai, vLLM version
auto-capture nahi hua. Python 3.13.18, torch 2.14.1+cu130 setup check me,
CUDA 13.0, driver 580.82.07. Pip freeze hash teeno arms me ek hi hai:
9e19572bcd11457501c44ca93889684d3bf937f8a8a80a691d4052c01fc5311f.

Server command har arm me sirf max-num-batched-tokens badla:
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision
b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16
--quantization awq --enable-chunked-prefill --disable-prefix-caching
--max-model-len 4608 --max-num-batched-tokens {512|2048|8192}
--max-num-seqs 16 --gpu-memory-utilization 0.90 --seed 42
--host 127.0.0.1 --port 8000

Run har arm me: 50 measured requests, 10 warmup, concurrency 4,
closed loop, timeout 120s, seed 42, repeat-index 0. Arm order
512 = 0, 2048 = 1, 8192 = 2. Har arm fresh server par hua aur
measured run se pehle smoke gates pass hue.

## Pehli attempt aur clean rerun kyun hua

Pehli attempt me 512 aur 2048 complete ho gaye the. 512 wall 500.2s,
TTFT p50 22.632s, TTFT p95 26.891s, total p50 32.733s,
total p95 39.117s, total max 43.585s, aggregate 1.505 tok/s,
goodput 0, quality 12/50. Us server history me pehla PID 16960
104.1s me ready hua, baad me PID 17953 dikha, pehla smoke loading
ke dauran fail hua aur retry smoke 12:57:16 par pass hua.
2048 wall 520.3s, TTFT p50 16.941s, TTFT p95 33.688s,
total p50 34.166s, total p95 52.746s, total max 59.846s,
aggregate 1.442 tok/s, goodput 0, quality 12/50. Server PID 21375
86.0s me ready hua aur smoke 13:09:55 par pass hua.

8192 chalate waqt Colab GPU limit hit ho gayi. Preservation zip
download nahi hua tha aur purana runtime disk chala gaya, isliye
pehli attempt ke raw records, logs aur full summary/manifest
artifacts recover nahi hue. Main numbers aur quality answers chat
record me bache the.

Isliye dusre account par same Tesla T4, same driver, Python, torch,
vLLM 0.36.0 aur same pip freeze hash ke saath teeno arms clean
rerun hue. Repo fresh clone hua commit 0db330f par. vLLM install
181.9s laga, returncode 0, lekin kuch Colab packages ke dependency
conflict warnings aaye: ipython/jedi, google-adk/opentelemetry,
numba-cuda/cuda-core, cuml/cudf/numba, bigframes/setuptools aur
datasets/huggingface-hub. Verify pass hua: vLLM 0.36.0 import hua,
CLI help chala, GPU Tesla T4 41C aur 0 MiB used tha.

Final proof ke numbers rerun wale hain. Purane numbers sirf history
aur repeatability check ke liye upar diye hain. Har rerun arm ke
baad zip download hua, aur ant me combined zip bhi download hua:
b12_rerun_all_512_2048_8192.zip, 55141 bytes, sha256
ed8e67b72db9e665e3af8d53504373d5f8688db8c4e9f7496a3c5053e1b29187.

## Rerun server history

512: server PID 3407, ready 180.2s. Pehli baar model download hua,
model loading 5.28 GiB aur 72.41s. Available KV cache memory
6.73 GiB, GPU KV cache size 123904 tokens, 4608 tokens per request
par maximum concurrency 26.89x. Engine init 53.23s, compilation
35.56s. Chunked prefill enabled line me max_num_batched_tokens=512
record hai. Smoke 13:45:27 par pass. Run wall 500.2s. Run ke baad
GPU 75C, 0 percent, 12559 MiB used.

2048: purana 512 server PID 3407 2.0s me band, GPU 68C aur 0 MiB.
Naya PID 6984, ready 124.1s. Model loading 5.28 GiB aur 24.10s.
Available KV cache memory 6.71 GiB, GPU KV cache size 123904
tokens, maximum concurrency 26.89x. Engine init 59.19s,
compilation 35.44s. Non-default args me chunked prefill true aur
max_num_batched_tokens=2048 record hai. Smoke 13:57:17 par pass.
Run wall 523.3s. Run ke baad GPU 76C, 6 percent, 12783 MiB used.

8192: purana 2048 server PID 6984 2.0s me band, GPU 68C aur 0 MiB.
Naya PID 10367, ready 156.1s. Model loading 5.28 GiB aur 15.97s.
Available KV cache memory 6.63 GiB, GPU KV cache size 121856
tokens, maximum concurrency 26.44x. Engine init 100.74s,
compilation 35.37s. Chunked prefill enabled line me
max_num_batched_tokens=8192 record hai. Smoke 14:10:01 par pass.
Run wall 511.2s. Run ke baad GPU 75C, 0 percent, 13845 MiB used.

Manifest timestamps UTC: 512 = 2026-12-27T13:53:48.788864+00:00,
2048 = 2026-12-27T14:06:01.189725+00:00,
8192 = 2026-12-27T14:18:32.934562+00:00.

## Workload aur SLO shape

Config configs/experiments/b12_chunked_prefill.yaml me sweep
512, 2048, 8192 hai, concurrency 4, dtype float16, quantization awq,
chunked prefill true, max_model_len 4608, max_num_seqs 16,
gpu_memory_utilization 0.9, prefix caching false.

Workload configs/workloads/rag_long_input.yaml: slo_key rag,
item_bank prompts/questions_rag.jsonl, prefix_file
prompts/rag_prefix_4k.txt, template rag, input_target_tokens 4150,
max_tokens 128, temperature 0.0, quality_required true.

Asal input har arm me kul 204382 tokens, min 4083, median 4087,
max 4098. Output kul 617 tokens, min 7, median 13, max 18.
Item draw har arm me ek jaisa: rag-001 12, rag-002 13,
rag-003 13, rag-004 12. Prefix caching off tha, isliye lambe
shared prefix ka prefill har request me dobara hua.

SLO version 0, rag row: TTFT max 5.0s, total max 15.0s,
decode minimum 15.0 tok/s. Error rate max 0.01. Teeno arms me
error rate 0 hai, lekin saare 50 TTFT har arm me 5s se upar gaye,
isliye goodput teeno me 0.0 hai.

## Summary

| Batched tokens | Wall | TTFT p50 | TTFT p95 | TTFT max | Total p50 | Total p95 | Total max | Decode p50 | Decode tok/s p50 | Aggregate tok/s | RPS | Goodput | Quality |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 512 | 500.2s | 22.692s | 26.944s | 32.853s | 32.794s | 34.673s | 49.633s | 9.603s | 1.035 | 1.502 | 0.122 | 0.0 | 0.24 |
| 2048 | 523.3s | 16.919s | 33.766s | 34.134s | 34.173s | 44.327s | 54.488s | 17.166s | 0.658 | 1.440 | 0.117 | 0.0 | 0.24 |
| 8192 | 511.2s | 16.585s | 32.766s | 32.822s | 33.337s | 58.311s | 58.474s | 16.978s | 0.846 | 1.475 | 0.120 | 0.0 | 0.24 |

Har arm me n_requests 50, n_ok 50, input_tokens_total 204382,
output_tokens_total 617, error_rate 0, timeout_rate 0, shed_rate 0.
Confidence label measured hai aur summary caveats khaali hain.

## Records breakdown

512: 50 measured, 10 warmup, 50 ok, 50 stop, quality 12 pass.
TTFT 5s se upar 50, total 15s se upar 49. Sabse slow
r0000 rag-003 TTFT 32.853s total 49.633s, r0004 rag-003
TTFT 26.099s total 42.961s, r0003 rag-001 TTFT 24.613s
total 35.485s.

2048: 50 measured, 10 warmup, 50 ok, 50 stop, quality 12 pass.
TTFT 5s se upar 50, total 15s se upar 49. Sabse slow
r0000 rag-003 TTFT 34.134s total 54.488s, r0003 rag-001
TTFT 25.494s total 51.227s, r0035 rag-001 TTFT 25.421s
total 45.450s.

8192: 50 measured, 10 warmup, 50 ok, 50 stop, quality 12 pass.
TTFT 5s se upar 50, total 15s se upar 45. Sabse slow
r0000 rag-003 TTFT 32.822s total 58.474s, r0028 rag-003
TTFT 16.379s total 58.355s, r0040 rag-003 TTFT 16.356s
total 58.335s.

## Quality

Teeno arms me answers exact same aaye. Budget badalne se answer
quality nahi badli.

| Item | Question | Expected / check | Answer har baar | Pass |
| --- | --- | --- | --- | ---: |
| rag-001 | In what year was Meridian Controls founded? | exact_match 2011 | Meridian Controls was founded in 2011. | 0/12 |
| rag-002 | In which city is Meridian Controls headquartered? | exact_match dortmund | Meridian Controls is headquartered in Dortmund, Germany. | 0/13 |
| rag-003 | What is the name of Meridian Controls' main product line? | exact_match vectra | The main product line of Meridian Controls is the Vectra family of sensor hubs. | 0/13 |
| rag-004 | According to the context, what does an amber status LED on a Vectra hub mean? Answer with a short phrase. | required_terms firmware + update, expected null | Firmware update in progress. | 12/12 |

Pehle teen answers me sahi fact hai, lekin pura sentence hone ki
wajah se exact_match fail hue. Rag-004 exact_match nahi hai,
required terms check hai, isliye expected null hai aur answer sahi
tareeke se pass hua. Kul quality 12/50 = 0.24 har arm me.

## Interpretation

Bada budget median TTFT sudharta hai: 512 par 22.692s, 2048 par
16.919s, 8192 par 16.585s. 512 se 8192 tak median TTFT lagbhag
27 percent kam hua, lekin 2048 ke baad fayda bahut chhota reh gaya.

Tail ulta kharab hua. TTFT p95 512 par 26.944s hai, 2048 par
33.766s aur 8192 par 32.766s. Total p95 512 par 34.673s,
2048 par 44.327s aur 8192 par 58.311s hai. Total max bhi 512 par
sabse kam 49.633s hai aur 8192 par sabse zyada 58.474s.

Total p50 aur throughput me bhi 512 best hai: total p50 32.794s
aur aggregate 1.502 tok/s. 8192 total p50 33.337s aur aggregate
1.475 tok/s hai. 2048 total p50 34.173s aur aggregate 1.440 tok/s
ke saath teeno me sabse peeche hai.

Simple matlab: chhota 512 budget kaam ko chhote tukdo me baant kar
requests ko zyada barabar mauka deta hai, isliye tail control me
raha. Bada budget kuch requests ka prefill jaldi aage badhata hai,
isliye median TTFT sudhra, lekin dusre requests der tak atke aur
decode bhi der se chala. Is workload, Tesla T4 aur concurrency 4
par 512 sabse balanced setting hai.

Phir bhi koi arm SLO ke paas nahi hai. Har TTFT 5s SLO se bahut
upar hai aur goodput 0 hai. Sirf batched-token budget badal kar
4K-token RAG prefill overload theek nahi hota. Asli dikkat lambe
prefix ka har request me dobara prefill, concurrency 4 ka kul
prefill load aur T4 ki seema hai.

Rerun numbers pehli attempt ke close aaye. 512 wall dono baar
500.2s raha aur median lagbhag same raha. 2048 median bhi lagbhag
same raha, rerun tail pehli attempt se kuch behtar aaya. Isse
pattern repeat hua: bada budget median TTFT sudharta hai, tail aur
total kharab karta hai.

## Prediction audit

1. Bada budget TTFT median kam karega: sahi. 22.692s se 16.585s.
2. Bada budget total aur throughput bhi sudharega: galat.
   Total p50, total p95, total max aur aggregate me 512 best raha.
3. 8192 par tail aur kharab ho sakta hai: sahi. Total p95
   58.311s aur total max 58.474s, teeno me sabse kharab.
4. Goodput 0 rahega: sahi. Saare TTFT 5s SLO se upar gaye.
5. Answers same rahenge: sahi. Teeno arms me exact same answers
   aur quality 0.24 rahi.

## Caveats

Ek hi clean rerun set hai, har arm ek run hai. Repeat aur CI nahi
hai. Arm order fixed tha 512, 2048, 8192, isliye order aur garam
GPU ka asar alag se measure nahi hua. GPU temperature run ke baad
75C, 76C aur 75C record hai.

8192 arm me KV cache size 121856 tokens tha, 512 aur 2048 me
123904 tokens. Farak chhota hai lekin record hai. 512 startup me
model download bhi tha, lekin woh measured run se pehle tha aur
warmup 10 requests the.

Item pool sirf 4 RAG questions hai aur wahi ghum rahe hain. Quality
exact_match format par bahut sensitive hai: sahi fact wale full
sentence answers fail hue. Quality number ko model ke fact galat
hone ka saboot mat samjho.

Prefix caching off tha. Ye B12 ka design hai taaki batched-token
budget ka asar alag dikhe, lekin asal shared-prefix RAG me prefix
cache on hone par numbers bahut alag ho sakte hain. Result sirf
Tesla T4, is model, 4K RAG input aur concurrency 4 ke liye hai.

vLLM version manifest me auto-capture nahi hua, doc me install aur
verify output se 0.36.0 record hai. Dependency conflict warnings
rerun setup me aaye, lekin pip freeze hash pehli attempt wala hi
hai aur teeno arms me same hai.

Raw records, warmup records aur server logs combined zip me laptop
par preserve hain. Summary aur manifest docs me proof ke roop me
push hue. Raw records GitHub par push nahi hue.

## Artifacts aur hashes, sha256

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

Project status at this point: 10 B experiments fully done once this
proof is pushed (B1, B2, B3, B4, B5, B6, B8, B12, B13, B17), B15 half
done (vLLM arms only, Ollama arms pending), 5 pending (B9, B10,
B11, B16, B18). B7 is merged into B8. B14 is the cold-start
manifest work. B10 is the final verdict and goes last, with any
SLO revision considered only before B10.
