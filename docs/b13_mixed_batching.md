# B13 Mixed batching: chhote aur lambe request ek saath

Date: 2026-12-27, Colab Tesla T4, naya account fresh setup.
Experiment: b13_mixed_batching, workload mixed, backend vLLM.
Run id: b13_mixed_vllm. Git commit: d32eaff.
Model: Qwen/Qwen2.5-7B-Instruct-AWQ, revision
b25037543e9394b818fdfca67ab2a00ecc7dd641.
vLLM version 0.36.0, install output se record hai. Manifest ka
software_versions sirf serveverdict 0.1.0 bolta hai, vLLM version
auto-capture nahi hua. Torch 2.14.0+cu130, CUDA 13.0, driver 580.82.07.
Server command: vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision
b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16
--quantization awq --enable-chunked-prefill --disable-prefix-caching
--max-model-len 4608 --max-num-batched-tokens 2048 --max-num-seqs 16
--gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000
Run: 100 measured requests, 5 warmup, concurrency 8, closed loop,
seed 42. Run wall time 105.9s. Smoke gates passed pehle.

Setup note: pehla server start model download ke baad ready ho gaya
tha, lekin cell output atakne par stop dabane se SIGINT gaya aur
server band ho gaya. Model cache 5.2GB ban chuka tha. Restart setsid
se hua aur server 40.2s me ready ho gaya. Measured run restart ke
baad wale server par hua.

## Workload shape

Mixed workload 70 percent short, 30 percent long design hai,
ratio_short 0.7, seed file seed 4242. Short pool classifier items
hain, max_tokens 16. Long pool me RAG item 2K prefix ke saath
max_tokens 128, aur do chat items max_tokens 512 hain.
Asal draw me 66 classifier, 25 chat, 9 RAG aaye. Exact 70/30 nahi
hota kyunki per-index seeded draw hai.
Mixed workload ka slo_key null hai, isliye kul mixed goodput
evaluate nahi hua. Summary me goodput 0.0 ke saath caveat hai:
goodput not evaluated, no SLO row provided. Per-workload goodput
apne SLO row se aaya hai.

## Summary, ok records par

| Workload | n | n_ok | TTFT p50 | TTFT p95 | Total p50 | Total p95 | Decode tok/s p50 | Aggregate tok/s | Goodput | Quality |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier | 66 | 66 | 0.208s | 2.093s | 0.249s | 3.189s | 30.48 | 1.90 | 0.909 | 1.0 |
| chat_long_output | 25 | 18 | 0.217s | 0.467s | 20.066s | 26.686s | 23.04 | 111.95 | 0.360 | 1.0 |
| rag_long_input | 9 | 9 | 3.064s | 3.212s | 3.617s | 5.569s | 29.48 | 2.09 | 0.889 | 0.0 |
| mixed kul | 100 | 93 | 0.224s | 3.063s | 0.379s | 21.661s | 27.10 | 110.80 | not evaluated | 0.903 |

Input tokens kul 22801, output tokens summary me 8622. Ye output
sirf ok records ka hai, truncated chat ke tokens isme nahi hain.

## Records breakdown, kul 100

Classifier: 66 ok, 66 stop, quality 66 pass. Output har ek 2
tokens. TTFT 1s se zyada 4 ka, total 2s se zyada 6 ka. Sabse slow
teen shuru ke request the: r0006 total 3.293s, r0005 total 3.250s,
r0004 total 3.230s, teeno ka TTFT 2.5s se zyada.
RAG: 9 ok, 9 stop, quality 0 pass. Output har ek 17 tokens.
TTFT sabka 1s se zyada, sabse slow r0024 total 6.602s.
Chat: 18 ok stop, 7 truncated length. Quality 18 pass. Output
min 438, median 474, max 512 tokens. Total 20s se zyada 15 ka.
Sabse slow asal chat r0067 total 27.996s truncated tha, jo summary
stats se bahar hai. Summary total max 26.725s sirf ok walo ka hai.

## Interpretation

