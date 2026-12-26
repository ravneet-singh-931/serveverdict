# ServeVerdict — Cleaned Story and Execution Report

## Scope and source

This report is a cleaned consolidation of the supplied texts. The original excerpt contains **Sections 2–13 only**. Additional supplied logs are included as follows: the initial smoke test in **Section 14**, streaming and repeatability tests in **Section 15**, the long-prompt prefill/decode test in **Section 16**, the 4-request default-config concurrency test in **Section 17**, the Ollama restart with parallel config in **Section 18**, the parallel 4-request concurrency repeat in **Section 19**, the 8-request two-wave concurrency test in **Section 20**, the Ollama baseline summary in **Section 21**, the vLLM environment audit in **Section 22**, the vLLM install in **Section 23**, and the vLLM serve-flags verification and baseline decision in **Section 24**; the vLLM server start/startup observations plus its pending list in **Section 25**; the vLLM smoke/first-streaming observations plus its pending list in **Section 26**; the vLLM three-warm-streaming-repeat observations plus its pending list in **Section 27**; the vLLM first-long-prompt-run observations plus its earlier pending list in **Section 28**; the vLLM long-prompt-repeat-run observations plus its pending list in **Section 29**; the vLLM 4-request concurrency result and earlier pending list in **report Section 30**; the vLLM 8-request identical-prompt result in **report Section 31** (source Section 26) with its source Section 27 pending list; the vLLM 16-request cap-limit result in **report Section 32** (source Section 27) with its source Section 28 pending list; and the vLLM 8 different-counting-prompt result in **report Section 33** (source Section 28) with its earlier source Section 29 pending list; the prefix-cache-ON restart in **report Section 34** (source Section 30) with its earlier source Section 31 pending list; the cold/cached long-prompt pair in **report Section 35** (source Section 31) with its earlier source Section 32 pending list; the warm-cache long-prompt 4-request concurrency result in **report Section 36** (source Section 32) with its earlier source Section 33 pending list; the partial-prefix/new-text results in **report Section 37** (source Section 33) with its earlier source Section 34 pending list in **Section 37.7**; the Ollama parallel-4 restart in **report Section 38** (source Section 34) with its earlier source Section 35 pending list in **Section 38.7**; the Ollama cold/repeat/partial-prefix long-prompt runs in **report Section 39** (source Section 35) with its earlier source Section 36 pending list in **Section 39.7**; the Ollama cold-cache long-prompt 4-request concurrency result in **report Section 40** (source Section 36) with its earlier source Section 37 pending list in **Section 40.7**; the Ollama warm-slot-cache long-prompt 4-request repeat in **report Section 41** (source Section 37); the draft Ollama-vs-vLLM comparison table and verdict in **report Section 42** (source Section 38) with its earlier source Section 39 pending list in **Section 42.7**; and the Ollama short-prompt 4-request repeat in **report Section 43** (source Section 39) with its earlier source Section 40 pending list in **Section 43.7**; the Ollama short-prompt 8-request repeat in **report Section 44** (source Section 40) with the source Section 41 pending list in **Section 44.8** and the separate source Section 41 progress check in **Section 44.9**; the vLLM cache-OFF restart in **report Section 45** (source Section 42) with the earlier source Section 43 pending list in **Section 45.5**; and the vLLM short-prompt 4/8-request repeat in **report Section 46** (source Section 43) with the latest source Section 44 pending list in **Section 46.7**. Duplicate source/result/pending numbers are kept under descriptive headings; in particular, the two source Section 41 logs and the two source Section 43 logs are not merged. The new eight-entry source Sections 44–48 batch is included as report Sections 47–54 in supplied order (44, 45, 46, 47, 47, 48, 47, 48). The two source Section 47 quick-test copies and two source Section 48 pending copies are retained separately in report Sections 51 and 53 and Sections 52 and 54, respectively; they are not independent runs or additional pending items. The later seven-entry source Sections 48–51 batch is included as report Sections 57–63 in supplied order (48, 49, 49, 50, 50, 51, 51). The completeness audit is in **Section 64**, and interpretation limits are in **Section 65**. Section 1 and any earlier-chat test results not included in any supplied text are not invented or silently added. This is not a verbatim raw transcript. All reported experimental values below come from the supplied texts; the report does not independently re-run or verify the experiments. **Missing**, **Not stated**, and **Pending** are intentional labels, not omissions.

Where the pasted Hindi summary uses ambiguous `main`/`tumne` pronouns, the cleaned report describes the action without guessing who performed it. The attribution-sensitive wording from Section 12 is preserved separately below.

## Executive summary

* **ServeVerdict** was defined as an **LLM inference and serving decision tool**. Its proof approach is similar to a car-engine dyno test: run the same workload against different engines and use real measured numbers instead of brochure claims.
* The main goal was to demonstrate value through **proofs of work** and show elite value. MCP was an **optional future goal**, not the main focus.
* The planned design had two separate plugs: a **developer plug** for coding assistants and a **model plug** for target model endpoints. The same adapter approach was intended to support a hosted model, Ollama, and vLLM.
* **Ollama** was planned for local measured proofs and GGUF quantization comparisons. **vLLM** was planned for serving-engine proofs involving continuous batching, prefix cache, chunked prefill, KV metrics, and configuration tuning. **Google Colab free GPU** was included in the plan for real GPU experiments.
* **B8** is the confirmed experiment design in the supplied notes: **P0**, Session **B**, vLLM, `prefix\_on`/`prefix\_off` arms, and a shared **3K** prefix.
* The original excerpt reports a vLLM smoke test, an Ollama smoke test, and a 128-token sanity test. A separate additional Ollama Colab log dated **2026-12-26, evening IST** records two runs of a `qwen2.5:7b-instruct-q4\_K\_M` smoke request. Section 15 now also reports one warm streaming run and three same-prompt warm repeat runs, including TTFT/decode observations and medians. These are smoke/sanity observations, not final benchmark proof.
* Section 16 adds a single long-prompt prefill/decode run with **1853 prompt tokens**, **TTFT 1.686 sec**, and **decode 33.93 tok/sec**, plus GPU before/after readings. The long-prompt and GPU observations are now supplied.
* Section 17 adds the initial default-config 4-request concurrency test: requests were served serially in the order **REQ 1 → REQ 3 → REQ 4 → REQ 2**, with aggregate throughput **32.58 tok/sec** and last-request TTFT **11.762 sec**.
* Section 18 adds the Ollama restart with `OLLAMA\_NUM\_PARALLEL=4` and `OLLAMA\_MAX\_LOADED\_MODELS=1`: warmup HTTP **200** in **4.1 sec**, the model again **100% on GPU**, model size **5.6 GB**, and GPU memory **5465 MiB** (approximately **800 MiB** increase).
* Section 19 adds the parallel 4-request repeat: wall time **6.97 sec**, aggregate throughput **73.47 tok/sec**, and approximately **2.25× throughput** versus one default run, while individual request latency increased to approximately **6.97 sec**.
* Section 20 adds the 8-request test with `OLLAMA\_NUM\_PARALLEL=4`: two waves of 4, wall time **13.65 sec**, aggregate throughput **74.99 tok/sec**, and maximum TTFT **6.898 sec**. The median TTFT **3.551 sec** is misleading because requests waited approximately **0.21 sec or 6.89 sec**, not 3.551 sec. Section 21 summarizes the Ollama baseline. The 8-request test is now supplied.
* Section 22 adds the vLLM environment audit: Python **3.13.18**, `VLLM\_PATH=None`, Torch **2.14.1+cu130**, CUDA available, Tesla T4 capability **(7, 5)**, **113.2 GB** disk free, **12 Gi** RAM, and Ollama using **5471 MiB**. vLLM **0.36.0** is pinned for repeatability.
* Section 23 adds the vLLM install: `vllm==0.36.0`, `VLLM\_PATH=/usr/local/bin/vllm`, Torch downgraded from **2.14.1+cu130 to 2.14.0+cu130**, CUDA **13.0**, and Ollama still loaded.
* Section 24 verifies the vLLM 0.36.0 serve flags and records the baseline: `Qwen/Qwen2.5-7B-Instruct-AWQ`, AWQ, float16, context **4096**, GPU memory utilization **0.90**, max sequences **16**, max batched tokens **4096**, prefix caching explicitly OFF, enforce-eager **False**, host/port **127.0.0.1:8000**, and served-model-name `serveverdict-qwen-awq`. Fairness caveats are GGUF Q4\_K\_M versus AWQ 4-bit, non-identical weights, and Ollama slots **4** versus vLLM cap **16**. Ollama stopping/free GPU memory and the vLLM server start/startup time are supplied in Section 25; two vLLM smoke runs and the first streaming run are supplied in Section 26; three warm vLLM streaming repeats and medians are supplied in Section 27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7.
* Section 25 records the Ollama stop/cooling and the first vLLM 0.36.0 server start on a Tesla T4: `VLLM\_READY`, `/v1/models` HTTP **200**, `STARTUP\_SEC: 273.2` including **116.86 sec** download, GPU KV cache **122,880 tokens**, and **12443 MiB** GPU memory after start. The subsequent two smoke runs and first streaming run are supplied in Section 26; three warm streaming repeats and medians are supplied in Section 27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7.
* Section 26 adds two vLLM smoke runs (`HTTP 200`, **1.352/0.143 sec**, `OK`, **34 prompt / 2 completion tokens**) and one streaming run (`HTTP 200`, **TTFT 0.299 sec**, **TOTAL 6.58 sec**, **46/256 tokens**, **40.77 tok/sec client measured**, with `ANSWER\_START` **1–43**). GPU after streaming was **79 C**, **65.98 W**, and **12447 MiB**. These are smoke/single-run observations, not final benchmark proof; the subsequent three warm repeats and medians are supplied in Section 27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7.
* Section 27 adds three warm vLLM streaming repeats with prefix caching **OFF**: median **TTFT 0.057 sec**, **TOTAL 6.48 sec**, and **decode 39.80 tok/sec client measured**. The log reports approximately **15% higher median decode** and **13% lower median total** for this workload only; cache, quantization, weight, and measurement-method differences remain. GPU before/after was **77 C → 81 C**, with **12447 MiB** throughout.
* Section 28 adds the first vLLM long-prompt run with the same **1853-token** construction: **HTTP 200**, **TTFT 2.623 sec**, **TOTAL 6.14 sec**, **prefill 706.39 tok/sec approx client measured**, **decode 36.45 tok/sec client measured**, and **128 completion tokens**. GPU before/after was **76 C → 80 C**, with **12447 → 12709 MiB**. Possible causes remain unconfirmed. Section 29 adds runs 2 and 3; across all three runs, median TTFT is **2.528 sec**, median approximate prefill is **732.98 tok/sec**, median decode is **36.45 tok/sec client measured**, and median total is **6.02 sec**. The later Ollama cold/repeat/partial-prefix runs are supplied in Section 39.2; the warm long-prompt 4-request repeat is supplied in Section 41.2, the draft comparison table in Section 42, and the Ollama short-prompt 4-request repeat in Section 43.3; remaining repeats for runs not explicitly supplied are pending in Section 46.7.
* Section 30 adds the vLLM 4-request concurrency test with four identical counting prompts, `ThreadPoolExecutor max\_workers 4`, prefix caching **OFF**, and `max-num-seqs` cap **16**: **wall 3.49 sec**, **512 total completion tokens**, **aggregate 146.71 tok/sec**, **median TTFT 0.193 sec**, and **maximum TTFT 0.239 sec**. GPU before/after was **76 C → 79 C**, with **12709 → 12711 MiB**. The original run is in this section; Runs 2–3 and the three-run summary are supplied in Sections 46.2–46.3. The 8-request identical-prompt test is supplied in Section 31.2, the 16-request cap-limit test in Section 32.2, and the 8 different-counting-prompt test in Section 33.2; remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), and cache-miss/eviction testing remain pending in Section 46.7; prefix-cache-ON long-prompt tests are supplied in Sections 35–37.
* Section 31 adds the vLLM 8-request identical-counting-prompt test with `ThreadPoolExecutor max\_workers 8`, prefix caching **OFF**, and `max-num-seqs` cap **16**: **wall 3.91 sec**, **1024 total completion tokens**, **aggregate 262.21 tok/sec**, **median TTFT 0.501 sec**, and **maximum TTFT 0.525 sec**. The Ollama parallel comparison is **13.65 sec / 74.99 tok/sec / 3.551 sec median TTFT / 6.898 sec maximum TTFT**; the source observes approximately **3.5× aggregate** for vLLM in this run only.
* Section 32 adds the vLLM 16-request cap-limit test: **wall 4.8 sec**, **2048 total completion tokens**, **aggregate 426.69 tok/sec**, **median TTFT 0.664 sec**, **median total 4.78 sec**, and **maximum total 4.79 sec**. REQ 1 had **0.222 sec TTFT**, REQ 2–16 had **0.650–0.674 sec**, and all totals were **4.76–4.79 sec**. No Ollama 16-concurrency comparison was supplied.
* Section 33 adds eight different counting prompts with start numbers **1, 101, 201, 301, 401, 501, 601, 701**, per-request seeds **43–50**, prefix caching **OFF**, and `max-num-seqs` not stated: **wall 3.82 sec**, **1024 total completion tokens**, **aggregate 268.25 tok/sec**, and **median TTFT 0.427 sec**. The comparison with the identical-prompt vLLM run is **268.25 versus 262.21 tok/sec**; some `ANSWER\_START` excerpts are truncated, and the same real workload on Ollama (the vLLM real workload is supplied in Section 47) and remaining cache-OFF/warm long-prompt concurrency repeats remain pending in Section 46.7.
* The original excerpt had repeat runs pending; Ollama's three warm repeats, vLLM's three warm streaming repeats, vLLM's three long-prompt runs (the first run plus two repeats), vLLM's 4-request, 8-request identical-prompt, 16-request cap-limit, and 8 different-counting-prompt concurrency runs, the prefix-cache-ON restart, the cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and the partial-prefix/new-text runs are now supplied. The Ollama return to parallel 4 slots, sequential cold/repeat/partial-prefix runs, and cold-cache 4-request concurrency are also supplied in Sections 38–40; the warm long-prompt repeat, draft comparison table, and Ollama short-prompt 4-request repeat are supplied in Sections 41–43. The Ollama short-prompt 8-request repeat, vLLM cache-OFF restart, and vLLM short-prompt 4/8-request repeats are supplied in Sections 44–46. The vLLM real workload is supplied in Section 47; Ollama quick-mode execution and source-reported JSON save remain supplied in Sections 51 and 53 (the second is a duplicate copy). The later source Sections 48–51 batch supplies the vLLM quick-mode switch/run and JSON-verified metrics in Sections 57 and 59 (the same result file, not independent repeats), README creation in Section 61, and a source-reported final file check and one-line final verdict in Section 63. Current pending items are the detailed same real workload on Ollama, detailed side-by-side quality comparison, repository inclusion checklist, vLLM 16-request and other unsupplied concurrency repeats/medians, cache-OFF long-prompt concurrency repeat/raw log, new-text cache-miss confirmation, prefill-reason testing, final cross-workload raw benchmark evidence, and repeated/other-configuration restart timing beyond the supplied observations; optional version 2 items are deferred in Section 46.7 (32 concurrency/cap increase, Ollama slot 8, Q4-vs-Q8, long context, cache eviction, and open-loop load testing). No-download vLLM restarts are supplied for one prefix-cache-ON restart in Section 34.2 at **120.0 sec**, one cache-OFF restart in Section 45.2 at **135.0 sec**, and an additional restart in Section 57 at **125.1 sec**, not as universal restart-time claims. No final cross-workload raw benchmark result is supplied.
* **Sections 34–37 add the prefix-cache-ON evidence:** one restart without download took **120.0 sec** (Section 34.2); the identical long-prompt cold/cached pair had TTFT **2.587/0.159 sec**, totals **6.09/3.67 sec**, and decode **36.51/36.44 tok/sec** (Section 35.2); warm-cache four identical long prompts had wall **5.05 sec**, aggregate **101.44 tok/sec**, and median/max TTFT **0.584/0.709 sec** (Section 36.2); partial-prefix and new-text runs had TTFT **0.264/2.476 sec**, totals **3.74/6.02 sec**, and decode **36.78/36.13 tok/sec** (Section 37.2). These are run-specific observations, not universal scaling, cache-hit, or cross-workload claims.
* **Sections 38–40 add the Ollama evidence:** one parallel-4 restart was ready in **10.0 sec** with **21.37 sec** warmup (Section 38.2); sequential cold/repeat/partial-prefix long-prompt runs had TTFT **1.694/0.050/0.065 sec**, totals **5.53/3.89/4.00 sec**, and decode **33.37/33.37/32.55 tok/sec** (Section 39.2); cold-cache four-request concurrency had wall **13.66 sec**, aggregate **37.47 tok/sec**, and median/max TTFT **4.905/7.003 sec** (Section 40.2). These are one-run/sequential observations, not universal startup, cache, scaling, or cross-workload claims.
* **Sections 41–43 add the latest Ollama evidence:** the warm long-prompt four-request repeat had wall **7.38 sec**, aggregate **69.35 tok/sec**, and median/max TTFT **0.374/0.378 sec** (Section 41.2); the Ollama-versus-vLLM table and verdict in Section 42 remain **draft** because quantization, slot caps, cache states, decode measurement methods, run counts, and answer quality are not controlled or supplied (Section 42); the Ollama short-prompt four-request three-run summary had median wall **6.81 sec** and aggregate **75.13 tok/sec** (Section 43.3). These are run-specific observations, not universal superiority, guaranteed cache-hit, inferred per-request decode-rate, or final cross-workload claims.
* **Sections 44–46 add the latest repeat/restart evidence:** Ollama's 8-request short-prompt three-run medians were wall **13.65 sec**, aggregate **74.99 tok/sec**, and median TTFT **3.538 sec** (Section 44.4); one vLLM cache-OFF restart took **135.0 sec**, with **128,000 KV tokens** and the supplied startup breakdown (Section 45.2); vLLM short-prompt 4/8-request three-run aggregate medians were **146.71/271.04 tok/sec**, with wall medians **3.49/3.78 sec** and median TTFT **0.193/0.312 sec** (Section 46.3). The source compares 8-request aggregate as approximately **3.6×** Ollama's **74.99 tok/sec**, while Ollama's 4/8 medians were **75.13/74.99 tok/sec**. These are counting-workload/Tesla T4 observations, not universal model/GPU ceilings, real-workload results, or a final verdict.



* **Sections 47–54 add the real-workload and runner evidence:** the vLLM code/RAG QA/summary/reasoning prompts were run one at a time with temperature `0`, seed `42`, `max\_tokens 220`, and prefix caching **OFF**. Client decode was **39.74–41.31 tok/sec** and TTFT was **0.122–0.17 sec**; RAG\_QA failed the date condition, SUMMARY was **PARTIAL**, and REASONING was **INCOMPLETE** at the 220-token limit. The Ollama quick-mode log supplies warmup **0.118/3.97 sec**, single-short **0.039/8.0 sec** with **46/256 tokens** and **32.15 tok/sec**, single-long **1.672/5.7 sec** with **1853/128 tokens** and **31.76 tok/sec**, and concurrency-4 **6.95 sec / 73.67 tok/sec**. It reports `results\_ollama\_1798300263.json` at **3.1K**; this is source-reported, not independently verified. The repeated quick-test and pending copies in Sections 53–54 are not independent runs. The detailed same real workload on Ollama, detailed side-by-side quality comparison, repository inclusion checklist, and remaining raw benchmark evidence remain pending in Section 46.7; the vLLM quick-mode run, README creation/final file check, and source-reported final verdict are supplied in Sections 57–63.
* **Sections 57–63 add the vLLM quick-run, README, and completion evidence:** the source Section 48 switch log records a vLLM restart of **125.1 sec** and `results\_vllm\_1798300531.json`; the source Section 49 JSON-verified log records one quick run with settings `temperature 0`, `seed 42`, `context 4096`, `repeats 1`, `concurrency\_levels \[4]`, `quick True`, single-short **0.054/6.32 sec** with **46/256 tokens** and **40.87 tok/sec**, single-long **2.406/5.85 sec** with **1853/128 tokens** and **37.15 tok/sec**, and concurrency-4 **3.41 sec / 150.36 tok/sec / 0.178 sec median TTFT**. GPU before/after was **75 C/31.47 W/12723 MiB → 77 C/37.46 W/12991 MiB**. These are one-run smoke observations, not a new three-run median. The README-creation log is in Section 61; the final file check in Section 63 reports source-reported sizes/lines/flags and a one-line verdict: light/single-user setup favors Ollama, concurrent users favor vLLM (about **3.6×** at 8 concurrency), and no quality winner. These completion statements are source-reported, not independent verification of every raw test.



## 2\. ServeVerdict ki shuruat — Project origin

* The excerpt says **Section 2: LLM Inference and Serving** was studied from notes.
* The idea was not to leave the study only in notes; it was to turn it into a project that shows **real value**.
* The final project name became **ServeVerdict**.
* ServeVerdict is an **LLM inference and serving decision tool**.
* Simple analogy: a **car engine dyno test**—same workload, different engines, no brochure claims, and real measured numbers.
* The main focus was locked on showing **proofs of work** to demonstrate elite value.
* The MCP part was not the main focus; it was an **optional future goal**.

## 3\. MCP plug idea

The excerpt records a question about making ServeVerdict an easy plug-in for coding assistants, for developers and users, whether the target is a frontier model or self-hosted.

Two different plugs were made clear:

|Plug|Connection described in the excerpt|
|-|-|
|**Developer plug**|The coding assistant connects to ServeVerdict through **MCP**.|
|**Model plug**|ServeVerdict connects to the target model endpoint, whether it is a frontier API or self-hosted.|

Additional design points:

* The target needs a **streaming chat endpoint**, ideally **OpenAI compatible**.
* The same benchmark engine could test a **hosted model, Ollama, and vLLM**—all three.
* MCP could run locally over **stdio** or remotely over **Streamable HTTP**; both were discussed.

## 4\. Ollama and vLLM roles

The excerpt records the question **“did u added ollama / vllm?”** The answer was yes: both were added, but their roles were different.

|Component|Role|Planned proof/comparison area|
|-|-|-|
|**Ollama**|Local measured proof|Initially **Q4 versus Q8**, comparing **TTFT, TPS, concurrency, and quality**. Later, the plan was **GGUF Q4, Q5, Q8 quantization compare**.|
|**vLLM**|Serving-engine proof|**Continuous batching, prefix cache, chunked prefill, KV metrics, and config tuning**.|

Execution-plan details:

* Earlier, vLLM work included a **config generator** and **metrics parser**, with an optional real benchmark if a GPU was available.
* The excerpt says **Google Colab free GPU** was available, so real GPU experiments entered the plan.
* Both backends were to use the **same adapter design**, so ServeVerdict could plug into either endpoint.

## 5\. Full plan requested

The excerpt records a request for a complete plan covering what the project is, its name, what it uses, what it measures, the differences, and which benchmarks will run—fully complete.

The plan included these parts:

* **Google Colab** free GPU lab.
* **Ollama** local quantization comparison.
* **vLLM** serving-engine proof.
* **Python** benchmark runner, calculators, and simulators.

The verdict was not to be based only on speed. It also had to include **throughput, goodput, errors, and quality**.

Recommendation examples were:

* Context trim.
* Output cap.
* Concurrency increase.
* Prefix cache enable.
* Quantization change.
* Engine config change.
* Route the workload elsewhere.

Each claim was to have a confidence label. The labels stated in the excerpt are **measured, calculated, simulated, and explained**.

**Missing:** The exact complete technology-stack list was not confirmed in the note.

## 6\. Section 2 coverage and Brief

The target was to cover **95 percent (95%) of the topics**.

Coverage levels were:

|Level|Meaning|
|-|-|
|**M**|Measured|
|**C**|Calculated|
|**S**|Simulated|
|**E**|Explained|
|**X**|Skipped because it was too expensive or impossible at that stage|

The rule was that core topics would be measured, while only heavy-hardware topics could remain simulated or explanation-only, so claims stay honest.

### 2.1 Prefill vs decode

Planned coverage:

* **RAG, agent JSON, chat, and classifier workloads**.
* **TTFT and TPS split**.
* **Latency formula**.
* **TFLOPS**.
* **Memory bandwidth and VRAM** for the GPU selector.
* **Long output versus direct answer** experiment.
* Level **M plus C plus E** (`M + C + E`).

### 2.2 KV cache

Planned coverage:

* **Layers**.
* **KV heads**.
* **Head dim**.
* **Bytes**.
* **KV calculator using GQA**.
* **Context and concurrency** portion.

The coverage level for 2.2 was not explicitly stated in the excerpt.

**Missing:** The exact complete list of sections after **2.2** was not present in the retrieved note and was not guessed.

**Brief management rule:** **Brief v2.0 Part 1** was to be the single source of truth. Each generated part was to be saved and followed by **NEXT**. If a limit was reached, **compact mode** was to be used.

## 7\. Confirmed benchmark design: B8

The supplied notes confirm this B8 design:

|Field|Value|
|-|-|
|Experiment|**B8**|
|Priority|**P0**|
|Session|**B**|
|Hypothesis|On a shared **3K** prefix, enabling prefix cache should reduce **TTFT p95 by at least 40 percent (40%)**.|
|Hypothesis backend|**vLLM**|
|Arms|**prefix\_on** and **prefix\_off**|
|Workload|**rag\_shared\_prefix**|
|Prompt source|`prompts/rag\_prefix.txt`|
|Fixed prefix|**3K-token** fixed system prefix|
|Variable part|Seeded sample from `questions\_rag.jsonl`|
|Input tokens target|**4096**, to be verified with the tokenizer at load time|
|Max output tokens|**128**|
|Temperature|**0.0**|
|Seed|**42**|
|Quality check|**null**|

The lock was explicit: **prefix cache stays OFF in base runs; only the B8 ON arm has it ON.**

**Missing:** The exact complete list of experiments other than B8 was not confirmed in the supplied notes.

## 8\. Agent Direction part

* On **26 Dec, afternoon (dopahar)**—the excerpt does not state a year—the **ServeVerdict Agent Direction** text was shared.
* For the codebase agent, the rule was to use **direction only through clear prompts**, because the codebase agent has more codebase-specific knowledge.
* **Missing:** The exact full Agent Direction text and its final decision were not complete in the supplied note.
* **Missing:** The scaffold/code repository's current state was not confirmed.

## 9\. Evening execution started

The excerpt records the question **“do you remember my ServeVerdict project?”** It then says some commands were to be run first. The exact initial commands are not included in the excerpt.

Reported environment:

|Item|Reported value|
|-|-|
|vLLM|**0.36.0**|
|torch|**2.14.0+cu130**|
|CUDA|**True**|
|GPU|**Tesla T4**|

Version and compatibility points:

* The old plan was based on **vLLM 0.9.2**, while the available version was **0.36.0**; the old launch command should not be pasted directly.
* In this version, prefix cache may default to **ON**; for base runs it must be **forced OFF**.
* `vllm serve --help` was to be used to check flags for **disable prefix caching, quantization, revision, chunked prefill, and max model len**.
* GPU name, **memory total, memory free, and disk space** were to be checked.
* Warning: `python -m vllm.entrypoints.openai.api\_server` is deprecated and will be removed in **v0.37.0**; use **`vllm serve`** instead.

## 10\. vLLM smoke test

Reported result:

|Measurement|Reported value|
|-|-|
|HTTP|**200**|
|TIME\_SEC|**1.79**|
|ANSWER|**4**|
|Prompt tokens|**45**|
|Completion tokens|**2**|
|Total tokens|**47**|
|Review|**PASS**|

The model did not merely load; it also worked. The prompt-token count of **45** was explained by the small question plus the chat format and default system instructions.

## 11\. Ollama not found to Ollama smoke test

After the vLLM smoke test, the excerpt records **“ollama not found.”** Ollama still needed to be installed, and the question **“how can i install ollama”** was recorded.

The later Ollama smoke test used the endpoint:

```text
127.0.0.1:11434/api/chat
```

The test code was to print:

* HTTP
* TIME\_SEC
* ANSWER
* PROMPT\_TOKENS
* OUTPUT\_TOKENS
* LOAD\_SEC

It also included an `ollama ps` check and a GPU memory check.

Reported Ollama smoke result:

|Measurement|Reported value|
|-|-|
|HTTP|**Not stated in the excerpt**|
|TIME\_SEC|**Missing**|
|ANSWER|**4**|
|PROMPT\_TOKENS|**32**|
|PROMPT\_EVAL\_SEC|**0.037**|
|OUTPUT\_TOKENS|**2**|
|EVAL\_SEC|**0.034**|
|LOAD\_SEC|**Missing**|
|Review|**PASS**|

The derived decode was approximately **59 tok/sec**, but it came from a **2 token sample**, so the excerpt says not to rely on it.

The first load and warmup took more time. The exact installation steps and the exact Ollama smoke **TIME\_SEC** and **LOAD\_SEC** were **missing**.

## 12\. Note-taking rule and 128-token test

After the Ollama smoke test, the instruction was to note **everything from top to bottom without omitting anything**.

Reported 128-token sanity-test result:

|Measurement|Reported value|
|-|-|
|HTTP|**200**|
|TIME\_SEC|**3.45**|
|PROMPT\_TOKENS|**41**|
|OUTPUT\_TOKENS|**128**|
|LOAD\_SEC|**0.001**|
|EVAL\_SEC|**3.354**|
|DECODE|**38.2 tok/sec**|
|Review|**PASS**|

* `ANSWER\_START` counting began at **`1 | 2 | 3`** and was cut at **`36 | 3`**.
* This was a **warm run**.
* The output cap was hit **exactly**.
* Prefill and overhead were approximately **0.095 sec**.
* **38.2 tok/sec** was described as a sustained baseline, but it was a **single run**, so it was not final benchmark proof.
* The excerpt records an instruction to run the same run **4 more times** (`4 baar aur`).
* The execution was then stopped so that everything could be noted first.
* The initial note covered only recent tests; it was corrected to require notes from **previous chats, from the beginning through the present**, because this was a new chat.

**Attribution-sensitive source wording preserved:**

> “Maine same run 4 baar aur chalane ko bola tha.”  
> “Tumne roka aur bola pehle har cheez note karo.”  
> “Maine sirf recent tests ka note banaya, tumne correct kiya ki pichli chats se shuruat se ab tak note karo, ye new chat hai.”

## 13\. Missing items and execution status at the end of the original excerpt

These are the statuses explicitly recorded in the original Sections 2–13 excerpt. Later supplied logs add results in Sections 14–30; they do not erase this historical status list.

The supplied notes explicitly identify these gaps:

|Item|Status|
|-|-|
|Model name and quantization|**Missing**|
|Ollama run GPU and memory details|**Missing**|
|Exact prompts, temperature, and seed in the smoke tests|**Missing**|
|Exact complete Section 2 list after 2.2|**Missing**|
|Exact complete list of benchmark experiments other than B8|**Missing**|
|Full technology stack and scaffold/code repository current state|**Missing**|
|Exact full Agent Direction text|**Missing**|
|Agent Direction final decision|**Missing**|
|Repeat runs|**Pending in the original excerpt; Ollama's 3 warm streaming repeats are supplied in Section 15.2, vLLM's 3 warm streaming repeats are supplied in Sections 27.2–27.3, and vLLM's 3 long-prompt runs are supplied in Sections 28–29. Ollama's warm long-prompt 4-request repeat is supplied in Section 41.2; remaining repeats for runs not explicitly supplied are pending in Section 46.7**|
|Final benchmark|**Not started in the original excerpt; no later final-benchmark result is supplied**|

Additional details not supplied in this pasted excerpt:

* Section 1 of the original conversation.
* Exact initial environment-check commands and full smoke-test code.
* The Ollama smoke test's HTTP status.
* The year for the “26 Dec afternoon” reference.
* The specific environment used for each smoke test—Colab versus another machine.

## 14\. Additional Ollama Colab Smoke Test Log

**Date:** 2026-12-26, evening IST  
**Project:** ServeVerdict  
**Goal:** Check Ollama runs on GPU before any benchmark.

> This additional log describes a \*\*fresh Colab runtime\*\*. It is retained as a separate execution record and does not overwrite the earlier excerpt's reported vLLM environment.

### 14.1 Starting audit

|Field|Reported value|
|-|-|
|OLLAMA\_PATH|`None`|
|VLLM\_PATH|`None`|
|GPU|Tesla T4, **14910 MiB** reported in audit|

Meaning and decision recorded in the log:

* This was a **fresh Colab runtime**.
* Ollama and vLLM were both not installed.
* GPU was available.
* Decision: use **only Ollama first**; vLLM was not yet used.
* Reason: use **one engine at a time**, otherwise confusion would occur.

### 14.2 Ollama install and server start

* Ollama version: **0.40.26**.
* API check: `{"version":"0.40.26"}`.

Warning seen:

```text
Warning: could not connect to a running Ollama instance
Warning: client version is 0.40.26
```

Interpretation recorded in the log:

* The warning appeared **before the server started**.
* The API response showed that the server was running.
* This was **not an error**.

### 14.3 Model pull

|Field|Reported value|
|-|-|
|Model|`qwen2.5:7b-instruct-q4\_K\_M`|
|Model ID|`845dbda0ea48`|
|Size|**4.7 GB**|
|Quantization|**Q4\_K\_M**|

### 14.4 Smoke test settings

* Endpoint: `POST http://127.0.0.1:11434/v1/chat/completions`.
* Prompt: `Reply with only: OK`.
* temperature: `0`.
* max\_tokens: `5`.
* The same request was run **2 times**.

### 14.5 Smoke test results

#### Run 1

|Measurement|Reported value|
|-|-|
|HTTP|**200**|
|TIME\_SEC|**169.08**|
|ANSWER|`OK`|
|prompt\_tokens|**34**|
|cached\_tokens|**0**|
|completion\_tokens|**2**|
|total\_tokens|**36**|

#### Run 2

|Measurement|Reported value|
|-|-|
|HTTP|**200**|
|TIME\_SEC|**0.07**|
|ANSWER|`OK`|
|prompt\_tokens|**34**|
|cached\_tokens|**33**|
|completion\_tokens|**2**|
|total\_tokens|**36**|

#### OLLAMA\_PS

|Field|Reported value|
|-|-|
|NAME|`qwen2.5:7b-instruct-q4\_K\_M`|
|SIZE|**4.7 GB**|
|PROCESSOR|**100% GPU**|
|CONTEXT|**4096**|
|RUNNER|`llamacpp`|
|UNTIL|**4 minutes from now**|

#### GPU

* GPU: **Tesla T4**.
* Used: **4653 MiB**.
* Total: **15360 MiB**.

The starting audit reports **14910 MiB**, while the later GPU check reports **15360 MiB total**. Both values are retained exactly as reported; the supplied log does not explain the difference.

### 14.6 Interpretation

* Run 1's **169.08 sec** was **not inference speed** and was not an allowed latency claim.
* Run 1 was a **cold start**: the model was loaded into GPU for the first time.
* The reason for the **169 sec** duration was **not confirmed**.
* Run 2's **0.07 sec** was also **not speed proof**.
* Run 2 had only **2 output tokens**, and **33 prompt tokens were cached**.
* The actual proof was that the model ran **100% on GPU**, not on CPU.
* GPU memory use was **4653 MiB**.

### 14.7 Locks and decisions

* Do **not mix cold start** into benchmark time.
* Keep **warmup always separate**.
* Do **not make a tok/sec claim** from a small output.
* Lock **`num\_ctx` explicitly to 4096**; do not depend on the default.
* Use **temperature 0** and **seed 42** for repeatability.
* Use **`keep\_alive 30m`**.
* Reason: without `keep\_alive`, the model unloads after approximately **5 minute** of idle time.
* vLLM had **not yet been installed** at this stage.

### 14.8 Claim allowed

**Allowed:**

* Ollama **0.40.26** ran on **Tesla T4**.
* The **Qwen2.5 7B Q4\_K\_M** model loaded **100% on GPU**.
* The OpenAI-compatible endpoint returned **HTTP 200**.

**Not allowed yet:**

* Claim that the model is fast or slow.
* Call **169.08 sec** latency.
* Call **0.07 sec** speed.
* Give any tok/sec number.

### 14.9 Pending at the time of the initial log

* Streaming test result: **Pending at that point**.
* TTFT measurement: **Pending at that point**.
* Decode tok/sec measurement: **Pending at that point**.
* Check `UNTIL` after **`keep\_alive 30m`**: **Pending at that point**.

**Status update from Sections 15–37:** The streaming result, warm TTFT/decode observations, three same-prompt repeat runs, and an `UNTIL: 29 minutes from now` observation are now supplied. Long-prompt TTFT and GPU temperature/power/clock observations are now supplied in Section 16. The initial default-config 4-request concurrency test is now supplied in Section 17, the parallel-config restart/warmup is supplied in Section 18, the same 4-request parallel repeat plus default-vs-parallel comparison are supplied in Section 19, the 8-request two-wave test is supplied in Section 20, the vLLM environment audit is supplied in Section 22, vLLM 0.36.0 installation plus the Torch recheck are supplied in Section 23, and vLLM serve-flag verification plus the baseline decision are supplied in Section 24. Ollama stopping/free GPU memory and vLLM server start/startup time are supplied in Section 25; two vLLM smoke runs, the first streaming run, and three warm vLLM streaming repeats with medians are supplied in Sections 26–27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; Q4-vs-Q8 quantization, final cross-workload benchmarking, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), and prefill-reason testing also remain pending; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec. Earlier pending references are in Sections 15.3, 16.7, 17.6, 18.7, 19.7, 21.2, 22.5, 23.4, 24.4, 25.8, 26.7, 27.7, 28.7, 29.7, 30.7, 31.7, 32.7, 33.7, 34.7, 35.7, and 36.7; the latest pending list is in Section 46.7, including the remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat) and the prefill-reason test.

## 15\. Streaming and Repeatability Tests — Additional Ollama Colab Log

The source contains two sections labeled **Section 10**. They are kept as separate repeatability and pending-list subsections below so neither is lost.

### 15.1 Streaming test (source Section 9)

**Endpoint:** `POST http://127.0.0.1:11434/api/chat`  
**Prompt:** `Count from 1 to 100, separated by commas. No explanation.`

|Setting|Value|
|-|-|
|stream|`true`|
|keep\_alive|`30m`|
|temperature|`0`|
|seed|`42`|
|num\_predict|`256`|
|num\_ctx|`4096`|

**Result**

|Measurement|Reported value|
|-|-|
|HTTP|**200**|
|TTFT\_SEC|**0.077**|
|TOTAL\_SEC|**6.9**|
|PROMPT\_TOKENS|**46**|
|EVAL\_TOKENS|**256**|
|DECODE\_TOK\_PER\_SEC|**37.54**|

`ANSWER\_START` was:

```text
1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,
```

**OLLAMA\_PS**

|Field|Reported value|
|-|-|
|NAME|`qwen2.5:7b-instruct-q4\_K\_M`|
|ID|`845dbda0ea48`|
|SIZE|**4.7 GB**|
|PROCESSOR|**100% GPU**|
|CONTEXT|**4096**|
|RUNNER|`llamacpp`|
|UNTIL|**29 minutes from now**|

