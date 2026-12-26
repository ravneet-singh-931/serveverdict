# B5 Concurrency Sweep

Date: 2026-12-26 UTC, Colab Tesla T4
vLLM: Qwen/Qwen2.5-7B-Instruct-AWQ, context 9216, max_num_seqs 32,
prefix cache on, prompt har request unique start tha.
Ollama: qwen2.5:7b-instruct-q4_K_M, context 4096, parallel 4, 100 percent GPU.
Output har request 128 tokens, repeats 3, temperature 0, seed 42, top_p 1, penalty 1.
Prompt chota count prompt tha, unique request id ke sath.

## Measurements, median of repeats 3

| Engine | Conc | Wall sec | Aggregate tok/s | TTFT median sec | TTFT p95 sec | Per request tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vLLM | 1 | 3.895 | 32.9 | 0.106 | 0.106 | 32.9 |
| vLLM | 2 | 3.746 | 68.3 | 0.169 | 0.185 | 34.2 |
| vLLM | 4 | 3.757 | 136.3 | 0.319 | 0.323 | 34.1 |
| vLLM | 8 | 4.200 | 243.8 | 0.501 | 0.504 | 30.5 |
| vLLM | 16 | 5.877 | 348.5 | 0.942 | 0.945 | 21.8 |
| vLLM | 32 | 7.820 | 523.8 | 1.727 | 1.733 | 16.4 |
| Ollama | 1 | 5.211 | 24.6 | 0.099 | 0.099 | 24.6 |
| Ollama | 2 | 6.293 | 40.7 | 0.172 | 0.173 | 20.3 |
| Ollama | 4 | 8.104 | 63.2 | 0.367 | 0.368 | 15.8 |
| Ollama | 8 | 17.390 | 58.9 | 4.519 | 8.732 | 7.4 |
| Ollama | 16 | 34.349 | 59.6 | 12.501 | 25.505 | 3.7 |
| Ollama | 32 | 66.427 | 61.7 | 29.090 | 58.466 | 1.9 |

## Reading

vLLM wall conc 1 se 4 tak lagbhag same raha, batching ka fayda hai.
vLLM aggregate conc 32 tak badha, saturation abhi nahi aaya.
vLLM per request speed conc 32 pe 16.4 tok/s gir gayi, har user slow hua.
Ollama aggregate conc 4 ke baad flat hai, 4 slot saturation pakka hai.
Ollama conc 8 do wave, conc 32 aath wave me gaya, queue TTFT me dikhi.
Conc 32 pe vLLM aggregate Ollama se 8.5 guna hai.

## Caveats

Quantization alag hai, AWQ vs Q4_K_M, pure engine compare nahi hai.
Context alag hai, vLLM 9216 Ollama 4096.
Prompt chota tha, lamba RAG prompt pe number badlega.
GPU garam band me tha, temperature raw JSON me har block pe record hai.

## Verdict

Ek user ya 2 user hai to dono chalenge, vLLM thoda tez hai.
4 se zyada ek sath user hai to vLLM saaf jeet-ta hai.
Ollama parallel 4 ke upar queue hai, speed nahi badhti.
