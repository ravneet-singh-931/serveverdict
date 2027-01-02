# B9 Ollama Quantization Sweep: Q4_K_M vs Q5_K_M vs Q8_0

Date: 2026-12-27, Colab Tesla T4.
Experiment: b9_ollama_quant, workload rag_long_input, backend Ollama.
Status: measured, 3 quants x 2 repeats x 50 measured requests = 300/300 ok.
Git commit: 002fde1de4d48307e3db83ad4d04027c66d1aca4.
Ollama version: 0.40.26, server command `ollama serve`, endpoint
127.0.0.1:11434. Hardware: Tesla T4, 15360 MiB, driver 580.82.07,
CUDA 13.0. Pip freeze hash in every cell manifest:
bcb153b8858177d2d1c95296f2b52bc52e497fd1409cbf453d25da78e90a6a58.

## Question

How much difference do decode speed, latency, VRAM, and answer
quality show when the same Qwen2.5-7B-Instruct model runs on Ollama
with Q4_K_M, Q5_K_M, and Q8_0 quantization?

## Locks

- Workload: rag_long_input, prefix prompts/rag_prefix_4k.txt, item bank
  prompts/questions_rag.jsonl, template rag.
- Input was 4083-4098 tokens in each measured request, with total
  204382 input tokens in each cell. Item draw was the same in each
  cell: rag-001 12, rag-002 13, rag-003 13, rag-004 12.
- Closed loop, concurrency 1, 5 warmup + 50 measured per cell, seed 42,
  temperature 0, max tokens / num_predict 128, num_ctx 4534.
- OLLAMA_NUM_PARALLEL 1, max loaded models 1. Before each cell, the
  current model was unloaded, then the target quant was preloaded
  with a canary. --allow-shakedown was not used in measured cells.
  Dry-run was mock and shakedown is not included in headline
  numbers.
- Arm order repeat 0: Q4 arm 0, Q5 arm 1, Q8 arm 2.
  Arm order repeat 1: Q8 arm 0, Q5 arm 1, Q4 arm 2.
- SLO version 0, rag row: TTFT max 5.0s, total max 15.0s, decode minimum
  15.0 tok/s, error rate max 0.01. All three quants stayed inside
  all three SLO numbers and error rate stayed 0.

Manifest gap: each cell manifest captures git commit, seed, warmup,
model id, model revision, repeat index, and arm order index, but
engine_config is empty. num_ctx, concurrency, Ollama version, and
VRAM-after are therefore recorded from the operator ledger, not
auto-captured from the manifest. dataset_hash and
tokenizer_revision are also null.

## Models

| Quant | Model id | Size bytes | Digest | VRAM after run |
|---|---|---:|---|---:|
| Q4_K_M | qwen2.5:7b-instruct-q4_K_M | 4683087332 | 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e | 4839 MiB |
| Q5_K_M | qwen2.5:7b-instruct-q5_K_M | 5444845028 | a1040ddd2b499d1e4bbf451ec0e8720216e2585d985921a967a1d23d29a5e6ba | 5499 MiB |
| Q8_0 | qwen2.5:7b-instruct-q8_0 | 8098538978 | 2d9500c948416525a044cc51a47a1ef93deb045aebf2f61e8d6b3ac3a3cf2290 | 7833 MiB |

In each preload, ollama ps showed 100% GPU and context 4534.

## Per-cell measurements

| Cell | OK | TTFT p50 | TTFT p95 | Service p50 | Service p95 | Decode TPS p50 | Aggregate TPS | RPS | Out tokens | Contains |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Q4 repeat 0 | 50/50 | 0.102s | 0.156s | 0.537s | 0.804s | 25.327 | 22.143 | 1.794 | 617 | 50/50 |
| Q5 repeat 0 | 50/50 | 0.105s | 0.158s | 0.593s | 0.923s | 22.655 | 19.840 | 1.577 | 629 | 50/50 |
| Q8 repeat 0 | 50/50 | 0.111s | 0.160s | 0.677s | 0.999s | 19.723 | 17.618 | 1.430 | 616 | 50/50 |
| Q8 repeat 1 | 50/50 | 0.114s | 0.159s | 0.689s | 0.995s | 19.728 | 17.513 | 1.422 | 616 | 50/50 |
| Q5 repeat 1 | 50/50 | 0.115s | 0.153s | 0.613s | 0.912s | 22.197 | 19.599 | 1.558 | 629 | 50/50 |
| Q4 repeat 1 | 50/50 | 0.106s | 0.154s | 0.541s | 0.832s | 25.250 | 21.892 | 1.774 | 617 | 50/50 |

Repeatability was tight. Decode TPS p50 repeat differences were:
Q4 25.327 vs 25.250, Q5 22.655 vs 22.197, Q8 19.723 vs 19.728.

## Aggregate, mean of 2 repeats

