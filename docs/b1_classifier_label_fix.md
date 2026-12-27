# B1 classifier label fix validation

## What we did

The original B1 classifier arm scored quality 0 because the prompt never gave the model the allowed labels. This validation run checks the fixed prompt. The original B1 doc and numbers are unchanged; this doc is a separate addendum.

Old instruction:

```text
Classify the user request. Reply with the label only.
```

New instruction:

```text
Classify the user request into exactly one of these labels: billing, technical, general. Reply with the label only.
```

The fix and the B4 chat workloads were pushed in commit `5db1e90` (`Fix classifier labels and add B4 chat workloads`). Colab synced to that commit and the test suite passed: 23 passed.

## Exact run setup

| Item | Value |
|---|---|
| Run ID | `b1_classifier_label_fix_validation` |
| Experiment | `b1_prefill_vs_decode` |
| Timestamp (UTC) | `2026-12-27T11:10:35.728135+00:00` |
| Git commit | `5db1e90be33cd5a3decd6da37b10d6362c875ba0` |
| Backend | vLLM |
| Model | `Qwen/Qwen2.5-7B-Instruct-AWQ` |
| Model revision | `b25037543e9394b818fdfca67ab2a00ecc7dd641` |
| Hardware | Tesla T4, 15360 MiB, driver 580.82.07, CUDA 13.0 |
| Kernel note | T4 AWQ slower dequant path; no Marlin |
| Schedule | closed |
| Requests | 50 measured |
| Concurrency | 4 (recorded here; the manifest has no concurrency field) |
| Warmup | 10 |
| Seed | 42 |
| Repeat index | 0 |
| Arm order index | 0 |
| Workload | `classifier`, item bank `prompts/tasks_classifier.jsonl` |
| Max tokens | 16 |
| Temperature | 0.0 |
| SLO version | 0 |
| Classifier SLO | TTFT at most 1.0 s, total at most 2.0 s, no decode TPS floor |
| Server | existing server reused, no restart, health HTTP 200 before the run |
| GPU before | 47 C, 12519 MiB used of 15360 MiB, 0% util |
| GPU after | 51 C, 12519 MiB used of 15360 MiB, 0% util |
| Export verify | SYNC_INDEX verification passed |

Server command recorded in the manifest:

```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --dtype float16 --quantization awq --enable-chunked-prefill --disable-prefix-caching --max-model-len 1024 --max-num-batched-tokens 2048 --max-num-seqs 4 --gpu-memory-utilization 0.90 --seed 42 --host 127.0.0.1 --port 8000
```

## Old B1 vs validation

| Metric | Old B1 | Validation | Reading |
|---|---:|---:|---|
| Git commit | `8cec367` | `5db1e90` | fix included |
| Requests | 50 | 50 | same |
| Concurrency | 4 | 4 | same |
| Warmup | 10 | 10 | same |
| Input tokens total | 1957 | 2557 | +600 total, +12 per request |
| Input tokens avg | 39.14 | 51.14 | label list costs input tokens |
| Output tokens total | 162 | 100 | shorter answers |
| Output tokens avg | 3.24 | 2.00 | exact label only |
| TTFT p50 | 0.231 s | 0.308 s | slower |
| TTFT p95 | 0.280 s | 0.441 s | slower |
| Service total p50 | 0.333 s | 0.410 s | slower |
| Service total p95 | 0.397 s | 0.535 s | slower |
| RPS | 11.76 | 9.77 | lower throughput |
| Quality pass rate | 0.0 | 1.0 | fix worked |
| Goodput | 1.0 | 1.0 | SLO passed both times |
| Error rate | 0.0 | 0.0 | no errors |

Validation extremes: TTFT max 0.452 s, service total max 0.592 s, user total max 0.592 s. Aggregate TPS 19.55. Decode time p50 0.083 s, p95 0.192 s, max 0.203 s.

## Per-item results

Only 4 unique classifier items exist; the 50 measured requests repeat them.

