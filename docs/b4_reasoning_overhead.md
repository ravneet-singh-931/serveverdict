# B4 reasoning overhead

## What we did

Same chat item bank, same model, same server. One arm used the direct template, the other used the reasoning template. The question: how much extra time and how many extra tokens does a reasoning instruction cost?

Answer from this run: the reasoning instruction added 4 input tokens per item and did not make outputs longer overall. Outputs got shorter in total.

## Exact run setup

| Item | Direct arm | Reasoning arm |
|---|---|---|
| Run ID | `b4_vllm_direct` | `b4_vllm_reasoning` |
| Experiment | `b4_reasoning_overhead` | `b4_reasoning_overhead` |
| Timestamp (UTC) | `2026-12-27T11:21:59.255548+00:00` | `2026-12-27T11:30:28.211842+00:00` |
| Git commit | `4415227ac03116001328467e9096b94f5e0c966d` | `4415227ac03116001328467e9096b94f5e0c966d` |
| Workload | `b4_chat_direct` | `b4_chat_reasoning` |
| Template | direct | reasoning |
| Item bank | `prompts/questions_chat.jsonl` | `prompts/questions_chat.jsonl` |
| Backend | vLLM | vLLM |
| Model | `Qwen/Qwen2.5-7B-Instruct-AWQ` | same |
| Model revision | `b25037543e9394b818fdfca67ab2a00ecc7dd641` | same |
| Hardware | Tesla T4, 15360 MiB, driver 580.82.07, CUDA 13.0 | same |
| Kernel note | T4 AWQ slower dequant path; no Marlin | same |
| Schedule | closed | closed |
| Requests | 30 measured | 30 measured |
| Concurrency | 1 (recorded here; the manifest has no concurrency field) | 1 |
| Warmup | 5 | 5 |
| Seed | 42 | 42 |
| Repeat index | 0 | 0 |
| Arm order index | 0, ran first | 1, ran second |
| Max tokens | 512 | 512 |
| Temperature | 0.0 | 0.0 |
| SLO version | 0 | 0 |
| Chat SLO | TTFT at most 2.0 s, total at most 20.0 s, decode at least 15 tok/s | same |
| Server | existing server reused, no restart, health HTTP 200 before the run | same server, no restart |
| GPU before | 47 C, 12519 MiB used of 15360 MiB, 0% util | 55 C, 12519 MiB used, 0% util |
| GPU after | 74 C, 12519 MiB used, 0% util | 73 C, 12519 MiB used, 0% util |
| Export verify | SYNC_INDEX verification passed | SYNC_INDEX verification passed |

Server command recorded in both manifests:

```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 1024 --max-num-batched-tokens 2048 --max-num-seqs 4 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000
```

## Direct vs reasoning

Summary metrics below are computed over the 23 ok requests in each arm. Truncated requests are counted separately and are not in the summary token totals or latency percentiles.

| Metric | Direct | Reasoning | Reading |
|---|---:|---:|---|
| Requests | 30 | 30 | same |
| Ok | 23 | 23 | same |
| Truncated | 7 | 7 | same item, `cht-001` |
| Input tokens total, ok only | 1092 | 1184 | +92 over 23 ok, +4 per item |
| Output tokens total, ok only | 8969 | 8382 | -587 |
| Output avg, ok only | 390 | 364 | -26 tokens |
| Output avg, all 30 | 418 | 399 | -20 tokens |
| TTFT p50 | 0.093 s | 0.090 s | about the same |
| TTFT p95 | 0.149 s | 0.147 s | about the same |
| TTFT max | 0.152 s | 0.153 s | about the same |
| Service total p50, ok only | 11.16 s | 8.54 s | median item changed, see per-item table |
| Service total p95, ok only | 11.84 s | 11.31 s |  |
| Service total max, ok only | 11.91 s | 11.35 s |  |
| Decode TPS p50 | 39.77 | 39.60 | same |
| Decode TPS p95 | 42.12 | 41.20 |  |
| Aggregate TPS | 28.42 | 27.63 |  |
| RPS | 0.073 | 0.076 |  |
| Quality pass rate | 1.0 | 1.0 | over checked requests only |
| Goodput | 0.767 | 0.767 | 23 of 30 |
| Error rate | 0.0 | 0.0 | no errors |
| Timeout rate | 0.0 | 0.0 | no timeouts |

The service total p50 gap is a median artifact: the middle ok answer was 442 output tokens in the direct arm and 337 in the reasoning arm. The per-item table is the honest comparison.

## Per-item results

Only 4 unique chat items exist; the 30 measured requests repeat them. Temperature 0 made each item's output length identical on every repeat.

| Item | n | Direct input | Reasoning input | Direct output | Reasoning output | Output diff | Direct total median | Reasoning total median | Total diff | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `cht-001` | 7 | 47 | 51 | 512 truncated | 512 truncated | 0 | 12.98 s | 13.08 s | +0.10 s | not checked, truncated |
| `cht-002` | 8 | 43 | 47 | 274 | 324 | +50 | 6.95 s | 8.28 s | +1.33 s | 8/8 both |
| `cht-003` | 8 | 55 | 59 | 442 | 337 | -105 | 11.18 s | 8.57 s | -2.61 s | 8/8 both |
| `cht-004` | 7 | 44 | 48 | 463 | 442 | -21 | 11.73 s | 11.23 s | -0.50 s | 7/7 both |

