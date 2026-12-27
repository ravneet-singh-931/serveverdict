# B1 Prefill vs Decode

Date: 2026-12-27 UTC, Colab Tesla T4
vLLM: 0.36.0, Qwen/Qwen2.5-7B-Instruct-AWQ,
revision b25037543e9394b818fdfca67ab2a00ecc7dd641,
dtype float16, quantization awq, chunked prefill on, prefix cache off,
max_model_len 4608, max_num_batched_tokens 2048, max_num_seqs 16,
gpu_memory_utilization 0.90, server seed 42.
Har cell: 50 requests, concurrency 4, warmup 10 sequential, seed 42,
temperature 0. SLO v0, revision B10 se pehle hogi.
Server restart launch se health 135.0 sec, model cache me tha.
File docs/b1_cold_start.json.

## Measurements

| Workload | Ok | Input avg | Output avg | TTFT p50 | TTFT p95 | Total p50 | Total p95 | Decode tok/s p50 | Aggregate tok/s | RPS | Goodput | Quality |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier | 50/50 | 39.1 | 3.2 | 0.231 | 0.280 | 0.333 | 0.397 | 22.9 | 38.1 | 11.76 | 1.0 | 0 |
| agent_json | 50/50 | 64.4 | 26.7 | 0.229 | 0.376 | 0.853 | 1.406 | 38.5 | 113.3 | 4.24 | 1.0 | 0.24 |
| chat_long_output | 48/50 | 48.3 | 407.5 | 0.167 | 0.295 | 12.101 | 13.169 | 37.2 | 132.0 | 0.311 | 0.96 | 1.0 |
| rag_long_input | 50/50 | 4087.6 | 12.3 | 17.072 | 25.599 | 34.457 | 51.524 | 0.65 | 1.43 | 0.116 | 0 | 0.24 |

Chat cell wall 258.5 sec warmup samet, RAG cell wall 520.4 sec
warmup samet. Confidence label measured hai.

## Reading

Choti prompt pe prefill ka time dikhta nahi. Classifier aur agent
ka TTFT ek jaisa hai, 0.231 aur 0.229 sec, input 39 aur 64 token
hone ke baad bhi. Ye fixed system kharcha hai.
Chat decode heavy hai. TTFT sabse kam 0.167 sec, total 12.101 sec,
decode time hi 11.878 sec hai. Padhai muft hai, likhna mehenga hai.
RAG prefill heavy hai aur decode ko bhooka marta hai. Jawab sirf
12.3 token ka hai phir bhi total 34.457 sec hai, decode speed
0.65 tok/s gir gayi, chat me 37.2 thi.
Ek hi GPU, ek hi model, sirf workload badla aur RPS 11.76 se
0.116 ho gaya, lagbhag 100 guna farak. Aggregate chat me
132.0 tok/s hai, RAG me 1.43 tok/s hai.
RAG ka andaza run se pehle likha tha, TTFT median lagbhag 20 sec,
total lagbhag 32, RPS lagbhag 0.12, goodput 0. Aaya 17.07,
34.46, 0.116, 0. Andaza zyadatar sahi nikla.

## Caveats

Har cell sirf ek baar chala, repeat nahi hai. Ye ek run ka
measured baseline hai, final sach ka daava nahi hai.
Engine metrics khali aaye, engine_metrics_delta empty hai.
Input target se kam aaya, classifier target 80 asal 39.1,
agent target 150 asal 64.4, chat target 100 asal 48.3.
Doc me asal number hai.
Chat me 2 truncated hain, 512 token hadd pe ruke, finish
reason length, error nahi. Isliye ok 48 hai, error rate 0 hai.
Item bank chota hai, wahi sawal repeat hue. Chat output 333
token terah baar aaya.
Quality checker exact match sakht hai. Classifier quality 0,
agent 0.24, RAG 0.24, chat 1.0. Tez hona sahi hona nahi hai.
RAG me prefix cache off tha aur har request me wahi lamba
prefix tha. Prefix on ka number B8 me hai, TTFT drop 96.47
percent. Ye B1 number prefix off wala hai.
SLO v0 hai. RAG goodput 0 hai kyunki TTFT hadd 5 sec aur
total hadd 15 sec hai, asal 17.07 aur 34.46 hai.

## Verdict

Pehle workload pehchano, phir engine chuno. Choti prompt chota
jawab hai to ye setup aaram se chalega, 11.76 RPS mila.
Lamba jawab hai to decode ka kharcha gino, 0.311 RPS mila.
Lambi prompt hai to prefix cache off me ye setup nahi chalega,
0.116 RPS aur goodput 0 mila. Ya prefix on karo, ya prompt
chota karo, ya bada GPU lo.