| Item | Expected label | n | Input tokens | Output tokens | TTFT median | Service total median | Quality |
|---|---|---:|---:|---:|---:|---:|---:|
| `cls-001` | billing | 12 | 55 | 2 | 0.242 s | 0.381 s | 12/12 |
| `cls-002` | technical | 13 | 49 | 2 | 0.347 s | 0.436 s | 13/13 |
| `cls-003` | general | 13 | 48 | 2 | 0.360 s | 0.438 s | 13/13 |
| `cls-004` | billing | 12 | 53 | 2 | 0.303 s | 0.387 s | 12/12 |

Measured output counts: `billing` 24, `technical` 13, `general` 13. All 50 records have status `ok`, finish reason `stop`, and token source `engine_api`.

Warmup records: 10 ok, outputs `billing` 4, `general` 3, `technical` 3. Warmup quality is `None` because warmup is not quality-checked.

## Prediction audit

Predictions recorded before the run:

| Prediction | Actual | Verdict |
|---|---|---|
| Quality 50/50 | 50/50 | correct |
| Output avg 1 to 2 tokens | 2.00 | correct |
| Input avg about 50 tokens | 51.14 | correct |
| TTFT p50 0.20 to 0.26 s | 0.308 s | wrong, slower |
| Total p50 0.28 to 0.36 s | 0.410 s | wrong, slower |
| SLO 50/50 | 50/50, goodput 1.0 | correct |

## Meaning

The quality failure was a prompt defect, not a model defect. Giving the allowed label set fixed quality from 0 to 50/50 at a cost of 12 extra input tokens per request, while output shrank to exactly 2 tokens per answer.

Latency was worse than both the old B1 arm and the prediction. That difference cannot be attributed to the prompt alone: the old B1 server ran `max_model_len 4608` and `max_num_seqs 16`, while this validation reused the current server with `max_model_len 1024` and `max_num_seqs 4`. With concurrency 4 and max sequences 4 there is no headroom. The quality comparison is direct; the latency comparison carries this caveat.

## Caveats

- Only 4 unique items, repeated to 50 requests.
- Server config differs from the original B1 run, so latency is not a clean prompt-only comparison.
- Decode TPS p50 12.11 and p95 573.40 are not reliable at 2 output tokens; tiny timing differences explode the ratio. Do not use decode TPS from this run.
- `engine_metrics_delta`, `gauge_peak`, and `gauge_mean` are empty in the summary.
- Manifest fields `engine_config` and `cold_start` are empty, and `smoke_ref`, `tokenizer_revision`, `dataset_hash`, `metrics_pre_ref`, `metrics_post_ref`, `output_len_compliance`, and `notes` are null. They are recorded as-is, not filled in.
- Concurrency is not in the manifest; it is recorded in this doc.
- Raw records stay in Colab `results/b1_classifier_label_fix_validation/`; the summary, manifest, and this doc are the pushed proof.
- SLO version 0 was not changed. Goodput excludes quality; quality is reported separately.

## Artifacts

| File | SHA256 |
|---|---|
| `docs/b1_classifier_label_fix_summary.json` | `6153b0224681d256904d6c25c66a440de7f4eb96312960108e115e3ea99502c4` |
| `docs/b1_classifier_label_fix_manifest.json` | `f575e6c010db231a2ded4024a3418c79a69793d88ae38edc97e991da5b4d22f7` |

Pip freeze hash in the manifest: `b88e901e3f9f21dda14a807d940ca8e90277af6895ac86c5a4224f3c70199910`.

## Status and next step

Project status at this point: 6 B experiments fully done (B1, B2, B3, B5, B6, B8), B15 half done (vLLM arms only), 9 pending (B4, B9, B10, B11, B12, B13, B16, B17, B18). B7 is merged into B8. B14 is the cold-start manifest work.

Next: push this proof, sync Colab, then confirm before the B4 long run (`b4_vllm_direct` and `b4_vllm_reasoning`, 30 requests each, concurrency 1, warmup 5, seed 42, current server, no restart).