TTFT medians per item, direct then reasoning: `cht-001` 0.087 s and 0.096 s, `cht-002` 0.111 s and 0.133 s, `cht-003` 0.084 s and 0.085 s, `cht-004` 0.089 s and 0.090 s.

All 30 records in each arm have token source `engine_api`. Finish reasons in each arm: `stop` 23, `length` 7. Quality: passed 23, not checked 7 in each arm.

## Warmup records

Each arm had 5 warmup requests with the same item order: `cht-003`, `cht-002`, `cht-004`, `cht-001`, `cht-003`. In each arm 4 finished ok and 1 truncated (`cht-001` at 512 tokens). Warmup output lengths matched the measured lengths per item: direct 442, 274, 463, 512, 442; reasoning 337, 324, 442, 512, 337.

## Prediction audit

Predictions recorded before the runs:

| Prediction | Direct actual | Reasoning actual | Verdict |
|---|---|---|---|
| TTFT p50 0.10 to 0.18 s | 0.093 s | 0.090 s | slightly wrong, faster |
| Decode 43 to 45 tok/s | 39.77 | 39.60 | wrong, slower in both arms |
| Direct output avg 380 to 430 | 390 ok only, 418 all | n/a | correct |
| Reasoning output avg 460 to 512 | n/a | 364 ok only, 399 all | wrong, much shorter |
| Direct total p50 9 to 10 s | 11.16 s | n/a | wrong, slower |
| Reasoning total p50 11 to 12 s | n/a | 8.54 s | wrong, faster |
| Quality 100% both | 23/23 checked | 23/23 checked | correct over checked only |
| Goodput 1.0 both | 0.767 | 0.767 | wrong, truncation |

## Meaning

On this model and template, asking for reasoning did not create a long reasoning chain. The only guaranteed overhead was 4 extra input tokens per item. Output length moved per item in both directions: one item grew by 50 tokens, two shrank, one by 105 tokens. Net output fell.

`cht-001` truncated at 512 tokens under both templates, 7 of 7 times each. That item does not fit the 512 token budget either way. Because truncated answers are not quality-checked, the quality rate of 1.0 covers only 23 of 30 answers per arm. Goodput 0.767 is the number that shows the truncation cost.

## Caveats

- Only 4 unique items, repeated to 30 requests per arm. One item changing style moves the average.
- Temperature 0: identical output length on every repeat of an item. This shows repeatability, not that new questions would behave the same.
- Direct arm ran first starting at GPU 47 C; reasoning ran second starting at 55 C. Decode TPS was nearly identical, so no large thermal effect is visible, but arm order and temperature are recorded here.
- Summary metrics exclude truncated requests. All-30 output averages in this doc include them at 512 tokens.
- `engine_metrics_delta`, `gauge_peak`, and `gauge_mean` are empty in both summaries.
- Manifest fields `engine_config` and `cold_start` are empty, and `smoke_ref`, `tokenizer_revision`, `dataset_hash`, `metrics_pre_ref`, `metrics_post_ref`, `output_len_compliance`, and `notes` are null in both manifests. Recorded as-is.
- Concurrency is not in the manifests; it is recorded in this doc.
- Raw records stayed in Colab `results/b4_vllm_direct/` and `results/b4_vllm_reasoning/`. After the manifest and hash export, the Colab GPU limit was exhausted, so Colab sync verification of this proof is pending until the next GPU session. The summaries, manifests, and this doc are the pushed proof.
- The reasoning summary in this repo was reconstructed from the captured summary output after the Colab GPU limit was exhausted, and the original Colab file could not be recovered because a new runtime does not keep the old temporary disk. One float is written differently: the Colab file had `11.307906969299439` for `user_total_p95`, the repo file has `11.30790696929944`. The numeric values are identical. The original Colab SHA256 was `3ae05570489053e120f0d0bb905721631230e30261de70176b38651cc1dbc69d`; the repo file SHA256 in the artifacts table is `2351a89b8536817b673aac2afe8eecb67f45709ed690a229eec3023f8d028a4a`. The other three JSON files match their Colab hashes exactly.
- SLO version 0 was not changed. Goodput excludes quality; quality is reported separately.

## Artifacts

| File | SHA256 |
|---|---|
| `docs/b4_vllm_direct_summary.json` | `adb42cbde001b546074df5f0151c17fc0ce623e46a84c73ec4e3feb19465f6de` |
| `docs/b4_vllm_direct_manifest.json` | `a5cf420b06464c1179df09ef022ecb09f6e80bd82760c6f1c1ad29c9cb470feb` |
| `docs/b4_vllm_reasoning_summary.json` | `2351a89b8536817b673aac2afe8eecb67f45709ed690a229eec3023f8d028a4a` |
| `docs/b4_vllm_reasoning_manifest.json` | `ca868cef7e0fa448a5fb833c1a29127d6d508c4cd4b71cee72ab669257ed3ba4` |

Pip freeze hash in both manifests: `b88e901e3f9f21dda14a807d940ca8e90277af6895ac86c5a4224f3c70199910`.

## Status and next step

Project status at this point: 7 B experiments fully done once this proof is pushed (B1, B2, B3, B4, B5, B6, B8), B15 half done (vLLM arms only, Ollama arms pending), 8 pending (B9, B10, B11, B12, B13, B16, B17, B18). B7 is merged into B8. B14 is the cold-start manifest work. B10 is the final verdict and goes last, with any SLO revision considered only before B10.

Next: push this proof from the laptop, then pick the next B when GPU access returns. Colab sync verification of this commit is pending until then.