| Quant | Decode TPS p50 | TTFT p50 | Service p50 | Service p95 | Aggregate TPS | RPS | VRAM after | Contains |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Q4_K_M | 25.289 | 0.104s | 0.539s | 0.818s | 22.018 | 1.784 | 4839 MiB | 100/100 |
| Q5_K_M | 22.426 | 0.110s | 0.603s | 0.917s | 19.719 | 1.568 | 5499 MiB | 100/100 |
| Q8_0 | 19.725 | 0.112s | 0.683s | 0.997s | 17.566 | 1.426 | 7833 MiB | 100/100 |

Vs Q4:

- Q5_K_M: decode -11.32%, service p50 +11.92%, TTFT p50 +5.42%,
  aggregate TPS -10.44%, RPS -12.15%, VRAM +660 MiB.
- Q8_0: decode -22.00%, service p50 +26.70%, TTFT p50 +7.76%,
  aggregate TPS -20.22%, RPS -20.09%, VRAM +2994 MiB.

## Quality

Recorded quality_pass_rate was 0.24 in each cell, meaning 12/50.
This is an exact-match scorer artifact. Answers came as full
sentences, so exact match against the expected short answer mostly
failed.

Contains-expected check was 50/50 in each cell and 100/100 in each
quant. Expected terms were: 2011 in rag-001, dortmund in rag-002,
vectra in rag-003, and firmware + update in rag-004.

Unique outputs across both repeats combined:

- Q4_K_M: "The main product line of Meridian Controls is the Vectra
  family of sensor hubs." x26, "Meridian Controls is headquartered in
  Dortmund, Germany." x26, "Firmware update in progress." x24,
  "Meridian Controls was founded in 2011." x24.
- Q5_K_M: same first, second, and fourth answers, with firmware answer
  "Firmware update is in progress." x24.
- Q8_0: "Meridian Controls' main product line is the Vectra family of
  sensor hubs." x26, headquarters answer same x26,
  "A firmware update is in progress." x24, founded answer same x24.

On this workload, the quality difference is only wording, not fact.
This contains check is simple, so it does not support a general
quality equivalence claim. B16 will need raw records and
output_text, so raw records are kept in the bundle.

## Warmup and TTFT caveat

The first warmup TTFT was large in each cell: Q4 r0 3.799s, Q5 r0
3.879s, Q8 r0 3.625s, Q8 r1 3.579s, Q5 r1 3.767s, Q4 r1 3.681s.
After that, warmup TTFT became about 0.09-0.16s.

Prompt cache stayed on and the shared RAG prefix stayed in cache.
Measured TTFT is therefore warm-prefix TTFT, not cold prefill TTFT.
The TTFT difference is small because the large shared prefix was
not being prefilled again. Decode and service differences are the
real quant differences in this setup.

Preload notes: Q8 repeat 0 preload took 55.475s, with load 36.554s
and prompt eval 18.667s, showing a first-compile type cost. Q8
repeat 1 preload was 31.790s, with prompt eval 0.279s. Q5 repeat 1
preload was 18.443s. Q4 repeat 1 preload was 18.265s.

## Verdict

In this T4, Ollama, concurrency 1, rag_long_input setup, Q4_K_M is
the clear winner: fastest decode, lowest VRAM, and contains
quality equal to Q5/Q8. Q5_K_M sits in between, but no quality gain
appeared on this workload, only 11.32% decode cost and 660 MiB
extra VRAM. Q8_0 is the most expensive: 22.00% decode cost and
2994 MiB extra VRAM, without measured quality gain.

Recommendation: keep Q4_K_M as the default for local Ollama serving
until a different quality-sensitive workload shows a Q5 or Q8
benefit with measured proof.

## Limitations

- Concurrency 1 only. Ranking can change under parallel serving.
- One workload, four RAG questions cycling, short outputs of 7-18
  tokens.
- This is warm-prefix TTFT; cold prefill needs a separate
  experiment.
- Quality check is contains-expected, not a deep quality eval.
- Tesla T4 only. Dequant and memory bandwidth differences on
  another GPU can change ranking.
- Ollama does not export engine metrics, so engine_metrics_delta is
  empty.

## Artifacts

Aggregate summary: docs/b9_ollama_quant_summary.json.
Aggregate manifest: docs/b9_ollama_quant_manifest.json.
Per-cell exports: docs/b9_q4_k_m_repeat0_summary.json,
docs/b9_q4_k_m_repeat0_manifest.json, docs/b9_q5_k_m_repeat0_summary.json,
docs/b9_q5_k_m_repeat0_manifest.json, docs/b9_q8_0_repeat0_summary.json,
docs/b9_q8_0_repeat0_manifest.json, docs/b9_q8_0_repeat1_summary.json,
docs/b9_q8_0_repeat1_manifest.json, docs/b9_q5_k_m_repeat1_summary.json,
docs/b9_q5_k_m_repeat1_manifest.json, docs/b9_q4_k_m_repeat1_summary.json,
docs/b9_q4_k_m_repeat1_manifest.json.

Raw records, warmup records, summaries, and manifests are in
results/<run_id>/ and will go in the Colab bundle. Their sha256
hashes are recorded in the aggregate manifest.