**Interpretation recorded in the log**

* `keep\_alive 30m` worked; `UNTIL` showed **29 minutes from now**.
* TTFT was **0.077 sec** with a warm model and short prompt, using **46 tokens**.
* The log says TTFT should increase on a long prompt, but the long-prompt test had **not** been done.
* Decode speed in this single run was observed as **37.54 tok/sec**.
* `EVAL\_TOKENS` was exactly **256**, meaning the `num\_predict` limit was hit.
* The answer did **not** complete through 100.
* `TOTAL\_SEC` **6.9** was **not** the task completion time.

**Claim allowed**

* In one warm streaming run, **TTFT 0.077 sec** was observed.
* In one warm streaming run, decode **37.54 tok/sec** was observed.

**Claim not allowed yet**

* Always getting **37.54 tok/sec**.
* On a long prompt, TTFT also remaining **0.077 sec**.
* The counting task completing in **6.9 sec**.

### 15.2 Repeatability test — same prompt, 3 runs (source Section 10)

**Settings:** Same as the streaming test in source Section 9.

|Run|TTFT\_SEC|TOTAL\_SEC|PROMPT\_EVAL\_SEC|EVAL\_TOKENS|DECODE\_TOK\_PER\_SEC|
|-|-:|-:|-:|-:|-:|
|RUN 1|**0.043**|**7.26**|**0.033**|**256**|**35.47**|
|RUN 2|**0.034**|**7.45**|**0.029**|**256**|**34.51**|
|RUN 3|**0.038**|**7.78**|**0.031**|**256**|**33.08**|

|Reported median|Value|
|-|-:|
|MEDIAN\_TTFT\_SEC|**0.038**|
|MEDIAN\_DECODE\_TOK\_PER\_SEC|**34.51**|

**Interpretation recorded in the log**

* The initial single run had decode **37.54 tok/sec**.
* The repeat runs had decode **35.47, 34.51, and 33.08 tok/sec**.
* Decode speed decreased in each run; the reason was **not confirmed**.
* Reporting the best number, **37.54**, would be **cherry-picking**.
* The median **34.51** was described as the more honest number.
* TTFT was initially **0.077 sec**; the repeat-run median was **0.038 sec**.
* Same-prompt repeats may have benefited from the prompt cache.
* This TTFT cannot be claimed as **fresh-prompt TTFT**.

**Claim allowed**

* In **3 warm repeat runs**, median decode **34.51 tok/sec** was observed.
* On same-prompt repeats, median TTFT **0.038 sec** was observed.

**Claim not allowed yet**

* Decode speed is always **37.54 tok/sec**.
* On a fresh prompt, TTFT will be **0.038 sec**.
* The reason for the speed decrease.

### 15.3 Pending items from the supplied logs

**First pending list (source Section 10; current status):**

* Same streaming test **3 times** for a stability check — **three repeat runs are now supplied in Section 15.2**; broader stability claims remain limited.
* Long-prompt TTFT test — **Supplied in Section 16**.
* Concurrency test — **Initial default-config test supplied in Section 17; restart supplied in Section 18; same-4-request repeat supplied in Section 19; 8-request test supplied in Section 20; vLLM environment audit supplied in Section 22; vLLM install supplied in Section 23; vLLM flags verification supplied in Section 24; vLLM server start supplied in Section 25; vLLM smoke, first streaming, three warm streaming repeats/medians, and three long-prompt runs supplied in Sections 26–29; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; vLLM 4-request concurrency is supplied in Section 30**.
* vLLM install — **Supplied in Section 23**; vLLM server start — **Supplied in Section 25**; vLLM smoke (two runs), first streaming, three warm streaming repeats/medians, and three long-prompt runs — **Supplied in Sections 26–29**; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency — **Supplied in Section 31.2**; vLLM 16-request concurrency — **Supplied in Section 32.2**; vLLM 8 different-counting-prompt concurrency — **Supplied in Section 33.2**; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 — **Pending** (see Section 46.7); Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs — **Supplied in Sections 34–37**; no-download restarts — **Supplied for the ON restart in Section 34.2** at **120.0 sec** and the cache-OFF restart in Section 45.2 at **135.0 sec**; further repeated/other-configuration timing remains **Pending** in Section 46.7.

**Second pending list (source Section 11; current status):**

* GPU temperature, power, and clock check — **Before/after observations supplied in Section 16**.
* Long-prompt TTFT test — **Supplied in Section 16**.
* Concurrency test — **Initial default-config test supplied in Section 17; restart supplied in Section 18; same-4-request repeat supplied in Section 19; 8-request test supplied in Section 20; vLLM environment audit supplied in Section 22; vLLM install supplied in Section 23; vLLM flags verification supplied in Section 24; vLLM server start supplied in Section 25; vLLM smoke, first streaming, three warm streaming repeats/medians, and three long-prompt runs supplied in Sections 26–29; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; vLLM 4-request concurrency is supplied in Section 30**.
* vLLM install — **Supplied in Section 23**; vLLM server start — **Supplied in Section 25**; vLLM smoke (two runs), first streaming, three warm streaming repeats/medians, and three long-prompt runs — **Supplied in Sections 26–29**; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency — **Supplied in Section 31.2**; vLLM 16-request concurrency — **Supplied in Section 32.2**; vLLM 8 different-counting-prompt concurrency — **Supplied in Section 33.2**; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 — **Pending** (see Section 46.7); Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs — **Supplied in Sections 34–37**; no-download restarts — **Supplied for the ON restart in Section 34.2** at **120.0 sec** and the cache-OFF restart in Section 45.2 at **135.0 sec**; further repeated/other-configuration timing remains **Pending** in Section 46.7.

Additional pending items from source Section 12 are listed in Section 16.7: **Q4-vs-Q8 quantization comparison** and **Ollama-vs-vLLM same-workload comparison**. Source Section 13's `OLLAMA\_NUM\_PARALLEL=4` restart is supplied in Section 18; its same-4-request repeat and default-vs-parallel comparison are supplied in Section 19. The 8-request test with slots full is supplied in Section 20; the vLLM environment audit is supplied in Section 22, vLLM installation is supplied in Section 23, and serve-flag verification is supplied in Section 24, while Ollama stopping/free GPU memory and server startup are supplied in Section 25; vLLM smoke, first streaming, three warm streaming repeats/medians, and three long-prompt runs are supplied in Sections 26–29; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; vLLM 4-request concurrency is supplied in Section 30.

## 16\. Long Prompt Test — Prefill vs Decode (source Section 11)

### 16.1 Prompt construction and settings

Prompt construction:

```text
"The quick brown fox jumps over the lazy dog. " repeated 180 times

Then: Ignore the repeated text above. Count from 1 to 100, separated by commas. No explanation.
```

|Setting|Value|
|-|-|
|stream|`true`|
|keep\_alive|`30m`|
|temperature|`0`|
|seed|`42`|
|num\_predict|`128`|
|num\_ctx|`4096`|

### 16.2 GPU before and smoke-test result

```text
GPU\_BEFORE: Tesla T4, 75 C, 31.77 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 4653 MiB
```

|Measurement|Reported value|
|-|-|
|HTTP|**200**|
|TTFT\_SEC|**1.686**|
|TOTAL\_SEC|**5.46**|
|PROMPT\_TOKENS|**1853**|
|PROMPT\_EVAL\_SEC|**1.67**|
|PREFILL\_TOK\_PER\_SEC|**1109.6**|
|EVAL\_TOKENS|**128**|
|DECODE\_TOK\_PER\_SEC|**33.93**|

`ANSWER\_START` was:

```text
1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30
```

```text
GPU\_AFTER: Tesla T4, 79 C, 69.42 W, 70.00 W limit, 1050 MHz, 1590 MHz max, 98 % util, 4665 MiB
```

### 16.3 Comparison with short prompt

* Short prompt: **46 tokens**, TTFT **0.077 sec**, median decode **34.51 tok/sec**.
* Long prompt: **1853 tokens**, TTFT **1.686 sec**, decode **33.93 tok/sec**.
* The log reports the prompt became approximately **40 times larger**.
* The log reports TTFT became approximately **22 times larger**.
* Decode speed remained within the previous **33.08 to 35.47 tok/sec** range.

### 16.4 Interpretation recorded in the log

* The extra time for the long prompt went into **prefill**, not decode.
* `PROMPT\_EVAL\_SEC` **1.67** and TTFT **1.686** were approximately equal.
* Prefill speed in this single run was observed as **1109.6 tok/sec**.
* GPU was already warm: **75 C before** the run and **79 C after** it.
* GPU power was **69.42 W**, with a **70 W** limit.
* GPU clock was observed at **1050 MHz**, with a maximum of **1590 MHz**.
* The power limit was a **possible factor** in the speed decrease, but this was **not confirmed**.

### 16.5 Claim allowed

* In one long-prompt run with **1853 tokens**, **TTFT 1.686 sec** was observed.
* In the same run, decode **33.93 tok/sec** was observed.
* The long prompt increased TTFT, while decode remained approximately the same.

### 16.6 Claim not allowed yet

* Prefill speed will always be **1109.6 tok/sec**.
* GPU thermal throttling is **confirmed**.
* Every long prompt will have the same TTFT.

### 16.7 Pending items (source Section 12)

* Concurrency test: **4 requests at the same time** — **Initial default-config test supplied in Section 17; restart supplied in Section 18; same-4-request repeat supplied in Section 19; 8-request test supplied in Section 20; vLLM environment audit supplied in Section 22; vLLM install supplied in Section 23; vLLM flags verification supplied in Section 24; vLLM server start supplied in Section 25; vLLM smoke, first streaming, three warm streaming repeats/medians, and three long-prompt runs supplied in Sections 26–29; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; vLLM 4-request concurrency is supplied in Section 30**.
* Quantization compare: **Q4 vs Q8** — **Pending**.
* vLLM install — **Supplied in Section 23**; vLLM server start — **Supplied in Section 25**; vLLM smoke (two runs), first streaming, three warm streaming repeats/medians, and three long-prompt runs — **Supplied in Sections 26–29**; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency — **Supplied in Section 31.2**; vLLM 16-request concurrency — **Supplied in Section 32.2**; vLLM 8 different-counting-prompt concurrency — **Supplied in Section 33.2**; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 — **Pending** (see Section 46.7); Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs — **Supplied in Sections 34–37**; no-download restarts — **Supplied for the ON restart in Section 34.2** at **120.0 sec** and the cache-OFF restart in Section 45.2 at **135.0 sec**; further repeated/other-configuration timing remains **Pending** in Section 46.7.
* Ollama vs vLLM same-workload comparison — **Streaming comparisons supplied in Sections 26.3 and 27.4 and long-prompt comparisons supplied in Sections 28.3 and 29.4; final Ollama-vs-vLLM verdict supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft**.

**Status update:** The long-prompt TTFT and GPU temperature/power/clock observations listed as pending in Section 15.3 are now supplied in this section. The initial default-config concurrency test is now supplied in Section 17, the parallel-config restart is supplied in Section 18, the same-4-request repeat is supplied in Section 19, and the 8-request test is supplied in Section 20. The vLLM environment audit is supplied in Section 22, vLLM 0.36.0 installation plus the Torch recheck are supplied in Section 23, and serve-flag verification plus the baseline decision are supplied in Section 24. Ollama stopping/free GPU memory and vLLM server start/startup time are supplied in Section 25; two vLLM smoke runs, the first streaming run, and three warm vLLM streaming repeats with medians are supplied in Sections 26–27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; the final cross-workload benchmark is pending in Sections 22.5 and 33.7. Quantization remains pending; streaming comparisons are supplied in Sections 26.3 and 27.4 and long-prompt comparisons in Sections 28.3 and 29.4, and the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft. Ollama cold/repeat/partial-prefix runs are supplied in Section 39.2; the remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat) and the prefill-reason test remain pending in Section 46.7.

## 17\. Concurrency Test — 4 Requests, Default Ollama Config (source Section 12)

The supplied logs contain duplicate section numbers. This concurrency test is kept separate from the earlier long-prompt pending source Section 12.

### 17.1 Settings

* **4 requests** were sent together, with a **barrier** so they started at the same time.
* Each prompt was different. The source wording is: `Request 1 / 2 / 3 / 4, phir counting prompt`.

|Setting|Value|
|-|-|
|stream|`true`|
|keep\_alive|`30m`|
|temperature|`0`|
|seed|`42`|
|num\_predict|`128`|
|num\_ctx|`4096`|
|OLLAMA\_NUM\_PARALLEL|**Not set**|

### 17.2 GPU before and request results

```text
GPU\_BEFORE: Tesla T4, 76 C, 31.87 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 4665 MiB
```

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|EVAL\_TOKENS|
|-|-:|-:|-:|-:|
|REQ 1|**0.106**|**3.88**|**50**|**128**|
|REQ 2|**11.762**|**15.71**|**50**|**128**|
|REQ 3|**3.936**|**7.75**|**50**|**128**|
|REQ 4|**7.817**|**11.70**|**50**|**128**|

|Aggregate measurement|Reported value|
|-|-:|
|WALL\_SEC|**15.72**|
|TOTAL\_EVAL\_TOKENS|**512**|
|AGGREGATE\_TOK\_PER\_SEC|**32.58**|
|MEDIAN\_TTFT\_SEC|**5.876**|
|MAX\_TTFT\_SEC|**11.762**|
|MAX\_TOTAL\_SEC|**15.71**|

```text
GPU\_AFTER: Tesla T4, 82 C, 69.56 W, 70.00 W limit, 885 MHz, 1590 MHz max, 98 % util, 4665 MiB
```

### 17.3 Interpretation recorded in the log

* Requests were served **serially, one after another**.
* Serving order was: **REQ 1 → REQ 3 → REQ 4 → REQ 2**.
* Each next request's TTFT increased by approximately **3.9 sec**.
* Total time increased in the approximate pattern **3.88, 7.75, 11.70, 15.71 sec**.
* Aggregate throughput was **32.58 tok/sec**.
* The log interprets the single-request median decode of **34.51 tok/sec** versus aggregate **32.58 tok/sec** as **no throughput gain from concurrency**.
* GPU memory remained **4665 MiB**.
* GPU temperature increased from **76 C to 82 C**.
* GPU power was **69.56 W**, with a **70 W** limit.
* GPU clock was observed at **885 MHz**, with a maximum of **1590 MHz**.

### 17.4 Claim allowed

* In this default config, **4 concurrent requests were served serially**.
* In this config, aggregate throughput **32.58 tok/sec** was observed.
* The last request's TTFT **11.762 sec** was observed.

### 17.5 Claim not allowed yet

* Ollama cannot handle concurrency at all.
* vLLM is faster because vLLM has not yet been tested.
* The same result will occur with a parallel config.

### 17.6 Pending items (source Section 13)

* Ollama restart with **`OLLAMA\_NUM\_PARALLEL=4`** — **Supplied in Section 18**.
* Same **4 request concurrency test repeat** with `OLLAMA\_NUM\_PARALLEL=4` — **Supplied in Section 19**; default-config vs parallel-config comparison is also supplied in Section 19.
* Quantization compare: **Q4 vs Q8** — **Pending**.
* vLLM install — **Supplied in Section 23**; vLLM server start — **Supplied in Section 25**; vLLM smoke (two runs), first streaming, three warm streaming repeats/medians, and three long-prompt runs — **Supplied in Sections 26–29**; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency — **Supplied in Section 31.2**; vLLM 16-request concurrency — **Supplied in Section 32.2**; vLLM 8 different-counting-prompt concurrency — **Supplied in Section 33.2**; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 — **Pending** (see Section 46.7); Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs — **Supplied in Sections 34–37**; no-download restarts — **Supplied for the ON restart in Section 34.2** at **120.0 sec** and the cache-OFF restart in Section 45.2 at **135.0 sec**; further repeated/other-configuration timing remains **Pending** in Section 46.7.
* Ollama vs vLLM same-workload comparison — **Streaming comparisons supplied in Sections 26.3 and 27.4 and long-prompt comparisons supplied in Sections 28.3 and 29.4; final Ollama-vs-vLLM verdict supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft**.

**Status update:** The initial default-config concurrency test is now supplied in Section 17, the parallel-config restart/warmup is supplied in Section 18, and the same 4-request repeat with `OLLAMA\_NUM\_PARALLEL=4` plus the default-vs-parallel comparison is supplied in Section 19. The 8-request test with slots full is now supplied in Section 20. The vLLM environment audit is supplied in Section 22, vLLM 0.36.0 installation plus the Torch recheck are supplied in Section 23, and serve-flag verification plus the baseline decision are supplied in Section 24. Ollama stopping/free GPU memory and vLLM server start/startup time are supplied in Section 25; two vLLM smoke runs, the first streaming run, and three warm vLLM streaming repeats with medians are supplied in Sections 26–27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; the final cross-workload benchmark remains pending in Sections 22.5 and 33.7, with the vLLM 4-request result supplied in Section 30, the vLLM 8-request test supplied in Section 31.2, the vLLM 16-request test supplied in Section 32.2, and the vLLM 8 different-counting-prompt test supplied in Section 33.2; Q4-vs-Q8 quantization also remains pending.

## 18\. Ollama Restart with Parallel Config (source Section 13)

### 18.1 Configuration changes

* `OLLAMA\_NUM\_PARALLEL=4`
* `OLLAMA\_MAX\_LOADED\_MODELS=1`
* `OLLAMA\_HOST=127.0.0.1:11434`
* Other model and settings were kept the same.

### 18.2 Before restart

* GPU temperature cooled from **82 C to 75 C**.
* Ollama was then restarted.

### 18.3 Restart and warmup result

|Measurement|Reported value|
|-|-|
|GPU\_TEMP\_NOW|**75**|
|API|`{"version":"0.40.26"}`|
|WARMUP\_HTTP|**200**|
|WARMUP\_SEC|**4.1**|
|WARMUP\_ANSWER|`OK`|

**OLLAMA\_PS**

|Field|Reported value|
|-|-|
|NAME|`qwen2.5:7b-instruct-q4\_K\_M`|
|ID|`845dbda0ea48`|
|SIZE|**5.6 GB**|
|PROCESSOR|**100% GPU**|
|CONTEXT|**4096**|
|RUNNER|`llamacpp`|
|UNTIL|**29 minutes from now**|

```text
GPU: Tesla T4, 76 C, 40.76 W, 70.00 W limit, 660 MHz, 1590 MHz max, 38 % util, 5465 MiB used, 15360 MiB total
```

### 18.4 Comparison

* Model size was **4.7 GB** before and is **5.6 GB** now.
* GPU memory was **4665 MiB** before and is **5465 MiB** now.
* Memory increased by approximately **800 MiB**.
* Context is still **4096**.
* Model reload warmup took **4.1 sec**.
* The earlier **169.08 sec** cold start did **not** repeat.
* Disk cache was a **possible reason**, but this was **not confirmed**.

### 18.5 Claim allowed

* After the parallel config, GPU memory increased by approximately **800 MiB**.
* The model loaded again **100% on GPU**.
* Reload warmup this time was **4.1 sec**.

### 18.6 Claim not allowed yet

* Parallel config is fast.
* 4 requests will now be served together.
* The reason for the previous **169 sec** duration.

### 18.7 Pending items (source Section 14)

* Same **4 request concurrency test repeat** with `OLLAMA\_NUM\_PARALLEL=4` — **Supplied in Section 19**.
* Default config vs parallel config comparison — **Supplied in Section 19**.
* Quantization compare: **Q4 vs Q8** — **Pending**.
* vLLM install — **Supplied in Section 23**; vLLM server start — **Supplied in Section 25**; vLLM smoke (two runs), first streaming, three warm streaming repeats/medians, and three long-prompt runs — **Supplied in Sections 26–29**; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency — **Supplied in Section 31.2**; vLLM 16-request concurrency — **Supplied in Section 32.2**; vLLM 8 different-counting-prompt concurrency — **Supplied in Section 33.2**; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 — **Pending** (see Section 46.7); Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs — **Supplied in Sections 34–37**; no-download restarts — **Supplied for the ON restart in Section 34.2** at **120.0 sec** and the cache-OFF restart in Section 45.2 at **135.0 sec**; further repeated/other-configuration timing remains **Pending** in Section 46.7.
* Ollama vs vLLM same-workload comparison — **Streaming comparisons supplied in Sections 26.3 and 27.4 and long-prompt comparisons supplied in Sections 28.3 and 29.4; final Ollama-vs-vLLM verdict supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft**.

**Status update:** The restart with parallel config and its warmup observations are now supplied. The same 4-request repeat and default-config-vs-parallel-config comparison are now supplied in Section 19. The 8-request test with slots full is now supplied in Section 20. The vLLM environment audit is supplied in Section 22, vLLM 0.36.0 installation plus the Torch recheck are supplied in Section 23, and serve-flag verification plus the baseline decision are supplied in Section 24. Ollama stopping/free GPU memory and vLLM server start/startup time are supplied in Section 25; two vLLM smoke runs, the first streaming run, and three warm vLLM streaming repeats with medians are supplied in Sections 26–27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; the final cross-workload benchmark remains pending in Sections 22.5 and 33.7, with the vLLM 4-request result supplied in Section 30, the vLLM 8-request test supplied in Section 31.2, the vLLM 16-request test supplied in Section 32.2, and the vLLM 8 different-counting-prompt test supplied in Section 33.2; Q4-vs-Q8 quantization also remains pending.

## 19\. Concurrency Test Repeat — OLLAMA\_NUM\_PARALLEL=4 (source Section 14)

### 19.1 Settings

* Same **4 requests**, same prompts, and same model.
* The only change was **`OLLAMA\_NUM\_PARALLEL=4`**.

|Setting|Value|
|-|-|
|stream|`true`|
|keep\_alive|`30m`|
|temperature|`0`|
|seed|`42`|
|num\_predict|`128`|
|num\_ctx|`4096`|

### 19.2 GPU before and request results

```text
GPU\_BEFORE: Tesla T4, 77 C, 32.06 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 5465 MiB
```

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|EVAL\_TOKENS|
|-|-:|-:|-:|-:|
|REQ 1|**0.322**|**6.97**|**50**|**128**|
|REQ 2|**0.090**|**6.92**|**50**|**128**|
|REQ 3|**0.319**|**6.96**|**50**|**128**|
|REQ 4|**0.321**|**6.97**|**50**|**128**|

|Aggregate measurement|Reported value|
|-|-:|
|WALL\_SEC|**6.97**|
|TOTAL\_EVAL\_TOKENS|**512**|
|AGGREGATE\_TOK\_PER\_SEC|**73.47**|
|MEDIAN\_TTFT\_SEC|**0.32**|
|MAX\_TTFT\_SEC|**0.322**|
|MAX\_TOTAL\_SEC|**6.97**|

```text
GPU\_AFTER: Tesla T4, 82 C, 71.57 W, 70.00 W limit, 1080 MHz, 1590 MHz max, 95 % util, 5469 MiB
```

### 19.3 Default vs parallel 4 comparison and tradeoff

* `WALL\_SEC`: **15.72 → 6.97**, approximately **2.26 times faster**.
* `AGGREGATE\_TOK\_PER\_SEC`: **32.58 → 73.47**, approximately **2.25 times**.
* `MEDIAN\_TTFT\_SEC`: **5.876 → 0.320**.
* `MAX\_TTFT\_SEC`: **11.762 → 0.322**.
* `MAX\_TOTAL\_SEC`: **15.71 → 6.97**.
* Starting GPU temperature was approximately the same in both runs: **76 C and 77 C**.

Tradeoff:

* A single request previously completed in approximately **3.88 sec**.
* In parallel 4, each request took approximately **6.97 sec**.
* Individual latency increased, but total throughput increased.
* This is the **throughput-versus-latency tradeoff**.

### 19.4 Interpretation recorded in the log

* The 4 requests were served **together**, not queued in a line.
* Every request's TTFT was **0.322 sec or less**.
* Every request's total time was approximately equal.
* GPU temperature increased from **77 C to 82 C**.
* The GPU power snapshot showed **71.57 W**, with a **70 W** limit.
* GPU clock was observed at **1080 MHz**, with a maximum of **1590 MHz**.

### 19.5 Claim allowed

* In this run, parallel 4 config wall time **6.97 sec** was observed.
* In this run, aggregate throughput **73.47 tok/sec** was observed.
* Compared with one default-config run, approximately **2.25 times throughput** was observed.

### 19.6 Claim not allowed yet

* Always getting **2.25 times throughput**.
* Individual requests also becoming fast.
* The same result at **8 or more requests**.
* A vLLM comparison, because vLLM has not yet been tested.

### 19.7 Pending items (source Section 15)

* **8 requests test** with `OLLAMA\_NUM\_PARALLEL=4`, including what happens when slots are full — **Supplied in Section 20**.
* Quantization compare: **Q4 vs Q8** — **Pending**.
* vLLM install and test — **Install supplied in Section 23**; environment audit supplied in Section 22; flag verification supplied in Section 24; server start supplied in Section 25; smoke, first streaming, three warm streaming repeats/medians, and three long-prompt runs supplied in Sections 26–29; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; vLLM 4-request concurrency is supplied in Section 30.
* Ollama vs vLLM same-workload comparison — **Streaming comparisons supplied in Sections 26.3 and 27.4 and long-prompt comparisons supplied in Sections 28.3 and 29.4; final Ollama-vs-vLLM verdict supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft**.

**Status update:** The same 4-request repeat with parallel config and the default-vs-parallel comparison are now supplied. The 8-request test with slots full is now supplied in Section 20. Q4-vs-Q8 quantization remains pending. The vLLM environment audit is supplied in Section 22, vLLM 0.36.0 installation plus the Torch recheck are supplied in Section 23, and serve-flag verification plus the baseline decision are supplied in Section 24. Ollama stopping/free GPU memory and vLLM server start/startup time are supplied in Section 25; two vLLM smoke runs, the first streaming run, and three warm vLLM streaming repeats with medians are supplied in Sections 26–27; the three vLLM long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; the final cross-workload benchmark remains pending in Sections 22.5 and 33.7.

## 20\. Concurrency Test — 8 Requests, OLLAMA\_NUM\_PARALLEL=4 (source Section 15)

### 20.1 Settings

* **8 requests** were sent together, with a **barrier** so they started at the same time.
* Each prompt was different. The source wording is: `Request 1 to 8, phir counting prompt`.

|Setting|Value|
|-|-|
|stream|`true`|
|keep\_alive|`30m`|
|temperature|`0`|
|seed|`42`|
|num\_predict|`128`|
|num\_ctx|`4096`|
|OLLAMA\_NUM\_PARALLEL|**4**|

* GPU was cooled to **76 C** before the test.

### 20.2 GPU before and request results

```text
GPU\_BEFORE: Tesla T4, 76 C, 31.77 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 5469 MiB
```

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|EVAL\_TOKENS|
|-|-:|-:|-:|-:|
|REQ 1|**0.214**|**6.74**|**50**|**128**|
|REQ 2|**0.209**|**6.73**|**50**|**128**|
|REQ 3|**6.894**|**13.64**|**50**|**128**|
|REQ 4|**6.896**|**13.65**|**50**|**128**|
|REQ 5|**0.206**|**6.73**|**50**|**128**|
|REQ 6|**0.207**|**6.73**|**50**|**128**|
|REQ 7|**6.889**|**13.64**|**50**|**128**|
|REQ 8|**6.898**|**13.65**|**50**|**128**|

|Aggregate measurement|Reported value|
|-|-:|
|WALL\_SEC|**13.65**|
|TOTAL\_EVAL\_TOKENS|**1024**|
|AGGREGATE\_TOK\_PER\_SEC|**74.99**|
|MEDIAN\_TTFT\_SEC|**3.551**|
|MAX\_TTFT\_SEC|**6.898**|
|MAX\_TOTAL\_SEC|**13.65**|

```text
GPU\_AFTER: Tesla T4, 82 C, 43.03 W, 70.00 W limit, 1245 MHz, 1590 MHz max, 78 % util, 5471 MiB
```

### 20.3 Interpretation recorded in the log

* Requests were served in **two waves**.
* First wave: **REQ 1, 2, 5, 6**, with TTFT approximately **0.21 sec** and total time approximately **6.73 sec**.
* Second wave: **REQ 3, 4, 7, 8**, with TTFT approximately **6.89 sec** and total time approximately **13.64 sec**.
* After the **4 parallel slots** were full, the remaining requests waited in a queue.
* `WALL\_SEC` was **13.65**, approximately double the 4-request run's **6.97 sec**.
* Aggregate throughput was **74.99 tok/sec**, approximately the same as the 4-request run's **73.47 tok/sec**.
* The log interprets throughput as being near its limit; 8 requests did not increase it further.
* `MEDIAN\_TTFT` **3.551 sec** is **misleading**.
* In reality, half the requests waited approximately **0.21 sec** and half waited approximately **6.89 sec**.
* No request waited **3.551 sec**.
* Reporting only the median is wrong; **maximum and distribution** are also needed.
* GPU temperature increased from **76 C to 82 C**.
* The `GPU\_AFTER` snapshot was taken at the end of the work, so power and utilization do **not** show the peak.

### 20.4 Claim allowed

* In this run, **8 requests were served in two waves, 4 and 4**.
* In this run, aggregate throughput **74.99 tok/sec** was observed.
* In this run, maximum TTFT **6.898 sec** was observed.
* Throughput was approximately the same compared with the 4-request run.

### 20.5 Claim not allowed yet

* Median TTFT **3.551 sec** is the actual user experience.
* More parallel slots will always provide a benefit.
* vLLM is better because vLLM has not yet been tested.

## 21\. Ollama Baseline Summary (source Section 16)

### 21.1 Observed in this session

* Cold start is separate; **warmup must be kept separate**.
* Short prompt: **46 tokens**, TTFT **0.077 sec**.
* Long prompt: **1853 tokens**, TTFT **1.686 sec**.
* Single-request median decode: **34.51 tok/sec**.
* Default config: **4 concurrent requests were served serially**, aggregate **32.58 tok/sec**.
* `OLLAMA\_NUM\_PARALLEL=4`: **4 concurrent requests were served together**, aggregate **73.47 tok/sec**.
* `OLLAMA\_NUM\_PARALLEL=4`: **8 requests were served in two waves**, aggregate **74.99 tok/sec**.
* Individual latency increased, while total throughput increased.

### 21.2 Pending items (source Section 17)

* vLLM environment audit — **Supplied in Section 22**.
* vLLM install — **Supplied in Section 23** (`vllm==0.36.0`; Torch downgrade to **2.14.0+cu130** noted).
* vLLM server start with prefix cache explicitly **OFF** — **Supplied in Section 25** (`VLLM\_READY`; `STARTUP\_SEC: 273.2`).
* vLLM baseline test with prefix cache explicitly **OFF** — **First streaming runsupplied in Sections 26.2–26.3, three warm repeats in Section 27, and three long-prompt runs in Sections 28–29; final cross-workload benchmark Pending in Section 46.7**. The server start alone is not a baseline request test.
* vLLM **4-request concurrency test**, same workload — **Supplied in Section 30.2**; vLLM **8-request concurrency test**, same workload — **Supplied in Section 31.2**; vLLM **16-request concurrency test** — **Supplied in Section 32.2**; vLLM **8 different-counting-prompt concurrency test** — **Supplied in Section 33.2**. Smoke, first streaming, three warm streaming repeats/medians, and three long-prompt runs are supplied in Sections 26–29.
* Ollama vs vLLM comparison — **Streaming comparisons supplied in Sections 26.3 and 27.4 and long-prompt comparisons supplied in Sections 28.3 and 29.4; final Ollama-vs-vLLM verdict supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft**.
* Quantization compare: **Q4 vs Q8** — **Pending**.

**Status update:** The 8-request test is now supplied in Section 20, this baseline summary consolidates the session observations, the vLLM environment audit is supplied in Section 22, vLLM 0.36.0 installation plus the Torch recheck are supplied in Section 23, serve-flag verification plus the baseline decision are supplied in Section 24, and Ollama stopping/free GPU memory plus vLLM server start/startup time are supplied in Section 25. Two vLLM smoke runs and the first streaming run are supplied in Section 26. Three warm streaming repeats/medians are supplied in Section 27 and the three long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; Q4-vs-Q8 quantization also remains pending.

## 22\. vLLM Environment Audit (source Section 17)

### 22.1 Environment values

|Field|Reported value|
|-|-|
|PYTHON|**3.13.18**|
|VLLM\_PATH|`None`|
|OLLAMA\_PATH|`/usr/local/bin/ollama`|
|TORCH|**2.14.1+cu130**|
|TORCH\_CUDA|**13.0**|
|CUDA\_AVAILABLE|**True**|
|GPU\_NAME|**Tesla T4**|
|GPU\_CAPABILITY|**(7, 5)**|
|DISK\_TOTAL\_GB|**120.9**|
|DISK\_FREE\_GB|**113.2**|
|RAM\_TOTAL|**12Gi**|
|RAM\_AVAILABLE|**10Gi**|

### 22.2 GPU and Ollama state

```text
GPU: Tesla T4, 76 C, 5471 MiB used, 15360 MiB total, driver 580.82.07
```

```text
OLLAMA\_PS:
qwen2.5:7b-instruct-q4\_K\_M, 5.6 GB, 100% GPU, CONTEXT 4096, UNTIL 28 minutes
```

### 22.3 Interpretation recorded in the log

* vLLM is **not installed**.
* Python is **3.13.18**, so pinning the vLLM version is necessary.
* Torch **2.14.1+cu130** is already installed.
* **113.2 GB** disk free is enough for installation.
* RAM is **12 GB**, which is tight but workable.
* Ollama is currently using **5471 MiB** on GPU.
* Ollama can run during installation.
* Ollama must be stopped before starting the vLLM server.

### 22.4 Decision

* vLLM version pin: **0.36.0**.
* Reason: results can be repeated and to avoid a latest-version surprise.

### 22.5 Pending items (source Section 18)

* vLLM **0.36.0 install** — **Supplied in Section 23**.
* After installation, recheck the Torch version; if changed, note it — **Supplied in Section 23** (Torch changed from **2.14.1+cu130 to 2.14.0+cu130**; CUDA remained **13.0**).
* Stop Ollama and free GPU memory — **Supplied in Section 25** (GPU **76 C** after cooling and **3 MiB** after Ollama stopped).
* Start the vLLM server with prefix cache explicitly **OFF** — **Supplied in Section 25** (`VLLM\_READY`; `STARTUP\_SEC: 273.2`, including download).
* vLLM baseline test, same workload — **First streaming runsupplied in Sections 26.2–26.3, three warm repeats in Section 27, and three long-prompt runs in Sections 28–29; final cross-workload benchmark Pending in Section 46.7**. No final cross-workload benchmark for this newly started AWQ server has been supplied.

Additional item from source Section 19: verify vLLM serve flags, especially prefix caching — **Supplied in Section 24**.

**Status update:** The environment audit is supplied in Section 22, vLLM 0.36.0 installation plus the Torch recheck are supplied in Section 23, serve-flag verification is supplied in Section 24, and Ollama stopping/free GPU memory plus vLLM server start/startup time are supplied in Section 25. Two vLLM smoke runs and the first streaming run are supplied in Section 26. Three warm streaming repeats/medians are supplied in Section 27 and the three long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7.

## 23\. vLLM Install (source Section 18)

### 23.1 Installation and environment

|Field|Reported value|
|-|-|
|Installed|`vllm==0.36.0`|
|VLLM\_PATH|`/usr/local/bin/vllm`|
|VLLM|**0.36.0**|
|TORCH\_BEFORE|**2.14.1+cu130**|
|TORCH\_AFTER|**2.14.0+cu130**|
|TORCH\_CUDA\_AFTER|**13.0**|
|CUDA\_AVAILABLE|**True**|

### 23.2 GPU and Ollama state

```text
GPU: Tesla T4, 77 C, 5471 MiB used, 15360 MiB total
```

```text
Ollama still loaded: qwen2.5:7b-instruct-q4\_K\_M, 5.6 GB, 100% GPU, CONTEXT 4096, UNTIL 20 minutes
```

### 23.3 Interpretation recorded in the log

* vLLM **0.36.0** was installed.
* Torch changed from **2.14.1 to 2.14.0**, a small downgrade.
* CUDA version remained **13.0**.
* Ollama was still loaded on GPU.
* `vllm serve --help` did not show all flags together.
* The help system is per flag; example: `vllm serve --help=max-model-len`.

### 23.4 Pending items (source Section 19)

* Verify vLLM serve flags, especially prefix caching — **Supplied in Section 24**.
* Stop Ollama and free GPU memory — **Supplied in Section 25** (GPU **76 C** after cooling and **3 MiB** after Ollama stopped).
* Start the vLLM server with prefix cache explicitly **OFF** — **Supplied in Section 25** (`VLLM\_READY`; `STARTUP\_SEC: 273.2`, including download).
* vLLM baseline test, same workload — **First streaming runsupplied in Sections 26.2–26.3, three warm repeats in Section 27, and three long-prompt runs in Sections 28–29; final cross-workload benchmark Pending in Section 46.7**. Smoke, first streaming, three warm repeats, and three long-prompt runs are supplied in Sections 26–29; the start-up check is not a request benchmark.

**Status update:** vLLM 0.36.0 installation and the Torch version change are now supplied, serve-flag verification is supplied in Section 24, and Ollama stopping/free GPU memory plus vLLM server start/startup time are supplied in Section 25. Two vLLM smoke runs and the first streaming run are supplied in Section 26. Three warm streaming repeats/medians are supplied in Section 27 and the three long-prompt runs are supplied in Sections 28–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7.

## 24\. vLLM Serve Flags Verified and Baseline Decision (source Section 19)

### 24.1 Verified flags — local vLLM 0.36.0

Source: `vllm serve --help=<flag>`.

|Area|Verified flags / default|
|-|-|
|Prefix caching|`--enable-prefix-caching`, `--disable-prefix-caching`; default **None**|
|Quantization|`--quantization`, `-q`|
|Context|`--max-model-len`|
|GPU memory|`--gpu-memory-utilization`|
|Max sequences|`--max-num-seqs`; default **None**|
|Max batched tokens|`--max-num-batched-tokens`|
|dtype|`--dtype`; for AWQ, **half / float16** recommended|
|Eager mode|`--enforce-eager`, `--no-enforce-eager`; default **False**|

### 24.2 Decision for vLLM baseline

|Setting|Decision|
|-|-|
|Model|`Qwen/Qwen2.5-7B-Instruct-AWQ`|
|quantization|`awq`|
|dtype|`float16`|
|max-model-len|**4096**, same as Ollama context|
|gpu-memory-utilization|**0.90**|
|max-num-seqs|**16**|
|max-num-batched-tokens|**4096**|
|prefix caching|Explicitly **OFF**: `--disable-prefix-caching`|
|enforce-eager|**False**; CUDA graphs remain on|
|host|`127.0.0.1`|
|port|**8000**|
|served-model-name|`serveverdict-qwen-awq`|

### 24.3 Fairness caveats

