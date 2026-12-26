> Label: shakedown measured, preliminary.
> Colab Tesla T4 session, 2026-12-26. This was not a runbook Session A/B run,
> so it does not populate the B experiment table in the README.
> Runner: scripts/bench.py. Raw quick JSON stays local under results/raw/,
> gitignored by repo rule. Quick summary is at the end of this doc.

# Shakedown: Ollama vs vLLM on Colab Tesla T4, 2026-12-26

Measured answers for one question: for a 7B model on a small GPU,
when is Ollama enough, and when does vLLM earn its extra complexity?

Version 1 compares Ollama and vLLM serving Qwen2.5 7B Instruct
on a Colab 【entity-Tesla T4¦canonical_name=Tesla】, with repeated runs, cache tests, concurrency
tests, and a small real workload quality check.

## Verdict

| Situation | Pick | Why, measured |
|---|---|---|
| One user, local app, simple setup | Ollama | Ready to answer in about 28 to 31 sec, uses about 5.5 GB GPU memory |
| Many users at the same time | vLLM | 8 concurrent requests: 271.04 vs 74.99 aggregate tok/sec, about 3.6x |
| 4 users at the same time | vLLM | 146.71 vs 75.13 aggregate tok/sec, about 1.95x |
| Single user decode speed | vLLM, slightly | 39.80 vs 34.51 tok/sec median, about 15 percent faster |
| Long prompt, first time, no cache | Ollama | TTFT 1.694 vs 2.528 sec for an 1853 token prompt |
| Same long prompt repeated | Both cache well | Repeat TTFT 0.050 sec Ollama, 0.159 sec vLLM with prefix cache on |
| 4 long prompts together, warm cache | vLLM | Wall 5.05 vs 7.38 sec |
| Answer quality | No winner | Both failed the same RAG question, see quality section |

Short version: Ollama is the easy, light, fast to start option.
vLLM is the throughput option when requests arrive together.
The gap is small for one user and large under concurrency.

## Setup

- GPU: Tesla T4, 15360 MiB, Colab, 70 W power limit
- Model: Qwen2.5 7B Instruct
- Ollama: qwen2.5:7b-instruct-q4_K_M, GGUF Q4_K_M, parallel slots 4, context 4096
- vLLM: Qwen/Qwen2.5-7B-Instruct-AWQ, AWQ 4-bit, float16, max model len 4096
- vLLM config: gpu memory utilization 0.90, max num seqs 16, max num batched tokens 4096
- Temperature 0, seed 42, unless a test says otherwise
- Medians are from 3 runs, unless a row says 1 run

Important: the quantization formats differ, GGUF Q4_K_M vs AWQ.
This is a comparison of two serving setups as a user would run them,
not a pure engine only comparison with identical weights.

## Results

### Single request

| Test | Ollama | vLLM |
|---|---:|---:|
| Short prompt decode, median | 34.51 tok/sec | 39.80 tok/sec |
| Short prompt TTFT | 0.038 sec, prompt cached | 0.057 sec, prefix cache off |
| Long prompt, 1853 tokens, cold TTFT | 1.694 sec | 2.528 sec median, cache off |
| Long prompt decode | 33.37 tok/sec | 36.45 tok/sec |
| Long prompt repeat TTFT | 0.050 sec | 0.159 sec, prefix cache on |
| Long prompt partial prefix TTFT | 0.065 sec | 0.264 sec, prefix cache on |
| New long text TTFT, cache on | Not measured | 2.476 sec |

TTFT rows have different cache states, read the labels before comparing.

### Concurrency, short prompt, 128 output tokens each

| Concurrent requests | Ollama wall | Ollama aggregate | vLLM wall | vLLM aggregate |
|---:|---:|---:|---:|---:|
| 4 | 6.81 sec | 75.13 tok/sec | 3.49 sec | 146.71 tok/sec |
| 8 | 13.65 sec | 74.99 tok/sec | 3.78 sec | 271.04 tok/sec |
| 16 | Not tested, slots were 4 | Not tested | One run only | 426.69 tok/sec, 1 run |

Median TTFT at 8 concurrent: Ollama 3.538 sec, vLLM 0.312 sec.
Ollama ran 8 requests in two waves of 4 slots.
vLLM cap was 16 sequences, so all 8 ran together.

Setup lesson: with Ollama default parallel settings, 4 concurrent
requests took 15.72 sec wall and 32.58 aggregate tok/sec.
Setting OLLAMA_NUM_PARALLEL=4 changed the result to the table above.
Check your parallel setting before blaming the engine.

