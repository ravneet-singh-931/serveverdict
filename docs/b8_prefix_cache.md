# B8 Prefix Cache A/B

Date: 2026-12-26 UTC, Colab Tesla T4

## Setup

- Model: Qwen/Qwen2.5-7B-Instruct-AWQ
- Engine: vLLM 0.36.0
- Prefix file: `prompts/rag_prefix_2k.txt`, 10490 chars,
  counted as 2040 tokens
- Prefix sha256: `d696f49b6fbfbb585c8b5fe9e71e14a9ecda30d81f981295a3ff6dc56a6798f1`
- Prompt tokens from server usage were 2082 to 2085. The suffix
  question was new every time.

## Server config

Both arms used the same config; only the cache flag changed.

- max_model_len 9216, max_num_seqs 32,
  max_num_batched_tokens 8192, gpu_memory_utilization 0.90,
  seed 42
- OFF arm: `enable_prefix_caching False`, confirmed in the log
- ON arm: `enable_prefix_caching True`, confirmed in the log
- KV cache: 121856 tokens, maximum concurrency 13.22x at
  9216 context

## Method

Engine warmup used a separate small prompt and was not counted.
Then came cold shared, 5 warm shared requests with unique suffixes,
and changed prefix 1 and 2. The changed prefix was made by reversing
the same words, keeping the same length, so it should miss the
cache.

Output was 16 tokens, temperature 0, seed 42, top_p 1, and
repetition penalty 1.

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

ON warm TTFT dropped 96.47 percent from cold, making it 28.3 times
faster. The difference between OFF warm and ON warm was 29.3 times.
With the changed prefix, TTFT returned to 3.029 sec, so the control
passed.

## GPU record

OFF started at 68 C and ended at 81 C. ON started at 66 C and ended
at 73 C. OFF performed 8 full prefills and ON performed 2 full
prefills.

## Caveats

- There was one sequence per arm; repeats of 3 have not been run
  yet.
- `cached_tokens` in usage was None. The proof comes from TTFT and
  the changed-prefix control.
- Warmup TTFT was 1.818 sec for OFF and 0.114 sec for ON.
- This used the AWQ model on a Tesla T4 with 16 output tokens.

## Verdict

For RAG or system-prompt workloads with a shared prefix, keep
prefix cache on. TTFT fell from 3.1 sec to 0.106 sec. If the prompt
is unique every time, this benefit will not apply and the first
prefill will be paid in full.