* Ollama quantization was **Q4\_K\_M GGUF**; vLLM quantization is **AWQ 4-bit**.
* The base model is the same, but the **weights are not identical**.
* Ollama parallel slots were **4**; vLLM `max-num-seqs` cap is **16**.
* This difference must **always be written in comparisons**.

### 24.4 Pending items (earlier source Section 20)

* Stop Ollama and free GPU memory — **Supplied in Section 25**: cooling to **76 C**, then **3 MiB** GPU memory after Ollama stopped.
* Start the vLLM server and note startup time — **Supplied in Section 25**: `VLLM\_READY`, `/v1/models` HTTP **200**, and `STARTUP\_SEC: 273.2`, including **116.86 sec** download; no-download restarts are also **Supplied** for the prefix-cache-ON restart in Section 34.2 at **120.0 sec** and the cache-OFF restart in Section 45.2 at **135.0 sec**. Further repeated/other-configuration timing remains **Pending** in Section 46.7.
* vLLM smoke test — **Two runs supplied in Section 26.1**; the new log does not explicitly confirm smoke-prompt identity with the earlier Ollama smoke prompt.
* vLLM single, long-prompt, 4 and 8 concurrency tests, same workload — **Single-request smoke, first streaming, three warm streaming repeats, and three long-prompt runs supplied in Sections 26–29; vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2; final cross-workload benchmark is Pending in Section 46.7**.
* Ollama vs vLLM comparison — **Streaming comparisons supplied in Sections 26.3 and 27.4 and long-prompt comparisons supplied in Sections 28.3 and 29.4; final Ollama-vs-vLLM verdict supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft**.
* vLLM prefix cache **ON** test, separately — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.

**Status update:** Serve flags are verified, the baseline decision is recorded, Ollama stopping/free GPU memory is supplied, and the vLLM server start/startup time is supplied in Section 25. Two smoke runs, the first streaming run, three warm streaming repeats with medians, and three long-prompt runs are supplied in Sections 26–29. vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; final cross-workload benchmark, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending in Section 46.7; see Section 46.7.

## 25\. vLLM Server Start (source Section 20; result log)

This is a separate later log whose source number duplicates an earlier pending source Section 20. The descriptive heading keeps the two source logs distinct.

### 25.1 Ollama stopped and GPU before start

* Ollama was stopped before the vLLM server was started.
* After cooling, the GPU temperature was **76 C**.
* After Ollama was stopped, GPU memory was only **3 MiB**.

```text
GPU\_BEFORE\_VLLM: Tesla T4, 76 C, 13.92 W, 300 MHz, 0 % util, 3 MiB used
```

### 25.2 Serve command

```text
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --host 127.0.0.1 --port 8000 --served-model-name serveverdict-qwen-awq --quantization awq --dtype float16 --max-model-len 4096 --gpu-memory-utilization 0.90 --max-num-seqs 16 --max-num-batched-tokens 4096 --disable-prefix-caching --no-enforce-eager
```

The command explicitly used `--disable-prefix-caching` and `--no-enforce-eager`. This records the server-start configuration; it is not a request benchmark.

### 25.3 Start result and startup timing

```text
VLLM\_READY
STARTUP\_SEC: 273.2
Model id: serveverdict-qwen-awq
Root model: Qwen/Qwen2.5-7B-Instruct-AWQ
max\_model\_len: 4096
```

* The supplied interpretation reports that `/v1/models` returned **HTTP 200**.
* Total startup was **273.2 sec**, including **116.86 sec** spent downloading weights.
* A restart without the weight download has **not** been measured.

### 25.4 Startup breakdown and KV cache

|Reported field|Value|
|-|-|
|Time spent downloading weights|**116.86 sec**|
|Model loading took|**5.28 GiB memory and 139.67 sec**|
|torch.compile and initial profiling/warmup|**36.21 sec**|
|init engine, profile plus KV cache plus warmup|**71.87 sec**|
|Available KV cache memory|**6.69 GiB**|
|GPU KV cache size|**122,880 tokens**|
|Maximum concurrency for 4,096 tokens per request|**30.00x**|
|Extended KV cache to|**1920 blocks, 6.56 GiB**|

### 25.5 GPU after vLLM start

```text
GPU\_AFTER\_VLLM\_START: Tesla T4, 71 C, 30.98 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12443 MiB used, 15360 MiB total
```

### 25.6 Interpretation recorded in the log

* vLLM server became ready, and `/v1/models` returned **HTTP 200**.
* Total startup was **273.2 sec**, of which **116.86 sec** was weight download.
* Restart time without the download is still unknown.
* GPU KV cache size was **122,880 tokens**.
* Ollama had **4 slots × 4096 = 16,384 tokens** of space.
* vLLM's KV cache token capacity is therefore approximately **7.5×** larger by this calculation.
* `max-num-seqs` was capped at **16**. The KV-cache calculation allows **30** full-length requests, but that does not establish that 30 requests will run together at good speed; the cap is **16**. The vLLM 4-request concurrency test is supplied in Section 30, while the 8-request test is supplied in Section 31.2 and the 16-request cap-limit test is supplied in Section 32.2; 32-request/cap-increase testing remains pending in Section 46.7.
* GPU memory was **12443 MiB** because vLLM reserves memory for the KV cache in advance, as interpreted in the supplied log.
* The temperature at vLLM start was **71 C**, whereas the Ollama tests started around **76–77 C**. This difference must be noted in the comparison.

### 25.7 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* vLLM **0.36.0** started on a Tesla T4.
* The first startup took **273.2 sec**, including the download.
* GPU KV cache size **122,880 tokens** was observed.

**Claim not allowed yet:**

* vLLM always starts in approximately **273 sec**.
* vLLM is faster than Ollama; the supplied smoke, streaming, and long-prompt observations do not establish a general speed advantage.
* **30 requests** will run together at good speed — not established: the configured cap is **16**, the supplied 4-request test does not prove 30-request behavior, and the 8-request test is supplied in Section 31.2 and the 16-request cap-limit test is supplied in Section 32.2; 32-request/cap-increase testing remains pending in Section 46.7.

### 25.8 Pending items (source Section 21; earlier supplied log)

These items concern the newly started vLLM 0.36.0 AWQ server. The earlier original-excerpt vLLM smoke result in Section 10 is a separate earlier result.

* vLLM smoke test using the same prompt run on Ollama — **Smoke runs supplied in Section 26.1**; the new log does not explicitly confirm that its smoke prompt was identical to the earlier Ollama smoke prompt.
* vLLM streaming test, including TTFT and decode — **First runsupplied in Section 26.2; three warm repeats and medians supplied in Sections 27.2–27.3**.
* vLLM long-prompt test using the **1853-token** prompt — **Three vLLM long-prompt runs supplied in Sections 28.2 and 29.2**.
* vLLM **4-request concurrency test**, same workload — **Supplied in Section 30.2**.
* vLLM **8-request concurrency test**, same workload — **Supplied in Section 31.2**.
* Ollama-vs-vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; the streaming comparisons in Sections 26.3 and 27.4 and long-prompt comparisons in Sections 28.3 and 29.4 are not the final Ollama-vs-vLLM verdict.
* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* vLLM same-workload baseline/final benchmark — **First streaming runsupplied in Sections 26.2–26.3, three warm repeats in Section 27, and three long-prompt runs in Sections 28–29; final cross-workload benchmark Pending in Section 46.7**. The server start and `/v1/models` check are not request benchmarks.
* vLLM prefix cache **ON** test, separately — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.
* Q4-vs-Q8 quantization comparison — **Pending**; carried forward from the earlier pending lists.

**Status update:** Ollama stopping/free GPU memory and vLLM server start/startup time are supplied in this section. Two smoke runs, the first streaming run, three warm streaming repeats with medians, and the three long-prompt runs are supplied in Sections 26–29. vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; final cross-workload benchmarking, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec. Neither startup nor the supplied runs establishes a universal speed, prefill, or final cross-workload benchmark result.

## 26\. vLLM Smoke and First Streaming Test (source Section 21; result log)

This is a later source log numbered Section 21. It is distinct from report Section 21 (the Ollama baseline) and from the earlier source Section 21 pending list.

### 26.1 Smoke settings and two runs

|Setting|Value|
|-|-|
|Endpoint|`POST http://127.0.0.1:8000/v1/chat/completions`|
|Model|`serveverdict-qwen-awq`|
|Prompt|`Reply with only: OK`|
|temperature|`0`|
|seed|`42`|
|max\_tokens|`5`|

```text
SMOKE 1: HTTP 200, TIME\_SEC 1.352, ANSWER OK, prompt\_tokens 34, completion\_tokens 2
SMOKE 2: HTTP 200, TIME\_SEC 0.143, ANSWER OK, prompt\_tokens 34, completion\_tokens 2
```

These are the two supplied vLLM smoke runs. The log does not explicitly state that this smoke prompt was identical to the earlier Ollama smoke prompt; the explicit same-workload comparison below is for the streaming prompt.

### 26.2 First streaming test

**Settings:**

* Prompt: `Count from 1 to 100, separated by commas. No explanation.`
* temperature: `0`
* seed: `42`
* max\_tokens: `256`
* stream: `true`

```text
STREAM HTTP: 200
TTFT\_SEC: 0.299
TOTAL\_SEC: 6.58
PROMPT\_TOKENS: 46
COMPLETION\_TOKENS: 256
DECODE\_TOK\_PER\_SEC\_CLIENT: 40.77
```

```text
ANSWER\_START: 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,
```

```text
GPU\_AFTER: Tesla T4, 79 C, 65.98 W, 70.00 W limit, 1260 MHz, 1590 MHz max, 93 % util, 12447 MiB
```

### 26.3 First-run comparison recorded in the log

This is the supplied first-run comparison, **not** the draft Ollama-vs-vLLM comparison table in Section 42 or the final verdict.

* TTFT: Ollama **0.077 sec**, vLLM **0.299 sec**.
* TOTAL: Ollama **6.90 sec**, vLLM **6.58 sec**.
* Decode: Ollama **37.54 tok/sec server reported**, vLLM **40.77 tok/sec client measured**.
* Prompt tokens: **46** in both; completion tokens: **256** in both.
* The supplied comparison says both answers started with the same counting sequence and stopped at the limit.

### 26.4 Interpretation recorded in the log

* The first smoke request took **1.352 sec**, and the second took **0.143 sec**. The log interprets the first request as including extra warmup; this is not a repeated timing study.
* In this run, vLLM's first token arrived later, its decode value was higher, and its total time was slightly lower.
* Decode was measured differently in the two engines: Ollama was **server reported**, while vLLM was **client measured**. This caveat remains and prevents treating the values as a like-for-like measurement.
* The log says vLLM prefix cache was off and that Ollama had a cache benefit. This is a reported interpretation, not a controlled prefix-cache comparison.
* GPU temperature rose from **71 C** at vLLM start to **79 C** after this streaming run.

### 26.5 Claim allowed

* In one vLLM streaming run, **TTFT 0.299 sec** and **decode 40.77 tok/sec client measured** were observed.
* On the supplied same-workload comparison, **total time 6.58 sec** was observed for vLLM.

### 26.6 Claim not allowed yet

* vLLM is faster than Ollama.
* vLLM's TTFT is always higher.
* vLLM decode will always be **40.77 tok/sec**.

### 26.7 Pending items (source Section 22; earlier supplied log)

* vLLM streaming test **3 times repeat**, median calculation — **Supplied in Sections 27.2–27.3**; the first run is in Section 26.2 and the three warm repeats are in Section 27.2.
* vLLM long-prompt test using the **1853-token** prompt — **Three vLLM long-prompt runs supplied in Sections 28.2 and 29.2**.
* vLLM **4-request concurrency test**, same workload — **Supplied in Section 30.2**.
* vLLM **8-request concurrency test**, same workload — **Supplied in Section 31.2**.
* Ollama-vs-vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; the first-run streaming comparison in Section 26.3, three-run streaming comparison in Section 27.4, and long-prompt comparisons in Sections 28.3 and 29.4 are not the final Ollama-vs-vLLM verdict.
* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Three long-prompt runs supplied in Sections 28–29 and three warm streaming repeats in Section 27; final cross-workload benchmark Pending in Section 46.7**.
* vLLM prefix cache **ON** test, separately — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.
* Q4-vs-Q8 quantization comparison — **Pending**; carried forward from earlier lists.

**Status update:** Two vLLM smoke runs, the first vLLM streaming run, three warm vLLM streaming repeats with medians, and the three vLLM long-prompt runs are supplied in Sections 26–29. vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; final cross-workload benchmarking, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec. The observations do not establish a general vLLM speed, TTFT, prefill, or decode advantage.

## 27\. vLLM Streaming Repeat — 3 Warm Runs (source Section 22; result log)

This is a later source log numbered Section 22. It is distinct from report Section 22 (the vLLM environment audit) and from the earlier source Section 22 pending list.

### 27.1 Settings and GPU before

* Same counting prompt as Section 26.2: `Count from 1 to 100, separated by commas. No explanation.`
* temperature: `0`
* seed: `42`
* max\_tokens: `256`
* stream: `true`
* Prefix caching: **OFF**

```text
GPU\_BEFORE: Tesla T4, 77 C, 31.85 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12447 MiB
```

### 27.2 Three warm run results

|Run|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|COMPLETION\_TOKENS|DECODE\_TOK\_PER\_SEC\_CLIENT|
|-|-:|-:|-:|-:|-:|
|RUN 1|**0.083**|**6.48**|**46**|**256**|**40.01**|
|RUN 2|**0.051**|**6.48**|**46**|**256**|**39.80**|
|RUN 3|**0.057**|**6.49**|**46**|**256**|**39.79**|

### 27.3 Medians and GPU after

```text
MEDIAN\_TTFT\_SEC: 0.057
MEDIAN\_TOTAL\_SEC: 6.48
MEDIAN\_DECODE\_TOK\_PER\_SEC\_CLIENT: 39.8
```

```text
GPU\_AFTER: Tesla T4, 81 C, 42.34 W, 70.00 W limit, 1110 MHz, 1590 MHz max, 100 % util, 12447 MiB
```

### 27.4 Comparison with Ollama 3 repeat runs

|Metric|Ollama 3 repeats|vLLM 3 warm repeats|
|-|-|-|
|Median TTFT|**0.038 sec**, with cache|**0.057 sec**, cache OFF|
|Median total|**7.45 sec**|**6.48 sec**|
|Median decode|**34.51 tok/sec server reported**|**39.80 tok/sec client measured**|
|Decode across runs|**35.47, 34.51, 33.08**|**40.01, 39.80, 39.79**|

* The log reports vLLM median decode approximately **15% higher** for this workload.
* The log reports vLLM median total approximately **13% lower** for this workload.
* vLLM decode was stable across the three runs: **40.01, 39.80, 39.79**. Ollama decode decreased across its three runs: **35.47, 34.51, 33.08**.
* The first vLLM streaming run's **TTFT 0.299 sec** is interpreted in the log as a warmup effect; the repeat median is **0.057 sec**.

These are workload-specific observations. Ollama decode was server-reported, vLLM decode was client-measured, and the cache, quantization, and weight configurations are not identical. The percentages are not general speed claims.

### 27.5 Interpretation recorded in the log

* After warmup, vLLM TTFT stayed in the **0.051–0.083 sec** range.
* Decode speed was more stable for vLLM in these three runs.
* GPU start temperature was **77 C**, around the Ollama tests; GPU end temperature was **81 C**.

### 27.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* In three warm vLLM runs, median **TTFT 0.057 sec** was observed.
* In three warm vLLM runs, median **decode 39.80 tok/sec client measured** was observed.
* For this workload, vLLM median total was observed to be lower than Ollama median total.

**Claim not allowed yet:**

* vLLM is **15% faster on every workload**.
* The same result will hold for the long prompt.
* The same result will hold for concurrency.
* The quantization and measurement-method differences have been eliminated.

### 27.7 Pending items (source Section 23; earlier supplied log)

* vLLM long-prompt test using the **1853-token** prompt, with the same construction — **Three vLLM long-prompt runs supplied in Sections 28.2 and 29.2**.
* vLLM **4-request concurrency test**, same workload — **Supplied in Section 30.2**.
* vLLM **8-request concurrency test**, same workload — **Supplied in Section 31.2**.
* Ollama-vs-vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; the streaming comparisons in Sections 26.3 and 27.4 and the long-prompt comparisons in Sections 28.3 and 29.4 are not the final Ollama-vs-vLLM verdict.
* vLLM prefix cache **ON** test, separately — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.
* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Three long-prompt runs supplied in Sections 28–29 and three warm streaming repeats in Section 27; final cross-workload benchmark Pending in Section 46.7**.
* Q4-vs-Q8 quantization comparison — **Pending**; carried forward from earlier lists.

**Status update:** Three warm vLLM streaming runs and their medians are supplied in this section, and the three vLLM long-prompt runs are supplied in Sections 28–29. vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; final cross-workload benchmarking, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec. The observations do not establish a universal 15% advantage, a universal long-prompt result, or a confirmed cause.

## 28\. vLLM Long Prompt — First Run (source Section 23; result log)

This is a later source log numbered Section 23. It is distinct from report Section 23 (the vLLM install) and from the earlier source Section 23 pending list.

### 28.1 Prompt construction and settings

* Prompt construction is the same as the Ollama long-prompt test:

  * `"The quick brown fox jumps over the lazy dog. "` repeated **180 times**
  * Then the counting instruction
* temperature: `0`
* seed: `42`
* max\_tokens: `128`
* stream: `true`
* Prefix caching: **OFF**

### 28.2 GPU before and first-run result

The source's entity annotation is preserved verbatim in the GPU lines; the GPU name is Tesla T4.

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 76 C, 31.77 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12447 MiB
```

```text
HTTP: 200
TTFT\_SEC: 2.623
TOTAL\_SEC: 6.14
PROMPT\_TOKENS: 1853
PREFILL\_TOK\_PER\_SEC\_APPROX: 706.39
COMPLETION\_TOKENS: 128
DECODE\_TOK\_PER\_SEC\_CLIENT: 36.45
```

```text
ANSWER\_START: 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30
```

```text
GPU\_AFTER: 【entity-Tesla¦canonical\_name=Tesla】 T4, 80 C, 63.20 W, 70.00 W limit, 1245 MHz, 1590 MHz max, 96 % util, 12709 MiB
```

### 28.3 Comparison with the Ollama long prompt

|Metric|Ollama long prompt|vLLM first long-prompt run|
|-|-|-|
|Prompt tokens|**1853**|**1853**|
|TTFT|**1.686 sec**|**2.623 sec**|
|Prefill|**1109.6 tok/sec server reported**|**706.39 tok/sec approx client measured**|
|Decode|**33.93 tok/sec**|**36.45 tok/sec client measured**|
|Total|**5.46 sec**|**6.14 sec**|
|GPU start temperature|**76 C**|**76 C**|

The prefill measurement methods differ: Ollama was **server reported**, while vLLM was **approximately client measured**. vLLM decode was **client measured**. This is the first-run comparison, not a general prefill or long-prompt ranking; Section 29.4 provides the three-run vLLM median comparison while Ollama remains a single run.

### 28.4 Interpretation recorded in the log

* In this one run, vLLM's TTFT was higher than Ollama's, vLLM decode was higher, and Ollama's total time was lower.
* Possible reasons are **not confirmed**:

  * This was the first run of this prompt length; warmup or kernel compilation may have occurred.
  * AWQ prefill on the T4 may be heavy.
  * vLLM scheduling or chunked-prefill configuration may have had an effect.
* GPU memory changed from **12447 MiB** to **12709 MiB**.

### 28.5 Claim allowed

* In one vLLM long-prompt run, **TTFT 2.623 sec** was observed.
* In that same run, **decode 36.45 tok/sec client measured** was observed.

### 28.6 Claim not allowed yet

* vLLM prefill is always slower than Ollama prefill.
* Ollama is always better on long prompts.
* The reason for the observed difference is confirmed.

### 28.7 Pending items (source Section 24; earlier supplied log)

* Same long prompt **2 additional repeats**, to check whether warmup affected the first run or the first run represents the actual speed — **Supplied in Section 29.2**; the first run is supplied in Section 28.2.
* vLLM **4-request concurrency test**, same workload — **Supplied in Section 30.2**.
* vLLM **8-request concurrency test**, same workload — **Supplied in Section 31.2**.
* Ollama-vs-vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; the first-run comparison in Section 28.3 and the three-run vLLM median comparison in Section 29.4 are not the final Ollama-vs-vLLM verdict.
* vLLM prefix cache **ON** test, separately — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.
* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Pending**; the three long-prompt runs do not complete the cross-workload benchmark.
* Q4-vs-Q8 quantization comparison — **Pending**; carried forward from earlier lists.

**Status update:** The first vLLM long-prompt run is supplied in this section, and runs 2 and 3 are supplied in Section 29. vLLM 4-request concurrency is supplied in Section 30; vLLM 8-request concurrency is supplied in Section 31.2 and vLLM 16-request concurrency is supplied in Section 32.2; final cross-workload benchmarking, remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, and Q4-vs-Q8 remain pending; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; see Section 46.7 for the latest pending list. The observations do not confirm a general prefill difference, universal Ollama advantage, or a cause.

## 29\. vLLM Long Prompt Repeat — Runs 2 and 3 (source Section 24; result log)

This is a later source log numbered Section 24. It is distinct from report Section 24 (the vLLM serve-flags verification) and from the earlier source Section 24 pending list.

### 29.1 Settings and GPU before

* Same **1853-token** long prompt as Section 28: `"The quick brown fox jumps over the lazy dog. "` repeated **180 times**, then the counting instruction.
* temperature: `0`
* seed: `42`
* max\_tokens: `128`
* stream: `true`
* Prefix caching: **OFF**

The repeat log does not supply HTTP status or `ANSWER\_START` values for runs 2 and 3; none are inferred here.

```text
GPU\_BEFORE: Tesla T4, 76 C, 31.87 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12709 MiB
```

### 29.2 Repeat run results

|Run|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|PREFILL\_TOK\_PER\_SEC\_APPROX|COMPLETION\_TOKENS|DECODE\_TOK\_PER\_SEC\_CLIENT|
|-|-:|-:|-:|-:|-:|-:|
|RUN 2|**2.528**|**6.02**|**1853**|**732.98**|**128**|**36.65**|
|RUN 3|**2.454**|**6.01**|**1853**|**755.17**|**128**|**36.03**|

```text
GPU\_AFTER: Tesla T4, 82 C, 62.85 W, 70.00 W limit, 1275 MHz, 1590 MHz max, 100 % util, 12709 MiB
```

### 29.3 Three-run summary and medians

Section 28 supplied the first run; this log supplies runs 2 and 3. All three vLLM runs used the same long-prompt construction and prefix caching **OFF**, with **1853 prompt tokens** and **128 completion tokens** per run.

|Metric|RUN 1 (Section 28)|RUN 2|RUN 3|Median|
|-|-:|-:|-:|-:|
|TTFT|**2.623 sec**|**2.528 sec**|**2.454 sec**|**2.528 sec**|
|Prefill, approximately client measured|**706.39 tok/sec**|**732.98 tok/sec**|**755.17 tok/sec**|**732.98 tok/sec**|
|Decode, client measured|**36.45 tok/sec**|**36.65 tok/sec**|**36.03 tok/sec**|**36.45 tok/sec**|
|Total|**6.14 sec**|**6.02 sec**|**6.01 sec**|**6.02 sec**|

The source's Hinglish summary, **“Teen runs ka summary”**, reports these same three values and medians.

### 29.4 Comparison with the Ollama long-prompt single run

|Metric|Ollama long prompt, single run|vLLM three-run median|
|-|-|-|
|Prompt tokens|**1853**|**1853**|
|TTFT|**1.686 sec**|**2.528 sec**|
|Prefill|**1109.6 tok/sec server reported**|**732.98 tok/sec approx client measured**|
|Decode|**33.93 tok/sec**|**36.45 tok/sec client measured**|
|Total|**5.46 sec**|**6.02 sec**|

The Ollama long-prompt side is still only **one run**. The vLLM median is based on three runs, so this is not yet a like-for-like repeated comparison.

### 29.5 Interpretation recorded in the log

* **Pehla run warmup nahi tha, repeat me bhi TTFT 2.45 sec se upar raha.** The source interprets the first run as not being a warmup run because the repeats also had TTFT above **2.45 sec**. This is the supplied interpretation, not independent proof that warmup was impossible.
* **Is config me long prompt prefill Ollama me tez observed hua.** In this configuration, long-prompt prefill was observed to be faster in Ollama.
* **Decode vLLM me tez observed hua.** In this configuration, decode was observed to be faster in vLLM.
* **Possible reasons, confirm nahi hain:**

  * **AWQ prefill Tesla T4 par heavy pad sakta hai.** AWQ prefill on the Tesla T4 may be heavy.
  * **vLLM chunked prefill ya scheduling config ka effect ho sakta hai.** vLLM chunked prefill or scheduling configuration may have had an effect.
  * **Quantization format ka farak, Q4\_K\_M GGUF vs AWQ.** The quantization formats differ: Q4\_K\_M GGUF versus AWQ.
* **Ollama long prompt sirf ek run tha, fairness ke liye use bhi repeat karna padega.** Ollama had only one long-prompt run; it must also be repeated for fairness.

### 29.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* In three vLLM long-prompt runs, median **TTFT 2.528 sec** was observed.
* In this configuration, vLLM prefill of approximately **733 tok/sec median** was observed; the exact reported median is **732.98 tok/sec**, approximately client measured.
* In this configuration, long-prompt total time was observed to be greater than Ollama's single run: vLLM median **6.02 sec** versus Ollama **5.46 sec**.

The supplied summary also reports median decode **36.45 tok/sec client measured**; this remains a three-run, workload-specific observation.

**Claim not allowed yet:**

* **vLLM ka prefill hamesha slow hota hai** — vLLM prefill is always slow.
* **Reason confirm ho gaya** — the reason is confirmed.
* **Har long prompt workload par Ollama better hai** — Ollama is better on every long-prompt workload.

### 29.7 Pending items (source Section 25; earlier supplied log)

* vLLM **4 concurrency test**, same workload jo Ollama par tha (the same workload as on Ollama) — **Supplied in Section 30.2**.
* vLLM **8 concurrency test**, same workload — **Supplied in Section 31.2**.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**. The comparisons in Sections 26.3, 27.4, 28.3, 29.4, and 30.3 are not the final Ollama-vs-vLLM verdict.
* **Ollama long prompt cold/repeat/partial prefix** — **Supplied in Section 39.2** as sequential runs; the warm Ollama 4-request concurrency repeat is **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied are **Pending** in Section 46.7.
* vLLM prefix cache **ON** test, alag se — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.
* **Prefill slow hone ka reason test, baad me** — **Pending**; the reason for slower prefill remains unconfirmed and requires a later test.

Carried forward from earlier pending lists:

* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Pending**; the three vLLM long-prompt runs and the streaming repeats do not complete it.
* Q4-vs-Q8 quantization comparison — **Pending**.

**Status update:** Three vLLM long-prompt runs are now supplied: the first run in Section 28 and runs 2 and 3 in this section. Their medians are **TTFT 2.528 sec**, **prefill 732.98 tok/sec approx client measured**, **decode 36.45 tok/sec client measured**, and **TOTAL 6.02 sec**. The vLLM 4-request concurrency test is supplied in Section 30.2. Remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, and prefill-reason testing remain pending in Section 46.7; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37; vLLM 8-request concurrency is supplied in Section 31.2, vLLM 16-request concurrency is supplied in Section 32.2, and vLLM 8 different-counting-prompt concurrency is supplied in Section 33.2. Final cross-workload benchmarking and Q4-vs-Q8 also remain carried-forward pending items; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec. These observations do not establish always-slower vLLM prefill, a confirmed cause, or Ollama being better on every long-prompt workload. The final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft.

## 30\. vLLM Concurrency Test — 4 Requests (source Section 25; result log)

This is a later source log numbered Section 25. It is distinct from report Section 25 (the vLLM server start) and from the earlier source Section 25 pending list.

### 30.1 Settings and GPU before

* **4 requests ek saath**, using `ThreadPoolExecutor` with `max\_workers 4`.
* Same counting prompt as the earlier counting workload: `Count from 1 to 100, separated by commas. No explanation.`
* temperature: `0`
* seed: `42`
* max\_tokens: `128`
* stream: `true`
* Prefix caching: **OFF**
* `max-num-seqs` cap: **16**

The log does not supply HTTP statuses, `ANSWER\_START` sequences, or per-request decode tok/sec values; none are inferred here.

```text
GPU\_BEFORE: Tesla T4, 76 C, 31.87 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12709 MiB
```

### 30.2 Four request results and aggregate metrics

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|COMPLETION\_TOKENS|
|-|-:|-:|-:|-:|
|REQ 1|**0.149**|**3.46**|**46**|**128**|
|REQ 2|**0.239**|**3.49**|**46**|**128**|
|REQ 3|**0.237**|**3.49**|**46**|**128**|
|REQ 4|**0.144**|**3.46**|**46**|**128**|

```text
WALL\_SEC: 3.49
TOTAL\_COMPLETION\_TOKENS: 512
AGGREGATE\_TOK\_PER\_SEC: 146.71
MEDIAN\_TTFT\_SEC: 0.193
MAX\_TTFT\_SEC: 0.239
MAX\_TOTAL\_SEC: 3.49
```

```text
GPU\_AFTER: Tesla T4, 79 C, 67.26 W, 70.00 W limit, 1335 MHz, 1590 MHz max, 100 % util, 12711 MiB
```

### 30.3 Comparison with the Ollama 4-request tests

|Metric|Ollama default|Ollama parallel, 4 slots|vLLM, 4 requests|
|-|-:|-:|-:|
|Wall time|**15.72 sec**|**6.97 sec**|**3.49 sec**|
|Aggregate|**32.58 tok/sec**|**73.47 tok/sec**|**146.71 tok/sec**|
|Median TTFT|**5.876 sec**|**0.32 sec**|**0.193 sec**|
|Max TTFT|**11.762 sec**|**0.322 sec**|**0.239 sec**|

The source records: **vLLM aggregate Ollama parallel config se lagbhag 2 guna observed hua** — in this test, the vLLM aggregate was approximately twice the Ollama parallel-config aggregate. This is a one-run, workload-specific observation, not a general speed claim.

### 30.4 Interpretation recorded in the log

* **Chaaro requests lagbhag ek saath khatam hui, 3.46 to 3.49 sec.** The four requests finished at approximately the same time, with total times from **3.46 to 3.49 sec**.
* **Single request ke muqable per request time lagbhag nahi badha.** The log interprets per-request time as approximately unchanged relative to a single request; this is an observation from the supplied run, not a general guarantee.
* **Continuous batching ka fayda saaf dikha.** The log interprets the result as a visible continuous-batching benefit; one run does not prove general scaling.
* **GPU power 67.26 W gaya, 70 W limit ke paas.** GPU power was **67.26 W**, near the **70 W** limit.

### 30.5 Caveats

* **Ye ek run tha; repeat ab supplied hai.** The original run is in this section; Runs 2–3 and the three-run summary are supplied in Sections 46.2–46.3.
* **Chaaro prompts identical the, alag prompts wala test baki tha.** The original caveat was that a different-prompts test remained; eight different counting prompts are now supplied in Section 33.2, while the same real workload on Ollama (the vLLM real workload is supplied in Section 47) and remaining cache-OFF/warm long-prompt concurrency repeats remain pending in Section 46.7.
* **Quantization alag hai, Q4\_K\_M GGUF vs AWQ.** The quantization formats differ: Q4\_K\_M GGUF versus AWQ.
* **Ollama slots 4 the, vLLM max-num-seqs cap 16 tha.** Ollama had **4 slots**, while vLLM had a `max-num-seqs` cap of **16**.

### 30.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* **Is test me vLLM 4 concurrency par 146.71 tok/sec aggregate observed hua.** In this test, vLLM 4-request concurrency had **146.71 tok/sec** aggregate throughput.
* **Is test me median TTFT 0.193 sec observed hua.** In this test, median TTFT was **0.193 sec**.
* **Is test me vLLM aggregate Ollama parallel config se lagbhag 2 guna observed hua.** In this test, vLLM aggregate was approximately twice the Ollama parallel-config aggregate.

**Claim not allowed yet:**

* **vLLM hamesha 2 guna fast hai** — vLLM is always twice as fast.
* **Alag prompts par bhi yahi hoga** — the same result will hold for different prompts.
* **8 ya 16 concurrency par bhi yahi scaling hogi** — the same scaling will hold at 8 or 16 concurrency.

### 30.7 Pending items (source Section 26; earlier supplied log)

* vLLM **8 concurrency test**, same workload — **Supplied in Section 31.2**.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**. The comparisons in Sections 17, 19, 30.3, 31.3, and 33.3 are not the final Ollama-vs-vLLM verdict.
* **Concurrency test repeat, median ke liye** — **Supplied in Sections 46.2–46.3**; the three-run aggregate median is **146.71 tok/sec**.
* **Alag alag prompts wala concurrency test** — **Supplied for eight different counting prompts in Section 33.2**; the original four-prompt run used identical prompts. The same real workload on Ollama (the vLLM real workload is supplied in Section 47) and cache-OFF/warm long-prompt concurrency repeats remain pending in Section 46.7.
* **Ollama long prompt cold/repeat/partial prefix** — **Supplied in Section 39.2** as sequential runs; the warm Ollama 4-request concurrency repeat is **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied are **Pending** in Section 46.7.
* vLLM prefix cache **ON** test, alag se — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.

Carried forward from earlier pending lists:

* **Prefill slow hone ka reason test, baad me** — **Pending**; the reason for slower prefill remains unconfirmed.
* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Pending**; the supplied single-request, long-prompt, and 4-request concurrency runs do not complete it.
* Q4-vs-Q8 quantization comparison — **Pending**.

**Status update:** The vLLM 4-request concurrency test is now supplied in this section: **WALL\_SEC 3.49**, **aggregate 146.71 tok/sec**, **median TTFT 0.193 sec**, and **maximum TTFT 0.239 sec**. The vLLM 8-request test is supplied in Section 31.2, the 16-request test in Section 32.2, and the different-counting-prompt test in Section 33.2. Remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), cache-miss/eviction testing, and prefill-reason testing remain pending in Section 46.7; Prefix-cache-ON restart, cold/cached long-prompt pair, warm 4-request long-prompt concurrency, and partial-prefix/new-text runs are supplied in Sections 34–37. Final cross-workload benchmarking and Q4-vs-Q8 also remain carried-forward pending items; no-download restarts are supplied for the ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec. These are one-run observations; they do not prove always-2× scaling, general behavior on real diverse or long prompts, or universal scaling at 8 or 16 concurrency. The final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft.

## 31\. vLLM Concurrency Test — 8 Requests (source Section 26; result log)

This is a later source log numbered Section 26. It is distinct from report Section 26 (the vLLM smoke/first-streaming log) and from the earlier source Section 26 pending list in Section 30.7.

### 31.1 Settings and GPU before

* **8 requests ek saath**, using `ThreadPoolExecutor` with `max\_workers 8`.
* Same counting prompt as the earlier counting workload: `Count from 1 to 100, separated by commas. No explanation.`
* temperature: `0`
* seed: `42`
* max\_tokens: `128`
* stream: `true`
* Prefix caching: **OFF**
* `max-num-seqs` cap: **16**

The log does not supply HTTP statuses, `ANSWER\_START` sequences, or per-request decode tok/sec values; none are inferred here.

```text
GPU\_BEFORE: Tesla T4, 74 C, 31.57 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12711 MiB
```

### 31.2 Eight request results and aggregate metrics

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|COMPLETION\_TOKENS|
|-|-:|-:|-:|-:|
|REQ 1|**0.372**|**3.87**|**46**|**128**|
|REQ 2|**0.525**|**3.88**|**46**|**128**|
|REQ 3|**0.521**|**3.88**|**46**|**128**|
|REQ 4|**0.505**|**3.87**|**46**|**128**|
|REQ 5|**0.505**|**3.86**|**46**|**128**|
|REQ 6|**0.498**|**3.86**|**46**|**128**|
|REQ 7|**0.490**|**3.85**|**46**|**128**|
|REQ 8|**0.482**|**3.84**|**46**|**128**|

```text
WALL\_SEC: 3.91
TOTAL\_COMPLETION\_TOKENS: 1024
AGGREGATE\_TOK\_PER\_SEC: 262.21
MEDIAN\_TTFT\_SEC: 0.501
MAX\_TTFT\_SEC: 0.525
MAX\_TOTAL\_SEC: 3.88
```

```text
GPU\_AFTER: Tesla T4, 77 C, 68.89 W, 70.00 W limit, 1305 MHz, 1590 MHz max, 100 % util, 12711 MiB
```

### 31.3 Comparison with the Ollama 8-request test

The source comparison is for **8 requests with 128 completion tokens each**.

|Metric|Ollama parallel, 4 slots|vLLM, 8 requests|
|-|-:|-:|
|Wall time|**13.65 sec**|**3.91 sec**|
|Aggregate|**74.99 tok/sec**|**262.21 tok/sec**|
|Median TTFT|**3.551 sec**|**0.501 sec**|
|Max TTFT|**6.898 sec**|**0.525 sec**|

The source records: **vLLM aggregate Ollama parallel config se lagbhag 3.5 guna observed hua** — in this test, the vLLM aggregate was approximately 3.5 times the Ollama parallel-config aggregate. This is a one-run, workload-specific observation, not a general speed claim.

### 31.4 Scaling summary recorded in the log

* **1 request decode median:** **39.80 tok/sec**.
* **4 requests aggregate:** **146.71 tok/sec**, approximately **3.7×** the single-request decode median.
* **8 requests aggregate:** **262.21 tok/sec**, approximately **6.6×** the single-request decode median.
* **4 to 8 requests:** aggregate increased by approximately **1.79×**.
* **Median TTFT:** **0.193 sec** at 4 requests and **0.501 sec** at 8 requests.

These are the source's same-workload scaling observations, not a general scaling guarantee.

### 31.5 Interpretation recorded in the log

* **8 requests bhi lagbhag ek saath khatam hui, 3.84 to 3.88 sec.** The log interprets the eight requests as finishing at approximately the same time, with total times from **3.84 to 3.88 sec**.
* **Per request time 4 wale test se sirf thoda badha.** The log says per-request time increased only slightly relative to the 4-request test.
* **TTFT badha, lekin abhi bhi 0.525 sec max raha.** TTFT increased, while the maximum remained **0.525 sec**.
* **GPU power 68.89 W gaya, 70 W limit ke paas hai.** GPU power reached **68.89 W**, near the **70 W** limit.
* **Aage scaling power limit se ruk sakti hai, ye abhi guess hai.** The log speculates that later scaling could be constrained by the power limit; this is explicitly a guess, not a confirmed cause.

### 31.6 Caveats and claim limits

**Caveats recorded in the log:**

* **Ye ek run tha; repeat ab supplied hai.** The original run is in this section; Runs 2–3 and the three-run summary are supplied in Sections 46.2–46.3.
* **Saare prompts identical the.** All prompts were identical.
* **Quantization alag hai, Q4\_K\_M GGUF vs AWQ.** The quantization formats differ: Q4\_K\_M GGUF versus AWQ.
* **Ollama slots 4 the, vLLM max-num-seqs cap 16 tha.** Ollama had **4 slots**, while vLLM had a `max-num-seqs` cap of **16**.
* **GPU start temperature 74 C tha, Ollama 8 wale test se thanda ho sakta hai.** The vLLM run started at **74 C**; the log suggests this may have been cooler than the Ollama 8-request test. That temperature explanation is not a controlled finding.

**Claim allowed by the supplied log:**

* **Is test me vLLM 8 concurrency par 262.21 tok/sec aggregate observed hua.** In this test, vLLM 8-request concurrency had **262.21 tok/sec** aggregate throughput.
* **Is test me median TTFT 0.501 sec observed hua.** In this test, median TTFT was **0.501 sec**.
* **Is test me vLLM aggregate Ollama parallel config se lagbhag 3.5 guna observed hua.** In this test, vLLM aggregate was approximately 3.5 times the Ollama parallel-config aggregate.

**Claim not allowed yet:**

* **vLLM hamesha 3.5 guna fast hai** — vLLM is always 3.5 times as fast.
* **16 concurrency par bhi yahi scaling hogi** — the same scaling will hold at 16 concurrency.
* **Alag prompts aur long prompts par bhi yahi hoga** — the same result will hold for different prompts and long prompts.

The later 16-request run in Section 32 and different-counting-prompt run in Section 33 are separate observations; they do not make these general claims allowed.

### 31.7 Pending items (source Section 27; earlier supplied log)

* vLLM **16 concurrency test**, cap ki limit par scaling check karna — **Supplied in Section 32.2**.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; the supplied comparisons are not the final Ollama-vs-vLLM verdict. See Section 46.7.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request repeats are **Supplied in Section 46.3**; the 16-request repeat remains **Pending** in Section 46.7, and the different-prompt run remains a single observation.
* **Alag alag prompts wala concurrency test** — **Supplied for eight different counting prompts in Section 33.2**. The same real workload on Ollama remains pending in Section 46.7 (the vLLM real workload is supplied in Section 47).
* Long prompt concurrency test — **Cache-OFF vLLM long-prompt repeats and remaining warm Ollama repeats remain pending in Section 46.7; the first warm Ollama repeat is supplied in Section 41.2**; vLLM prefix-cache-ON warm concurrency is supplied in Section 36.2 and Ollama cold concurrency in Section 40.2.
* Ollama long prompt cold/repeat/partial prefix — **Supplied in Section 39.2**; warm concurrency repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending**; see Section 46.7.
* vLLM prefix cache **ON** test, alag se — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.

Carried forward from earlier pending lists:

* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.
* Prefill slow hone ka reason test, baad me — **Pending**; the reason remains unconfirmed.

**Status update:** The 8-request identical-prompt run is supplied in this section. The 16-request cap-limit run is supplied in Section 32.2, and the 8 different-counting-prompt run is supplied in Section 33.2. The latest consolidated pending list is Section 46.7.

## 32\. vLLM Concurrency Test — 16 Requests (source Section 27; result log)

This is a later source log numbered Section 27. It is distinct from report Section 27 (the vLLM streaming-repeat log) and from the earlier source Section 27 pending list in Section 31.7.

### 32.1 Settings and GPU before

* **16 requests ek saath**, using `ThreadPoolExecutor` with `max\_workers 16`.
* Same counting prompt as the earlier counting workload: `Count from 1 to 100, separated by commas. No explanation.`
* temperature: `0`
* seed: `42`
* max\_tokens: `128`
* stream: `true`
* Prefix caching: **OFF**
* `max-num-seqs` cap: **16**, i.e. the test is at the cap limit.

The source summarizes request timings as ranges rather than supplying sixteen individual rows. It does not supply HTTP statuses, `ANSWER\_START` sequences, or per-request decode tok/sec values; none are inferred here.

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 74 C, 31.47 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12711 MiB
```