### Long prompts together, 1853 tokens each

| Test | Ollama | vLLM |
|---|---:|---:|
| 4 long, cold wall | 13.66 sec | 14.23 sec, cache off |
| 4 long, warm wall | 7.38 sec | 5.05 sec, cache on |

### Startup and memory

| Item | Ollama | vLLM |
|---|---:|---:|
| Server start, model already downloaded | 7.6 to 10.0 sec | 120.0, 125.1, 135.0 sec restarts |
| First warmup answer after start | 20.15 to 21.37 sec | Included in engine startup |
| First ever start with download | Model pull not timed here | 273.2 sec, including 116.86 sec download |
| GPU memory while serving | 5465 to 5487 MiB | About 12723 MiB |
| KV cache capacity reported | Not reported | 128000 tokens |

### Real workload quality check

Same 4 prompts on both engines, max 220 output tokens.
Prompt tokens were identical on both: 60, 125, 164, 108.

| Task | vLLM | Ollama |
|---|---|---|
| Code, merge intervals | Correct | Correct |
| RAG QA, return window question | Wrong, said Yes | Wrong, said Yes |
| Summary, exactly 3 bullets | Clean 3 bullets, missed prefix caching point | Points covered, but switched to Chinese and broke format |
| Reasoning, change calculation | Correct working, cut off at 220 tokens | Correct working, cut off at 220 tokens |

The RAG context allowed hardware returns within 15 days.
The question said the device was bought 20 days ago.
The correct answer was No. Both engines answered Yes.
That is a model limitation in this test, not an engine difference.

Real workload decode range: vLLM 39.74 to 41.31 tok/sec,
Ollama 32.34 to 35.94 tok/sec.
Real workload TTFT range: vLLM 0.122 to 0.170 sec,
Ollama 0.087 to 0.172 sec.

## What these numbers do not prove

- One GPU, one model size, one context length, 4096
- Quantization differs: GGUF Q4_K_M vs AWQ 4-bit
- Concurrency caps differ: Ollama 4 slots, vLLM 16 sequences
- Counting prompts are synthetic, real workload was only 4 prompts
- Cache state changes TTFT a lot, always check the label
- Colab T4 is a 70 W card, results will differ on bigger GPUs
- Quality check was manual and small, not a benchmark suite

## Reproduce

Start Ollama with 4 parallel slots:

    OLLAMA_NUM_PARALLEL=4 ollama serve
    ollama pull qwen2.5:7b-instruct-q4_K_M
    python scripts/bench.py --engine ollama

Start vLLM with prefix cache off:

    vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --host 127.0.0.1 --port 8000 --served-model-name serveverdict-qwen-awq --quantization awq --dtype float16 --max-model-len 4096 --gpu-memory-utilization 0.90 --max-num-seqs 16 --max-num-batched-tokens 4096 --disable-prefix-caching --no-enforce-eager
    python scripts/bench.py --engine vllm

Quick smoke test, 1 repeat, concurrency 4 only:

    python scripts/bench.py --engine ollama --quick
    python scripts/bench.py --engine vllm --quick

scripts/bench.py measures TTFT and decode from the client side,
runs a warmup that is not counted, repeats tests, reports medians,
and saves a JSON result with settings and GPU snapshots.
The long prompt cache state depends on server history,
so treat that row as labeled, not as a guaranteed cold run.

The median table above comes from repeated manual test cells
recorded in the notes. The quick JSON files are smoke tests
that prove the runner works on both engines.

## Files

- scripts/bench.py: benchmark runner for Ollama and vLLM
- Lab record: [lab_record_2026-12-26.md](lab_record_2026-12-26.md), all sections with audit and limits
- results/raw/: local raw JSON only, gitignored, summary below

## Status

Version 1 is complete for the setup above.
Possible version 2 ideas: 32 concurrency, Ollama slots 8,
Q4 vs Q8, longer context, cache eviction, open loop load test.


## Quick runner smoke results

One repeat, concurrency 4 only. Smoke test for the runner,
not the source of the median table above.
Raw JSON files stay local under results/raw/, gitignored by repo rule.

| Engine | Single decode | Long TTFT | Concurrency 4 aggregate |
|---|---:|---:|---:|
| Ollama | 32.15 tok/sec | 1.672 sec | 73.67 tok/sec |
| vLLM | 40.87 tok/sec | 2.406 sec | 150.36 tok/sec |

Local files: results_ollama_1798300263.json,
results_vllm_1798300531.json.
