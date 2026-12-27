# B6 Open Loop Poisson

Date: 2026-12-27 UTC, Colab Tesla T4
vLLM: 0.36.0, Qwen/Qwen2.5-7B-Instruct-AWQ,
revision b25037543e9394b818fdfca67ab2a00ecc7dd641,
dtype float16, quantization awq, chunked prefill on, prefix cache off,
max_model_len 4608, max_num_batched_tokens 2048, max_num_seqs 32,
gpu_memory_utilization 0.90, seed 42.
Workload: rag_long_input, asal input 4083 se 4098 tokens,
output natural 7 se 18 tokens, max_tokens 128, temperature 0.
SLO v0: TTFT max 5 sec, total max 15 sec, decode kam se kam 15 tok/s,
error rate max 1 percent. SLO revise nahi kiya.
Plan rates 0.25, 0.5, 1, 2, 4 rps, har rate 150 sec, trim 15/15 sec.
D25 stop rule: goodput offered ke 50 percent se neeche gaya to ruk jao.
Cold start: launch se health 170.0 sec, download load compile sab shamil,
first choti request TTFT 0.111 sec. File docs/b6_cold_start.json.

## Diagnostic pehle

| Test | Input tokens | Output tokens | TTFT sec | Total sec |
| --- | ---: | ---: | ---: | ---: |
| Single pehli | 4087 | 18 | 8.978 | 9.464 |
| Single repeat 1 | 4087 | 18 | 7.976 | 8.461 |
| Single repeat 2 | 4083 | 11 | 7.901 | 8.195 |
| Single repeat 3 | 4098 | 7 | 8.020 | 8.195 |
| Conc 4, chaaro | 4083 se 4098 | 7 se 18 | 8.061 se 31.930 | lagbhag 32 |

Akele capacity lagbhag 0.12 req/s hai. Conc 4 pe bhi kul capacity
0.125 req/s rahi, prefill ek ke baad ek serial hua, batching ka
fayda lambi prompt pe nahi mila.

## Measurements, rate 0.25 as-config

Seed formula 42:0.25 hai, isliye asal offered 0.142 rps aaya,
target 0.25 nahi. Steady window 120 sec, trim 15/15 sec.
Warmup 0 rakha, server pehle se garam tha diagnostic request se.

| Metric | Value |
| --- | ---: |
| Steady requests | 17 |
| OK | 14 |
| Timeout | 3 |
| Timeout rate | 17.6 percent |
| Offered rps | 0.142 |
| Accepted rps | 0.142 |
| Goodput | 0.0 |
| TTFT p50 sec | 67.019 |
| TTFT p95 sec | 78.579 |
| Service total p50 sec | 104.979 |
| Service total p95 sec | 117.718 |
| Decode tps p50 | 0.241 |
| Quality pass rate | 0.357 |
| Confidence label | measured |

Raw kul 26 records, 23 ok, 3 timeout. TTFT pehli request 8.1 sec se
badhta gaya, 89.3 sec tak gaya, arrival band hone ke baad 62 se
73 sec ke beech raha. Queue pure run me bharti rahi, khali nahi hui.

## Reading

Capacity sabse kam rate se bhi neeche hai, isliye pehle rate pe hi
collapse ho gaya. Aage ke rate stop rule se nahi chalaye.
Asal bojh decode nahi prefill hai. Output sirf 7 se 18 tokens tha,
phir bhi total 105 sec median gaya.
Decode speed akele 34 tok/s thi, bheed me 0.24 tok/s gir gayi.
Lambi padhai likhne walo ko bhooka maar rahi hai, chunked prefill
is config me use rok nahi paya.
Pehli request ka total 75.5 sec tha, akele wahi 8.2 sec ki thi.
Sirf queue lambi nahi hai, chal raha kaam bhi ruk ruk ke hota hai.

## Caveats

Seed ki wajah se asal offered 0.142 rps tha, target 0.25 nahi.
Report me offered rps hi sach hai.
Timeout wali 3 request me input tokens 3266 se 3269 likha hai,
ye andaze wali ginati hai, server se asal usage nahi mila.
Baki request me asal input 4083 se 4098 hai.
Mock run me input 3270 aaya tha, wo bhi nakli ginati thi.
Quality exact match hai, sahi sentence wala jawab bhi fail hota hai
agar checker ko ek shabd chahiye. Quality pass 35.7 percent is
sakhti ke sath padhna hai.
SLO v0 hai, revise nahi hua. Raw records save hain, naya SLO aaya
to goodput dobara gin sakte hain.
Prefix cache off tha aur har request me wahi lamba prefix tha.
Prefix on hota to number bilkul alag hota, B8 me 96.47 percent
TTFT drop dikh chuka hai. Ye B6 number prefix off wala hai.

## Verdict

T4 pe AWQ model, 4k RAG prompt, prefix off, is combination me
0.25 rps bhi zyada hai. Goodput 0 hai, timeout 17.6 percent hai.
Ya to prefix cache on karo, ya prompt chota karo, ya bada GPU lo,
ya rate 0.12 req/s se neeche rakho. Knee dekhna hai to alag label
se chote rate wala exploratory run hoga, is result se mix nahi hoga.