### 32.2 Request results and aggregate metrics

```text
REQ 1 TTFT 0.222 sec, baaki REQ 2 to 16 TTFT 0.650 to 0.674 sec
Saari requests total 4.76 to 4.79 sec me khatam hui
Har request prompt\_tokens 46, completion\_tokens 128
```

Thus, REQ 1 had **0.222 sec TTFT**, REQ 2–16 had **0.650–0.674 sec TTFT**, all requests finished in **4.76–4.79 sec**, and each request had **46 prompt tokens** and **128 completion tokens**. Individual TTFT and total values for REQ 2–16 were not supplied and are not invented.

```text
WALL\_SEC: 4.8
TOTAL\_COMPLETION\_TOKENS: 2048
AGGREGATE\_TOK\_PER\_SEC: 426.69
MEDIAN\_TTFT\_SEC: 0.664
MAX\_TTFT\_SEC: 0.674
MEDIAN\_TOTAL\_SEC: 4.78
MAX\_TOTAL\_SEC: 4.79
```

```text
GPU\_AFTER: 【entity-Tesla¦canonical\_name=Tesla】 T4, 77 C, 67.12 W, 70.00 W limit, 1290 MHz, 1590 MHz max, 100 % util, 12711 MiB
```

### 32.3 Scaling summary recorded in the log

* **1 request:** decode median **39.80 tok/sec**, median TTFT **0.057 sec**.
* **4 requests:** aggregate **146.71 tok/sec**, median TTFT **0.193 sec**, per-request total approximately **3.48 sec**.
* **8 requests:** aggregate **262.21 tok/sec**, median TTFT **0.501 sec**, per-request total approximately **3.87 sec**.
* **16 requests:** aggregate **426.69 tok/sec**, median TTFT **0.664 sec**, per-request total approximately **4.78 sec**.
* **8 to 16 requests:** aggregate increased by approximately **1.63×**.
* Completion tokens doubled, while wall time increased by only approximately **23%**.
* The 16-request aggregate was approximately **10.7×** the single-request decode median.

These are the source's same-workload scaling observations; they are not evidence of behavior at 32 concurrency or on other workloads.

### 32.4 Interpretation recorded in the log

* **16 cap par bhi saturation nahi aaya, aggregate ab bhi badh raha hai.** The log reports that no saturation was observed at the 16 cap and that aggregate throughput was still increasing.
* **Zyada concurrency se total throughput badhta hai.** The log observes higher total throughput with greater concurrency.
* **Saath me per request TTFT aur total time bhi badhta hai.** The log also observes higher per-request TTFT and total time.
* **Ye throughput vs latency tradeoff hai.** The log interprets this as a throughput-versus-latency tradeoff.
* **REQ 1 ka TTFT 0.222 sec tha, baaki ka 0.65 sec ke aas paas, pehli request pehle schedule hui.** REQ 1 had **0.222 sec TTFT**, the others were around **0.65 sec**, and the log says the first request was scheduled first.

These are interpretations of the supplied run, not independent proof of general scaling or scheduling behavior.

### 32.5 Caveats

* **Ye ek run hai, repeat baki hai.** This 16-request run is one observation; its repeat remains **Pending** in Section 46.7.
* **Saare prompts identical the, alag prompts wala test baki tha.** All prompts were identical in this run. The later eight-different-counting-prompt run is supplied in Section 33.2, but the same real workload on Ollama (the vLLM real workload is supplied in Section 47) and remaining cache-OFF/warm long-prompt concurrency repeats remain pending in Section 46.7.
* **Ollama par 16 concurrency test nahi hua, ye comparison nahi hai.** No Ollama 16-concurrency test was performed, so this is not an Ollama-versus-vLLM comparison.
* Quantization and configuration differences remain caveats: **Q4\_K\_M GGUF versus AWQ**, and the earlier Ollama/vLLM slot-cap differences must not be hidden.

### 32.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* **Is test me vLLM 16 concurrency par 426.69 tok/sec aggregate observed hua.** In this test, vLLM 16-request concurrency had **426.69 tok/sec** aggregate throughput.
* **Is test me median TTFT 0.664 sec aur median total 4.78 sec observed hua.** In this test, median TTFT was **0.664 sec** and median total was **4.78 sec**.
* **16 cap tak aggregate badhta raha, saturation observed nahi hua.** Through the 16 cap, aggregate increased and no saturation was observed in this run.

**Claim not allowed yet:**

* **32 concurrency par bhi yahi hoga** — the same behavior will hold at 32 concurrency.
* **Alag prompts par bhi yahi scaling hogi** — the same scaling will hold for different prompts.
* **Long prompts par bhi yahi scaling hogi** — the same scaling will hold for long prompts.
* **Ye best concurrency setting hai** — this is the best concurrency setting.

### 32.7 Pending items (source Section 28; earlier supplied log)

* **Alag alag prompts wala 8 concurrency test, identical prompt caveat hatana** — **Supplied for eight different counting prompts in Section 33.2**. The log removes the identical-prompt caveat only for this workload type; the same real workload on Ollama remains pending (the vLLM real workload is supplied in Section 47).
* Long prompt concurrency test — **Cache-OFF vLLM long-prompt repeats and remaining warm Ollama repeats remain pending in Section 46.7; the first warm Ollama repeat is supplied in Section 41.2**; vLLM prefix-cache-ON warm concurrency is supplied in Section 36.2 and Ollama cold concurrency in Section 40.2.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; the supplied comparisons are not the final Ollama-vs-vLLM verdict. See Section 46.7.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Section 46.3**; the 16-request repeat remains **Pending** in Section 46.7, and other unsupplied concurrency repeats remain pending.
* Ollama long prompt cold/repeat/partial prefix — **Supplied in Section 39.2**; warm concurrency repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending**; see Section 46.7.
* vLLM prefix cache **ON** test, alag se — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.
* **32 concurrency ya cap badhakar saturation dhundhna, baad me** — **Pending**; testing beyond the 16 cap or increasing the cap to find saturation remains for later.

Carried forward from earlier pending lists:

* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.
* Prefill slow hone ka reason test, baad me — **Pending**.

**Status update:** The 16-request cap-limit run is supplied in this section, and the 8 different-counting-prompt run is supplied in Section 33.2. The latest consolidated pending list is Section 46.7.

## 33\. vLLM Concurrency Test — 8 Different Prompts (source Section 28; result log)

This is a later source log numbered Section 28. It is distinct from report Section 28 (the first vLLM long-prompt run) and from the earlier source Section 28 pending list in Section 32.7.

### 33.1 Settings and GPU before

* **8 requests ek saath**, with a different prompt for each request.
* Start numbers: REQ 1 `count from 1`; REQ 2 `count from 101`; REQ 3 `count from 201`; REQ 4 `count from 301`; REQ 5 `count from 401`; REQ 6 `count from 501`; REQ 7 `count from 601`; REQ 8 `count from 701`.
* temperature: `0`
* seed: different for each request, supplied as **43 to 50**. The log does not provide an explicit request-to-seed mapping.
* max\_tokens: `128`
* stream: `true`
* Prefix caching: **OFF**
* `max-num-seqs`: **Not stated in this different-prompt log**.

The log does not supply HTTP statuses or per-request decode tok/sec values. Its `ANSWER\_START` strings are reproduced below as supplied; several end abruptly and are not completed or inferred.

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 74 C, 31.27 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12711 MiB
```

### 33.2 Eight different-prompt request results

```text
REQ 1 START\_NUM 1 | TTFT 0.438 | TOTAL 3.81 | PROMPT\_TOKENS 46 | COMPLETION\_TOKENS 128 | ANSWER\_START 1,2,3,4,5,6,7,8,9,10,11,12,13,
REQ 2 START\_NUM 101 | TTFT 0.436 | TOTAL 3.81 | PROMPT\_TOKENS 48 | COMPLETION\_TOKENS 128 | ANSWER\_START 101, 102, 103, 104, 105, 106,
REQ 3 START\_NUM 201 | TTFT 0.188 | TOTAL 3.78 | PROMPT\_TOKENS 48 | COMPLETION\_TOKENS 128 | ANSWER\_START 201, 202, 203, 204, 205, 206,
REQ 4 START\_NUM 301 | TTFT 0.430 | TOTAL 3.80 | PROMPT\_TOKENS 48 | COMPLETION\_TOKENS 128 | ANSWER\_START 301, 302, 303, 304, 305, 306,
REQ 5 START\_NUM 401 | TTFT 0.431 | TOTAL 3.81 | PROMPT\_TOKENS 48 | COMPLETION\_TOKENS 128 | ANSWER\_START 401, 402, 403, 404, 405, 406,
REQ 6 START\_NUM 501 | TTFT 0.424 | TOTAL 3.80 | PROMPT\_TOKENS 48 | COMPLETION\_TOKENS 128 | ANSWER\_START 501,502,503,504,505,506,507,50
REQ 7 START\_NUM 601 | TTFT 0.419 | TOTAL 3.79 | PROMPT\_TOKENS 48 | COMPLETION\_TOKENS 128 | ANSWER\_START 601,602,603,604,605,606,607,60
REQ 8 START\_NUM 701 | TTFT 0.419 | TOTAL 3.79 | PROMPT\_TOKENS 48 | COMPLETION\_TOKENS 128 | ANSWER\_START 701,702,703,704,705,706,707,70
```

The abrupt endings in the supplied `ANSWER\_START` strings are preserved verbatim. They do not establish a complete output sequence or completion of the counting task.

### 33.3 Aggregate metrics and comparison with identical prompts

```text
WALL\_SEC: 3.82
TOTAL\_COMPLETION\_TOKENS: 1024
AGGREGATE\_TOK\_PER\_SEC: 268.25
MEDIAN\_TTFT\_SEC: 0.427
MAX\_TTFT\_SEC: 0.438
MEDIAN\_TOTAL\_SEC: 3.8
MAX\_TOTAL\_SEC: 3.81
```

```text
GPU\_AFTER: 【entity-Tesla¦canonical\_name=Tesla】 T4, 76 C, 65.59 W, 70.00 W limit, 1395 MHz, 1590 MHz max, 100 % util, 12711 MiB
```

|Metric|Identical-prompt 8 requests|Different-prompt 8 requests|
|-|-:|-:|
|Aggregate|**262.21 tok/sec**|**268.25 tok/sec**|
|Wall time|**3.91 sec**|**3.82 sec**|
|Median TTFT|**0.501 sec**|**0.427 sec**|
|Median total|**3.87 sec**|**3.80 sec**|

The source also states: **Har answer sahi start number se shuru hua** — each answer started at the correct start number. The supplied excerpts support the stated starting numbers, but the truncated sequences do not support a full-answer or task-completion claim.

### 33.4 Interpretation recorded in the log

* **Identical prompt ki wajah se ache number nahi aaye the.** The log attributes the earlier less favorable numbers to the identical prompts. This is an interpretation, not an independently confirmed causal explanation.
* **Alag prompts par bhi aggregate lagbhag wahi raha, thoda zyada observed hua.** With different prompts, aggregate was approximately the same and slightly higher in this observation: **268.25 tok/sec** versus **262.21 tok/sec**.
* **Kaam ab bhi ek jaisa tha, counting, real diverse workload baki hai.** The workload was still counting; the vLLM real workload is supplied in Section 47; the same workload on Ollama remains pending.
* **Har answer sahi start number se shuru hua.** The log states that each answer started at the correct start number, subject to the truncated-sequence limitation above.

### 33.5 Evidence limitations

* This is one supplied run with **eight different counting prompts**, not a real chat, code, RAG, or long-prompt concurrency test.
* REQ 1 had **46 prompt tokens**, while REQ 2–8 had **48 prompt tokens**, and the seeds differed by request. The comparison with the identical-prompt run is therefore not fully controlled.
* `max-num-seqs` is not stated in this log; the earlier cap of **16** is not silently treated as a setting of this run.
* The comparison in Section 33.3 is against the vLLM identical-prompt 8-request run in Section 31, not against a new Ollama different-prompt run.
* Some `ANSWER\_START` excerpts are truncated; no complete answer or counting-task completion is inferred.

### 33.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* **8 different counting prompts par 268.25 tok/sec aggregate observed hua.** For these eight different counting prompts, **268.25 tok/sec** aggregate was observed.
* **Identical prompt caveat is workload type ke liye hat gaya.** The identical-prompt caveat is removed **for this counting-workload type only**; it is not removed for real diverse or long-prompt workloads.

**Claim not allowed yet:**

* **Real chat, code ya RAG workload par bhi yahi hoga** — the same result will hold for real chat, code, or RAG workloads.
* **Long prompt concurrency par bhi yahi hoga** — the same result will hold for long-prompt concurrency.

### 33.7 Pending items (source Section 29; earlier supplied log)

* Long prompt 4 concurrency test, RAG wala scene — **Supplied for vLLM prefix-cache-ON warm-cache identical long prompts in Section 36.2 and for partial-prefix/new-text scenarios in Section 37.2**; Ollama cold-cache long-prompt 4 concurrency is supplied in Section 40.2; its warm repeat is supplied in Section 41.2; the same real workload on Ollama (the vLLM real workload is supplied in Section 47) and remaining repeats for runs not explicitly supplied remain pending in Section 46.7.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**. The supplied comparisons, including Sections 31.3 and 33.3, are not the final Ollama-vs-vLLM verdict.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Sections 43.3, 44.4, and 46.3** as three-run summaries; the original 4-, 8-, 16-, and different-prompt runs were single observations. The vLLM 16-request repeat and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**.
* Ollama long prompt cold/repeat/partial prefix — **Supplied in Section 39.2** as sequential runs. Ollama long prompt 4 concurrency cold cache — **Supplied in Section 40.2**; warm repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending** in Section 46.7. The separate vLLM prefix-cache-ON warm-cache 4-request long-prompt concurrency run is supplied in Section 36.2.
* vLLM prefix cache **ON** test, alag se — **Supplied in Sections 34–37** (restart, cold/cached long-prompt pair, warm 4-request concurrency, and partial/new-text runs); base runs remain OFF and ON arms remain separate in the B8 ON arm. Partial-prefix generalization and eviction remain pending in Section 46.7; the final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the draft comparison table is supplied in Section 42; supplied cache comparisons are in Sections 39.3 and 40.3.

Carried forward from earlier pending lists:

* **32 concurrency ya cap badhakar saturation dhundhna, baad me** — **Pending**; testing beyond the 16 cap or increasing the cap to find saturation remains for later.
* Prefill slow hone ka reason test, baad me — **Pending**; the reason remains unconfirmed.
* Restart without weight download and its startup time — **Supplied for the prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; not a universal 120 sec claim; the cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.

**Status update:** The 8-request identical-prompt run is supplied in Section 31.2, the 16-request cap-limit run in Section 32.2, and the 8 different-counting-prompt run in Section 33.2. The latest consolidated pending list is Section 46.7. These are separate one-run observations; they do not establish general scaling, real diverse or long-prompt behavior, or a final cross-workload comparison.

## 34\. vLLM Restart with Prefix Cache ON (source Section 30; result log)

This is a later source log numbered Section 30. It is distinct from report Section 30 (the 4-request concurrency log) and from the first vLLM server-start log in report Section 25.

### 34.1 Stop and restart settings

The old vLLM server was stopped first. GPU memory after stopping was **3 MiB**.

```text
GPU\_BEFORE\_RESTART: Tesla T4, 72 C, 13.83 W, 300 MHz, 0 % util, 3 MiB
```

The command had only one intended change:

```text
Before: --disable-prefix-caching
Now: --enable-prefix-caching
```

The remaining configuration was reported as the same: **AWQ**, **float16**, `max-model-len 4096`, `gpu-memory-utilization 0.90`, `max-num-seqs 16`, and `max-num-batched-tokens 4096`.

### 34.2 Startup result and GPU after restart

```text
VLLM\_READY\_PREFIX\_CACHE\_ON
RESTART\_STARTUP\_SEC: 120.0
Model id: serveverdict-qwen-awq, max\_model\_len 4096
```

```text
GPU\_AFTER\_RESTART: Tesla T4, 75 C, 31.59 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12723 MiB
```

### 34.3 Startup breakdown and KV cache

* Model loading took **5.28 GiB memory** and **24.31 sec**.
* `torch.compile` and initial profiling/warmup took **24.22 sec**.
* Engine initialization took **49.31 sec**, including **24.22 sec** compilation.
* Available KV-cache memory: **7.23 GiB**.
* GPU KV-cache size: **128,000 tokens**.
* Maximum concurrency for **4,096 tokens per request**: **31.25×**.
* Extended KV cache to **2,000 blocks / 6.84 GiB**.

The **31.25×** value is the source's KV-cache capacity calculation. The configured `max-num-seqs` cap remains **16**; the calculation does not prove that 31.25 requests will run together at good speed or establish a speed advantage.

### 34.4 Comparison with the first startup

|Metric|First startup|Prefix-cache-ON restart|
|-|-:|-:|
|Total startup|**273.2 sec**|**120.0 sec**|
|Download|**116.86 sec**|**No download**|
|Model loading|**139.67 sec**|**24.31 sec**|
|`torch.compile` plus warmup|**36.21 sec**|**24.22 sec**|
|Engine init|**71.87 sec**|**49.31 sec**|
|KV cache|**122,880 tokens**|**128,000 tokens**|

This is a comparison between the earlier first startup and one later restart. Download absence, restart state, and prefix-cache configuration are not isolated as a controlled cause of the timing difference.

### 34.5 Interpretation recorded in the log

* **Bina download ke restart me 120.0 sec lage, lagbhag 2 minute.** The log observes a **120.0 sec** restart without download, approximately two minutes, in this setup.
* **Server restart ka matlab lagbhag 2 minute downtime hai, is setup me.** The log interprets this restart as approximately two minutes of downtime for this setup, not a universal restart-time guarantee.
* **KV cache is baar thoda bada mila, reason confirm nahi hai.** The KV cache was slightly larger this time, but the reason is not confirmed.

### 34.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* **Ek restart me startup 120.0 sec observed hua.** One restart had a **120.0 sec** startup.
* **Prefix cache ON config me server ready ho gaya.** The server became ready with prefix caching **ON**.

**Claim not allowed yet:**

* **Har restart 120 sec me hoga** — every restart will take 120 sec.
* **Prefix cache se long prompt fast ho jayega, test baki hai** — prefix caching will make every long prompt fast; the general claim remains unproven.
* **KV cache prefix cache ki wajah se bada hua** — the larger KV cache was not proven to be caused by prefix caching.

The later long-prompt tests in Sections 35–37 are run-specific observations; they do not make the general long-prompt-speed claim allowed.

### 34.7 Pending items (source Section 31; earlier supplied log)

* Prefix cache **ON** long prompt two runs, first cold and second cached — **Supplied in Section 35.2**.
* Prefix cache **ON** long prompt 4 concurrency test — **Supplied in Section 36.2** with a warm cache.
* Ollama long prompt cold/repeat/partial prefix — **Supplied in Section 39.2**; Ollama long prompt 4 concurrency cold cache — **Supplied in Section 40.2**; warm repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending**; see Section 46.7. The earlier source Section 34 list requested those tests; their current status is in Sections 38–40 and Section 46.7.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; see Section 46.7.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Sections 43.3, 44.4, and 46.3**; the vLLM 16-request repeat, cache-OFF long-prompt concurrency repeat/raw log, and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**.

Carried forward and later status notes:

* Partial prefix test, same long text with a different question — **Supplied in Section 37.2**.
* Bilkul naya long text test — **New-text runsupplied in Section 37.2**; cache-miss confirmation is not supplied because no cache-miss metric was provided.
* Cache eviction test — **Pending**.
* 32 concurrency ya cap badhakar saturation dhundhna, baad me — **Pending**.
* Prefill slow hone ka reason test, baad me — **Pending**.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.
* Restart without weight download — **Supplied for this prefix-cache-ON restart in Section 34.2** as one **120.0 sec** observation; it is not a universal 120 sec claim. The cache-OFF restart in Section 45.2 is also **Supplied** at **135.0 sec**. Repeated or other-configuration restart timing beyond those observations remains **Pending** in Section 46.7.

**Status update:** The prefix-cache-ON restart is supplied in this section. The two long-prompt cache runs are supplied in Section 35.2, warm-cache 4-request long-prompt concurrency in Section 36.2, and partial-prefix/new-text runs in Section 37.2. The latest consolidated pending list is Section 46.7.

## 35\. Prefix Cache ON — Long Prompt Two Runs (source Section 31; result log)

This is a later source log numbered Section 31. It is distinct from report Section 31 (the 8-request concurrency log) and from the earlier source Section 31 pending list in Section 34.7.

### 35.1 Settings and GPU before

* Same long prompt run twice: **1,853 prompt tokens**, `max\_tokens 128`.
* temperature: `0`
* seed: `42`
* stream: `true`
* Prefix caching: **ON**
* The server had had a fresh restart; the first long-prompt test was **cold cache**.

```text
GPU\_BEFORE: Tesla T4, 76 C, 31.88 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12723 MiB
```

### 35.2 Cold and cached run results

|Run|Cache state|HTTP|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|COMPLETION\_TOKENS|DECODE\_TOK\_PER\_SEC\_CLIENT|
|-|-|-:|-:|-:|-:|-:|-:|
|RUN 1|Cold|**200**|**2.587**|**6.09**|**1853**|**128**|**36.51**|
|RUN 2|Cached|**200**|**0.159**|**3.67**|**1853**|**128**|**36.44**|

### 35.3 GPU after and comparison with cache OFF

```text
GPU\_AFTER: Tesla T4, 82 C, 39.60 W, 70.00 W limit, 1260 MHz, 1590 MHz max, 86 % util, 12989 MiB
```

|Run/configuration|TTFT\_SEC|TOTAL\_SEC|Decode tok/sec|
|-|-:|-:|-:|
|Cache OFF median from Sections 28–29|**2.528**|**6.02**|**36.45**|
|Cache ON cold RUN 1|**2.587**|**6.09**|**36.51**|
|Cache ON cached RUN 2|**0.159**|**3.67**|**36.44**|

The source observes that the cached run's TTFT was approximately **16× lower** than the cold run's TTFT, while decode was approximately the same across the three configurations. The usage output did **not** include a cached-tokens field, so cache hits are not directly measured by that field.

### 35.4 Interpretation recorded in the log

* **Prefix cache kaam kar raha hai.** The log interprets the timings as showing that prefix caching is working; the missing cached-tokens field means this is not independently confirmed by cache telemetry.
* **Cache sirf prompt padhne ka kaam, yani prefill, bachata hai.** The log interprets the benefit as avoiding repeated prompt reading/prefill.
* **Decode speed par cache ka asar observed nahi hua.** No decode-speed effect was observed in these runs.
* **Ye poora identical prompt tha, partial prefix test baki tha.** The test used the entire identical prompt. The later partial-prefix test is supplied in Section 37.2.

### 35.5 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* **Identical long prompt repeat par TTFT 2.587 sec se 0.159 sec observed hua.** For the identical long-prompt repeat, TTFT was observed moving from **2.587 sec** to **0.159 sec**.
* **Cached run ka total 3.67 sec observed hua.** The cached run's total was **3.67 sec**.

**Claim not allowed yet:**

* **Partial prefix, same document alag sawaal, par bhi itna hi fayda hoga** — the same benefit is not guaranteed for a partial prefix with the same document and a different question.
* **Cache hamesha hit hoga, eviction test baki hai** — the cache will not always hit; an eviction test remains pending.
* **Ollama ke cache se ye better hai, comparison baki hai** — this is not proven better than Ollama's cache; that comparison remains pending.

The specific partial-prefix run in Section 37.2 is an observation, not a universal partial-prefix guarantee.

### 35.6 Evidence limitations

* One cold run and one cached run are supplied; this is not a repeated median study.
* The full identical prompt was used; partial-prefix behavior is addressed separately in Section 37.
* No cached-tokens field or cache-hit/eviction telemetry was supplied.
* No Ollama cache comparison was supplied in that source log; the later Ollama comparison is supplied in Section 39.3.

### 35.7 Pending items (source Section 32; earlier supplied log)

* Prefix cache **ON**, warm cache, long prompt 4 concurrency test — **Supplied in Section 36.2**.
* Partial prefix test, same long text with a different question — **Supplied in Section 37.2**.
* Ollama long prompt cold/repeat/partial prefix — **Supplied in Section 39.2**; Ollama long prompt 4 concurrency cold cache — **Supplied in Section 40.2**; warm repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending**; see Section 46.7.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; see Section 46.7.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Sections 43.3, 44.4, and 46.3**; the vLLM 16-request repeat, cache-OFF long-prompt concurrency repeat/raw log, and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**.

Carried forward and later status notes:

* Bilkul naya long text test — **New-text runsupplied in Section 37.2**; cache-miss confirmation is not supplied.
* Cache eviction test — **Pending**.
* 32 concurrency ya cap badhakar saturation dhundhna, baad me — **Pending**.
* Prefill slow hone ka reason test, baad me — **Pending**.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.
* Restart without weight download — **Supplied for the prefix-cache-ON restart in Section 34.2** as one observation.

**Status update:** The cold/cached long-prompt pair is supplied in this section. Warm-cache 4-request concurrency is supplied in Section 36.2, and partial-prefix/new-text runs are supplied in Section 37.2. The latest consolidated pending list is Section 46.7.

## 36\. Prefix Cache ON — Warm Cache, Long Prompt 4 Concurrency (source Section 32; result log)

This is a later source log numbered Section 32. It is distinct from report Section 32 (the 16-request concurrency log) and from the earlier source Section 32 pending list in Section 35.7.

### 36.1 Settings and GPU before

* **4 requests ek saath**, with the same long prompt: **1,853 prompt tokens each**.
* temperature: `0`
* seed: `42`
* max\_tokens: `128`
* stream: `true`
* Prefix caching: **ON**
* The cache was already warm: the same prompt had been run twice in the single-request test.

```text
GPU\_BEFORE: Tesla T4, 75 C, 31.49 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12989 MiB
```

### 36.2 Four request results and aggregate metrics

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_TOKENS|COMPLETION\_TOKENS|
|-|-:|-:|-:|-:|
|REQ 1|**0.461**|**5.01**|**1853**|**128**|
|REQ 2|**0.709**|**5.04**|**1853**|**128**|
|REQ 3|**0.458**|**5.01**|**1853**|**128**|
|REQ 4|**0.707**|**5.04**|**1853**|**128**|

```text
WALL\_SEC: 5.05
TOTAL\_COMPLETION\_TOKENS: 512
AGGREGATE\_COMPLETION\_TOK\_PER\_SEC: 101.44
MEDIAN\_TTFT\_SEC: 0.584
MAX\_TTFT\_SEC: 0.709
MEDIAN\_TOTAL\_SEC: 5.03
MAX\_TOTAL\_SEC: 5.04
```

### 36.3 GPU after and comparison with cache OFF

```text
GPU\_AFTER: Tesla T4, 79 C, 53.54 W, 70.00 W limit, 1365 MHz, 1590 MHz max, 100 % util, 12991 MiB
```

|Metric|Cache OFF comparison values|Cache ON warm|
|-|-:|-:|
|Wall time|**14.23 sec**|**5.05 sec**|
|Median TTFT|**7.331 sec**|**0.584 sec**|
|Max TTFT|**9.732 sec**|**0.709 sec**|
|Median total|**14.21 sec**|**5.03 sec**|
|Aggregate completion|**35.99 tok/sec**|**101.44 tok/sec**|

The cache-OFF values are comparison values quoted by the new source log. The raw cache-OFF long-prompt 4-request concurrency log was not included in this batch, so those values are not independently reconstructed or treated as a newly supplied raw run.

### 36.4 Interpretation recorded in the log

* **Garam cache ke saath long prompt concurrency ki dikkat lagbhag khatam ho gayi.** The log interprets warm-cache long-prompt concurrency as having greatly reduced the earlier problem.
* **TTFT ab bhi do groups me aaya, 0.46 aur 0.71 sec, scheduling waves ab bhi hain lekin kharcha chhota hai.** TTFT still formed two groups around **0.46 sec** and **0.71 sec**; scheduling waves remained, but the log describes their cost as small.
* **Per request total 5.03 sec raha, single cached 3.67 sec aur short prompt 4 concurrency 3.49 sec se zyada.** Median per-request total was **5.03 sec**, higher than the single cached **3.67 sec** and short-prompt 4-request concurrency **3.49 sec**.
* **Lamba context cache ke baad bhi decode ko slow karta hai.** The log interprets long context as still slowing decode after caching.
* **Context repeat ho to cache bada fayda hai, har request alag ho to fayda nahi hoga.** The log says repeated context benefits caching and different requests may not benefit. The later partial-prefix test concerns the same document with a different question, not wholly different documents, so it does not confirm a universal rule for every different request.

These are interpretations of the supplied runs, not independent proof of a general RAG or scheduling rule.

### 36.5 Caveats

* **Cache pehle se garam tha.** The cache was already warm.
* **Chaaro prompts identical the.** All four prompts were identical.
* **Partial prefix test baki tha.** The partial-prefix test was pending at that point; it is now supplied in Section 37.2.
* **Cache eviction test baki hai, bahut saare alag documents aaye to purana cache hat sakta hai.** Cache eviction remains untested; many different documents could evict old cache entries.

### 36.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* **Garam cache ke saath 4 identical long prompts par wall 5.05 sec observed hua.** With a warm cache and four identical long prompts, wall time was **5.05 sec**.
* **Median TTFT 0.584 sec observed hua, cache OFF wale 7.331 sec ke muqable.** Median TTFT was **0.584 sec**, compared with the source's cache-OFF comparison value of **7.331 sec**.

**Claim not allowed yet:**

* **Har RAG workload me itna hi fayda hoga** — the same benefit is not guaranteed for every RAG workload.
* **Partial prefix par bhi itna hi fayda hoga** — the same benefit is not guaranteed for every partial prefix.
* **Cache kabhi evict nahi hoga** — the cache is not proven never to be evicted.

### 36.7 Pending items (source Section 33; earlier supplied log)

* Partial prefix test, same long text with a different question — **Supplied in Section 37.2**.
* Bilkul naya long text test, cache miss confirm karna — **New-text runsupplied in Section 37.2**; cache-miss confirmation is not supplied because no cache-miss metric was provided.
* Ollama long prompt cold/repeat/partial prefix — **Supplied in Section 39.2**; Ollama long prompt 4 concurrency cold cache — **Supplied in Section 40.2**; warm repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending**; see Section 46.7.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; see Section 46.7.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Sections 43.3, 44.4, and 46.3**; the vLLM 16-request repeat, cache-OFF long-prompt concurrency repeat/raw log, and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**.

Carried forward and later status notes:

* Cache eviction test — **Pending**.
* 32 concurrency ya cap badhakar saturation dhundhna, baad me — **Pending**.
* Prefill slow hone ka reason test, baad me — **Pending**.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.
* Restart without weight download — **Supplied for the prefix-cache-ON restart in Section 34.2** as one observation.

**Status update:** Warm-cache 4-request long-prompt concurrency is supplied in this section. Partial-prefix and new-text runs are supplied in Section 37.2. The latest consolidated pending list is Section 46.7.

## 37\. Prefix Cache ON — Partial Prefix and New Text (source Section 33; result log)

This is a later source log numbered Section 33. It is distinct from report Section 33 (the different-counting-prompt concurrency log) and from the earlier source Section 33 pending list in Section 36.7.

### 37.1 Settings and GPU before

* max\_tokens: `128`
* temperature: `0`
* seed: `42`
* stream: `true`
* Prefix caching: **ON**
* `max-num-seqs`: **Not stated in this log**.

```text
GPU\_BEFORE: Tesla T4, 77 C, 31.98 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12991 MiB
```

### 37.2 Partial-prefix and new-text run results

**RUN\_A\_PARTIAL\_PREFIX:**

* Same long text, with a different question: `Count from 101 to 200`.
* HTTP **200**, `TTFT\_SEC 0.264`, `TOTAL\_SEC 3.74`.
* USAGE: **1855 prompt tokens**, **128 completion tokens**.
* `DECODE\_TOK\_PER\_SEC\_CLIENT 36.78`.
* `ANSWER\_START 101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,`

**RUN\_B\_NEW\_TEXT:**

* Completely new long text: `Pack my box with five dozen liquor jugs, repeated 180 times`.
* HTTP **200**, `TTFT\_SEC 2.476`, `TOTAL\_SEC 6.02`.
* USAGE: **1853 prompt tokens**, **128 completion tokens**.
* `DECODE\_TOK\_PER\_SEC\_CLIENT 36.13`.
* `ANSWER\_START 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,`

Both `ANSWER\_START` strings end with a trailing comma in the supplied text. They are reproduced verbatim and are not extended into complete output sequences or task-completion claims.

### 37.3 GPU after and comparison

```text
GPU\_AFTER: Tesla T4, 82 C, 64.16 W, 70.00 W limit, 1110 MHz, 1590 MHz max, 100 % util, 12991 MiB
```

|Run|TTFT\_SEC|TOTAL\_SEC|Decode tok/sec|
|-|-:|-:|-:|
|Cold identical long prompt|**2.587**|**6.09**|**36.51**|
|Cached identical long prompt|**0.159**|**3.67**|**36.44**|
|Partial prefix, same text with a different question|**0.264**|**3.74**|**36.78**|
|New text|**2.476**|**6.02**|**36.13**|

The source describes decode as remaining around **36 tok/sec** across these runs. No cache-miss metric was supplied for the new-text run; the full-prefill statement is an interpretation, not independent cache-miss confirmation.

### 37.4 Interpretation recorded in the log

* **Prefix cache shuru wale same hisse ka fayda deta hai.** The log interprets the cache as benefiting the same initial portion of the text.
* **Document same aur sawaal alag ho, tab bhi TTFT chhota raha.** With the same document but a different question, TTFT remained small in this run.
* **Naya text aate hi poora prefill wapas lag gaya.** The log interprets the new text as requiring full prefill again; no cache-miss telemetry was supplied.
* **Ye RAG wala scene hai, jaha context repeat hota hai aur sawaal badalta hai.** The log describes this as a RAG-like scenario with repeated context and changing questions.

These are source interpretations, not independent proof of cache behavior on every RAG workload.

### 37.5 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* **Partial prefix par TTFT 0.264 sec observed hua.** The partial-prefix run had **0.264 sec TTFT**.
* **Naye long text par TTFT 2.476 sec observed hua.** The new long-text run had **2.476 sec TTFT**.
* **Cache ka fayda same prefix par milta hai, naye text par nahi.** The source observes a benefit for the same prefix and not for the new text in these runs; this is run-specific and does not include direct cache-miss telemetry.

**Claim not allowed yet:**

* **Har RAG workload me itna hi fayda hoga** — the same benefit is not guaranteed for every RAG workload.
* **Cache eviction kab hoga, test baki hai** — when cache eviction will occur remains untested.
* **Ollama cache se ye better hai, Ollama test baki hai** — this is not proven better than Ollama's cache; the Ollama test remains pending.

### 37.6 Evidence limitations

* One partial-prefix run and one new-text run are supplied; this is not a repeated median study.
* The partial-prefix run used the same long text with a different question, not arbitrary different documents.
* The new-text run has no cache-miss metric; the full-prefill statement remains an interpretation.
* The trailing-comma `ANSWER\_START` strings are preserved without completing them or claiming task completion.
* No Ollama cache comparison was supplied in that source log; the later Ollama comparison is supplied in Section 39.3, and `max-num-seqs` was not stated in this log.

### 37.7 Pending items (source Section 34; earlier supplied log)

* vLLM band karke Ollama parallel 4 slot par wapas jaana — **Supplied in Section 38.2** as one Ollama restart observation.
* Ollama long prompt cold, repeat aur partial prefix test — **Supplied in Section 39.2** as sequential runs.
* Ollama long prompt 4 concurrency test — **Cold-cache runsupplied in Section 40.2**; the warm-slot-cache repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending** in Section 46.7.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Sections 43.3, 44.4, and 46.3**; the vLLM 16-request repeat, cache-OFF long-prompt concurrency repeat/raw log, and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**.

Carried forward from earlier pending lists:

* Cache eviction test — **Pending**.
* 32 concurrency ya cap badhakar saturation dhundhna, baad me — **Pending**.
* Prefill slow hone ka reason test, baad me — **Pending**.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.

Supplied status notes:

* Prefix cache **ON** long-prompt cold/cached pair — **Supplied in Section 35.2**.
* Prefix cache **ON** warm-cache long-prompt 4-request concurrency — **Supplied in Section 36.2**.
* Partial-prefix and new-text runs — **Supplied in Section 37.2**; cache-miss confirmation remains not supplied.
* Restart without weight download — **Supplied for one prefix-cache-ON restart in Section 34.2** as a **120.0 sec** observation, not a universal restart-time claim.
* Return to Ollama parallel 4 slots — **Supplied in Section 38.2** as one restart observation.
* Ollama cold/repeat/partial-prefix long-prompt runs — **Supplied in Section 39.2**.
* Ollama cold-cache long-prompt 4-request concurrency — **Supplied in Section 40.2** as one run; warm repeat is supplied in Section 41.2; remaining repeats for runs not explicitly supplied are pending in Section 46.7.

**Status update:** This is the earlier source Section 34 pending list. The prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; the Ollama return, sequential long-prompt tests, and cold-cache concurrency run are supplied in Sections 38–40. The latest consolidated pending list is **Section 46.7**, including remaining Ollama repeats, repeats/medians, the same real workload on Ollama (the vLLM real workload is supplied in Section 47), and other carried-forward items; the first warm repeat is supplied in Section 41.2. The final Ollama-vs-vLLM verdict is supplied as a source-reported one-line conclusion in Section 63; the Section 42 table remains draft.

## 38\. Ollama Restart, Parallel 4 Slots (source Section 34; result log)

This is a later source log numbered Section 34. It is distinct from report Section 34 (the vLLM prefix-cache-ON restart) and from the earlier Ollama parallel-config restart in report Section 18.

### 38.1 Stop and settings

The vLLM server was stopped first. GPU memory after stopping was **3 MiB**.

```text
GPU\_BEFORE\_OLLAMA: Tesla T4, 75 C, 17.29 W, 300 MHz, 0 % util, 3 MiB
```

Ollama configuration:

* `OLLAMA\_NUM\_PARALLEL`: **4**
* `OLLAMA\_KEEP\_ALIVE`: **30m**
* Model: `qwen2.5:7b-instruct-q4\_K\_M`
* `num\_ctx`: **4096**

### 38.2 Restart result and OLLAMA\_PS

```text
OLLAMA\_READY
OLLAMA\_START\_SEC: 10.0
WARMUP\_HTTP: 200
WARMUP\_SEC: 21.37
WARMUP\_ANSWER: OK
PROMPT\_EVAL\_COUNT: 34
EVAL\_COUNT: 2
```

`OLLAMA\_PS` details:

* name: `qwen2.5:7b-instruct-q4\_K\_M`
* size: **5595316878 bytes**, approximately **5.6 GB**
* size\_vram: **5595316878**, so the whole model was on the GPU
* format: `gguf`
* family: `qwen2`
* parameter\_size: **7.6B**
* quantization\_level: `Q4\_K\_M`
* context\_length: **4096**
* runner: `llamacpp`

### 38.3 GPU after start and comparison with the vLLM restart

```text
GPU\_AFTER\_OLLAMA\_START: Tesla T4, 78 C, 38.05 W, 70.00 W limit, 600 MHz, 1590 MHz max, 35 % util, 5465 MiB
```

The source compares this restart with the vLLM prefix-cache-ON restart in Section 34.2:

* Ollama server ready in approximately **10 sec**; model load with warmup took **21.37 sec**, for approximately **31 sec** in total.
* vLLM restart startup was **120.0 sec**.
* Ollama GPU memory was **5465 MiB**, versus **12723 MiB** for vLLM.
* The source attributes vLLM's larger memory footprint to compilation and a larger KV-cache reservation; Ollama did not do those in this setup.

These are observations from one restart in each serving stack, not a controlled universal startup or memory comparison.

### 38.4 Interpretation recorded in the log

* In this setup, Ollama start and model load were observed to be faster than the vLLM restart.
* Ollama used less GPU memory in these snapshots.
* Startup and memory favored Ollama here, while the previously observed concurrency throughput favored vLLM. Startup/memory and throughput are different measures.

### 38.5 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* One Ollama restart had the server ready in approximately **10 sec**.
* Model load with warmup took **21.37 sec** in that restart.

**Claim not allowed yet:**

* Ollama is always better than vLLM in every respect.
* Startup time is the most important benchmark metric.

### 38.6 Evidence limitations

* One Ollama restart and one vLLM restart are compared; this is not a repeated median study.
* `OLLAMA\_START\_SEC` and `WARMUP\_SEC` measure different stages and should not be added as if they were identical startup phases without noting the source's approximate total.
* GPU memory and temperature are snapshots, not proof of a general memory or thermal advantage.

### 38.7 Pending items (source Section 35; earlier supplied log)

* Ollama long prompt cold, repeat aur partial prefix test — **Supplied in Section 39.2**.
* Ollama long prompt 4 concurrency test — **Cold-cache runsupplied in Section 40.2**; the warm-slot-cache repeat — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending** in Section 46.7.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; see Section 46.7.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Sections 43.3, 44.4, and 46.3**; the vLLM 16-request repeat, cache-OFF long-prompt concurrency repeat/raw log, and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**; see Section 46.7.

**Status update:** The Ollama parallel-4 restart is supplied in this section. The sequential long-prompt tests are supplied in Section 39.2, and the cold-cache 4-request concurrency run is supplied in Section 40.2. The latest consolidated pending list is Section 46.7.

## 39\. Ollama Long Prompt — Cold, Repeat and Partial Prefix (source Section 35; result log)

This is a later source log numbered Section 35. It is distinct from report Section 35 (the vLLM prefix-cache-ON long-prompt pair) and from the earlier Ollama long-prompt run in report Section 16.

### 39.1 Settings and GPU before

* Model: `qwen2.5:7b-instruct-q4\_K\_M`
* `num\_ctx`: **4096**
* `num\_predict`: **128**
* temperature: `0`
* seed: `42`
* stream: `true`
* `keep\_alive`: **30m**
* Ollama parallel slots: **4**
* The three runs were sequential, one after another.

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 76 C, 31.87 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 5465 MiB
```

