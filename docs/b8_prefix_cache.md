# B8 Prefix Cache A/B

Date: 2026-12-26 UTC, Colab 【entity-Tesla¦canonical_name=Tesla】 T4
Model: Qwen/Qwen2.5-7B-Instruct-AWQ
Engine: vLLM 0.36.0
Prefix file: prompts/rag_prefix_2k.txt, 10490 chars, counted 2040 tokens
Prefix sha256: [STRIPPED 68 bytes] prompt tokens server usage se 2082 se 2085 aaye, suffix sawal har baar naya tha.

## Server config, dono arm same, sirf cache flag badla

max_model_len 9216, max_num_seqs 32, max_num_batched_tokens 8192,
gpu_memory_utilization 0.90, seed 42.
OFF arm me enable_prefix_caching False log confirm hai.
ON arm me enable_prefix_caching True log confirm hai.
KV cache 121856 tokens, 9216 context pe max concurrency 13.22x.

## Method

Engine warmup alag chota prompt tha, counted nahi.
Phir cold shared, 5 warm shared unique suffix ke sath,
phir changed prefix 1 aur 2. Changed prefix wahi shabd ulta karke banaya,
lambai wahi, cache miss hona chahiye.
Output 16 tokens, temperature 0, seed 42, top_p 1, repetition penalty 1.

## Result

| Request | OFF TTFT sec | ON TTFT sec |
| --- | ---: | ---: |
| Cold shared | 3.076 | 3.007 |
| Warm shared 1 | 3.036 | 0.105 |
| Warm shared 2 | 3.066 | 0.106 |
| Warm shared 3 | 3.115 | 0.113 |
| Warm shared 4 | 3.135 | 0.105 |
| Warm shared 5 | 3.175 | 0.110 |
| Warm median | 3.115 | 0.106 |
| Changed prefix 1 | 3.197 | 3.029 |
| Changed prefix 2 | 3.235 | 0.098 |

ON warm drop cold se 96.47 percent hai, 28.3 guna tez.
OFF warm aur ON warm ka farak 29.3 guna hai.
Changed prefix pe TTFT wapas 3.029 sec ho gaya, control pass hai.

## GPU record

OFF start 68 C, end 81 C. ON start 66 C, end 73 C.
OFF ne 8 full prefill kiye, ON ne 2 full prefill kiye.

## Caveats

Ek sequence per arm hai, repeats 3 abhi nahi hai.
cached_tokens usage me None aaya, proof TTFT aur changed control se hai.
Warmup TTFT OFF 1.818 sec, ON 0.114 sec tha.
AWQ model hai, 【entity-Tesla¦canonical_name=Tesla】 T4 hai, output 16 tokens hai.

## Verdict

Shared prefix wale RAG ya system prompt workload me prefix cache on rakho.
TTFT 3.1 sec se 0.106 sec ho gaya.
Unique prompt har baar hai to ye fayda nahi milega, pehla prefill pura lagega.