Chhote request phase, pakka saboot hai. Classifier total p50
0.249s hai lekin p95 3.189s hai. B1 me classifier goodput 1.0 tha,
yahan 0.909 hai. 66 me se 6 SLO se bahar gaye kyunki lambe chat
request GPU ko der tak roke rahe.
Chat sabse zyada slow hua. B1 me chat total p50 12.101s aur decode
37.20 tok/s tha. Yahan total p50 20.066s aur decode 23.04 tok/s
hai. Goodput 0.96 se 0.360 ho gaya. GPU dusre requests ke saath
bant raha tha.
RAG TTFT p50 3.064s hai. Ye 2K prefix wala item hai. B1 RAG 8K
class ka tha aur TTFT p50 17.072s tha, isliye seedha compare nahi
kiya gaya. RAG latency SLO ke andar zyada tar rahi, goodput 0.889,
lekin quality 9 ke 9 fail hue.
Kul aggregate 110.80 output tok/s hai. B5 concurrency 8 par 243.8
tok/s tha, lekin wahan prompt chhota count prompt tha. Yahan lambe
prompt aur 474 token median chat output hai, isliye throughput kam
hai. Workload alag hai, engine ka seedha faisla nahi hai.

## Prediction audit

1. TTFT do hisso me bantega, median aur p95 me bada farak hoga:
   sahi. Kul TTFT p50 0.224s, p95 3.063s.
2. Kuch chhote classifier request lambe ke peeche phasenge: sahi.
   Classifier total p95 3.189s, 6 request total 2s se zyada.
3. Throughput B5 concurrency 8 se kam hoga: sahi. 110.80 banaam
   243.8 tok/s, workload farak caveat ke saath.

## Caveats

Summary stats ok records par bane hain. 7 truncated chat summary
se bahar hain, isliye asal sabse slow chat aur kul output tokens
summary se zyada hain. Truncated matlab server error nahi hai,
model 512 token limit par ruk gaya aur jawab adhoora reh gaya.
Ek hi run hai, repeat nahi hua. B13 config me repeats nahi diye,
isliye number ek run ka measured hai, CI nahi hai.
Item pool chhota hai: 4 classifier, 1 RAG, 2 chat item hi ghum
rahe hain. Full 190 item dataset nahi hai.
RAG quality 0 hai, latency acchi hone ke bawjud jawab quality
check pass nahi hua.
vLLM version manifest me auto-capture nahi hua, doc me install
output se 0.36.0 record hai. Purane B runs ka vLLM version record
nahi tha, isliye cross-B compare me ye caveat rahega.
Server ek baar ready hone ke baad galti se band hua aur restart
hua. Measured run restart ke baad hua, warmup 5 requests the.

## Artifacts aur hashes, sha256

6782a1a97dc29266251f88fcd98a0c70dc299a005951d231b60ffe11cce409fd  docs/b13_mixed_summary.json
a26457886df0a51e5a8ad85f98d2ac1e986a163f91a497c380e43c675590d03b  docs/b13_mixed_manifest.json
a4b2104b4c58268cdc2fdfe860349b0c0ff4a4e6a58cc5a273cea9855d27d22a  results/b13_mixed_vllm/records.raw.jsonl
9159c6f2d0b3220f4b2f4e98083b67c88be232346429ce7ad7933ddb05262ab9  results/b13_mixed_vllm/warmup_records.raw.jsonl
941a7aca08dc59c22e4adac800cabf1bb9ff647b90dfe77f4c7a3735ce8e5e37  results/SYNC_INDEX.json
698943456b0a94692a296c10e6e56a016d5c8beba8ba824437d403cafb8d977d  configs/experiments/b13_mixed_batching.yaml
9ce913d6379eeb27e2639ee562bf70675f7cb93ec5d9d31e12a32d255804460e  configs/workloads/mixed.yaml

Raw records Colab results me hain, summary aur manifest docs me
proof ke roop me push hue. Pip freeze hash manifest me hai:
9e19572bcd11457501c44ca93889684d3bf937f8a8a80a691d4052c01fc5311f

Project status at this point: 9 B experiments fully done once this
proof is pushed (B1, B2, B3, B4, B5, B6, B8, B13, B17), B15 half
done (vLLM arms only, Ollama arms pending), 6 pending (B9, B10,
B11, B12, B16, B18). B7 is merged into B8. B14 is the cold-start
manifest work. B10 is the final verdict and goes last, with any
SLO revision considered only before B10.