### 39.2 Cold, repeat, and partial-prefix results

|Run|HTTP|TTFT\_SEC|TOTAL\_SEC|PROMPT\_EVAL\_COUNT|PROMPT\_EVAL\_SEC|PREFILL\_TOK\_PER\_SEC\_SERVER|EVAL\_COUNT|EVAL\_SEC|DECODE\_TOK\_PER\_SEC\_SERVER|
|-|-:|-:|-:|-:|-:|-:|-:|-:|-:|
|RUN\_A\_COLD|**200**|**1.694**|**5.53**|**1853**|**1.676**|**1105.81**|**128**|**3.836**|**33.37**|
|RUN\_B\_REPEAT|**200**|**0.050**|**3.89**|**1853**|**0.024**|Not supplied|**128**|**3.836**|**33.37**|
|RUN\_C\_PARTIAL\_PREFIX|**200**|**0.065**|**4.00**|**1855**|**0.051**|Not supplied|**128**|**3.933**|**32.55**|

RUN\_A\_COLD used the same long prompt for the first time after this restart. RUN\_B\_REPEAT used that prompt again. RUN\_C\_PARTIAL\_PREFIX used the same long text with a different question, `count from 101`.

### 39.3 GPU after and comparisons

```text
GPU\_AFTER: Tesla T4, 82 C, 69.66 W, 70.00 W limit, 840 MHz, 1590 MHz max, 98 % util, 5485 MiB
```

Comparison with the vLLM prefix-cache-ON runs:

|Scenario|Ollama|vLLM prefix cache ON|
|-|-:|-:|
|Cold TTFT|**1.694 sec**|**2.587 sec**|
|Cold total|**5.53 sec**|**6.09 sec**|
|Repeat TTFT|**0.050 sec**|**0.159 sec**|
|Repeat total|**3.89 sec**|**3.67 sec**|
|Partial-prefix TTFT|**0.065 sec**|**0.264 sec**|
|Partial-prefix total|**4.00 sec**|**3.74 sec**|
|Decode|**33.37 tok/sec**|**36.44 tok/sec**|

The vLLM values are from Sections 35.2 and 37.2. Ollama decode is server-reported, whereas the earlier vLLM decode values are client-measured; the comparison also retains different quantization, weights, serving configuration, and cache behavior. It is not a general ranking. The source's statement that vLLM was ahead on total time applies to the repeat/partial-prefix comparisons, not to the cold run, where Ollama's total was lower.

Comparison with the earlier Ollama long-prompt run in Section 16:

|Metric|Earlier Ollama cold run|New Ollama cold run|
|-|-:|-:|
|TTFT|**1.686 sec**|**1.694 sec**|
|Prefill|**1109.6 tok/sec**|**1105.81 tok/sec**|
|Total|**5.46 sec**|**5.53 sec**|
|Decode|**33.93 tok/sec**|**33.37 tok/sec**|

The source says the cold long-prompt number repeated. These are two supplied cold observations, not a repeated median study or proof of universal stability.

### 39.4 Interpretation recorded in the log

* The source interprets the sequential repeat as showing that Ollama's prompt cache works.
* Repeat and partial-prefix TTFT were both very small in these runs.
* `PROMPT\_EVAL\_COUNT` remained **1853** on the cache-hit repeat; only the elapsed prompt-evaluation time dropped. The partial-prefix count was **1855**.
* A cache-hit prefill tok/sec calculation from these fields is invalid and should not be used.
* On the repeat/partial-prefix comparisons, vLLM had lower total time and higher reported decode; this does not overturn the cold-run comparison or prove a general rule.
* These were sequential runs, so the source says one slot's cache was probably used. Whether concurrency gives each slot a separate cache or shares it remains untested.

These are source interpretations, not independent cache telemetry or proof of concurrency behavior.

### 39.5 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* Ollama cold long-prompt TTFT was approximately **1.69 sec** in the earlier and new cold observations.
* Ollama repeat long-prompt TTFT was **0.050 sec**.
* Ollama partial-prefix TTFT was **0.065 sec**.

**Claim not allowed yet:**

* Ollama's cache is always better than vLLM's cache.
* The same cache benefit will occur under concurrency.
* A cache-hit prefill speed of **77440 tok/sec** is valid; that calculation must not be used.

### 39.6 Evidence limitations

* One cold, one repeat, and one partial-prefix run are supplied sequentially; this is not a concurrency or repeated-median study.
* No cache-hit telemetry or cache-miss metric was supplied. The cache interpretation is based on the timings and the source's account.
* `PROMPT\_EVAL\_COUNT` still reports the prompt token count on the repeat; it is not evidence that prefill was skipped in the token-count field.
* No per-request `ANSWER\_START` or task-completion evidence was supplied for these three runs; HTTP **200** and token counts are preserved without inferring completion.
* The partial-prefix run changed the question, not the underlying long text.
* The earlier and new cold runs are separate observations, not two repetitions of one identical cold run.

### 39.7 Pending items (source Section 36; earlier supplied log)

* Ollama long prompt 4 concurrency test, new text, cold cache — **Supplied in Section 40.2**.
* The same 4-request concurrency repeat with warm slot cache — **Supplied in Section 41.2**; remaining repeats for runs not explicitly supplied — **Pending**; see Section 46.7.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict **supplied as a source-reported one-line conclusion in Section 63**; see Section 46.7.
* **Concurrency tests repeat, median ke liye** — 4- and 8-request short-prompt repeats are **Supplied in Sections 43.3, 44.4, and 46.3**; the vLLM 16-request repeat, cache-OFF long-prompt concurrency repeat/raw log, and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**; see Section 46.7.

**Status update:** The sequential Ollama cold/repeat/partial-prefix runs are supplied in this section. The cold-cache Ollama long-prompt 4-request concurrency run is supplied in Section 40.2; its warm-slot-cache repeat is supplied in Section 41.2, the draft comparison table is supplied in Section 42, and the other listed items remain pending in Section 46.7.

## 40\. Ollama Long Prompt 4 Concurrency — Cold Cache (source Section 36; result log)

This is a later source log numbered Section 36. It is distinct from report Section 36 (the vLLM prefix-cache-ON warm-cache concurrency log) and from the earlier Ollama concurrency tests in report Sections 17–20.

### 40.1 Settings and GPU before

* Four requests were sent at once.
* The long text was new to Ollama: `Pack my box with five dozen liquor jugs, repeated 180 times`.
* Each request had **1853 prompt tokens**.
* `num\_ctx`: **4096**
* `num\_predict`: **128**
* temperature: `0`
* seed: `42`
* stream: `true`
* Ollama parallel slots: **4**

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 73 C, 31.19 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 5485 MiB
```

### 40.2 Four request results and aggregate metrics

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_EVAL\_COUNT|PROMPT\_EVAL\_SEC|EVAL\_COUNT|EVAL\_SEC|
|-|-:|-:|-:|-:|-:|-:|
|REQ 1|**2.121**|**13.44**|**1853**|**1.854**|**128**|**11.323**|
|REQ 2|**7.003**|**13.66**|**1853**|**2.126**|**128**|**6.657**|
|REQ 3|**5.854**|**13.60**|**1853**|**2.850**|**128**|**7.741**|
|REQ 4|**3.957**|**13.52**|**1853**|**3.665**|**128**|**9.565**|

```text
WALL\_SEC: 13.66
TOTAL\_EVAL\_TOKENS: 512
AGGREGATE\_COMPLETION\_TOK\_PER\_SEC: 37.47
MEDIAN\_TTFT\_SEC: 4.905
MAX\_TTFT\_SEC: 7.003
MEDIAN\_TOTAL\_SEC: 13.56
MAX\_TOTAL\_SEC: 13.66
```

Per-request decode tok/sec values were not supplied; they are not inferred from the aggregate.

### 40.3 GPU after and comparison with vLLM cache OFF

```text
GPU\_AFTER: Tesla T4, 80 C, 72.01 W, 70.00 W limit, 1185 MHz, 1590 MHz max, 90 % util, 5487 MiB
```

Comparison with the vLLM cache-OFF 4-long-prompt concurrency values quoted by the source:

|Metric|Ollama cold cache|vLLM cache OFF comparison|
|-|-:|-:|
|Wall|**13.66 sec**|**14.23 sec**|
|Median TTFT|**4.905 sec**|**7.331 sec**|
|Max TTFT|**7.003 sec**|**9.732 sec**|
|Median total|**13.56 sec**|**14.21 sec**|
|Aggregate completion|**37.47 tok/sec**|**35.99 tok/sec**|

The source also states that both GPU start temperatures were **73 C**. The raw vLLM cache-OFF long-prompt 4-request concurrency log was not included in this batch, so the quoted vLLM values and that temperature comparison are not independently reconstructed or treated as a newly supplied raw run.

### 40.4 Interpretation recorded in the log

* The source observes Ollama slightly ahead in this cold long-prompt concurrency test.
* The source lists TTFT in increasing order as **2.121, 3.957, 5.854, 7.003 sec** and suggests prefill happened approximately in a line. The raw request rows above retain the original REQ order.
* Requests finished approximately together, from **13.44 to 13.66 sec**.
* The source interprets the first request's decode as slowing while later requests were prefilling. This is an interpretation of one run, not independent proof of a scheduling mechanism.

### 40.5 Caveats

* The text was different from earlier long prompts, although the token count was the same at **1853**.
* This is **one run**.
* Quantization and configuration differences remain.
* The warm-slot-cache repeat has not been supplied.
* No per-request decode rates or cache telemetry were supplied.

### 40.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* In this test, Ollama's four cold long prompts had wall time **13.66 sec**.
* In this test, Ollama's median TTFT was **4.905 sec**.

**Claim not allowed yet:**

* Ollama is always better for long-prompt concurrency.
* The repeat will show the same cache benefit; that test remains pending.

### 40.7 Pending items (source Section 37; earlier supplied log)

* The same Ollama long-prompt 4-request concurrency repeat with warm slot cache — **Supplied in Section 41.2** as one warm run.
* Ollama vs vLLM comparison table — **Draft supplied in Section 42**; final verdict — **Pending** in Section 46.7.
* **Concurrency tests repeat, median ke liye** — Ollama short-prompt 4-request repeat is **Supplied in Section 43.3**, Ollama 8-request repeat is **Supplied in Section 44.4**, and vLLM 4/8-request repeats are **Supplied in Section 46.3**; the vLLM 16-request repeat and other unsupplied repeats remain **Pending** in Section 46.7.
* Real diverse workload test — vLLM **Supplied in Section 47**; same workload on Ollama **Pending**; see Section 46.7.

Carried forward from earlier pending lists:

* Cache-OFF long-prompt 4-request concurrency repeat/raw log — **Pending**; the comparison values in this batch are quoted, not independently reconstructed.
* vLLM new-text cache-miss confirmation and cache eviction test — **Pending**.
* 32 concurrency or increasing the cap to find saturation — **Pending**.
* Prefill slow-down reason test — **Pending**.
* Final cross-workload benchmark — **Pending**.
* Q4-vs-Q8 quantization comparison — **Pending**.

Supplied status notes:

* Return from vLLM to Ollama parallel 4 slots — **Supplied in Section 38.2** as one restart observation.
* Ollama long-prompt cold/repeat/partial-prefix tests — **Supplied in Section 39.2** as sequential runs.
* Ollama long-prompt 4-request cold-cache concurrency — **Supplied in Section 40.2** as one run; warm repeat — **Supplied in Section 41.2** as one warm run.
* Prefix-cache-ON restart, cold/cached pair, warm 4-request concurrency, and partial-prefix/new-text runs — **Supplied in Sections 34–37**.
* Draft Ollama-vs-vLLM comparison table and verdict — **Supplied in Section 42**, not final.
* Ollama short-prompt 4-request repeat — **Supplied in Section 43.3** as three runs, aggregate median **75.13 tok/sec**.

**Status update:** This is the earlier source Section 37 pending list. The warm Ollama long-prompt repeat is supplied in Section 41.2, the draft comparison table in Section 42, and the Ollama short-prompt 4-request repeat in Section 43.3. The latest consolidated pending list is **Section 46.7**. The earlier source Section 34 pending list in Section 37.7 is retained as a historical list.



## 41\. Ollama Long Prompt 4 Concurrency — Warm Slot Cache (source Section 37; result log)

This is a later source log numbered Section 37. It is distinct from report Section 37 (the vLLM prefix-cache-ON partial-prefix/new-text log) and from report Section 40 (the Ollama cold-cache long-prompt concurrency log). The cold-cache log repeated in this batch is already retained in Section 40.2; this section adds the warm repeat.

### 41.1 Settings and GPU before

* Same test repeat as Section 40.2: the same long text, **4 requests at once**, with **1853 prompt tokens** per request, `num\_ctx 4096`, `num\_predict 128`, temperature `0`, seed `42`, `stream true`, and Ollama parallel slots **4**.
* The source says all four slots had seen this prompt in the previous test, so the slot cache was warm.

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 76 C, 31.78 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 5487 MiB
```

### 41.2 Warm-cache request results and aggregate metrics

|Request|TTFT\_SEC|TOTAL\_SEC|PROMPT\_EVAL\_COUNT|PROMPT\_EVAL\_SEC|EVAL\_COUNT|EVAL\_SEC|
|-|-:|-:|-:|-:|-:|-:|
|REQ 1|**0.378**|**7.38**|**1853**|**0.082**|**128**|**7.002**|
|REQ 2|**0.372**|**7.37**|**1853**|**0.083**|**128**|**7.001**|
|REQ 3|**0.374**|**7.37**|**1853**|**0.088**|**128**|**6.997**|
|REQ 4|**0.374**|**7.37**|**1853**|**0.089**|**128**|**6.996**|

```text
WALL\_SEC: 7.38
TOTAL\_EVAL\_TOKENS: 512
AGGREGATE\_COMPLETION\_TOK\_PER\_SEC: 69.35
MEDIAN\_TTFT\_SEC: 0.374
MAX\_TTFT\_SEC: 0.378
MEDIAN\_TOTAL\_SEC: 7.37
MAX\_TOTAL\_SEC: 7.38
```

Per-request decode tok/sec values were not supplied and are not inferred from the aggregate.

### 41.3 GPU after and comparisons

```text
GPU\_AFTER: 【entity-Tesla¦canonical\_name=Tesla】 T4, 80 C, 71.57 W, 70.00 W limit, 1035 MHz, 1590 MHz max, 96 % util, 5487 MiB
```

|Comparison|Values|
|-|-|
|Ollama cold versus warm wall|**13.66 sec → 7.38 sec**|
|Ollama cold versus warm median TTFT|**4.905 sec → 0.374 sec**|
|vLLM warm-cache wall and median TTFT|**5.05 sec** and **0.584 sec**|
|vLLM warm-cache aggregate|**101.44 tok/sec**|
|Ollama warm aggregate|**69.35 tok/sec**|

The vLLM warm-cache values are from Section 36.2. The source interprets all four Ollama slots as cache hits, observes lower Ollama TTFT than vLLM, and observes vLLM ahead on total time and aggregate throughput. Its pattern statement is that Ollama produced the first token quickly while vLLM completed more of the work quickly. These are source interpretations of one warm repeat, not independent cache telemetry or a general scheduling rule.

### 41.4 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* With warm slot cache, Ollama's four long prompts had wall time **7.38 sec**.
* Warm-cache median TTFT was **0.374 sec**.

**Claim not allowed yet:**

* Every run will have a cache hit.
* Different documents will produce the same result.

### 41.5 Evidence limitations

* One warm repeat is supplied; it is not a repeated median study.
* The same prompt had already been seen by all four slots according to the source; no cache-hit telemetry was supplied.
* No per-request decode rates were supplied.
* The earlier source Section 37 pending list is retained in Section 40.7; its warm-repeat item is now supplied in this section. The latest consolidated pending list is Section 46.7.

## 42\. Ollama vs vLLM Comparison Table — Draft Data and Verdict (source Section 38; comparison table/draft verdict)

This is a later source log numbered Section 38. It is distinct from report Section 38 (the Ollama restart) and from the earlier pairwise comparisons in Sections 34–41. The source explicitly labels the verdict **draft, not final**.

### 42.1 Setup and fairness

* GPU: `【entity-Tesla T4¦canonical\_name=Tesla】`, **15360 MiB**, Colab.
* Model family: `Qwen2.5 7B Instruct`.
* Ollama: `qwen2.5:7b-instruct-q4\_K\_M`, GGUF **Q4\_K\_M**, parallel slots **4**, `num\_ctx 4096`.
* vLLM: `Qwen/Qwen2.5-7B-Instruct-AWQ`, AWQ **4-bit**, float16, `max-model-len 4096`.
* vLLM configuration: `gpu-memory-utilization 0.90`, `max-num-seqs 16`, `max-num-batched-tokens 4096`.
* Temperature `0`, seed `42`, unless separately stated.
* Quantization differs and the weights are not identical.
* Some concurrency tests have three-run short-prompt summaries in Sections 43.3, 44.4, and 46.3; the vLLM 16-request and other unsupplied repeats remain pending.
* Most workloads were counting prompts; the same real workload on Ollama remains pending (the vLLM real workload is supplied in Section 47).

### 42.2 Startup and memory comparison

|Observation|Ollama|vLLM|
|-|-:|-:|
|Server ready|Approximately **10 sec**|First startup **273.2 sec** with download; restart **120.0 sec**|
|Model load/warmup|**21.37 sec**|See the startup breakdown in Section 34.3|
|GPU memory|Approximately **5465 MiB**|Approximately **12711 MiB** in this comparison table|
|KV-cache statement|**4 slots × 4096 = 16384 tokens**|**122880 → 128000 tokens**|

The Ollama token value is the source's four-slot context calculation, not a measurement of actual cached tokens. The comparison table's approximately **12711 MiB** vLLM value is a different snapshot from the **12723 MiB** value in the Section 34.2 restart log; both are retained without treating them as identical measurements.

### 42.3 Single-request comparisons

**Single short prompt — 46 prompt tokens, 256 output tokens, median of 3 runs:**

|Metric|Ollama|vLLM|
|-|-:|-:|
|TTFT|**0.038 sec** with cache|**0.057 sec** with cache OFF|
|Total|**7.45 sec**|**6.48 sec**|
|Decode|**34.51 tok/sec**|**39.80 tok/sec**|

**Single long prompt, cold — 1853 prompt tokens, 128 output tokens:**

|Metric|Ollama|vLLM|
|-|-:|-:|
|TTFT|**1.694 sec**|Median **2.528 sec** with cache OFF|
|Prefill|**1105.81 tok/sec**, server|**732.98 tok/sec**, approximate|
|Total|**5.53 sec**|Median **6.02 sec**|
|Decode|**33.37 tok/sec**|Median **36.45 tok/sec**|

**Single long prompt, cached repeat:**

|Metric|Ollama|vLLM|
|-|-:|-:|
|TTFT|**0.050 sec**|**0.159 sec**|
|Total|**3.89 sec**|**3.67 sec**|

**Single long prompt, partial prefix — same text with a different question:**

|Metric|Ollama|vLLM|
|-|-:|-:|
|TTFT|**0.065 sec**|**0.264 sec**|
|Total|**4.00 sec**|**3.74 sec**|

The comparison table labels the single short-prompt series as **256 output tokens**, while its concurrency rows and the later Ollama repeat in Section 43 use **128 output tokens**. These workload labels are kept separate rather than treated as identical runs. Ollama decode is server-reported and vLLM decode is client-measured.

### 42.4 Short-prompt concurrency — 128 output tokens each

|Engine/workload|Wall|Aggregate|Median TTFT|
|-|-:|-:|-:|
|Ollama parallel, 4 requests|**6.97 sec**|**73.47 tok/sec**|**0.32 sec**|
|vLLM, 4 requests|**3.49 sec**|**146.71 tok/sec**|**0.193 sec**|
|Ollama parallel, 8 requests|**13.65 sec**|**74.99 tok/sec**|**3.551 sec**|
|vLLM, 8 requests|**3.91 sec**|**262.21 tok/sec**|**0.501 sec**|
|vLLM, 8 different prompts|**3.82 sec**|**268.25 tok/sec**|**0.427 sec**|
|vLLM, 16 requests|**4.80 sec**|**426.69 tok/sec**|**0.664 sec**|
|Ollama default 1 slot, 4 requests|**15.72 sec**|**32.58 tok/sec**|**5.876 sec**|

These are the source's prior observations, mostly single runs with different request counts and prompt configurations; they are not a new controlled repeat of every row.

### 42.5 Long-prompt 4 concurrency — 1853 prompt tokens and 128 output tokens each

|Cache state/engine|Wall|Median TTFT|Aggregate|
|-|-:|-:|-:|
|Ollama cold|**13.66 sec**|**4.905 sec**|**37.47 tok/sec**|
|vLLM cache OFF, quoted comparison|**14.23 sec**|**7.331 sec**|**35.99 tok/sec**|
|Ollama warm slot cache|**7.38 sec**|**0.374 sec**|**69.35 tok/sec**|
|vLLM cache ON, warm|**5.05 sec**|**0.584 sec**|**101.44 tok/sec**|

The vLLM cache-OFF raw long-prompt concurrency log was not included in the batch, so those quoted values are not independently reconstructed. The Ollama warm values are supplied in Section 41.2; the vLLM warm values are from Section 36.2.

### 42.6 Draft verdict and mandatory caveats

**Draft verdict — not final:**

* One user, local use, simple setup: Ollama was observed with faster startup, lower memory, faster prefill, and lower cache TTFT.
* Many users at once with a short prompt: vLLM had much higher aggregate throughput.
* Repeated long context: the draft recommends keeping cache ON for both; vLLM was ahead on total time and Ollama on TTFT in the cited observations.
* Different long context every time: prefill was a bottleneck; Ollama was slightly ahead in the single and cold-concurrency observations.
* Low memory: Ollama; larger GPU and throughput requirement: vLLM.

These are draft interpretations, not a final benchmark recommendation or a change to the base prefix-cache-OFF launch configuration.

**Caveats that must remain attached:**

* Quantization differs: **Q4\_K\_M GGUF versus AWQ 4-bit**.
* Ollama slots **4**, vLLM `max-num-seqs` **16**.
* Decode measurement differs: Ollama **server**, vLLM **client**.
* Most concurrency tests are **one run**.
* The workload was mostly **counting**; the same real workload on Ollama remains pending (the vLLM real workload is supplied in Section 47).
* Tests were only on the supplied **Tesla T4** entity; results on another GPU may differ.
* **Quality was not compared.**

### 42.7 Pending items (source Section 39; earlier supplied log)

* Short-prompt concurrency repeat for both engines and medians — **Ollama 4-request repeat supplied in Section 43.3**, **Ollama 8-request repeat supplied in Section 44.4**, and **vLLM 4/8-request repeats supplied in Section 46.3** as three-run summaries; any other repeats remain pending in Section 46.7.
* vLLM real workload (code, RAG QA, summary, reasoning) — **Supplied in Section 47**; same workload on Ollama — **Pending** in Section 46.7.
* Quality check — **Source-reported summary supplied in Section 63** (both RAG answers wrong); detailed side-by-side answers/comparison — **Pending** in Section 46.7.
* Runner script/result saving — **Supplied in part**: script description in Section 49; Ollama quick-mode execution/source-reported JSON save in Sections 51 and 53; vLLM switch/run in Section 57 and JSON-verified metrics in Section 59 (same result file); final file inventory/check in Section 63 (source-reported). Detailed raw runner validation and repository inclusion checklist — **Pending** in Section 46.7.
* README with final table/verdict/caveats — **Supplied as source-reported creation/content statements in Sections 61 and 63**; the draft table in Section 42 remains draft and the raw cross-workload evidence remains pending.

**Status update:** The draft comparison table and verdict are supplied in this section, not as a final verdict. The latest consolidated pending list is Section 46.7.

## 43\. Ollama Short Prompt 4 Concurrency Repeat (source Section 39; result log)

This is a later source log numbered Section 39. It is distinct from report Section 39 (the Ollama long-prompt cold/repeat/partial-prefix log) and from the first Ollama parallel-4 repeat in report Section 19.

### 43.1 Settings and GPU before

