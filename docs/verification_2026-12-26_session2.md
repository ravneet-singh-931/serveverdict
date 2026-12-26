# Verification Session 2: Ollama vs vLLM, 2026-12-26

Label: preliminary verification, one Colab Tesla T4 session.
This does not replace shakedown Version 1. Config differs, see below.
Quantization differs: Ollama GGUF Q4_K_M vs vLLM AWQ 4-bit.
GPU was hot during later runs, 77 to 82 C, power near the 70 W limit.
Run order and temperature changed the numbers. Read caveats before quoting.

## Setup

| Item | Ollama | vLLM |
| --- | --- | --- |
| Model | qwen2.5:7b-instruct-q4_K_M | Qwen/Qwen2.5-7B-Instruct-AWQ |
| Parallel setting | OLLAMA_NUM_PARALLEL=4 | max-num-seqs 32 |
| Context | num_ctx 4096 in bench payload | max-model-len 9216 |
| Other config | Flash attention false in server log | max-num-batched-tokens 8192, chunked prefill, prefix cache off |
| GPU memory while serving | 5619 MiB | 12993 MiB |
| First answer after start | Warmup TTFT 20.209 sec, model load | Server startup about 210 sec in this session |

## Manual concurrency, prompt about 49-50 tokens, 64 output tokens each

| Engine config | Concurrent | Wall sec | Aggregate tok/s |
| --- | ---: | ---: | ---: |
| Ollama parallel 4 | 4 | 4.37 | 58.58 |
| Ollama parallel 4 | 8 | 9.117 | 56.16 |
| vLLM max-num-seqs 32 | 4 | 2.112 | 121.23 |
| vLLM max-num-seqs 32 | 8 | 2.29 | 223.55 |
| vLLM max-num-seqs 32 | 16 | 3.049 | 335.8 |
| vLLM max-num-seqs 32 | 32 | 4.294 | 476.95 |

Ollama 8 ran in two waves of 4. vLLM 32 all ran together,
TTFT came in three groups, about 0.269, 0.64-0.68, and 1.22-1.29 sec.

## bench.py runner, count prompt 46 tokens

| Test | Ollama | vLLM |
| --- | ---: | ---: |
| Single 256 decode, quick 1 run | 19.37 tok/s | 28.11 tok/s |
| Single 256 decode, repeat median 3 | 24.73 tok/s | 33.57 tok/s normal median |
| Long 1853 prompt TTFT | 1.983 sec | 3.109 quick, 2.838 normal run |
| Concurrency 4 x 128 aggregate | 59.91 quick 1 run | 127.62 quick, 134.98 median 3 |
| Concurrency 8 x 128 aggregate | 62.97, 1 run, two waves | 257.0 median 3 |

Quick single numbers were anomalies on both engines.
Repeats did not reproduce 19.37 or 28.11.
Each repeat got slower as GPU temperature rose from 77 to 82 C.
One run is not a verdict. Repeats, median, and temperature belong in the result.

Ollama concurrency 8 median TTFT was 4.021 sec, but no request waited 4 sec.
Four requests had TTFT about 0.1 sec and four waited about 7.9 sec.
Median alone hides two waves. Show the distribution.

## Runner flaws found

- bench.py default vLLM model is serveverdict-qwen-awq.
  This session server used Qwen/Qwen2.5-7B-Instruct-AWQ, so explicit --model was required.
- bench.py result settings record context 4096 even when vLLM server max-model-len was 9216.
- bench.py saves JSON only at the end. Interrupting concurrency 8 lost the normal vLLM JSON.
  Single and concurrency 4 medians above come from terminal output, concurrency 8 was rerun separately.
- bench.py does not set top_p, repetition penalty, or min_tokens.
  Ollama log showed defaults top_k 40, top_p 0.9, repeat_penalty 1.0, temp 0.
- Concurrency requests use the identical count prompt.
  vLLM prefix cache was off. Ollama prompt cache was on and log showed cached tokens 45, 24, 0, 0 at concurrency 4.

## Token count canary

Prompt file prompts/rag_prefix_512.txt, 2549 chars.
Raw prompt count was 517 tokens on both engines.
Chat templated count was 546 tokens on both engines.
Template overhead was 29 tokens.
Both engines counted the same prompt the same way in this check.
Chat length 546, not raw 517, is the length to lock for final benchmark.

## Files

- results/raw/results_vllm_quick_2026-12-26_session2.json, local raw, gitignored
- results/raw/results_ollama_quick_2026-12-26_session2.json, local raw, gitignored
- Normal vLLM JSON was not saved because of the interrupt.

## Verdict from this session

Many users together: vLLM, about 4x aggregate at concurrency 8 in bench.py test.
One user, simple and light: Ollama, 5.6 GB GPU memory vs about 13 GB for vLLM here.
Long prompt first token: Ollama faster in this session, 1.983 vs 2.838-3.109 sec.
Speed numbers move with GPU temperature. Cooldown and repeats are part of the method, not decoration.
