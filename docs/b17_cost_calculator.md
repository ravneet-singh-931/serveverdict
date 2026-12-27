# B17 Cost calculator: measured throughput par theoretical cost

Date: 2026-12-27, calculator session, koi GPU run nahi.
Config: configs/experiments/b17_cost_calculator.yaml, backend none.
Calculator: src/serveverdict/calculators/cost.py.
Input: B1 aur B5 ka measured throughput. Output: theoretical cost.
Hourly cost caller-supplied example hai, kisi cloud ka daam nahi.

## Formula

cost per 1M tokens = hourly_cost / (tokens_per_s * 3600 / 1,000,000)
breakeven hourly cost = api_price_per_1M * tokens_per_s * 3600 / 1,000,000

B1 me wall time n_ok / rps se nikala. Input rate input_tokens_total / wall.
Output rate aggregate_tps hai, jo output tokens per second hai.
B5 me har concurrency ke 3 repeats ka median liya. Output rate
aggregate_tok_per_sec ka median hai. Input rate har block ke kul
prompt tokens bante wall_sec ka median hai.
Blended cost me asli measured input share use hua, default 0.5 nahi.
Classifier ke liye label fix validation summary use hua, quality 1.0 wala.
Purana classifier summary quality 0 tha, isliye nahi liya.

## B1 cost, $1 per hour example par

| Workload | Input rate | Output rate | Input share | Cost/1M input | Cost/1M output | Blended calculator | Total-token | Goodput |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier label fix | 499.78 | 19.55 | 0.962 | $0.5558 | $14.2119 | $0.5767 | $0.5349 | 1.0 |
| agent_json | 273.08 | 113.27 | 0.707 | $1.0172 | $2.4524 | $1.2279 | $0.7190 | 1.0 |
| chat_long_output | 15.65 | 131.99 | 0.106 | $17.7470 | $2.1045 | $2.3214 | $1.8814 | 0.96 |
| rag_long_input | 474.59 | 1.43 | 0.997 | $0.5853 | $193.8797 | $0.5871 | $0.5835 | 0.0 |

## B1 breakeven, output tokens par

| Workload | Vs $1/1M example | Vs $5/1M example |
| --- | ---: | ---: |
| classifier label fix | $0.0704/hr | $0.3518/hr |
| agent_json | $0.4078/hr | $2.0388/hr |
| chat_long_output | $0.4752/hr | $2.3759/hr |
| rag_long_input | $0.0052/hr | $0.0258/hr |

## B5 cost, $1 per hour example par, median of 3 repeats

| Engine | Conc | Input rate | Output rate | Cost/1M output | Median TTFT | Median total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vLLM | 1 | 16.94 | 32.86 | $8.4536 | 0.106s | 3.895s |
| vLLM | 2 | 34.44 | 68.34 | $4.0648 | 0.169s | 3.732s |
| vLLM | 4 | 68.72 | 136.29 | $2.0382 | 0.319s | 3.750s |
| vLLM | 8 | 124.52 | 243.80 | $1.1394 | 0.501s | 4.196s |
| vLLM | 16 | 182.74 | 348.47 | $0.7971 | 0.942s | 5.868s |
| vLLM | 32 | 276.34 | 523.79 | $0.5303 | 1.727s | 7.798s |
| Ollama | 1 | 12.09 | 24.56 | $11.3090 | 0.099s | 5.210s |
| Ollama | 2 | 21.14 | 40.68 | $6.8282 | 0.172s | 6.292s |
| Ollama | 4 | 32.21 | 63.18 | $4.3967 | 0.367s | 8.102s |
| Ollama | 8 | 30.03 | 58.88 | $4.7174 | 4.519s | 12.979s |
| Ollama | 16 | 31.41 | 59.62 | $4.6589 | 12.501s | 20.721s |
| Ollama | 32 | 32.55 | 61.66 | $4.5049 | 29.090s | 37.195s |

## Hourly cost sensitivity, cost per 1M output tokens

| Cell | $0.50/hr | $1/hr | $2/hr |
| --- | ---: | ---: | ---: |
| B1 agent_json | $1.2262 | $2.4524 | $4.9048 |
| B1 chat_long_output | $1.0523 | $2.1045 | $4.2090 |
| B5 vLLM conc 16 | $0.3986 | $0.7971 | $1.5942 |
| B5 vLLM conc 32 | $0.2652 | $0.5303 | $1.0606 |
| B5 Ollama conc 4 | $2.1984 | $4.3967 | $8.7934 |