* **4 requests at once**, counting prompt, **46 prompt tokens**, `num\_predict 128`.
* Ollama parallel slots: **4**.

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 76 C, 31.77 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 5487 MiB
```

### 43.2 RUN 2 and RUN 3 raw results

**RUN 2:**

```text
REQ TTFT: 0.095, 0.261, 0.256, 0.257 sec
REQ total: 6.75 to 6.79 sec
WALL\_SEC: 6.8
AGGREGATE\_TOK\_PER\_SEC: 75.35
MEDIAN\_TTFT\_SEC: 0.256
MAX\_TTFT\_SEC: 0.261
```

**RUN 3:**

```text
REQ TTFT: 0.062, 0.065, 0.062, 0.059 sec
REQ total: all 6.81 sec
WALL\_SEC: 6.81
AGGREGATE\_TOK\_PER\_SEC: 75.13
MEDIAN\_TTFT\_SEC: 0.062
MAX\_TTFT\_SEC: 0.065
```

### 43.3 Three-run summary and GPU after

|Run|Wall|Aggregate|Median TTFT|
|-|-:|-:|-:|
|Run 1 summary, previously supplied in Section 19|**6.97 sec**|**73.47 tok/sec**|**0.32 sec**|
|Run 2|**6.80 sec**|**75.35 tok/sec**|**0.256 sec**|
|Run 3|**6.81 sec**|**75.13 tok/sec**|**0.062 sec**|
|Three-run median|**6.81 sec**|**75.13 tok/sec**|Run medians: **0.32 / 0.256 / 0.062 sec**|

```text
GPU\_AFTER: 【entity-Tesla¦canonical\_name=Tesla】 T4, 82 C, 67.20 W, 70.00 W limit, 1215 MHz, 1590 MHz max, 94 % util, 5487 MiB
```

Run 1's individual request values are not repeated in this log; only its summary is supplied here, with the earlier raw run retained in Section 19. No per-request decode rates or total-token field is supplied for these repeat runs.

### 43.4 Interpretation recorded in the log

* Aggregate throughput stayed approximately stable in the **73–75 tok/sec** range.
* TTFT decreased on the repeats as the slot cache became warm.
* For these short prompts, cache warmth had little effect on aggregate throughput.

These are interpretations of three runs, not proof that every future repeat will have the same TTFT.

### 43.5 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* Ollama's 4-request concurrency aggregate median was **75.13 tok/sec** across three runs.

**Claim not allowed yet:**

* TTFT will always be **0.062 sec**; that is the warm-cache Run 3 value.

### 43.6 Evidence limitations

* Run 2 supplies a total-time range; Run 3 supplies a common total of **6.81 sec**. Individual values are not invented.
* Three runs are supplied, but they are not a real diverse workload or a quality comparison.
* The earlier Run 1 summary and the new Runs 2–3 use the same counting-prompt setup as stated here; the comparison table's separate **256-output** single-prompt series is not merged with this **128-output** repeat.

### 43.7 Pending items (source Section 40; earlier supplied log)

* Ollama short-prompt 8-request concurrency repeat — **Supplied in Sections 44.2–44.4** as three runs, with aggregate median **74.99 tok/sec**.
* vLLM short-prompt 4- and 8-request concurrency repeats — **Supplied in Sections 46.2–46.3** as three runs, with aggregate medians **146.71/271.04 tok/sec**.
* vLLM real workload (code, RAG QA, summary, reasoning) — **Supplied in Section 47**; same workload on Ollama — **Pending**; the latest source Section 44 list also includes reasoning for vLLM and separately lists the same workload for Ollama in Section 46.7.
* Quality check — **Source-reported summary supplied in Section 63** (both RAG answers wrong); detailed side-by-side answers/comparison — **Pending**; see Section 46.7.
* Runner script/result saving — **Supplied in part**: script description in Section 49; Ollama quick-mode execution/source-reported JSON save in Sections 51 and 53; vLLM switch/run in Section 57 and JSON-verified metrics in Section 59 (same result file); final file inventory/check in Section 63 (source-reported). Detailed raw runner validation and repository inclusion checklist — **Pending**; see Section 46.7.
* README with final table/verdict/caveats — **Supplied as source-reported creation/content statements in Sections 61 and 63**; the draft table remains in Section 42, and the raw cross-workload evidence remains pending.

Carried forward from earlier pending lists:

* Final Ollama-vs-vLLM verdict — **Supplied as a source-reported one-line conclusion in Section 63**; the draft table remains in Section 42.
* Remaining concurrency repeats/medians for runs not explicitly supplied — **Pending**; the short-prompt repeats above are now supplied, while the vLLM 16-request repeat and other unsupplied repeats remain in Section 46.7.
* Cache-OFF long-prompt 4-request concurrency repeat/raw log — **Pending**; quoted comparison values are not independently reconstructed; see Section 46.7.
* vLLM new-text cache-miss confirmation and cache eviction test — **Pending**; see Section 46.7.
* 32-request or cap-increase saturation testing — **Pending**; see Section 46.7, including the optional version 2 label.
* Prefill slow-down reason test — **Pending**; see Section 46.7.
* Final cross-workload benchmark — **Pending**; see Section 46.7.
* Q4-vs-Q8 quantization comparison — **Pending**; see Section 46.7, including the optional version 2 label.

Supplied status notes:

* Ollama warm long-prompt 4-request concurrency repeat — **Supplied in Section 41.2** as one warm run.
* Draft Ollama-vs-vLLM comparison table and verdict — **Supplied in Section 42**, not final.
* Ollama short-prompt 4-request repeat — **Supplied in Section 43.3** as three runs, with aggregate median **75.13 tok/sec**.
* Ollama short-prompt 8-request repeat — **Supplied in Section 44.4** as three runs, with aggregate median **74.99 tok/sec**.
* vLLM cache-OFF restart — **Supplied in Section 45.2** as one restart observation at **135.0 sec**.
* vLLM short-prompt 4- and 8-request repeats — **Supplied in Section 46.3** as three runs, with aggregate medians **146.71/271.04 tok/sec**.
* Ollama return, sequential long-prompt tests, and cold-cache long-prompt concurrency — **Supplied in Sections 38–40**.

**Status update:** This is the earlier source Section 40 pending list, retained as a historical list; the new source Section 40 result log is separately retained in Section 44. The latest consolidated pending list is **Section 46.7**. The earlier source Section 37 pending list in Section 40.7, source Section 39 pending list in Section 42.7, source Section 41 pending/progress logs in Sections 44.8–44.9, and source Section 43 pending list in Section 45.5 are also retained as historical lists.



## 44\. Ollama Short Prompt 8 Concurrency Repeat (source Section 40; result log)

This is a later source log numbered **Section 40**. It is distinct from report Section 40 (the Ollama long-prompt 4-request cold-cache concurrency log) and from the earlier source Section 40 pending list retained in report Section 43.7. The two later logs also numbered **Section 41** are kept separately as the pending list and the progress check in Sections 44.8–44.9.

### 44.1 Settings and GPU before

* **8 requests at once**, counting prompt, `num\_predict 128`, Ollama parallel slots **4**.

```text
GPU\_BEFORE: Tesla T4, 75 C, 31.59 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 5487 MiB
```

### 44.2 RUN 2 raw results

* **Pehli wave / first wave:** TTFT **0.083–0.168 sec**, total **6.70–6.75 sec**.
* **Dusri wave / second wave:** TTFT **6.777–6.820 sec**, total **13.45–13.49 sec**.
* `WALL\_SEC: 13.5`
* `AGGREGATE\_TOK\_PER\_SEC: 75.86`
* `MEDIAN\_TTFT\_SEC: 3.473`
* `MAX\_TTFT\_SEC: 6.82`

### 44.3 RUN 3 raw results

* **Pehli wave / first wave:** TTFT **0.045–0.089 sec**, total **6.93–7.00 sec**.
* **Dusri wave / second wave:** TTFT **6.988–7.086 sec**, total **13.72–13.83 sec**.
* `WALL\_SEC: 13.83`
* `AGGREGATE\_TOK\_PER\_SEC: 74.04`
* `MEDIAN\_TTFT\_SEC: 3.538`
* `MAX\_TTFT\_SEC: 7.086`

### 44.4 Three-run summary and GPU after

|Run|Wall|Aggregate|Median TTFT|
|-|-:|-:|-:|
|Run 1, previously supplied in Section 20|**13.65 sec**|**74.99 tok/sec**|**3.551 sec**|
|Run 2|**13.50 sec**|**75.86 tok/sec**|**3.473 sec**|
|Run 3|**13.83 sec**|**74.04 tok/sec**|**3.538 sec**|
|Three-run median|**13.65 sec**|**74.99 tok/sec**|**3.538 sec**|

Run 1's individual request values are not repeated in this log; the earlier raw run remains in Section 20. The summary values above are the supplied three-run values.

```text
GPU\_AFTER: Tesla T4, 79 C, 72.55 W, 70.00 W limit, 1230 MHz, 1590 MHz max, 91 % util, 5487 MiB
```

### 44.5 Interpretation recorded in the log

* The source observes **two clear waves**; with **4 slots**, the second wave waits.
* The source interprets an Ollama aggregate ceiling of approximately **75 tok/sec** in this setup.
* Going from **4 to 8 requests** did not increase aggregate throughput; TTFT worsened.
* The 4-request median aggregate was **75.13 tok/sec** (Section 43.3), while the 8-request median aggregate is **74.99 tok/sec** in this section.

These are source interpretations of the supplied runs, not a proven hard ceiling or a general scheduling rule.

### 44.6 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* Ollama's 8-request concurrency aggregate median was **74.99 tok/sec** across three runs.
* In this setup, an Ollama aggregate ceiling of approximately **75 tok/sec** was observed.

**Claim not allowed yet:**

* Every model and every GPU will have a ceiling of **75 tok/sec**.
* Increasing the slot count will not increase the ceiling; that requires a separate slot test.

### 44.7 Evidence limitations

* Run 1 is the earlier Section 20 summary; Runs 2–3 are the new raw results above. Individual values for Run 1 are not repeated here.
* The first- and second-wave values are ranges, not invented per-request rows. Because requests occur in two waves, the supplied median TTFT must not be interpreted as the latency of every request; maximum TTFT and the wave distribution remain necessary.
* No per-request decode rates or total-token field were supplied for these repeat runs; neither is inferred.
* The evidence is a counting-prompt, parallel-slots-4, Tesla T4 observation. It does not establish a real-workload result or a result for another model/GPU.

### 44.8 Pending items (source Section 41; earlier supplied log)

* vLLM cache OFF config par restart — **Supplied in Section 45.2** as one cache-OFF restart observation.
* vLLM short prompt 4 aur 8 concurrency repeat — **Supplied in Sections 46.2–46.3** as Runs 2–3 plus three-run summaries.
* Real diverse workload test — **Pending**; see the latest list in Section 46.7.
* Quality check — **Pending**; see Section 46.7.
* Runner script aur README — **Pending**; the runner/result-saving and README items are separately retained in Section 46.7.

**Status update:** This is the earlier source Section 41 pending list, retained as a historical list. The separate source Section 41 progress check is in Section 44.9. The latest consolidated pending list is **Section 46.7**.

### 44.9 Progress check (source Section 41)

This is a separate later log also numbered **Section 41**; it is not merged with the pending list in Section 44.8. The following is the source's progress statement, with report references updated:

**Ho gaya / completed according to the source:**

* Ollama single, long-prompt, cache, and partial-prefix observations — supplied in Sections 14–20 and 38–41.
* Ollama 4- and 8-request concurrency, **3–3 runs**, medians ready — 4-request summary in Section 43.3 and 8-request summary in Section 44.4.
* Ollama long-prompt 4-request concurrency, cold and warm cache — cold in Section 40.2 and warm in Section 41.2.
* vLLM single, long-prompt, cache ON and OFF, and partial-prefix observations — supplied in Sections 25–37; the cache-OFF restart in Section 45.2 is startup evidence, not a new request benchmark.
* vLLM 4, 8, and 16 concurrency, one run each — original runs in Sections 30.2, 31.2, and 32.2; 4- and 8-request repeats are now supplied in Section 46.3, while 16 remains a one-run observation.
* vLLM 8 different prompts — supplied in Section 33.2.
* vLLM long-prompt 4-request concurrency, cold and warm cache — this is the source's progress statement. The warm prefix-ON run is in Section 36.2, and cache-OFF comparison values are quoted in Sections 40.3 and 42.5; the raw cache-OFF long-prompt concurrency log is still pending in Section 46.7.
* Comparison table ka pehla draft, source Section 38 — retained as **report Section 42**; it remains a draft, not a final verdict.

**Bacha hai / earlier remaining items and their current status:**

* vLLM 4- and 8-request concurrency repeats for medians — **Supplied in Section 46.3**.
* Real diverse workload test, both engines — **Pending**; see Section 46.7.
* Quality check — **Pending**; see Section 46.7.
* Runner script that automatically runs tests and saves results — **Pending**; see Section 46.7.
* README with the final table and verdict — **Pending**; see Section 46.7.

**Optional, version 2 ke liye:**

* 32 concurrency — **Pending**, optional version 2.
* Ollama slot 8 — **Pending**, optional version 2.
* Q4 vs Q8 — **Pending**, optional version 2 and carried forward from earlier lists.
* Context length — **Pending**, optional version 2.
* Cache eviction — **Pending**, optional version 2 and carried forward from earlier lists; new-text cache-miss confirmation also remains pending.

This progress check is a source status statement, not independent proof that every listed item was validated. The latest consolidated pending list is **Section 46.7**.

## 45\. vLLM Restart with Cache OFF (source Section 42; result log)

This is a later source log numbered **Section 42**. It is distinct from report Section 42 (the Ollama-vs-vLLM draft comparison table). The pending list immediately following this restart is retained separately as source Section 43 in Section 45.5; the same-numbered vLLM short-prompt result log is retained in Section 46.

### 45.1 Settings and GPU before

* Ollama was stopped first; GPU memory was **3 MiB**.

```text
GPU\_BEFORE\_VLLM: Tesla T4, 76 C, 13.33 W, 300 MHz, 0 % util, 3 MiB
```

* Configuration: the earlier baseline config with `--disable-prefix-caching`.
* Remaining settings: AWQ, float16, `max-model-len 4096`, `gpu-memory-utilization 0.90`, `max-num-seqs 16`, and `max-num-batched-tokens 4096`.

### 45.2 Cache-OFF restart results and startup breakdown

```text
VLLM\_READY\_CACHE\_OFF
STARTUP\_SEC: 135.0
```

* Model loading used **5.28 GiB** memory and took **28.33 sec**.
* GPU KV cache size: **128,000 tokens**, maximum concurrency **31.25x**.
* Init engine took **50.86 sec**; compilation took **25.32 sec**.

```text
GPU\_AFTER\_VLLM\_START: Tesla T4, 70 C, 30.80 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12723 MiB
```

### 45.3 Startup summary and comparison

|Startup observation|Startup time|
|-|-:|
|First startup with download|**273.2 sec** (Section 25)|
|Restart with cache ON|**120.0 sec** (Section 34.2)|
|Restart with cache OFF|**135.0 sec** (this section)|

The source states that the no-download restart range observed so far is **120–135 sec**. This is the range of the supplied restart observations, not a guaranteed range for every restart.

### 45.4 Evidence limitations and claim limits

**Observed claim allowed:** one cache-OFF restart produced `VLLM\_READY\_CACHE\_OFF` with **STARTUP\_SEC 135.0**, together with the supplied startup breakdown and GPU readings.

**Claims not allowed yet:**

* vLLM will always restart in **135.0 sec**, or every no-download restart will always fall within **120–135 sec**.
* Startup time proves request throughput, cache performance, or a controlled causal ON/OFF comparison.
* The restart log supplies no per-request concurrency metrics; none are inferred.

### 45.5 Pending items (source Section 43; earlier supplied log)

* vLLM 4 aur 8 concurrency repeat, run 2 aur 3 — **Supplied in Sections 46.2–46.3**.
* Real diverse workload test, both engines — **Pending**; see Section 46.7.
* Quality check — **Pending**; see Section 46.7.
* Runner script aur result save karna — **Pending**; see Section 46.7.
* README me final table aur verdict — **Pending**; see Section 46.7.

**Status update:** This is the earlier source Section 43 pending list, retained as a historical list. The same-numbered source Section 43 result log is separately retained in Section 46. The latest consolidated pending list is **Section 46.7**.

## 46\. vLLM Short Prompt Concurrency Repeat (source Section 43; result log)

This is a later source log numbered **Section 43**. It is distinct from report Section 43 (the Ollama short-prompt 4-request repeat) and from the same-numbered source Section 43 pending list retained in Section 45.5. The following source Section 44 pending list is retained in Section 46.7.

### 46.1 Settings, warmup, and GPU before

* Counting prompt, **46 prompt tokens**, `max\_tokens 128`, prefix cache **OFF**.
* A warmup request was run but was **not counted**:

```text
WARMUP\_NOT\_COUNTED TTFT 0.131 sec, TOTAL 3.25 sec
```

```text
GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 73 C, 31.09 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12723 MiB
```

### 46.2 CONC 4 and CONC 8 RUN 2 and RUN 3 raw results

|Run|Wall|Aggregate|Median TTFT|Median total|
|-|-:|-:|-:|-:|
|CONC 4 RUN 2|**3.52 sec**|**145.61 tok/sec**|**0.305 sec**|**3.50 sec**|
|CONC 4 RUN 3|**3.42 sec**|**149.65 tok/sec**|**0.186 sec**|**3.42 sec**|
|CONC 8 RUN 2|**3.73 sec**|**274.58 tok/sec**|**0.312 sec**|**3.72 sec**|
|CONC 8 RUN 3|**3.78 sec**|**271.04 tok/sec**|**0.312 sec**|**3.77 sec**|

### 46.3 Three-run summary and GPU after

Run 1 values are the earlier results in Sections 30.2 and 31.2; Runs 2–3 and the three-run summaries are supplied here.

|Concurrency|Metric|Run 1|Run 2|Run 3|Median|
|-|-|-:|-:|-:|-:|
|4|Wall|**3.49 sec**|**3.52 sec**|**3.42 sec**|**3.49 sec**|
|4|Aggregate|**146.71 tok/sec**|**145.61 tok/sec**|**149.65 tok/sec**|**146.71 tok/sec**|
|4|Median TTFT|**0.193 sec**|**0.305 sec**|**0.186 sec**|**0.193 sec**|
|8|Wall|**3.91 sec**|**3.73 sec**|**3.78 sec**|**3.78 sec**|
|8|Aggregate|**262.21 tok/sec**|**274.58 tok/sec**|**271.04 tok/sec**|**271.04 tok/sec**|
|8|Median TTFT|**0.501 sec**|**0.312 sec**|**0.312 sec**|**0.312 sec**|

```text
GPU\_AFTER: 【entity-Tesla¦canonical\_name=Tesla】 T4, 80 C, 43.74 W, 70.00 W limit, 1335 MHz, 1590 MHz max, 100 % util, 12765 MiB
```

### 46.4 Comparison with Ollama three-run medians

|Comparison|Ollama median|vLLM median|Source comparison|
|-|-:|-:|-:|
|4-request aggregate|**75.13 tok/sec**|**146.71 tok/sec**|approximately **1.95×**|
|8-request aggregate|**74.99 tok/sec**|**271.04 tok/sec**|approximately **3.6×**|
|8-request wall|**13.65 sec**|**3.78 sec**|supplied comparison|
|8-request median TTFT|**3.538 sec**|**0.312 sec**|supplied comparison|

These are three-run median comparisons for the stated counting workload and setup, not universal speed ratios.

### 46.5 Claim allowed and claim not allowed yet

**Claim allowed by the supplied log:**

* Across three runs, vLLM's 4-request concurrency aggregate median was **146.71 tok/sec**.
* Across three runs, vLLM's 8-request concurrency aggregate median was **271.04 tok/sec**.
* In this setup, 8-request concurrency showed vLLM aggregate throughput approximately **3.6×** Ollama's observed median.

**Claim not allowed yet:**

* The same result will hold exactly on a real workload.
* The same result will hold on every GPU and every model.

### 46.6 Evidence limitations

* The warmup request is kept separate and was not counted in the benchmark runs.
* Run 1 summaries come from Sections 30.2 and 31.2; this log supplies Runs 2–3 and the three-run summaries, not new individual request rows for Run 1.
* No individual request TTFT/TOTAL rows, completion-token counts, HTTP statuses, `ANSWER\_START`, or per-request decode rates were supplied in this repeat log; none are inferred.
* The log states the counting prompt, **46 prompt tokens**, `max\_tokens 128`, and prefix cache **OFF**; it does not restate temperature or seed, so those are not silently assumed to be identical to earlier runs.
* Three runs are counting-workload, Tesla T4 observations. They are not a real diverse workload test or an answer-quality comparison, and the cache-OFF arm remains separate from cache-ON evidence.
* vLLM 4- and 8-request repeats are now supplied; the 16-request concurrency result remains a one-run observation with its repeat pending in Section 46.7.

### 46.7 Pending items (source Section 44; latest supplied log)

**Latest source Section 44 items:**

* Real diverse workload test on vLLM — code, RAG QA, summary, reasoning — **Pending**.
* The same real workload on Ollama — **Pending**.
* Quality check, with both answers side by side — **Pending**.
* Runner script and result saving — **Pending**.
* README with the final table and verdict — **Pending**.

**Carried forward from earlier pending lists:**

* Final Ollama-vs-vLLM comparison verdict — **Pending**; the first draft table is supplied in Section 42.
* Remaining concurrency repeats/medians — **Pending**, specifically the vLLM 16-request repeat and any other repeats not explicitly supplied. Ollama 4/8-request and vLLM 4/8-request short-prompt repeats are now supplied in Sections 43.3, 44.4, and 46.3.
* Cache-OFF long-prompt 4-request concurrency repeat/raw log — **Pending**; quoted comparison values are not independently reconstructed.
* vLLM new-text cache-miss confirmation — **Pending**.
* Prefill slow-down reason test — **Pending**.
* Final cross-workload benchmark — **Pending**.
* Repeated or other-configuration vLLM restart timing beyond the supplied ON/OFF observations — **Pending**.

**Optional, version 2 items, also carried forward where previously listed:**

* 32 concurrency / 32-request or cap-increase saturation testing — **Pending**, optional version 2.
* Ollama slot 8 — **Pending**, optional version 2.
* Q4 vs Q8 quantization comparison — **Pending**, optional version 2.
* Context-length testing — **Pending**, optional version 2.
* Cache eviction test — **Pending**, optional version 2 and carried forward from earlier lists.

**Supplied status notes:**

* Ollama short-prompt 8-request repeat — **Supplied in Sections 44.2–44.4** as three runs, with aggregate median **74.99 tok/sec**.
* vLLM cache-OFF restart — **Supplied in Section 45.2** as one restart observation at **135.0 sec**.
* vLLM short-prompt 4- and 8-request repeats — **Supplied in Sections 46.2–46.3** as three runs, with aggregate medians **146.71** and **271.04 tok/sec**.
* Ollama short-prompt 4-request repeat — **Supplied in Section 43.3**, with aggregate median **75.13 tok/sec**.
* Earlier source Section 40 pending list in Section 43.7, source Section 41 pending/progress logs in Sections 44.8–44.9, and source Section 43 pending list in Section 45.5 are retained as historical lists.

**Status update:** This Section 46.7 is the latest consolidated pending list. It supersedes the earlier **Section 43.7** list; the newly supplied Ollama 8-request repeat, vLLM cache-OFF restart, and vLLM 4/8-request repeats are not left pending.



**Current status after the new source Sections 44–48 batch (later status is consolidated in the Sections 48–51 overlay below):**

* The vLLM real workload is **Supplied in Section 47**; the detailed same workload on Ollama remains **Pending**.
* Ollama quick-mode execution and source-reported JSON save are **Supplied in Sections 51 and 53** (the second is an exact duplicate, not another run).
* The later vLLM quick-mode run is **Supplied in Sections 57 and 59** as one result file/run, not independent repeats or a three-run median.
* README creation/final file check and the one-line final verdict are **Supplied as source-reported statements in Sections 61 and 63**; Section 42 remains the earlier draft comparison.
* Detailed side-by-side quality comparison, detailed raw runner validation, the repository inclusion checklist, and final cross-workload raw benchmark evidence remain **Pending**.
* Duplicate source copies remain separately retained in Sections 53–54 and are not independent runs or additional pending items.

## 47\. Real Workload Test — vLLM (source Section 44; result log)

This is the later source Section 44 real-workload log. It is distinct from report Section 44 (the earlier Ollama short-prompt 8-request repeat) and from the earlier source Section 44 pending list retained in Section 46.7.

### 47.1 Supplied real-workload log

Settings: 4 alag kaam, ek ek karke, temperature 0, seed 42, max\_tokens 220, prefix cache OFF

GPU\_BEFORE: Tesla T4, 76 C, 31.77 W, 70.00 W limit, 585 MHz, 1590 MHz max, 0 % util, 12765 MiB

CODE:

* Prompt: merge\_intervals function, do example, explanation 50 words se kam
* TTFT 0.148 sec, TOTAL 4.28 sec, prompt\_tokens 60, completion\_tokens 166
* Decode client 40.2 tok/sec
* Quality: function sahi, dono example output sahi
* Kami: khaali list par crash hoga, ye manga nahi tha

RAG\_QA:

* Context: hardware return 15 din ke andar, unused aur original packaging me
* Sawaal: hardware 20 din pehle kharida, khola nahi, return ho sakta hai?
* Sahi jawab: No, 20 din 15 din se zyada hai
* Model ka jawab: Yes, galat
* TTFT 0.146 sec, TOTAL 0.97 sec, prompt\_tokens 125, completion\_tokens 34
* Decode client 41.31 tok/sec
* Quality: FAIL, context ki date wali shart miss kar di

SUMMARY:

* Prompt: diye gaye paragraph ki exactly 3 bullet summary
* TTFT 0.17 sec, TOTAL 1.66 sec, prompt\_tokens 164, completion\_tokens 60
* Decode client 40.36 tok/sec
* Quality: 3 bullet aaye, lekin prefix caching wala point gayab hai
* Quality: PARTIAL

REASONING:

* Prompt: 17 notebooks, 45 rupees each, 1000 rupee note, change 50 aur 10 ke notes me
* TTFT 0.122 sec, TOTAL 5.66 sec, prompt\_tokens 108, completion\_tokens 220
* Decode client 39.74 tok/sec
* Hisaab sahi: total 765 rupees, change 235 rupees
* Jawab 220 token limit par kat gaya, final notes ka count nahi aaya
* Quality: INCOMPLETE, jawab zyada lamba aur LaTeX bhara tha

GPU\_AFTER: Tesla T4, 82 C, 67.06 W, 70.00 W limit, 1245 MHz, 1590 MHz max, 90 % util, 12765 MiB

Interpretation:

* Real kaam par decode 39.74 to 41.31 tok/sec raha, counting wale number ke aas paas
* TTFT 0.122 to 0.17 sec raha
* Quality perfect nahi hai, RAG date wali shart miss hui
* Speed aur quality alag cheezein hain, dono report karni hain

Claim allowed:

* 4 real prompts par vLLM decode lagbhag 40 tok/sec observed hua
* RAG\_QA ka jawab galat observed hua

Claim not allowed yet:

* Model har RAG sawaal ka sahi jawab deta hai
* Ollama quality me better ya worse hai, test baki hai

## 48\. Pending Items — Version 1 (source Section 45; earlier supplied log)

This is the source Section 45 pending list. Its original entries are retained below; the current status is updated after the list.

### 48.1 Pending list (source Section 45)

* Wahi real workload Ollama par, engine switch ke saath
* Quality side by side comparison
* Runner script aur result save karna
* README me final table aur verdict



**Current status:** The vLLM real workload is **Supplied in Section 47**. The detailed same real workload on Ollama and detailed side-by-side quality comparison remain **Pending**. Runner/result saving is **Supplied in part**: script description in Section 49, Ollama quick-mode execution/source-reported JSON save in Sections 51 and 53, and the vLLM switch/run plus JSON-verified metrics in Sections 57 and 59 (the same result file). README creation/final file check and the one-line final verdict are **Supplied as source-reported statements in Sections 61 and 63**. Detailed raw runner validation and the repository inclusion checklist remain **Pending**.

## 49\. Runner Script — bench.py (source Section 46; script description)

This is the source Section 46 runner-script description, not an independent benchmark result. The script name and Colab links are preserved as supplied.

### 49.1 Runner-script description (source Section 46)

* [bench.py](http://bench.py) file Colab me ban gayi, Writing [bench.py](http://bench.py) output aaya
* Script dono engine support karti hai: ollama aur vllm
* Tests: warmup not counted, single short 256 tokens, single long 128 tokens, concurrency 4 aur 8
* Har test repeat hota hai aur median nikala jata hai
* Result JSON file me save hota hai, settings aur GPU before/after ke saath
* Quick mode: repeats 1, sirf concurrency 4
* Quick mode sirf script test ke liye hai, final claim ke liye nahi
* Long prompt ka cache state server history par depend karta hai, script me ye likha hai

## 50\. Pending Items — Version 1 (source Section 47; earlier supplied log)

This is the earlier source Section 47 pending list, distinct from the two source Section 47 quick-test logs in Sections 51 and 53.

### 50.1 Pending list (source Section 47; earlier log)

* [bench.py](http://bench.py) ko Ollama par quick mode me test karna
* Result JSON save hona confirm karna
* README me final table, verdict aur caveats



**Current status:** Ollama quick-mode testing is **Supplied in Sections 51 and 53** (the second is an exact duplicate, not another run), and the source-reported JSON save is recorded there (not independently verified). The vLLM quick-mode run is **Supplied in Sections 57 and 59**; README creation/final file check is **Supplied as source-reported statements in Sections 61 and 63**. Detailed raw runner validation and the repository inclusion checklist remain **Pending**.

## 51\. bench.py Quick Test — Ollama (source Section 47; first supplied copy)

This is the first supplied copy of the source Section 47 Ollama quick-test log. The identical second copy is retained in Section 53; neither copy is treated as an independent repeat.

### 51.1 Supplied quick-test log (first copy)

Command: python [bench.py](http://bench.py) --engine ollama --quick

Warmup, not counted: TTFT 0.118 sec, total 3.97 sec

Single short prompt, 256 tokens, 1 run:

* TTFT 0.039 sec, total 8.0 sec
* prompt\_tokens 46, completion\_tokens 256
* Decode client 32.15 tok/sec
* Answer start sahi: 1,2,3,... counting

Single long prompt, 128 tokens, 1 run:

* TTFT 1.672 sec, total 5.7 sec
* prompt\_tokens 1853, completion\_tokens 128
* Decode client 31.76 tok/sec
* TTFT purane cold 1.694 sec ke paas hai, cache hit nahi hua lagta hai
* Lekin script cache state ki guarantee nahi deti

Concurrency 4, 128 tokens each, 1 run:

* Wall 6.95 sec, aggregate 73.67 tok/sec
* Purana median wall 6.81 sec, aggregate 75.13 tok/sec tha, number paas hai

Result save hua:

* Saved: results\_ollama\_1798300263.json
* File size 3.1K

Interpretation:

* Script Ollama par chalti hai aur JSON save karti hai
* Script decode client side se ginti hai, total minus TTFT
* Purana single decode server eval\_duration se tha, isliye 34.51 aur 32.15 ko mix nahi karna
* Quick mode 1 run hai, final claim ke liye nahi hai

Claim allowed:

* [bench.py](http://bench.py) Ollama par quick mode me chali aur result JSON save hua

Claim not allowed yet:

* Script vLLM par bhi chalti hai, test baki hai

## 52\. Pending Items — Version 1 (source Section 48; first supplied copy)

This is the first supplied copy of the source Section 48 pending list. The identical second copy is retained in Section 54.

### 52.1 Pending list (source Section 48; first copy)

* [bench.py](http://bench.py) ko vLLM par quick mode me test karna, engine switch ke saath
* README me final table, verdict aur caveats



**Current status:** The vLLM quick-mode run is **Supplied in Sections 57 and 59** as one quick run, and README creation/final file check is **Supplied as source-reported statements in Sections 61 and 63**. The identical second pending copy is retained in Section 54 as historical source text, not an additional test or independent evidence.

## 53\. bench.py Quick Test — Ollama, Duplicate Supplied Copy (source Section 47; second supplied copy)

This is the second supplied copy of the source Section 47 Ollama quick-test log, retained separately because the source repeated the same heading and content. It is an exact duplicate of Section 51, not a new run or independent evidence.

### 53.1 Duplicate supplied quick-test log (second copy)

Command: python [bench.py](http://bench.py) --engine ollama --quick

Warmup, not counted: TTFT 0.118 sec, total 3.97 sec

Single short prompt, 256 tokens, 1 run:

* TTFT 0.039 sec, total 8.0 sec
* prompt\_tokens 46, completion\_tokens 256
* Decode client 32.15 tok/sec
* Answer start sahi: 1,2,3,... counting

Single long prompt, 128 tokens, 1 run:

* TTFT 1.672 sec, total 5.7 sec
* prompt\_tokens 1853, completion\_tokens 128
* Decode client 31.76 tok/sec
* TTFT purane cold 1.694 sec ke paas hai, cache hit nahi hua lagta hai
* Lekin script cache state ki guarantee nahi deti

Concurrency 4, 128 tokens each, 1 run:

* Wall 6.95 sec, aggregate 73.67 tok/sec
* Purana median wall 6.81 sec, aggregate 75.13 tok/sec tha, number paas hai

Result save hua:

* Saved: results\_ollama\_1798300263.json
* File size 3.1K

Interpretation:

* Script Ollama par chalti hai aur JSON save karti hai
* Script decode client side se ginti hai, total minus TTFT
* Purana single decode server eval\_duration se tha, isliye 34.51 aur 32.15 ko mix nahi karna
* Quick mode 1 run hai, final claim ke liye nahi hai

Claim allowed:

* [bench.py](http://bench.py) Ollama par quick mode me chali aur result JSON save hua

Claim not allowed yet:

* Script vLLM par bhi chalti hai, test baki hai

## 54\. Pending Items — Version 1, Duplicate Supplied Copy (source Section 48; second supplied copy)

This is the second supplied copy of the source Section 48 pending list, retained separately because the source repeated the list. It is an exact duplicate of Section 52 after trimming trailing whitespace, not an additional pending item.

### 54.1 Duplicate pending list (source Section 48; second copy)

* [bench.py](http://bench.py) ko vLLM par quick mode me test karna, engine switch ke saath
* README me final table, verdict aur caveats



**Current status:** Same as Section 52: the vLLM quick-mode run is **Supplied in Sections 57 and 59**, and README creation/final file check is **Supplied as source-reported statements in Sections 61 and 63**. This is an exact duplicate pending copy, retained as historical source text, not independent evidence.

**Current status after the new source Sections 48–51 batch (supersedes earlier pending entries where noted):**

* Real diverse workload test on vLLM — code, RAG QA, summary, reasoning — **Supplied in Section 47**. The detailed same real workload on Ollama — **Pending**; Section 63 reports both engines tested and both RAG answers wrong, but does not supply the detailed Ollama workload logs or metrics.
* Quality check — **Source-reported summary supplied in Section 63** (both RAG answers wrong). Detailed side-by-side answers/comparison — **Pending**.
* Runner script and result saving — **Supplied in part**: the script description is in Section 49; Ollama quick-mode execution plus source-reported JSON save are in Sections 51 and 53; the vLLM switch/run is in Section 57 and its JSON-verified metrics are in Section 59 (the same result file, not independent repeats); the final file inventory/check is in Section 63 (source-reported). Detailed raw runner validation and the repository inclusion checklist — **Pending**.
* vLLM quick-mode test with engine switch — **Supplied in Sections 57 and 59** as one quick run; it is not a three-run median.
* README with final table, verdict, and caveats — **Supplied as source-reported creation/content statements in Sections 61 and 63**; the README itself was not independently inspected.
* Final Ollama-vs-vLLM verdict — **Supplied as a source-reported one-line conclusion in Section 63**. Section 42 remains the earlier draft comparison; the final cross-workload raw benchmark evidence remains **Pending**.
* Files final list — **Source-reported final inventory/check supplied in Section 63**: [bench.py](http://bench.py) **8221 bytes**, [README.md](http://README.md) **7013 bytes**, `results\_ollama\_1798300263.json` **3137 bytes**, `results\_vllm\_1798300531.json` **3132 bytes**, README **161 lines**, bench.py **224 lines**, and no notes folder. Repository inclusion checklist — **Pending**.
* Restart timing — an additional vLLM restart of **125.1 sec** is supplied in Section 57, alongside the ON **120.0 sec** and OFF **135.0 sec** observations; further repeated/other-configuration timing — **Pending**.
* Carried forward: vLLM 16-request and other unsupplied repeats/medians, cache-OFF long-prompt repeat/raw log, new-text cache-miss confirmation, prefill-reason testing, final cross-workload raw benchmark evidence, detailed Ollama real-workload logs, detailed side-by-side quality comparison, and repository inclusion checklist remain **Pending**.
* Version 2 items remain deferred/pending: 32 concurrency/cap increase, Ollama slots 8, Q4-vs-Q8, long context, cache eviction, and open-loop load testing.
* The source Section 49 pending/JSON-verified entries and source Section 50/51 pending/result entries are retained as separate supplied stages/logs; the two vLLM quick-run entries refer to the same result file and are not independent repeats.

## 57\. vLLM Quick Test — Engine Switch (source Section 48; result log)

This is the later source Section 48 vLLM switch/quick-run log. It is distinct from report Section 48 (the source Section 45 pending list) and from the source Section 48 pending copies in report Sections 52 and 54. The same result file is JSON-verified in Section 59; Sections 57 and 59 are sequential stages of one supplied run, not independent repeats.

### 57.1 Supplied switch and quick-run log

STOPPING\_OLLAMA

GPU\_MEM\_USED\_AFTER\_OLLAMA\_STOP\_MIB: 3

VLLM\_CMD: vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --host 127.0.0.1 --port 8000 --served-model-name serveverdict-qwen-awq --quantization awq --dtype float16 --max-model-len 4096 --gpu-memory-utilization 0.90 --max-num-seqs 16 --max-num-batched-tokens 4096 --disable-prefix-caching --no-enforce-eager

VLLM\_READY

VLLM\_START\_SEC: 125.1

RUNNING\_BENCH\_VLLM\_QUICK

RESULT\_FILE: results\_vllm\_1798300531.json

Interpretation:

* vLLM restart 125.1 sec laga, purane 120.0 aur 135.0 sec ke beech me hai
* Result JSON file ban gayi, matlab script vLLM par chali
* Lekin script ke print output cell me nahi dikhe
* Number JSON khol ke confirm karna baki hai, guess nahi karna



**Current status:** The vLLM quick-mode run and engine switch are **Supplied in Sections 57 and 59** (the same result file, not independent repeats). The additional restart observation is **125.1 sec**. The JSON numbers are verified in Section 59 as source-reported; no print output or independent file inspection is supplied.

## 58\. Pending Items — Version 1 (source Section 49; earlier supplied log)

This is the earlier source Section 49 pending list, distinct from report Section 49 (the source Section 46 runner-script description) and from the JSON-verified source Section 49 log in Section 59.

### 58.1 Pending list (source Section 49; earlier log)

* results\_vllm JSON khol ke number confirm karna
* README me final table, verdict aur caveats



**Current status:** The vLLM JSON numbers are **Supplied in Section 59** as source-reported verification of the same result file. README creation and the final file check are supplied in Sections 61 and 63; the detailed Ollama real-workload logs, detailed side-by-side quality comparison, and repository checklist remain pending in Section 46.7.

## 59\. vLLM Quick Test — JSON Verified (source Section 49; result log)

This is the JSON-verified source Section 49 log for the same results\_vllm\_1798300531.json file first introduced in Section 57. It is distinct from report Section 49 (the runner-script description). It supplies one quick run, not a new three-run median.

### 59.1 Supplied JSON-verified quick-test log

FILE: results\_vllm\_1798300531.json

SIZE\_BYTES: 3132

ENGINE: vllm

MODEL: serveverdict-qwen-awq

SETTINGS: temperature 0, seed 42, context 4096, repeats 1, concurrency\_levels \[4], quick True

GPU\_BEFORE: 【entity-Tesla¦canonical\_name=Tesla】 T4, 75 C, 31.47 W, 70.00 W limit, 585 MHz, 0 % util, 12723 MiB, 15360 MiB

GPU\_AFTER: 【entity-Tesla¦canonical\_name=Tesla】 T4, 77 C, 37.46 W, 70.00 W limit, 1335 MHz, 100 % util, 12991 MiB, 15360 MiB

Single short, 256 tokens, 1 run:

* TTFT 0.054 sec, total 6.32 sec, prompt\_tokens 46, completion\_tokens 256
* Decode client 40.87 tok/sec, purana median 39.80 tok/sec tha

Single long, 128 tokens, 1 run, prefix cache OFF:

* TTFT 2.406 sec, total 5.85 sec, prompt\_tokens 1853, completion\_tokens 128
* Decode client 37.15 tok/sec, purana median TTFT 2.528 sec tha

Concurrency 4, 128 tokens each, 1 run:

* Wall 3.41 sec, aggregate 150.36 tok/sec, median TTFT 0.178 sec
* Purana median wall 3.49 sec, aggregate 146.71 tok/sec tha

Interpretation:

* [bench.py](http://bench.py) dono engine par chalti hai, Ollama aur vLLM
* Dono ke result JSON save hote hain, settings aur GPU snapshot ke saath
* Quick number purane median ke paas aaye, script sahi measure kar rahi hai
* Quick mode 1 run hai, final table purane 3 run median se hi banegi

Claim allowed:

* [bench.py](http://bench.py) Ollama aur vLLM dono par quick mode me chali aur JSON save hua



**Current status:** vLLM quick-mode execution and JSON save are **Supplied here** as source-reported evidence. The quick metrics are one-run smoke observations; they do not replace the earlier three-run medians or prove general scaling or quality.

## 60\. Pending Items — Version 1 (source Section 50; earlier supplied log)

This is the earlier source Section 50 pending list, distinct from report Section 50 (the earlier source Section 47 pending list) and from the README-created source Section 50 log in Section 61.

### 60.1 Pending list (source Section 50; earlier log)

* README banana, final table, verdict aur caveats ke saath
* Files ki final list check karna, [bench.py](http://bench.py), [README.md](http://README.md), results JSON, notes



**Current status:** README creation is **Supplied in Section 61**, and the final file inventory/check is **Supplied in Section 63** (both source-reported). The repository inclusion checklist is not separately supplied and remains pending in Section 46.7.

## 61\. README Created (source Section 50; result log)

This is the later source Section 50 README-creation log, distinct from report Section 50 (the earlier source Section 47 pending list). It describes the README in Colab; it is not an independently inspected README or a new benchmark run.

### 61.1 Supplied README-creation log

* [README.md](http://README.md) file Colab me ban gayi, Writing [README.md](http://README.md) output aaya
* README English me hai, repo dekhne wale ke liye
* Usme hai: verdict table, setup, single results, concurrency results
* Usme hai: long prompt cache results, startup aur memory, quality check
* Usme hai: kya prove nahi hota, reproduce commands, files list
* Final table purane 3 run median se hai
* Quick JSON ko smoke test likha hai, median ka source nahi
* Quantization fark saaf likha hai, GGUF Q4\_K\_M vs AWQ
* Concurrency cap fark saaf likha hai, Ollama 4 slots vs vLLM 16



**Current status:** README creation and its described contents are **Supplied as source-reported statements in this section**. The final file check is in Section 63; the quick JSON remains a smoke test, not a median source.

## 62\. Pending Items — Version 1 (source Section 51; earlier supplied log)

This is the earlier source Section 51 pending list, distinct from report Section 51 (the Ollama quick-test log) and from the Version 1 complete/final-file-check source Section 51 log in Section 63.

### 62.1 Pending list (source Section 51; earlier log)

* Files ki final list check karna
* Repo me kya kya jayega, uski checklist



**Current status:** The final file inventory/check is **Supplied in Section 63** as a source-reported statement. The repository inclusion checklist is not separately supplied and remains pending in Section 46.7.

## 63\. Version 1 Complete — Final File Check (source Section 51; result log)

This is the later source Section 51 completion/final-file-check log, distinct from report Section 51 (the Ollama quick-test log). Its file sizes, line counts, flags, test summary, and final verdict are source-reported; they are not independent verification of files or raw benchmark completeness.

### 63.1 Supplied completion and final-file-check log

[bench.py](http://bench.py) 8221 bytes

[README.md](http://README.md) 7013 bytes

results\_ollama\_1798300263.json 3137 bytes

results\_vllm\_1798300531.json 3132 bytes

README\_LINES: 161

BENCH\_LINES: 224

HAS\_VERDICT: True

HAS\_CAVEATS: True

HAS\_REPRODUCE: True

HAS\_QUANT\_CAVEAT: True

NOTES\_FOLDER\_EXISTS: False, Colab me notes folder nahi hai

Version 1 me kya kya hua:

* Ollama aur vLLM dono par Qwen2.5 7B, Tesla T4 par test hua
* Single, long prompt, cache, partial prefix, concurrency 4, 8, 16 test hue
* Har main number 3 run ke median se hai
* Real workload quality check hua, dono RAG me galat nikle
* [bench.py](http://bench.py) runner bana, dono engine par quick test pass hua
* Result JSON save hota hai, settings aur GPU snapshot ke saath
* README bana, verdict, table, caveats aur reproduce commands ke saath

Final verdict ek line me:

* Ek user, halka setup, jaldi start: Ollama
* Bahut user ek saath: vLLM, 8 concurrency par lagbhag 3.6 guna aggregate
* Quality me koi winner nahi

Version 2 ke liye park kiya gaya:

* 32 concurrency, Ollama slots 8, Q4 vs Q8
* Lamba context, cache eviction, open loop load test



**Current status:** Version 1 completion, the README/final file check, and the one-line final verdict are **Supplied as source-reported statements here**. Section 42 remains the earlier draft comparison; detailed raw logs for every claimed test and the repository checklist are not supplied. Version 2 items remain deferred/pending, including open-loop load testing.

## 64\. Completeness audit of the supplied excerpts

This audit covers the original Sections 2–13 excerpt, the additional Ollama Colab smoke log, and all subsequent supplied logs through the latest source Section 51 completion/final-file-check log, not unseen earlier chats. Rows labeled Section 2–13 refer to the original excerpt; later logs are listed under descriptive headings because source numbers repeat. The earlier eight-entry batch is retained in report Sections 47–54 in supplied order (44, 45, 46, 47, 47, 48, 47, 48), including both duplicate quick-test copies and both duplicate pending copies. The latest seven-entry source Sections 48–51 batch is retained in report Sections 57–63 in supplied order (48, 49, 49, 50, 50, 51, 51). Sections 57 and 59 describe the same vLLM quick run/result file, not independent repeats. Sections 44–46 remain the preserved earlier draft; their separate current-status overlays are not silently substituted for the source text.

Pending-list rows below preserve historical source lists; current-status notes and the latest overlay supersede entries that are now supplied. A historical row’s pending wording is source-list text, not a current status. The latest supplied evidence includes the vLLM real workload in Section 47, Ollama quick-mode execution plus source-reported JSON save in Sections 51 and 53, the vLLM switch/run in Section 57 and JSON-verified quick metrics in Section 59, README creation in Section 61, and the source-reported final file check and one-line verdict in Section 63. Current pending items are detailed Ollama real-workload logs, detailed side-by-side quality comparison, repository inclusion checklist, vLLM 16-request and other unsupplied repeats/medians, cache-OFF long-prompt repeat/raw log, new-text cache-miss confirmation, prefill-reason testing, final cross-workload raw benchmark evidence, and repeated/other-configuration restart timing beyond the supplied observations. Optional version 2 items remain deferred: 32 concurrency/cap increase, Ollama slot 8, Q4-vs-Q8, long context, cache eviction, and open-loop load testing. Earlier references to Section 43.7 identify the historical source Section 40 pending list; Section 40.7 identifies source Section 37, Section 42.7 identifies source Section 39, Section 44.8 identifies the source Section 41 pending list, Section 45.5 identifies the source Section 43 pending list, and Section 46.7 identifies the earlier source Section 44 pending list. The source Section 45 pending list is in Section 48, the earlier source Section 47 pending list is in Section 50, and the two source Section 48 pending copies are in Sections 52 and 54.

|Source section|Audit result|
|-|-|
|Section 2|Project origin, name, definition, analogy, real-measurement goal, and MCP status included.|
|Section 3|Both plugs, streaming/OpenAI compatibility, hosted/Ollama/vLLM support, stdio, and Streamable HTTP included.|
|Section 4|Ollama Q4/Q8 and Q4/Q5/Q8 plans, vLLM features, config generator, metrics parser, Colab GPU, and adapter design included.|
|Section 5|Full-plan scope, Colab/Ollama/vLLM/Python parts, verdict metrics, recommendations, confidence labels, and missing tech stack included.|
|Section 6|95 percent target, M/C/S/E/X levels, 2.1, 2.2, missing later sections, Brief v2.0 Part 1, NEXT, and compact mode included.|
|Section 7|B8/P0/B, 3K, 40 percent, both arms, workload paths, 4096, 128, 0.0, 42, null quality check, and prefix-cache lock included.|
|Section 8|26 Dec afternoon, Agent Direction rule, missing full text/final decision, and unconfirmed repository state included.|
|Section 9|vLLM 0.36.0, torch 2.14.0+cu130, CUDA True, Tesla T4, old vLLM 0.9.2, v0.37.0 warning, flags, and resource checks included.|
|Section 10|HTTP 200, TIME\_SEC 1.79, ANSWER 4, prompt 45, completion 2, total 47, and PASS included.|
|Section 11|Endpoint, PASS, ANSWER 4, 32 prompt tokens, 0.037, 2 output tokens, 0.034, approximate 59 tok/sec, 2 token sample, and missing fields included.|
|Section 12|128 tokens, HTTP 200, TIME\_SEC 3.45, 41 prompt tokens, 128 output tokens, 0.001, 3.354, 38.2 tok/sec, `1 \| 2 \| 3`, `36 \| 3`, PASS, warm run, exact cap, 0.095 sec, single run, and 4 more times included.|
|Section 13|Every listed missing item, pending repeat runs, and not-started final benchmark included.|
|Additional Ollama Colab log|Starting audit, Ollama 0.40.26, model pull, endpoint/settings, Runs 1–2, OLLAMA\_PS, GPU, interpretations, locks, allowed claims, and pending items included.|
|Additional streaming source Section 9|Endpoint, prompt, all settings, HTTP/TTFT/TOTAL/token results, complete ANSWER\_START sequence, OLLAMA\_PS, interpretations, allowed claims, and claim restrictions included.|
|Additional repeatability source Section 10|Same-prompt settings, all three runs, all TTFT/TOTAL/PROMPT\_EVAL/EVAL/decode values, reported medians, interpretations, allowed claims, and claim restrictions included.|
|Additional pending source Sections 10–11|Both pending lists included, including stability, long-prompt TTFT, concurrency, vLLM, and GPU temperature/power/clock checks.|
|Long-prompt source Section 11|Prompt construction (180 repetitions), settings, GPU\_BEFORE, HTTP/TTFT/TOTAL/token/prefill/decode results, complete ANSWER\_START 1–30, GPU\_AFTER, short-prompt comparison, interpretations, and claim limits included.|
|Long-prompt pending source Section 12|Concurrency **4 requests at once**, Q4 vs Q8 quantization, vLLM install/test, and Ollama-vs-vLLM same-workload comparison included.|
|Concurrency source Section 12|Barrier start, different-prompt note, default `OLLAMA\_NUM\_PARALLEL` unset, all four request rows, aggregate metrics, GPU\_BEFORE/GPU\_AFTER, serving order, interpretations, and claim limits included.|
|Concurrency pending source Section 13|`OLLAMA\_NUM\_PARALLEL=4` restart, same-4-request repeat, Q4 vs Q8, vLLM install/test, and Ollama-vs-vLLM comparison included; restart status is updated in Section 18.|
|Restart source Section 13|Configuration changes, cooling/restart sequence, GPU\_TEMP\_NOW/API/WARMUP fields, OLLAMA\_PS, GPU readings, comparisons, interpretations, and claim limits included.|
|Restart pending source Section 14|Parallel-config 4-request repeat, default-vs-parallel comparison, Q4 vs Q8, vLLM install/test, and Ollama-vs-vLLM comparison included; repeat/comparison status is updated in Section 19.|
|Parallel repeat source Section 14|Same prompts/model, only `OLLAMA\_NUM\_PARALLEL=4` change, all four request rows, aggregate metrics, GPU\_BEFORE/GPU\_AFTER, default-vs-parallel comparison, tradeoff, interpretations, and claim limits included.|
|Parallel repeat pending source Section 15|8-request test with slots full, Q4 vs Q8, vLLM install/test, and Ollama-vs-vLLM comparison included; 8-request status is updated in Section 20.|
|8-request source Section 15|Barrier start, different-prompt note, `OLLAMA\_NUM\_PARALLEL=4`, cooling, all eight request rows, aggregate metrics, GPU\_BEFORE/GPU\_AFTER, two-wave interpretation, median/distribution warning, and claim limits included.|
|Baseline source Section 16|Cold-start/warmup separation, short/long prompt TTFT, single-request decode, default/parallel 4/8 concurrency aggregates, and latency/throughput summary included.|
|Baseline pending source Section 17|Original pending list included: vLLM environment audit (supplied in Section 22), install/baseline with prefix cache OFF (supplied in Sections 23–24), vLLM 4- and 8-request concurrency, Ollama-vs-vLLM comparison, and Q4 vs Q8. Current status: vLLM 4-request concurrency is supplied in Section 30.2, 8-request concurrency in Section 31.2, 16-request concurrency in Section 32.2, and 8 different-counting-prompt concurrency in Section 33.2; current remaining tests are pending in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM audit source Section 17|Python/vLLM/Ollama paths, Torch/CUDA/GPU capability, disk/RAM, GPU driver/memory, OLLAMA\_PS, interpretations, and 0.36.0 version-pin decision included.|
|vLLM pending source Section 18|0.36.0 install, Torch recheck, stopping Ollama/freeing GPU, server start with prefix cache OFF, and same-workload baseline included; install/Torch-recheck status is updated in Section 23, stop/start status in Section 25, smoke/first-streaming status in Section 26, three-warm-repeat status in Section 27, three-run long-prompt status in Sections 28–29, and concurrency runs in Sections 30–33; final cross-workload benchmark, separate prefix-cache-ON test, long-prompt concurrency, repeats, and other remaining tests are pending in Section 37.7, with Ollama long-prompt repeat/concurrency and prefill-reason test carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM install source Section 18|Installed version/path, Torch before/after and CUDA, CUDA availability, GPU/Ollama-loaded state, help-flag behavior, and interpretations included.|
|vLLM install pending source Section 19|Serve-flag verification especially prefix caching, stopping Ollama/freeing GPU, server start with prefix cache OFF, and same-workload baseline included; flag-verification status is updated in Section 24, stop/start status in Section 25, smoke/first-streaming/repeat status in Sections 26–27 and three-run long-prompt status in Sections 28–29; vLLM 4-request, 8-request, 16-request, and 8 different-counting-prompt concurrency are supplied in Sections 30.2, 31.2, 32.2, and 33.2; other current remaining tests are pending in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM flags/baseline source Section 19|Verified prefix/quantization/context/GPU-memory/sequence/batched-token/dtype/eager flags and defaults, baseline model/settings/host/port/name, and fairness caveats included.|
|vLLM flags pending source Section 20 (earlier log)|Stopping Ollama/freeing GPU, server start/startup time, smoke test, single/long-prompt/4/8 concurrency same workload, and Ollama-vs-vLLM comparison included; stop/start status is updated in Section 25, smoke/first-streaming/repeat status in Sections 26–27 and three-run long-prompt status in Sections 28–29; vLLM 4-request, 8-request, 16-request, and 8 different-counting-prompt concurrency are supplied in Sections 30.2, 31.2, 32.2, and 33.2; other current remaining tests are pending in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM server-start source Section 20 (result log)|Ollama stop/cooling, GPU before/after readings, exact serve command, `VLLM\_READY`, `/v1/models` HTTP 200, startup **273.2 sec**, download **116.86 sec**, model/root/max-model-len, all startup/KV-cache fields, interpretations, and allowed/not-allowed claims included in Section 25.|
|vLLM server-start pending source Section 21 (earlier log)|Same-prompt smoke test, streaming TTFT/decode, **1853-token** long prompt, 4/8 concurrency with the same workload, and Ollama-vs-vLLM comparison table included; smoke runs and first streaming are updated in Section 26, three warm repeats in Section 27, and three long-prompt runs in Sections 28–29; vLLM 4-request, 8-request, 16-request, and 8 different-counting-prompt concurrency are supplied in Sections 30.2, 31.2, 32.2, and 33.2; final comparison and other remaining tests are pending in Section 37.7, with no-download restart, final cross-workload benchmark, separate prefix-cache-ON test, Ollama long-prompt repeat/concurrency, prefill-reason test, and Q4-vs-Q8 carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM smoke and first-streaming source Section 21 (result log)|Endpoint/model/prompt/temperature/seed/max\_tokens, both smoke runs with HTTP/times/answer/token counts, streaming settings and HTTP/TTFT/TOTAL/token/client-decode results, complete `ANSWER\_START` 1–43, GPU\_AFTER, first-run Ollama comparison, interpretations, and allowed/not-allowed claims included in Section 26.|
|vLLM smoke/streaming pending source Section 22 (earlier log)|Three-repeat streaming test with median, **1853-token** long prompt, 4/8 concurrency with the same workload, and Ollama-vs-vLLM comparison table included; three-repeat status is updated in Sections 27.2–27.3 and three long-prompt runs are supplied in Sections 28.2 and 29.2; vLLM 4-request, 8-request, 16-request, and 8 different-counting-prompt concurrency are supplied in Sections 30.2, 31.2, 32.2, and 33.2; final comparison and other remaining tests are pending in Section 37.7, with no-download restart, final cross-workload benchmark, separate prefix-cache-ON test, Ollama long-prompt repeat/concurrency, prefill-reason test, and Q4-vs-Q8 carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM three-warm-streaming-repeat source Section 22 (result log)|Same counting settings, prefix caching OFF, GPU\_BEFORE, all three runs with TTFT/TOTAL/token/client-decode values, all three medians, GPU\_AFTER, Ollama three-run comparison, reported approximately 15%/13% workload observations, interpretations, and allowed/not-allowed claims included in Section 27.|
|vLLM repeat pending source Section 23 (earlier log)|**1853-token** long prompt with same construction, 4/8 concurrency with the same workload, final Ollama-vs-vLLM comparison table, and separate prefix-cache-ON test included; the three long-prompt runs are supplied in Sections 28.2 and 29.2; vLLM 4-request, 8-request, 16-request, and 8 different-counting-prompt concurrency are supplied in Sections 30.2, 31.2, 32.2, and 33.2; final comparison and other remaining tests are pending in Section 37.7, with no-download restart, final cross-workload benchmark, Ollama long-prompt repeat/concurrency, prefill-reason test, and Q4-vs-Q8 carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM first-long-prompt source Section 23 (earlier log)|Prompt construction (180 repetitions plus counting instruction), settings and prefix caching OFF, GPU\_BEFORE with entity annotation, HTTP/TTFT/TOTAL/1853-token/prefill/128-token/decode results, complete `ANSWER\_START` 1–30, GPU\_AFTER, Ollama comparison, unconfirmed possible causes, and allowed/not-allowed claims included in Section 28; later runs 2 and 3 are in Section 29.|
|vLLM long-prompt pending source Section 24 (earlier log)|Two additional repeats of the same long prompt to check warmup versus actual speed, 4/8 concurrency with the same workload, final comparison table, and separate prefix-cache-ON test included; the two additional repeats are supplied in Section 29.2; vLLM 4-request, 8-request, 16-request, and 8 different-counting-prompt concurrency are supplied in Sections 30.2, 31.2, 32.2, and 33.2; final comparison and other remaining tests are pending in Section 37.7, with no-download restart, final cross-workload benchmark, Q4-vs-Q8, Ollama long-prompt repeat/concurrency, and prefill-reason test carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM long-prompt repeat source Section 24 (result log)|Same long prompt, temperature `0`, seed `42`, max\_tokens `128`, stream `true`, and prefix caching OFF; GPU\_BEFORE/GPU\_AFTER; RUN 2 and RUN 3 with TTFT/TOTAL/1853-token/approximate-prefill/128-token/client-decode values; three-run values and medians; Ollama single-run comparison; Hinglish interpretations and possible causes; allowed/not-allowed claims included in Section 29.|
|vLLM pending source Section 25 (earlier log)|vLLM 4 and 8 concurrency tests with the Ollama workload, Ollama-vs-vLLM comparison table, Ollama long-prompt repeat for fairness, separate vLLM prefix-cache-ON test, and later prefill-slow-reason test included; vLLM 4-request concurrency is supplied in Section 30.2, 8-request concurrency in Section 31.2, 16-request concurrency in Section 32.2, and 8 different-counting-prompt concurrency in Section 33.2; the other listed tests remain pending in Section 37.7; no-download restart, final cross-workload benchmark, and Q4-vs-Q8 carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM 4-request concurrency source Section 25 (result log)|Four identical counting prompts with `ThreadPoolExecutor max\_workers 4`, temperature `0`, seed `42`, max\_tokens `128`, stream `true`, prefix caching OFF, and `max-num-seqs` cap 16; GPU\_BEFORE/GPU\_AFTER; REQ 1–4 TTFT/TOTAL/46-token/128-token rows; wall **3.49 sec**, **512** completion tokens, aggregate **146.71 tok/sec**, median/max TTFT, and max total; Ollama default/parallel comparison; Hinglish interpretations, caveats, and allowed/not-allowed claims included in Section 30.|
|vLLM pending source Section 26 (earlier log)|vLLM 8 concurrency with the same workload, Ollama-vs-vLLM comparison table, concurrency repeat for the median, different-prompts concurrency test, Ollama long-prompt repeat for fairness, and separate vLLM prefix-cache-ON test included; vLLM 8-request concurrency is supplied in Section 31.2, 16-request concurrency in Section 32.2, and 8 different-counting-prompt concurrency in Section 33.2; long-prompt concurrency, repeats, final comparison, Ollama long-prompt repeat/concurrency, and cache-ON test remain pending in Section 37.7; prefill-reason test, no-download restart, final cross-workload benchmark, and Q4-vs-Q8 carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM 8-request concurrency source Section 26 (result log)|Eight identical counting prompts with `ThreadPoolExecutor max\_workers 8`, temperature `0`, seed `42`, max\_tokens `128`, stream `true`, prefix caching OFF, and `max-num-seqs` cap 16; GPU\_BEFORE/GPU\_AFTER; all eight REQ TTFT/TOTAL/46-token/128-token rows; wall **3.91 sec**, **1024** completion tokens, aggregate **262.21 tok/sec**, median/max TTFT, and max total; Ollama 8-request comparison and scaling summary; Hinglish interpretations, caveats, and allowed/not-allowed claims included in Section 31.|
|vLLM pending source Section 27 (earlier log)|vLLM 16 cap-limit concurrency test, final comparison table, concurrency repeats, different-prompts test, long-prompt concurrency, Ollama long-prompt repeat, and separate prefix-cache-ON test included; 16-request test is supplied in Section 32.2 and 8 different-counting-prompt test in Section 33.2; long-prompt concurrency, repeats, final comparison, Ollama long-prompt repeat/concurrency, and cache-ON test remain pending in Section 37.7. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM 16-request concurrency source Section 27 (result log)|Sixteen requests at the `max-num-seqs` cap 16 with the same counting settings and prefix caching OFF; GPU\_BEFORE/GPU\_AFTER with entity annotation; REQ 1 TTFT **0.222 sec**, REQ 2–16 TTFT **0.650–0.674 sec**, all totals **4.76–4.79 sec**, and **46/128 tokens** each; wall **4.8 sec**, **2048** completion tokens, aggregate **426.69 tok/sec**, median/max TTFT, and median/max total; scaling summary, interpretations, caveats, and claims included in Section 32.|
|vLLM pending source Section 28 (earlier log)|Eight different-prompt concurrency test, long-prompt concurrency, final comparison table, concurrency repeats, Ollama long-prompt repeat, separate prefix-cache-ON test, and 32/cap-increase saturation test included; 8 different-counting-prompt test is supplied in Section 33.2; other listed items remain pending in Section 37.7. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM 8-different-prompt concurrency source Section 28 (result log)|Eight distinct counting prompts with start numbers 1/101/201/301/401/501/601/701, temperature `0`, per-request seeds **43–50**, max\_tokens `128`, stream `true`, prefix caching OFF, and max-num-seqs not stated; GPU\_BEFORE/GPU\_AFTER; all eight raw TTFT/TOTAL/token/ANSWER\_START rows with abrupt endings preserved; wall **3.82 sec**, **1024** completion tokens, aggregate **268.25 tok/sec**, median/max TTFT, and median/max total; identical-prompt comparison, interpretations, evidence limits, and claims included in Section 33.|
|vLLM pending source Section 29 (earlier log)|Long-prompt 4/RAG concurrency, final comparison table, real diverse workload, Ollama long-prompt repeat and long-prompt concurrency, and separate prefix-cache-ON test included in Section 37.7; 32/cap-increase saturation testing, prefill-reason test, no-download restart, final cross-workload benchmark, and Q4-vs-Q8 carried forward. Current status (superseding the earlier pending entries): the no-download restarts are supplied for the prefix-cache-ON restart in Section 34.2 at 120.0 sec and the cache-OFF restart in Section 45.2 at 135.0 sec; prefix-cache-ON restart and long-prompt tests are supplied in Sections 34–37; current pending items are consolidated in Section 46.7; warm long-prompt repeat, draft comparison table, and Ollama short-prompt repeat are supplied in Sections 41–43; Ollama return, sequential long-prompt tests, and cold-cache concurrency are supplied in Sections 38–40.|
|vLLM prefix-cache-ON restart source Section 30 (result log)|Old server stopped with **3 MiB** GPU memory and GPU\_BEFORE\_RESTART **72 C / 13.83 W / 300 MHz / 0% / 3 MiB**; only `--disable-prefix-caching` changed to `--enable-prefix-caching`, with AWQ/float16/4096/0.90/16/4096 otherwise same; `VLLM\_READY\_PREFIX\_CACHE\_ON`, restart **120.0 sec**, model id and max\_model\_len, loading **5.28 GiB / 24.31 sec**, compile/warmup **24.22 sec**, init **49.31 sec**, KV **7.23 GiB / 128,000 tokens / 31.25x capacity / 2000 blocks / 6.84 GiB**, GPU\_AFTER\_RESTART, first-startup comparison, interpretations, and claim limits included in Section 34.|
|vLLM pending source Section 31 (earlier log)|Prefix-cache-ON long-prompt cold/cached pair, long-prompt 4 concurrency, Ollama long-prompt repeat/concurrency, comparison table, repeats, and real diverse workload included; the first two are supplied in Sections 35.2 and 36.2, while Ollama tests, table, repeats, and real diverse workload remain pending in Section 37.7. Current status: the warm Ollama long-prompt repeat is supplied in Section 41.2, the draft comparison table in Section 42, and the Ollama short-prompt 4-request repeat in Section 43.3; current pending items are in Section 46.7.|
|vLLM prefix-cache-ON long-prompt pair source Section 31 (result log)|Same **1853-token** prompt, max\_tokens `128`, temperature `0`, seed `42`, stream `true`, prefix caching ON, fresh restart/cold first run; GPU\_BEFORE/GPU\_AFTER; cold HTTP **200 / 2.587 / 6.09 / 1853 / 128 / 36.51**, cached HTTP **200 / 0.159 / 3.67 / 1853 / 128 / 36.44**; cache-OFF median comparison, approximately 16x TTFT observation, missing cached-tokens field, interpretations, and claims included in Section 35.|
|vLLM pending source Section 32 (earlier log)|Warm-cache long-prompt 4 concurrency, partial-prefix test, Ollama long-prompt repeat/concurrency, comparison table, repeats, and real diverse workload included; warm 4-request test is supplied in Section 36.2 and partial-prefix test in Section 37.2; new-text run is supplied but cache-miss confirmation is not; other items remain pending in Section 37.7. Current status: the warm Ollama long-prompt repeat is supplied in Section 41.2, the draft comparison table in Section 42, and the Ollama short-prompt 4-request repeat in Section 43.3; current pending items are in Section 46.7.|
|vLLM warm-cache long-prompt 4 concurrency source Section 32 (result log)|Four identical **1853-token** prompts, temperature `0`, seed `42`, max\_tokens `128`, stream `true`, prefix caching ON, cache already warm; GPU\_BEFORE/GPU\_AFTER; all four TTFT/TOTAL rows; wall **5.05 sec**, **512** completion tokens, aggregate **101.44 tok/sec**, median/max TTFT, and median/max total; quoted cache-OFF comparison values, interpretations, caveats, and claims included in Section 36.|
|vLLM pending source Section 33 (earlier log)|Partial-prefix test, new-text/cache-miss test, Ollama long-prompt repeat/concurrency, comparison table, repeats, and real diverse workload included; partial-prefix and new-text runs are supplied in Section 37.2, but cache-miss confirmation is not supplied; other items remain pending in Section 37.7. Current status: the warm Ollama long-prompt repeat is supplied in Section 41.2, the draft comparison table in Section 42, and the Ollama short-prompt 4-request repeat in Section 43.3; current pending items are in Section 46.7.|
|vLLM partial-prefix and new-text source Section 33 (result log)|max\_tokens `128`, temperature `0`, seed `42`, stream `true`, prefix caching ON; GPU\_BEFORE/GPU\_AFTER; partial-prefix HTTP **200 / 0.264 / 3.74 / 1855 / 128 / 36.78**, new text HTTP **200 / 2.476 / 6.02 / 1853 / 128 / 36.13**; trailing-comma ANSWER\_START strings preserved, comparisons, interpretations, and claim limits included in Section 37.|
|vLLM pending source Section 34 (earlier log)|Return from vLLM to Ollama parallel 4 slots, Ollama long-prompt cold/repeat/partial-prefix and 4-request concurrency, comparison table, repeats, and real diverse workload included in Section 37.7; cache eviction, 32/cap-increase saturation testing, prefill-reason test, final cross-workload benchmark, and Q4-vs-Q8 carried forward. Current status: the Ollama return is supplied in Section 38.2, sequential cold/repeat/partial-prefix runs in Section 39.2, and cold-cache 4-request concurrency in Section 40.2; the warm repeat is supplied in Section 41.2, the draft comparison table in Section 42, the Ollama short-prompt 4-request repeat in Section 43.3, and other current items are in Section 46.7.|
|Ollama restart source Section 34 (result log)|vLLM stopped with **3 MiB** GPU memory and GPU\_BEFORE\_OLLAMA **75 C / 17.29 W / 300 MHz / 0% / 3 MiB**; `OLLAMA\_NUM\_PARALLEL 4`, `OLLAMA\_KEEP\_ALIVE 30m`, `qwen2.5:7b-instruct-q4\_K\_M`, `num\_ctx 4096`; `OLLAMA\_READY`, start **10.0 sec**, warmup HTTP **200 / 21.37 sec / OK**, **34/2** tokens; OLLAMA\_PS size and size\_vram **5595316878 bytes**, GGUF/Qwen2/7.6B/Q4\_K\_M/4096/llamacpp; GPU\_AFTER\_OLLAMA\_START **78 C / 38.05 W / 600 MHz / 35% / 5465 MiB**; vLLM restart comparison, interpretations, and claims included in Section 38.|
|Ollama pending source Section 35 (earlier log)|Ollama cold/repeat/partial-prefix, 4-request concurrency, comparison table, repeats/medians, and real diverse workload included; sequential long-prompt runs are supplied in Section 39.2 and cold-cache concurrency in Section 40.2; warm repeat is supplied in Section 41.2, the draft comparison table in Section 42, the Ollama short-prompt 4-request repeat in Section 43.3, and other current items are in Section 46.7.|
|Ollama long-prompt cold/repeat/partial-prefix source Section 35 (result log)|Model/`num\_ctx 4096`/`num\_predict 128`/temperature `0`/seed `42`/stream `true`/`keep\_alive 30m`/parallel slots 4; sequential GPU\_BEFORE/GPU\_AFTER; all cold/repeat/partial-prefix HTTP, TTFT, TOTAL, PROMPT\_EVAL\_COUNT/SEC, PREFILL, EVAL\_COUNT/SEC, and DECODE fields; vLLM and earlier-Ollama comparisons, interpretations, and claims included in Section 39.|
|Ollama pending source Section 36 (earlier log)|New-text cold 4-request concurrency, warm-slot-cache repeat, comparison table, repeats/medians, and real diverse workload included; cold run is supplied in Section 40.2; warm repeat is supplied in Section 41.2, the draft comparison table in Section 42, the Ollama short-prompt 4-request repeat in Section 43.3, and other current items are in Section 46.7.|
|Ollama cold long-prompt 4 concurrency source Section 36 (result log)|Four new-text requests with **1853** prompt tokens each, temperature `0`, seed `42`, stream `true`, parallel slots 4; GPU\_BEFORE/GPU\_AFTER; all REQ TTFT/TOTAL/PROMPT\_EVAL\_COUNT/SEC/EVAL\_COUNT/SEC rows; wall **13.66 sec**, **512** tokens, aggregate **37.47 tok/sec**, median/max TTFT **4.905/7.003 sec**, median/max total **13.56/13.66 sec**; quoted vLLM cache-OFF comparison, interpretations, caveats, and claims included in Section 40.|
|Ollama pending source Section 37 (earlier log)|Warm-slot-cache 4-request repeat, Ollama-vs-vLLM comparison table, concurrency repeats/medians, and real diverse workload included in Section 40.7; carried-forward cache-OFF raw log, cache-miss/eviction testing, 32/cap-increase saturation testing, prefill-reason testing, final cross-workload benchmark, and Q4-vs-Q8 retained. Current status: the warm-slot-cache repeat is supplied in Section 41.2, the draft comparison table in Section 42, and the Ollama short-prompt 4-request repeat in Section 43.3; current pending items are in Section 46.7.|
|Ollama warm-slot-cache long-prompt 4 concurrency source Section 37 (result log)|Same test repeat as the cold-cache log, with all four slots previously seen the prompt; GPU\_BEFORE **76 C / 31.78 W / 585 MHz / 5487 MiB**; all REQ TTFT/TOTAL/PROMPT\_EVAL\_COUNT/SEC/EVAL\_COUNT/SEC rows; wall **7.38 sec**, **512** tokens, aggregate **69.35 tok/sec**, median/max TTFT **0.374/0.378 sec**, median/max total **7.37/7.38 sec**; GPU\_AFTER **80 C / 71.57 W / 1035 MHz / 96% / 5487 MiB**; cold/warm and vLLM warm comparisons, interpretations, and claims included in Section 41.|
|Ollama-vs-vLLM comparison table source Section 38 (comparison table/draft verdict)|Setup/fairness, Tesla T4 **15360 MiB**, Ollama Q4\_K\_M slots 4 versus vLLM AWQ 4-bit max-num-seqs 16; startup/memory/KV statements; single short/long/cached/partial-prefix comparisons; all short-prompt and long-prompt concurrency rows; draft verdict and mandatory quantization/slots/decode/run/workload/GPU/quality caveats included in Section 42. The verdict is explicitly not final.|
|Ollama pending source Section 39 (earlier log)|Short-prompt concurrency repeats for both engines/medians, real diverse workload (code/RAG QA/summary), side-by-side quality check, automatic JSON/CSV runner, and README comparison table/verdict included; Ollama 4-request repeat is supplied in Section 43.3, Ollama 8-request repeat in Section 44.4, and vLLM 4/8-request repeats in Section 46.3; other items remain in Section 46.7.|
|Ollama short-prompt 4 concurrency repeat source Section 39 (result log)|Four counting requests with **46 prompt tokens**, `num\_predict 128`, parallel slots 4; GPU\_BEFORE/GPU\_AFTER; RUN 2 TTFT **0.095/0.261/0.256/0.257**, total **6.75–6.79**, wall **6.8**, aggregate **75.35**; RUN 3 TTFT **0.062/0.065/0.062/0.059**, total **6.81**, wall **6.81**, aggregate **75.13**; three-run wall/aggregate medians **6.81/75.13**, run TTFT medians **0.32/0.256/0.062**, interpretations and claims included in Section 43.|
|Ollama pending source Section 40 (earlier log)|Ollama short-prompt 8-request repeat, vLLM short-prompt 4/8-request repeats, real diverse workload, quality check, runner script/README included in historical Section 43.7; Ollama 8-request repeat is supplied in Section 44.4 and vLLM 4/8-request repeats in Section 46.3; current pending items are in Section 46.7, with carried-forward final verdict, remaining repeats, cache-OFF raw log, cache-miss/eviction testing, saturation testing, prefill-reason testing, final cross-workload benchmark, and Q4-vs-Q8 retained.|
|Ollama short-prompt 8 concurrency repeat source Section 40 (result log)|Eight requests at once, counting prompt, `num\_predict 128`, parallel slots 4; GPU\_BEFORE **75 C / 31.59 W / 585 MHz / 5487 MiB**; RUN 2 first-wave TTFT **0.083–0.168**, total **6.70–6.75**, second-wave TTFT **6.777–6.820**, total **13.45–13.49**, wall **13.5**, aggregate **75.86**, median/max TTFT **3.473/6.82**; RUN 3 first-wave TTFT **0.045–0.089**, total **6.93–7.00**, second-wave TTFT **6.988–7.086**, total **13.72–13.83**, wall **13.83**, aggregate **74.04**, median/max TTFT **3.538/7.086**; GPU\_AFTER **79 C / 72.55 W / 1230 MHz / 91% / 5487 MiB**; three-run wall/aggregate/median-TTFT medians **13.65 sec / 74.99 tok/sec / 3.538 sec**, two-wave and approximately-75-tok/sec interpretations, allowed/not-allowed claims, and evidence limits included in Section 44.|
|Ollama pending source Section 41 (earlier log)|vLLM cache-OFF restart, vLLM short-prompt 4/8-request repeats, real diverse workload, quality check, and runner script/README included in Section 44.8; cache-OFF restart is supplied in Section 45.2 and vLLM repeats in Section 46.3; remaining items are in Section 46.7.|
|Ollama progress check source Section 41 (separate log)|Completed, remaining, and optional-version-2 status lists included separately in Section 44.9; the source progress statements are not independent validation, and the raw cache-OFF long-prompt concurrency log remains pending in Section 46.7.|
|vLLM cache-OFF restart source Section 42 (result log)|Ollama stopped with **3 MiB** GPU memory; GPU\_BEFORE **76 C / 13.33 W / 300 MHz / 3 MiB**; `--disable-prefix-caching`, AWQ/float16/4096/0.90/16/4096; `VLLM\_READY\_CACHE\_OFF`, startup **135.0 sec**, model loading **5.28 GiB / 28.33 sec**, KV **128,000 tokens / 31.25x**, init **50.86 sec**, compilation **25.32 sec**, GPU\_AFTER **70 C / 30.80 W / 585 MHz / 12723 MiB**; startup comparison **273.2/120.0/135.0 sec** and observed **120–135 sec** range, claim limits, and Section 45.5 pending list included in Section 45.|
|vLLM pending source Section 43 (earlier log)|vLLM 4/8-request repeat runs 2 and 3, real diverse workload on both engines, quality check, runner/result saving, and README final table/verdict included in Section 45.5; repeats are supplied in Section 46.3 and other items remain in Section 46.7.|
|vLLM short-prompt concurrency repeat source Section 43 (result log)|Counting prompt, **46 prompt tokens**, `max\_tokens 128`, prefix cache OFF; warmup not counted **TTFT 0.131 / TOTAL 3.25 sec**; GPU\_BEFORE **73 C / 31.09 W / 12723 MiB**; CONC 4 RUN 2 **3.52 sec / 145.61 tok/sec / 0.305 sec / 3.50 sec**, RUN 3 **3.42 / 149.65 / 0.186 / 3.42**, CONC 8 RUN 2 **3.73 / 274.58 / 0.312 / 3.72**, RUN 3 **3.78 / 271.04 / 0.312 / 3.77**; three-run summaries and GPU\_AFTER **80 C / 43.74 W / 1335 MHz / 100% / 12765 MiB**; Ollama comparisons **1.95× / 3.6×**, wall/TTFT comparisons, allowed/not-allowed claims, and evidence limits included in Section 46.|
|vLLM pending source Section 44 (earlier pending log)|Historical pending items are retained in Section 46.7. Current status: the vLLM real workload is supplied in Section 47; detailed Ollama real-workload logs and side-by-side quality comparison remain pending; the vLLM quick run, README/final file check, and source-reported verdict are supplied in Sections 57–63; remaining raw benchmark and repository-checklist items are pending.|
|Real workload vLLM source Section 44 (result log)|Four separate prompts with temperature `0`, seed `42`, `max\_tokens 220`, prefix cache OFF; GPU\_BEFORE **76 C / 31.77 W / 585 MHz / 12765 MiB**. CODE: TTFT **0.148**, TOTAL **4.28**, prompt/completion **60/166**, decode **40.2**, function/examples correct with empty-list caveat. RAG\_QA: TTFT **0.146**, TOTAL **0.97**, **125/34**, decode **41.31**, correct answer **No** versus model **Yes**, quality **FAIL**. SUMMARY: TTFT **0.17**, TOTAL **1.66**, **164/60**, decode **40.36**, quality **PARTIAL**. REASONING: TTFT **0.122**, TOTAL **5.66**, **108/220**, decode **39.74**, total **765** and change **235** correct but answer **INCOMPLETE** at the token limit. GPU\_AFTER **82 C / 67.06 W / 1245 MHz / 90 % util / 12765 MiB**; interpretations and allowed/not-allowed claims are in Section 47.|
|Real-workload pending source Section 45 (earlier log)|Historical pending items are retained in report Section 48. Current status: the vLLM real workload is supplied in Section 47; detailed Ollama real-workload logs and side-by-side quality comparison remain pending; runner/result saving is supplied in part through Sections 49, 51, 53, 57, and 59; README creation/final file check and the source-reported verdict are in Sections 61 and 63.|
|Runner script source Section 46 (script description)|`bench.py` Colab/Writing description, both-engine support statement, warmup not counted, single short **256 tokens**, single long **128 tokens**, concurrency **4 and 8**, repeats/medians, JSON settings and GPU before/after, quick mode **repeats 1 / concurrency 4 only**, and server-history cache-state dependence retained in Section 49; this is a script description, not independent validation.|
|Ollama quick-test pending source Section 47 (earlier log)|Historical pending items are retained in report Section 50. Current status: Ollama quick-mode execution plus source-reported JSON save is supplied in Sections 51 and 53 (duplicate copy); the vLLM quick run is supplied in Sections 57 and 59; README/final file check is source-reported in Sections 61 and 63; detailed raw runner validation and the repository checklist remain pending.|
|Ollama quick test source Section 47 (first supplied copy)|Command `python bench.py --engine ollama --quick`; warmup not counted **TTFT 0.118 / TOTAL 3.97**; single short **TTFT 0.039 / TOTAL 8.0**, **46/256 tokens**, decode **32.15**; single long **TTFT 1.672 / TOTAL 5.7**, **1853/128 tokens**, decode **31.76**; concurrency 4 **wall 6.95 / aggregate 73.67**; source-reported `results\_ollama\_1798300263.json` **3.1K**; interpretations and claims in Section 51.|
|vLLM quick-test pending source Section 48 (first supplied copy)|Historical pending list retained in report Section 52. Current status: the vLLM quick-mode switch/run is supplied in Sections 57 and 59 and README creation/final file check is source-reported in Sections 61 and 63; the identical second pending copy remains separately retained in Section 54 as historical text.|
|Ollama quick test source Section 47 (second supplied copy; exact duplicate)|The same quick-test heading and all the same values as the first copy are retained in Section 53; it is an exact duplicate supplied copy, not another run, repeat, or independent evidence.|
|vLLM quick-test pending source Section 48 (second supplied copy; exact duplicate)|The same historical pending list is retained in report Section 54 after trimming trailing whitespace. It is an exact duplicate, not another test or independent evidence; current supplied status is the same as Section 52.|
|vLLM switch source Section 48 (result log)|Report Section 57 preserves the Ollama-stop/vLLM-start command, `VLLM\_READY`, restart **125.1 sec**, and `results\_vllm\_1798300531.json`; it is the launch/switch record for the later JSON-verified run.|
|vLLM JSON pending source Section 49 (earlier log)|Report Section 58 preserves the earlier request to open the vLLM JSON and add README table/verdict/caveats; its current status points to Sections 59, 61, and 63.|
|vLLM JSON verified source Section 49 (result log)|Report Section 59 preserves the source-reported JSON size **3132 bytes**, engine/model/settings, GPU snapshots, one short run (**0.054/6.32 sec**, **46/256 tokens**, **40.87 tok/sec**), one long run (**2.406/5.85 sec**, **1853/128 tokens**, **37.15 tok/sec**), and concurrency 4 (**3.41 sec**, **150.36 tok/sec**, median TTFT **0.178 sec**). It is the same result file/run as Section 57, not an independent repeat or median source.|
|README pending source Section 50 (earlier log)|Report Section 60 preserves the earlier README/final-file pending list; current status points to the README creation in Section 61 and final check in Section 63.|
|README created source Section 50 (result log)|Report Section 61 preserves the source-reported README creation and described verdict/setup/results/caveats/reproduction contents; it explicitly treats the quick JSON as a smoke test, not a median source, and is not an independently inspected README.|
|Final-file pending source Section 51 (earlier log)|Report Section 62 preserves the earlier final-file/repository-checklist pending list; current status points to the source-reported final inventory in Section 63 while the repository inclusion checklist remains pending.|
|Version 1 complete/final check source Section 51 (result log)|Report Section 63 preserves the source-reported file sizes/lines/flags, `NOTES\_FOLDER\_EXISTS: False`, test summary, one-line verdict, and deferred version 2 items. These are source-reported summaries, not independent verification of every raw test or file.|



**Test events explicitly present:** The original excerpt contains the vLLM smoke test, Ollama smoke test, and 128-token sanity test. The additional Ollama Colab log contains **RUN 1 and RUN 2** of the same smoke request. The streaming log contains one warm streaming run, the repeatability log contains **three warm same-prompt runs**, the long-prompt log contains one long-prompt run, the concurrency log contains **four requests in one default-config test**, the restart log contains API/warmup observations rather than a new concurrency benchmark, the parallel-repeat log contains **four requests in one parallel-config test**, and the 8-request log contains **eight requests in two waves**. The vLLM server-start log contains a successful server start and a `/v1/models` **HTTP 200** observation. The later vLLM smoke/streaming log contains **two smoke requests and one streaming request**, including the complete `ANSWER\_START` **1–43** sequence. The vLLM three-warm-streaming-repeat result log contains **three additional warm streaming runs** with prefix caching **OFF** and their medians. The vLLM first-long-prompt log contains **one first long-prompt run** with **1853 prompt tokens**, HTTP **200**, the complete `ANSWER\_START` **1–30** sequence, and GPU readings. The vLLM long-prompt-repeat result log contains **two additional long-prompt runs** (RUN 2 and RUN 3) with the same settings, GPU\_BEFORE/GPU\_AFTER, and run/median values; together these make **three vLLM long-prompt runs**. HTTP status and `ANSWER\_START` were not supplied for the repeat runs. The vLLM 4-request concurrency log contains **four requests** with **512 total completion tokens**, **wall 3.49 sec**, **aggregate 146.71 tok/sec**, **median TTFT 0.193 sec**, and GPU readings. The source Section 26 eight-request log contains **eight identical-prompt requests** with **1024 completion tokens**, **wall 3.91 sec**, **aggregate 262.21 tok/sec**, **median TTFT 0.501 sec**, and GPU readings. The source Section 27 sixteen-request log contains **sixteen requests at the cap** with **2048 completion tokens**, **wall 4.8 sec**, **aggregate 426.69 tok/sec**, **median TTFT 0.664 sec**, and summarized timing ranges. The source Section 28 eight-different-prompt log contains **eight distinct counting prompts** with **1024 completion tokens**, **wall 3.82 sec**, **aggregate 268.25 tok/sec**, **median TTFT 0.427 sec**, and the supplied `ANSWER\_START` excerpts, some truncated. The source Section 30 restart log contains **one prefix-cache-ON restart without download**, **120.0 sec** startup, **128,000 KV tokens**, and the startup breakdown. The source Section 31 long-prompt log contains **two HTTP 200 runs** (cold and cached) with TTFT **2.587/0.159 sec**, totals **6.09/3.67 sec**, and client decode **36.51/36.44 tok/sec**. The source Section 32 warm-cache log contains **four identical long-prompt requests** with **512 completion tokens**, **wall 5.05 sec**, and **aggregate 101.44 tok/sec**. The source Section 33 partial/new-text log contains **two HTTP 200 runs** with trailing-comma `ANSWER\_START` strings and **no cache-miss metric**. The Ollama parallel-4 restart log contains one server-ready observation at **10.0 sec** and warmup **21.37 sec**. The Ollama long-prompt log contains **three sequential HTTP 200 runs** (cold/repeat/partial-prefix). The Ollama cold-cache long-prompt 4-request log contains **four requests** with **512 completion tokens**, **wall 13.66 sec**, and **aggregate 37.47 tok/sec**. The Ollama warm-slot-cache long-prompt 4-request log contains **four requests** with **512 completion tokens**, **wall 7.38 sec**, and **aggregate 69.35 tok/sec**. The source Section 38 comparison table supplies a **draft** cross-engine table and verdict, not a final verdict. The Ollama short-prompt 4-request repeat log contains **RUN 2 and RUN 3** plus a three-run summary: wall median **6.81 sec**, aggregate median **75.13 tok/sec**; RUN 2 wall **6.8 sec**/aggregate **75.35 tok/sec**, RUN 3 wall **6.81 sec**/aggregate **75.13 tok/sec**. The new source Section 40 Ollama log contains **RUN 2 and RUN 3** of eight-request concurrency with two-wave ranges and a three-run summary. The source Section 42 log contains **one vLLM cache-OFF restart**. The source Section 43 vLLM log contains a **warmup not counted** plus **CONC 4 and CONC 8 RUN 2 and RUN 3** and three-run summaries. The new source Section 44 log contains **four separate single-prompt real-workload tests** (CODE, RAG\_QA, SUMMARY, REASONING) with the supplied per-prompt metrics and GPU before/after readings. The source Section 46 entry is a **script description**, not a test event. The source Section 47 quick-test log contains a **warmup not counted**, one single-short run, one single-long run, and one concurrency-4 run, plus a source-reported JSON save; the identical second copy is **not counted as another test event**. The earlier source Section 48 entries are **pending lists**, not test events; the later source Section 48 switch log in report Section 57 is a restart/quick-run launch record, and the later source Section 49 JSON-verified log in report Section 59 contains one short, one long, and one concurrency-4 quick run for the same result file. The Ollama return, sequential long-prompt tests, cold-cache concurrency, warm long-prompt repeat, draft comparison table, Ollama short-prompt 4-request repeat, Ollama short-prompt 8-request repeat, vLLM cache-OFF restart, and vLLM short-prompt 4/8-request repeats are supplied in Sections 38–46; the source Section 41 progress check is a status statement, not independent validation. Current pending items are detailed Ollama real-workload logs, detailed side-by-side quality comparison, repository inclusion checklist, the vLLM 16-request and other unsupplied repeats/medians, cache-OFF long-prompt raw log, cache-miss confirmation, prefill-reason testing, final cross-workload raw benchmark evidence, and repeated/other-configuration restart timing beyond the supplied observations; optional version 2 items remain deferred (32 concurrency/cap increase, Ollama slot 8, Q4-vs-Q8, long context, cache eviction, and open-loop load testing). The latest source-reported README creation/final file check and one-line verdict are supplied in Sections 61 and 63, while Section 42 remains draft. No-download restart observations are supplied for one ON restart in Section 34.2 at **120.0 sec**, one cache-OFF restart in Section 45.2 at **135.0 sec**, and the additional switch run in Section 57 at **125.1 sec**; prefix-cache-ON tests are supplied in Sections 34–37. README creation/final file check and completion/verdict statements in Sections 61 and 63 are source-reported summaries, not independent raw-log or file verification. The baseline section is a summary, and the vLLM audit/install/flags/server-start logs are environment, configuration, or startup checks; the smoke/streaming/repeat/long-prompt logs supply single-run or three-run observations, not a final cross-workload benchmark. No additional test results are inferred beyond the supplied logs. If earlier chats contain more tests, their text must be supplied before those results can be added.

## 65\. Interpretation limits

* A smoke-test **PASS** means the model loaded and produced an answer; it does not by itself prove final benchmark performance.
* The approximately **59 tok/sec** Ollama value came from only a **2 token sample** and is not reliable as a performance claim.
* The **38.2 tok/sec** 128-token result was a **single warm run** and is not final benchmark proof.
* In the initial additional Ollama Colab log, **169.08 sec** was a cold-start observation, **0.07 sec** was not speed proof, and no tok/sec claim is allowed from the small output.
* Section 15 streaming observations are limited to one warm streaming run: **TTFT 0.077 sec** and decode **37.54 tok/sec**. They do not prove always 37.54 tok/sec, long-prompt TTFT of 0.077 sec, or counting-task completion in 6.9 sec.
* The streaming log reports `keep\_alive 30m` and `UNTIL: 29 minutes from now`; this is a single observed result, not a general guarantee.
* Section 15 repeat runs support only the reported same-prompt warm medians: **TTFT 0.038 sec** and decode **34.51 tok/sec**. They do not establish fresh-prompt TTFT or explain the decrease; reporting 37.54 as the best result would be cherry-picking.
* Section 16 long-prompt observations are limited to one run: **1853 prompt tokens**, **TTFT 1.686 sec**, prefill **1109.6 tok/sec**, and decode **33.93 tok/sec**. Prefill speed is not always 1109.6 tok/sec, thermal throttling is not confirmed, and every long prompt does not have the same TTFT.
* The long-prompt log reports GPU warming from **75 C to 79 C** and power **69.42 W** near the **70 W** limit; the power limit is only a possible factor, not a confirmed cause.
* Section 17 initial default-config concurrency observations are limited to four requests in one test: serial serving order **REQ 1 → REQ 3 → REQ 4 → REQ 2**, aggregate **32.58 tok/sec**, and last-request TTFT **11.762 sec**. They do not prove Ollama cannot handle concurrency, that vLLM is faster, or that a parallel config gives the same result.
* The concurrency log reports GPU warming from **76 C to 82 C**, power **69.56 W** near the **70 W** limit, clock **885 MHz**, and memory unchanged at **4665 MiB**.
* Section 18 restart observations are limited to the reported reload: warmup HTTP **200** in **4.1 sec**, the model again **100% on GPU**, model size **5.6 GB**, and GPU memory **5465 MiB** (approximately **800 MiB** increase). Parallel config is not proven fast, 4 requests are not proven to be served together, and the reason for the previous **169 sec** duration is not confirmed; disk cache is only a possible reason.
* The restart GPU reading reports **76 C**, **40.76 W**, **660 MHz**, **38% utilization**, and **5465 MiB used of 15360 MiB total**.
* Section 19 parallel-repeat observations are limited to one run: wall time **6.97 sec**, aggregate **73.47 tok/sec**, approximately **2.25× throughput** versus one default run, with individual latency around **6.97 sec** per request. They do not prove always 2.25× throughput, faster individual requests, the same behavior at 8 or more requests, or a vLLM comparison.
* The parallel-repeat GPU reading reports warming from **77 C to 82 C**, a power snapshot of **71.57 W** with a **70 W** limit, clock **1080 MHz**, and memory **5469 MiB**.
* Section 20 8-request observations are limited to one run: two waves of 4, wall time **13.65 sec**, aggregate **74.99 tok/sec**, and maximum TTFT **6.898 sec**. Throughput was approximately the same as the 4-request run's **73.47 tok/sec**. Median TTFT **3.551 sec** is misleading: half waited approximately **0.21 sec** and half approximately **6.89 sec**, and no request waited 3.551 sec; maximum and distribution are needed. More slots are not always beneficial, and vLLM is not proven better.
* The 8-request `GPU\_AFTER` snapshot was taken at the end, so power and utilization do not show peak: **82 C**, **43.03 W**, **1245 MHz**, **78% utilization**, and **5471 MiB**. Temperature rose from **76 C to 82 C**.
* Section 21 baseline summary consolidates prior observations and keeps cold start/warmup separate. Section 22 pre-install vLLM environment audit reports Python **3.13.18**, `VLLM\_PATH=None`, Torch **2.14.1+cu130**, CUDA available, Tesla T4 capability **(7, 5)**, **113.2 GB** disk free, **12 Gi** RAM, and Ollama using **5471 MiB**. vLLM **0.36.0** is pinned for repeatability. Section 23 installation later changed Torch to **2.14.0+cu130**.
* The Section 22 pre-install audit says vLLM was not installed, Torch was already present, disk was sufficient, RAM was tight but workable, Ollama could run during installation but had to be stopped before vLLM serve. Section 23 supplied vLLM 0.36.0 installation and the Torch recheck (**2.14.1+cu130 → 2.14.0+cu130**).
* The Section 23 install log reports GPU **77 C**, **5471 MiB used of 15360 MiB total**, and Ollama still loaded at **5.6 GB**, **100% GPU**, context **4096**, `UNTIL 20 minutes`. Help flags are per flag, e.g. `vllm serve --help=max-model-len`.
* Section 24 verifies vLLM 0.36.0 flags and records the baseline: `Qwen/Qwen2.5-7B-Instruct-AWQ`, AWQ, float16, max-model-len **4096**, GPU memory utilization **0.90**, max sequences **16**, max batched tokens **4096**, prefix caching explicitly **OFF**, enforce-eager **False** with CUDA graphs on, host/port **127.0.0.1:8000**, and served-model-name `serveverdict-qwen-awq`. Fairness caveats are Ollama **Q4\_K\_M GGUF** versus vLLM **AWQ 4-bit**, non-identical weights, and Ollama slots **4** versus vLLM cap **16**; always disclose these differences.
* Section 25 server-start observations are limited to one first startup: `VLLM\_READY`, `/v1/models` HTTP **200**, and `STARTUP\_SEC: 273.2`, including **116.86 sec** weight download. Section 34.2 supplies one separate prefix-cache-ON restart without weight download at **120.0 sec**, versus first startup **273.2 sec** and no-download startup **116.86 sec**; these are one-run observations, not universal restart timings or a controlled causal comparison, and vLLM does not always start in either value.
* The Section 25 startup command explicitly used `--disable-prefix-caching`; this records the server-start configuration, not a prefix-cache-OFF request benchmark. The observed GPU KV cache was **122,880 tokens**, with **6.69 GiB** available KV-cache memory and **1920 blocks / 6.56 GiB** after extension.
* The KV-cache calculation gives **30.00x** full-length 4096-token requests, but the configured `max-num-seqs` cap is **16**. This does not prove that 30 requests will run together at good speed; the vLLM 4-request test is supplied in Section 30; the 8-request and 16-request tests are supplied in Sections 31.2 and 32.2; 32-request/cap-increase testing remains pending, and no general vLLM-versus-Ollama speed claim is allowed from startup or the supplied streaming runs alone.
* GPU readings changed from **76 C, 13.92 W, 300 MHz, 0% util, 3 MiB used** before start to **71 C, 30.98 W, 70 W limit, 585 MHz, 1590 MHz max, 0% util, 12443 MiB used of 15360 MiB total** after start. The log attributes the memory use to advance KV-cache reservation; the **71 C** start temperature versus **76–77 C** in Ollama tests must be noted in comparisons.
* Section 26 smoke observations are limited to two supplied runs: both returned **HTTP 200** and `OK`, with **TIME\_SEC 1.352 / 0.143**, **34 prompt tokens**, and **2 completion tokens**. They do not establish a general warmup explanation or final benchmark performance.
* Section 26 streaming observations are limited to one run: `temperature 0`, `seed 42`, `max\_tokens 256`, `stream true`, **HTTP 200**, **TTFT 0.299 sec**, **TOTAL 6.58 sec**, **46 prompt tokens**, **256 completion tokens**, and **40.77 tok/sec client measured**. The supplied `ANSWER\_START` sequence is **1–43**; it does not prove that the counting task reached 100 or that the full output was identical to Ollama's.
* The first-run comparison reports Ollama **TTFT 0.077 sec**, **TOTAL 6.90 sec**, and **37.54 tok/sec server reported**, versus vLLM **TTFT 0.299 sec**, **TOTAL 6.58 sec**, and **40.77 tok/sec client measured**. The decode measurement methods differ, so these values do not prove vLLM is faster, that vLLM TTFT is always higher, or that decode will always be 40.77 tok/sec.
* GPU after the vLLM streaming run was **79 C**, **65.98 W**, **70.00 W limit**, **1260 MHz**, **1590 MHz max**, **93% util**, and **12447 MiB**; temperature rose from **71 C** at server start. This is a single after-run snapshot, not proof of a thermal or power-limit cause.
* The vLLM start command disabled prefix caching, and the log reports an Ollama cache benefit; this is not a controlled prefix-cache comparison. Prefix caching must remain **OFF in base runs** and **ON only in the B8 ON arm**.
* Section 27 repeat observations are limited to the supplied counting workload with **prefix caching OFF**: RUN 1 **TTFT 0.083 / TOTAL 6.48 / decode 40.01**, RUN 2 **0.051 / 6.48 / 39.80**, and RUN 3 **0.057 / 6.49 / 39.79**. Medians were **TTFT 0.057 sec**, **TOTAL 6.48 sec**, and **decode 39.8 tok/sec client measured** (reported as **39.80** in the comparison). Warm TTFT stayed in the **0.051–0.083 sec** range; these are three runs, not a universal result.
* The reported approximately **15% higher median decode** and **13% lower median total** apply only to this workload. Ollama's median **TTFT 0.038 sec with cache**, **total 7.45 sec**, and **decode 34.51 tok/sec** are compared with vLLM's cache-OFF values, but Ollama decode was server-reported and vLLM decode was client-measured; quantization, weights, cache, and measurement differences remain. The results do not prove vLLM is 15% faster on every workload, on the long prompt, or under concurrency.
* The first vLLM streaming run's **TTFT 0.299 sec** is interpreted in the log as a warmup effect; the repeat median **0.057 sec** is the observed three-run median, not proof that every future run will have that TTFT.
* GPU before the repeats was **77 C, 31.85 W, 585 MHz, 0% util, 12447 MiB**; after was **81 C, 42.34 W, 70 W limit, 1110 MHz, 1590 MHz max, 100% util, 12447 MiB**. The after reading is a single snapshot, not proof of a thermal or power-limit cause.
* Section 28 first long-prompt observations are limited to the first supplied run with the same **1853-token** construction and **prefix caching OFF**: **HTTP 200**, **TTFT 2.623 sec**, **TOTAL 6.14 sec**, **prefill 706.39 tok/sec approx client measured**, **128 completion tokens**, and **decode 36.45 tok/sec client measured**. The supplied `ANSWER\_START` sequence is **1–30**. This first run does not prove that vLLM prefill is always slower, that Ollama is always better on long prompts, or that a cause is confirmed.
* Section 28's first-run comparison reports Ollama **TTFT 1.686 sec**, **prefill 1109.6 tok/sec server reported**, **decode 33.93 tok/sec**, and **TOTAL 5.46 sec**, versus the vLLM first-run values above; both had **1853 prompt tokens** and started at **76 C**. Prefill measurement methods differ, and this is not a general ranking.
* Section 28 initially listed first-run warmup or kernel compilation as unconfirmed possibilities. Section 29 interprets the first run as not being a warmup run because later TTFT remained above **2.45 sec**, but the log still does not confirm the reason for the Ollama-vLLM difference. AWQ prefill being heavy on the T4, vLLM chunked-prefill/scheduling configuration, and **Q4\_K\_M GGUF versus AWQ** remain possible, unconfirmed factors; no cause is established.
* GPU before the Section 28 run was **76 C, 31.77 W, 585 MHz, 0% util, 12447 MiB**; after was **80 C, 63.20 W, 70 W limit, 1245 MHz, 1590 MHz max, 96% util, 12709 MiB**. Memory changed from **12447 MiB** to **12709 MiB**; the after reading is not proof of a thermal or power-limit cause.
* Section 29 repeat observations are limited to runs 2 and 3 with the same long prompt, temperature `0`, seed `42`, max\_tokens `128`, stream `true`, and prefix caching **OFF**. RUN 2 was **TTFT 2.528 / TOTAL 6.02 / prefill 732.98 / decode 36.65**, and RUN 3 was **2.454 / 6.01 / 755.17 / 36.03**; both had **1853 prompt tokens** and **128 completion tokens**. GPU before was **76 C, 31.87 W, 12709 MiB**, and after was **82 C, 62.85 W, 1275 MHz, 100% util, 12709 MiB**. Together with Section 28, the medians are **TTFT 2.528 sec**, **prefill 732.98 tok/sec approx**, **decode 36.45 tok/sec client measured**, and **TOTAL 6.02 sec**. The repeat log does not supply HTTP status or `ANSWER\_START` for runs 2 and 3.
* Section 29.4 compares the Ollama **single** long-prompt run (**TTFT 1.686 sec**, **prefill 1109.6 tok/sec server reported**, **decode 33.93 tok/sec**, **TOTAL 5.46 sec**) with the vLLM three-run medians above. The later Ollama cold/repeat/partial-prefix runs are supplied in Section 39.2; measurement methods, quantization, weights, and cache configurations differ, so this is not a general ranking.
* The source's interpretation that the first vLLM run was not a warmup run is recorded as an interpretation, not independent proof. The claims that vLLM prefill is always slow, the reason is confirmed, or Ollama is better on every long-prompt workload remain not allowed.
* Section 30 four-request concurrency observations are limited to one run with four identical counting prompts, `ThreadPoolExecutor max\_workers 4`, temperature `0`, seed `42`, max\_tokens `128`, stream `true`, prefix caching **OFF**, and `max-num-seqs` cap **16**; the separate Section 36 warm-cache prefix-cache-ON long-prompt concurrency result is not a replacement or repetition of this cache-OFF counting-prompt run. REQ 1–4 TTFT values were **0.149, 0.239, 0.237, 0.144 sec**, with totals **3.46, 3.49, 3.49, 3.46 sec** and **46 prompt / 128 completion tokens** each. Wall time was **3.49 sec**, total completion tokens **512**, aggregate **146.71 tok/sec**, median TTFT **0.193 sec**, maximum TTFT **0.239 sec**, and maximum total **3.49 sec**. GPU before was **76 C, 31.87 W, 12709 MiB**; after was **79 C, 67.26 W, 1335 MHz, 100% util, 12711 MiB**. The log does not supply HTTP statuses, `ANSWER\_START`, or per-request decode rates.
* Section 30.3 compares wall **15.72 / 6.97 / 3.49 sec**, aggregate **32.58 / 73.47 / 146.71 tok/sec**, median TTFT **5.876 / 0.32 / 0.193 sec**, and maximum TTFT **11.762 / 0.322 / 0.239 sec** for Ollama default, Ollama parallel 4 slots, and vLLM respectively. The approximately **2× vLLM aggregate versus Ollama parallel** observation is limited to this run. Ollama had **4 slots**, vLLM had cap **16**, and **Q4\_K\_M GGUF versus AWQ** differ; the result does not prove always-2× speed, general behavior on real diverse or long prompts, or universal scaling at 8 or 16 concurrency.
* The source's interpretations that the four requests finished approximately together, per-request time was approximately unchanged relative to a single request, and continuous batching showed a benefit are supplied interpretations, not independent proof of general scaling. GPU power **67.26 W** near the **70 W** limit is a snapshot, not a confirmed cause.
* Concurrency repeats for medians remain pending only for runs not explicitly supplied. Eight different counting prompts are supplied in Section 33.2, prefix-cache-ON long-prompt concurrency in Section 36.2, Ollama cold-cache long-prompt 4 concurrency in Section 40.2, the Ollama warm long-prompt repeat in Section 41.2, the Ollama short-prompt 4-request repeat in Section 43.3, the Ollama short-prompt 8-request repeat in Section 44.4, and the vLLM short-prompt 4/8-request repeats in Section 46.3. The same real workload on Ollama (the vLLM real workload is supplied in Section 47), the cache-OFF long-prompt concurrency run/repeat/raw log, the vLLM 16-request repeat and other unsupplied repeats, and cache eviction remain pending in Section 46.7.
* Section 31 eight-request observations are limited to one identical-prompt run with `ThreadPoolExecutor max\_workers 8`, temperature `0`, seed `42`, max\_tokens `128`, stream `true`, prefix caching **OFF**, and `max-num-seqs` cap **16**. Wall time was **3.91 sec**, total completion tokens **1024**, aggregate **262.21 tok/sec**, median TTFT **0.501 sec**, maximum TTFT **0.525 sec**, and maximum total **3.88 sec**. GPU before/after was **74 C, 31.57 W, 12711 MiB** and **77 C, 68.89 W, 12711 MiB**. The approximately **3.5× aggregate versus Ollama parallel** observation is limited to this run; Ollama had **4 slots**, vLLM had cap **16**, quantization differed, and the starting GPU temperatures differed. It does not prove always-3.5× speed, universal 16-request scaling, or different/long-prompt behavior. The power-limit explanation is a guess, not a confirmed cause.
* Section 32 sixteen-request observations are limited to one run at the `max-num-seqs` cap **16**, with the same counting settings and prefix caching **OFF**. REQ 1 had **0.222 sec TTFT**, REQ 2–16 had **0.650–0.674 sec**, all totals were **4.76–4.79 sec**, and each request had **46 prompt / 128 completion tokens**; individual REQ 2–16 values were not supplied. Wall time was **4.8 sec**, total completion tokens **2048**, aggregate **426.69 tok/sec**, median TTFT **0.664 sec**, maximum TTFT **0.674 sec**, median total **4.78 sec**, and maximum total **4.79 sec**. No Ollama 16-concurrency comparison was supplied. No saturation observed in this run does not prove 32-concurrency behavior, the best setting, or scaling on different/long prompts; a repeat remains pending.
* Section 33 different-prompt observations are limited to one run with eight distinct counting prompts and start numbers **1, 101, 201, 301, 401, 501, 601, 701**, temperature `0`, per-request seeds **43–50**, max\_tokens `128`, stream `true`, and prefix caching **OFF**. Wall time was **3.82 sec**, total completion tokens **1024**, aggregate **268.25 tok/sec**, median TTFT **0.427 sec**, maximum TTFT **0.438 sec**, median total **3.8 sec**, and maximum total **3.81 sec**. REQ 1 had **46 prompt tokens**, REQ 2–8 had **48**, seeds differed, and `max-num-seqs` was not stated. The comparison is vLLM identical-prompt versus vLLM different-prompt, not an Ollama comparison. Some `ANSWER\_START` excerpts are truncated. The identical-prompt caveat is removed only for this counting-workload type; no real chat, code, RAG, or long-prompt concurrency claim is allowed.
* The scaling ratios in Sections 31.4 and 32.3—approximately **3.7×**, **6.6×**, **1.79×**, **1.63×**, **23%**, and **10.7×**—are source-reported observations for this workload, not general guarantees. The **39.80 tok/sec** single-request median is the vLLM client-measured value from Section 27; Ollama's earlier **34.51 tok/sec** median was server-reported, so measurement-method differences remain. The possible power-limit constraint is unconfirmed.
* Section 42 is a **draft comparison table and verdict**, not a final benchmark recommendation. It consolidates prior observations with different cache states, quantization, slot caps, decode measurement methods, and mostly single-run/counting workloads. The single-short-prompt **256-output** label is kept separate from the **128-output** concurrency/repeat rows. The vLLM cache-OFF long-prompt raw log is absent, the approximately **12711 MiB** table value differs from the **12723 MiB** restart snapshot, and Ollama's **16384-token** value is a four-slot context calculation rather than measured cache occupancy. The vLLM real workload is supplied in Section 47; the detailed Ollama real workload and side-by-side quality comparison remain pending. The runner description and Ollama quick-mode execution/source-reported JSON save are supplied in Sections 49, 51, and 53; the vLLM quick run is supplied in Sections 57 and 59, and README/final file check are source-reported in Sections 61 and 63. Later three-run comparisons in Sections 44.4 and 46.3–46.4 update observed medians but do not make the Section 42 draft a final verdict.
* Section 34 startup/restart observations are limited to one prefix-cache-ON restart: **120.0 sec**, versus first startup **273.2 sec** and no-download startup **116.86 sec**, with **128,000** versus **122,880** KV tokens. They are not universal restart timings, proof of cache reuse, or a controlled attribution of the speed difference.
* Section 35 cold/cached long-prompt observations are limited to two identical **1853-token / 128-completion-token** runs with prefix caching ON: cold **HTTP 200 / TTFT 2.587 sec / TOTAL 6.09 sec / decode 36.51 tok/sec**, cached **HTTP 200 / 0.159 sec / 3.67 sec / 36.44 tok/sec**. No cached-tokens field was supplied. The approximately **16x** TTFT difference is one observed comparison, not a universal speedup; the decode rates do not support a decode-speed advantage.
* The Section 36 warm-cache long-prompt 4-request run is one identical-prompt, prefix-cache-ON observation: **wall 5.05 sec / 512 completion tokens / aggregate 101.44 tok/sec**, median/max TTFT **0.584/0.709 sec**, median/max total **5.03/5.04 sec**, and four TTFTs **0.461/0.709/0.458/0.707 sec**. The quoted cache-OFF comparison (**14.23 sec wall / 7.331 sec median TTFT / 35.99 tok/sec**) is not independently revalidated because its raw concurrency log was not in this batch; no general scaling or real-workload claim is allowed.
* Section 37 partial-prefix/new-text observations are separate single runs with prefix caching ON: partial prefix **1855 prompt + 128 completion tokens, TTFT 0.264 sec, TOTAL 3.74 sec, decode 36.78 tok/sec**; new text **1853 + 128 tokens, TTFT 2.476 sec, TOTAL 6.02 sec, decode 36.13 tok/sec**. No cache-miss metric was supplied, so the new-text run does not prove a cache miss; trailing-comma `ANSWER\_START` strings are preserved without inferring completion.
* Sections 52 and 54 retain two identical source Section 48 pending lists as historical source text. The vLLM quick-mode run is supplied in Sections 57 and 59, and README creation/final file check are source-reported in Sections 61 and 63. No additional HTTP status, `ANSWER\_START`, per-request decode rate, GPU reading, or independent JSON/README inspection is inferred for those source-reported statements.
* Section 38 Ollama restart observations are limited to one restart: server ready **10.0 sec**, warmup HTTP **200** in **21.37 sec**, approximately **31 sec** including the source's model-load/warmup stage, and **5465 MiB** GPU memory. The vLLM restart comparisons (**120.0 sec cache ON** and **135.0 sec cache OFF**, both with **12723 MiB** after-start snapshots) are setup-specific observations, not proof that Ollama always starts faster or uses less memory; startup and concurrency throughput are different measures.
* Section 39 Ollama long-prompt observations are three sequential runs, not a concurrency study: cold **HTTP 200 / TTFT 1.694 sec / TOTAL 5.53 sec / prefill 1105.81 tok/sec / decode 33.37 tok/sec**, repeat **0.050 / 3.89 / 33.37**, and partial-prefix **0.065 / 4.00 / 32.55**. `PROMPT\_EVAL\_COUNT` remained **1853** on the repeat and **1855** on the partial-prefix run. No cache-hit telemetry was supplied, cache-hit prefill tok/sec must not be inferred, and the source's one-slot-cache interpretation does not prove how concurrent slots share or separate cache.
* Section 40 Ollama cold-cache 4-request concurrency is one run with new text but **1853 prompt tokens** per request: wall **13.66 sec**, **512** completion tokens, aggregate **37.47 tok/sec**, median/max TTFT **4.905/7.003 sec**, and median/max total **13.56/13.66 sec**. Per-request decode rates were not supplied. The vLLM cache-OFF comparison values are quoted without the raw log, and the source's shared **73 C** start-temperature statement is not independently reconstructed; no universal Ollama advantage is allowed; the separate warm-cache result is supplied in Section 41.2.
* Section 41 Ollama warm-slot-cache long-prompt concurrency is one warm repeat: wall **7.38 sec**, **512** completion tokens, aggregate **69.35 tok/sec**, median/max TTFT **0.374/0.378 sec**, and median/max total **7.37/7.38 sec**. The source interprets all four slots as cache hits, but no cache-hit telemetry or per-request decode rates were supplied. Lower Ollama TTFT and vLLM's higher total/aggregate in the cited comparison do not prove behavior on different documents or every run.
* Current supplied evidence includes the earlier repeat/restart results and the latest batch: the vLLM real workload is supplied in Section 47; Ollama quick-mode execution plus source-reported JSON save are supplied in Sections 51 and 53 (the second is an exact duplicate); the vLLM quick switch/run and JSON-verified metrics are supplied in Sections 57 and 59 as one result file/run; README creation/final file check and the one-line final verdict are source-reported in Sections 61 and 63. Current pending items are detailed Ollama real-workload logs, detailed side-by-side quality comparison, repository inclusion checklist, vLLM 16-request and other unsupplied repeats/medians, cache-OFF long-prompt repeat/raw log, new-text cache-miss confirmation, prefill-reason testing, final cross-workload raw benchmark evidence, and repeated/other-configuration restart timing beyond the supplied observations. Optional version 2 items remain deferred: 32 concurrency/cap increase, Ollama slot 8, Q4-vs-Q8, long context, cache eviction, and open-loop load testing. Duplicate source copies are not independent runs or additional pending items; no final cross-workload raw benchmark result is supplied.
* Section 43 Ollama short-prompt 4-request repeat contains RUN 2 and RUN 3 plus a three-run summary: wall **6.97/6.80/6.81 sec**, aggregate **73.47/75.35/75.13 tok/sec**, and run TTFT medians **0.32/0.256/0.062 sec**; the aggregate median is **75.13 tok/sec**. Run 1 individual request values are not repeated here, Run 2 has a total-time range, and no per-request decode rates or total-token field are supplied. The **0.062 sec** TTFT is a warm-cache Run 3 observation, not a universal value; quality and the same real workload on Ollama remain pending; the vLLM real workload is supplied in Section 47.
* Section 44 Ollama short-prompt 8-request repeat contains two waves with four slots. Run 2 has first-wave TTFT **0.083–0.168 sec**, second-wave TTFT **6.777–6.820 sec**, wall **13.5 sec**, and aggregate **75.86 tok/sec**; Run 3 has **0.045–0.089 sec**, **6.988–7.086 sec**, wall **13.83 sec**, and aggregate **74.04 tok/sec**. The three-run medians are wall **13.65 sec**, aggregate **74.99 tok/sec**, and median TTFT **3.538 sec**. The wave ranges are not individual request rows, and the median TTFT must not be treated as every request's latency. The approximately **75 tok/sec** ceiling is a source observation for this setup, not a universal model/GPU limit or proof that increasing slots cannot help.
* Section 45 vLLM cache-OFF restart is one startup observation: `VLLM\_READY\_CACHE\_OFF`, **STARTUP\_SEC 135.0**, model loading **5.28 GiB / 28.33 sec**, KV **128,000 tokens / 31.25x**, init **50.86 sec**, and compilation **25.32 sec**. The **120–135 sec** no-download range describes the supplied ON/OFF restart observations only; it does not prove a universal restart range, request throughput, or a controlled causal cache comparison.
* Section 46 vLLM short-prompt repeat keeps the warmup request separate: **WARMUP\_NOT\_COUNTED TTFT 0.131 sec / TOTAL 3.25 sec**. The three-run aggregate medians are **146.71 tok/sec** at concurrency 4 and **271.04 tok/sec** at concurrency 8, with wall medians **3.49/3.78 sec** and median TTFT **0.193/0.312 sec**. The approximately **1.95×** and **3.6×** Ollama comparisons are limited to these counting-workload/T4 medians. No individual request rows, completion-token counts, HTTP statuses, `ANSWER\_START`, or per-request decode rates are supplied for the new repeat log; temperature and seed are not restated and are not inferred.
* The source Section 41 progress check is a status statement, not independent validation of every completed item. Its optional version 2 list—32 concurrency, Ollama slot 8, Q4 vs Q8, context length, and cache eviction—remains pending and is not silently promoted to a completed version 1 result. The raw cache-OFF long-prompt concurrency log and new-text cache-miss confirmation remain pending in Section 46.7.
* Section 47 real-workload observations are four separate single-prompt runs with temperature `0`, seed `42`, `max\_tokens 220`, and prefix caching **OFF**. CODE had **TTFT 0.148 / TOTAL 4.28 / 60 prompt / 166 completion tokens / decode 40.2 tok/sec**; RAG\_QA had **0.146 / 0.97 / 125 / 34 / 41.31**, with the correct **No** answer replaced by the model's incorrect **Yes**; SUMMARY had **0.17 / 1.66 / 164 / 60 / 40.36** and was **PARTIAL**; REASONING had **0.122 / 5.66 / 108 / 220 / 39.74**, with total **765** and change **235** correct but the answer **INCOMPLETE** at the token limit. The observed client-decode range **39.74–41.31 tok/sec** and TTFT range **0.122–0.17 sec** are setup-specific, not universal speed or RAG-correctness claims. The source quality labels are recorded, not independently validated. No HTTP statuses or `ANSWER\_START` sequences were supplied for these four prompts; none are inferred, and the empty-list CODE caveat was not tested.
* Section 49 is a **script description**, not an independent benchmark result. Its statement that both engines are supported does not establish a vLLM quick-mode run. The described repeat/median behavior is not proof that every described test was executed; the actual quick-mode log is one run with repeats `1` and concurrency `4` only, and is not a final claim. Long-prompt cache state depends on server history and is not guaranteed by the script.
* Sections 51 and 53 contain the same Ollama quick-test copy: warmup not counted **TTFT 0.118 / TOTAL 3.97**; single short **0.039 / 8.0**, **46 prompt / 256 completion tokens**, decode **32.15 tok/sec**; single long **1.672 / 5.7**, **1853 / 128 tokens**, decode **31.76 tok/sec**; concurrency 4 **wall 6.95 sec / aggregate 73.67 tok/sec**. Quick mode is one run, not a final claim. The source-reported `results\_ollama\_1798300263.json` and **3.1K** size are not independently verified. No CSV output is supplied. The second copy is an exact duplicate, not independent evidence. Client decode is calculated as total minus TTFT, unlike the earlier server `eval\_duration` measurement, so **34.51** and **32.15** must not be mixed. A cache hit is not guaranteed.
* Prefix-cache-ON sections are separate ON arms and do not alter the base prefix-cache-OFF evidence. Later pairwise comparisons and the draft table in Sections 39.3, 40.3, and 42 are supplied, while the one-line final verdict is **source-reported in Section 63**, not independently validated across all workloads. Cache eviction, prefill-reason testing, remaining repeated/median runs (including the vLLM 16-request repeat), detailed Ollama real-workload logs, detailed side-by-side quality comparison, repository inclusion checklist, and final cross-workload raw benchmark evidence remain pending. The vLLM quick run in Sections 57 and 59 is one smoke observation, not a median or scaling proof.
* Missing information must come from the original notes or another confirmed source; it must not be invented.
* Ollama stopping/free GPU memory and vLLM server start/startup time are supplied in Section 25; two vLLM smoke runs, the first streaming run, three warm vLLM streaming repeats with medians, three vLLM long-prompt runs, and the vLLM 4-request, 8-request identical-prompt, 16-request cap-limit, and 8 different-counting-prompt concurrency runs are supplied in Sections 26–33. Prefix-cache-ON evidence is supplied in Sections 34–37; no-download restart observations are **120.0 sec** (ON, Section 34.2), **135.0 sec** (OFF, Section 45.2), and **125.1 sec** (additional switch run, Section 57), not universal restart claims. Later Ollama/vLLM repeats, the real workload, quick runs, README, and completion statements are supplied in Sections 38–54 and 57–63 as labeled. Remaining concurrency repeats/medians for runs not explicitly supplied (including the vLLM 16-request repeat), cache-OFF long-prompt concurrency repeat/raw log, detailed Ollama real-workload logs, detailed side-by-side quality comparison, repository inclusion checklist, cache-miss/eviction confirmation, prefill-reason testing, and final cross-workload raw benchmark evidence remain pending. The new smoke log does not explicitly confirm smoke-prompt identity with the earlier Ollama smoke prompt.