## Interpretation

Cost workload ki shape par depend karta hai, sirf engine par nahi.
RAG output $193.8797 per 1M hai kyunki input 204382 tokens aur output
sirf 617 tha, aur goodput 0 tha. Classifier output $14.2119 hai kyunki
har jawab 2 tokens ka tha. Chat me input $17.7470 aur output $2.1045
hai, kyunki GPU ka time lamba output likhne me gaya. Agent sabse
balanced hai.
vLLM concurrency 1 se 32 par output rate 32.86 se 523.79 hua, lagbhag
15.9 guna, aur cost $8.4536 se $0.5303 ho gaya. Saath me median total
3.895s se 7.798s aur TTFT 0.106s se 1.727s hua. Sasta hua, der se mila.
Ollama concurrency 4 ke baad saturate ho gaya. Rate nahi badha, TTFT
29.090s tak gaya, cost bhi nahi gira.

## Prediction audit

1. B5 zyada concurrency par cost sabse kam hoga: sahi, vLLM conc 32
   par $0.5303.
2. B1 ka cost B5 se zyada hoga: sahi, B1 sabse sasta output chat
   $2.1045 hai.
3. Sabse sasta cell shayad SLO fail kare: latency catch dikha, lekin
   B5 asal run config workload par nahi tha, isliye SLO verdict nahi
   diya gaya.
4. Output cost input se zyada hoga: galat, chat me input $17.7470 aur
   output $2.1045 hai.

## Caveats

Throughput measured hai, cost theoretical hai. Hourly cost aur API
price example hain, kisi cloud ya company ke daam nahi. Calculator
100 percent utilization maanta hai, asli cost zyada hoga jab GPU
khaali baithega. Blended calculator formula input_share * input_rate
+ (1 - input_share) * output_rate hai, jo total tokens per second ke
barabar nahi hota, isliye total-token cost alag se diya hai.
B5 config rag_long_input, repeats 2, 60 requests, prefix off bolta
hai, lekin asal B5 run chhota count prompt, 128 output tokens,
repeats 3, prefix on, context 9216 tha. B17 ne asal measured JSON
use kiya hai aur mismatch yahan record hai. B5 quantization aur
context dono engine me alag the, pure engine compare nahi hai.
RAG aur classifier ka output cost akela poori kahani nahi hai, wahan
kaam input-heavy tha.

## Source hashes, sha256

6153b0224681d256904d6c25c66a440de7f4eb96312960108e115e3ea99502c4  docs/b1_classifier_label_fix_summary.json
ebfd9201c85571b435717d64616882cb823a3e8d18391f50dbd0bb0418d33ba3  docs/b1_agent_json_summary.json
4c2a47556c6587afd2701ed346aa84eff9f30da5f0f5caaa3e2c27d1d29969a3  docs/b1_chat_long_output_summary.json
19c93ab9648886afa58414a55f1d3f9d019ee3f95a113b3d3cc0a23a97eca018  docs/b1_rag_long_input_summary.json
6316f62cc35ef8d71c7a49c22dc921da9c4fe861a09b8e2a8eadab0c74b29407  docs/b5_vllm_concurrency.json
a17753d1bab6546b4f8130a0cf0db499f36ef1777b28de76e9f321c079af090f  docs/b5_ollama_concurrency_1_8.json
7d889de530a150fad549ec00e31ee19aedf7b985fee8ec4c35a1e523668a7861  docs/b5_ollama_concurrency_16_32.json
5c6bd6cc752890f3b7aabf7f85e9ec91aafdf0261f4eea1af28fc947578c096a  src/serveverdict/calculators/cost.py
58f34249300804d368fd1b45352d0fdb009683d430f0fd6f836d196dbe1f1c05  configs/experiments/b17_cost_calculator.yaml

Project status at this point: 8 B experiments fully done once this
proof is pushed (B1, B2, B3, B4, B5, B6, B8, B17), B15 half done
(vLLM arms only, Ollama arms pending), 7 pending (B9, B10, B11, B12,
B13, B16, B18). B7 is merged into B8. B14 is the cold-start manifest
work. B10 is the final verdict and goes last, with any SLO revision
considered only before B10.
