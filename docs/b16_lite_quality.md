# B16-lite quality audit: deterministic checker rerun + human spot-check

Date: 2026-12-27. Experiment: b16_lite_quality.
Source experiments: b1_prefill_vs_decode, b9_ollama_quant.
Git commit before B16 files: 57d8e91f84edfabe71192a052dbb274c75820373.
Status: measured audit. No new inference run.

## Question

Recorded quality numbers kitne bharosemand hain? Deterministic checker
dobara chalane par wahi result deta hai ya nahi, aur human judgment
checker se agree karta hai ya nahi?

## Scope aur deviation

Config `configs/experiments/b16_lite_quality.yaml` deterministic quality
evaluation aur B1+B9 outputs par 20-sample human spot-check kehta hai.
Executed scope isse thoda alag hai aur ye deviation chhupaya nahi gaya hai:

- B9: 300 raw records par deterministic checker rerun + 20-record human
  spot-check. Raw records local `results/b9_*/records.raw.jsonl` se aaye.
- B1: sirf recorded summary audit. B1 raw outputs local par available
  nahi the, isliye B1 checker rerun aur B1 human sample nahi hua.
- Isliye human sample B9-only hai, B1+B9 nahi.

## B1 recorded quality audit

| Cell | Run | Requests | OK | Recorded quality rate | Derived pass over OK |
|---|---|---:|---:|---:|---:|
| classifier_original | b1_classifier_asconfig | 50 | 50 | 0.0 | 0/50 |
| classifier_label_fix_validation | b1_classifier_label_fix_validation | 50 | 50 | 1.0 | 50/50 |
| agent_json | b1_agent_json_asconfig | 50 | 50 | 0.24 | 12/50 |
| chat_long_output | b1_chat_long_output_asconfig | 50 | 48 | 1.0 | 48/48 |
| rag_long_input | b1_rag_long_input_asconfig | 50 | 50 | 0.24 | 12/50 |

Classifier label-fix validation alag addendum hai; original classifier
0/50 ko usse replace nahi kiya gaya hai. Chat long output me 50 requests
par 48 ok aur quality rate 1.0 recorded hai; derived pass 48/48 ok hai.
Denominator summary me alag se recorded nahi hai.

## B9 deterministic rerun

Checker: `src/serveverdict/quality/checks.py`, item bank:
`prompts/questions_rag.jsonl`. Har raw record ka `output_text` dobara
check hua aur recorded `quality.passed` se compare hua.

| Cell | N | OK | Recorded pass | Rerun pass | Mismatch | Contains-expected |
|---|---:|---:|---:|---:|---:|---:|
| b9_q4_k_m_repeat0 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q4_k_m_repeat1 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q5_k_m_repeat0 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q5_k_m_repeat1 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q8_0_repeat0 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q8_0_repeat1 | 50 | 50 | 12 | 12 | 0 | 50 |
| **Total** | **300** | **300** | **72** | **72** | **0** | **300** |

Checker fully reproducible hai is rerun par: **0 mismatch / 300**.
Lekin recorded pass sirf **72/300** hai, jabki contains-expected
**300/300** hai. Farak scorer format ka hai, answer fact ka nahi.

### Per item

| Item | Checker | Expected / terms | N | Rerun pass | Contains | Unique outputs |
|---|---|---|---:|---:|---:|---:|
| rag-001 | exact_match | 2011 | 72 | 0 | 72 | 1 |
| rag-002 | exact_match | dortmund | 78 | 0 | 78 | 1 |
| rag-003 | exact_match | vectra | 78 | 0 | 78 | 2 |
| rag-004 | required_terms | firmware + update | 72 | 72 | 72 | 3 |

`rag-001`, `rag-002`, `rag-003` exact-match hain. Model full sentence
deta hai, expected sirf short answer hai, isliye exact-match 0 raha.
`rag-004` required-terms hai, isliye 72/72 pass hua.

### Per quant

| Quant | N | OK | Recorded pass | Rerun pass | Mismatch | Contains | Unique outputs |
|---|---:|---:|---:|---:|---:|---:|---:|
| q4_k_m | 100 | 100 | 24 | 24 | 0 | 100 | 4 |
| q5_k_m | 100 | 100 | 24 | 24 | 0 | 100 | 4 |
| q8_0 | 100 | 100 | 24 | 24 | 0 | 100 | 4 |

Teeno quant par checker pass aur contains barabar hai. Is 4-item RAG
bank par quant quality farak measured nahi hua; sirf wording farak hai.

### Unique outputs

300 records me sirf 7 unique item-output pairs hain.

| Group | Item | Count | Quants | Checker | Contains | Human | Output |
|---|---|---:|---|---|---|---|---|
| A | rag-001 | 72 | q4_k_m, q5_k_m, q8_0 | fail | pass | correct | Meridian Controls was founded in 2011. |
| B | rag-002 | 78 | q4_k_m, q5_k_m, q8_0 | fail | pass | correct | Meridian Controls is headquartered in Dortmund, Germany. |
| D | rag-003 | 26 | q8_0 | fail | pass | correct | Meridian Controls' main product line is the Vectra family of sensor hubs. |
| C | rag-003 | 52 | q4_k_m, q5_k_m | fail | pass | correct | The main product line of Meridian Controls is the Vectra family of sensor hubs. |
| F | rag-004 | 24 | q8_0 | pass | pass | correct | A firmware update is in progress. |
| G | rag-004 | 24 | q4_k_m | pass | pass | correct | Firmware update in progress. |
| E | rag-004 | 24 | q5_k_m | pass | pass | correct | Firmware update is in progress. |

## Human spot-check

Selection rule: har RAG item se 5 records, total 20. Sorted B9 cells par
deterministic rotation, har selected cell se item ka pehla occurrence.
Printed sample me checker result hidden tha, reference answer shown tha.
Sample ke 20 records me saare 7 unique outputs cover hue. Owner ne
7 grouped unique outputs A-G judge kiye, sab correct, aur judgment
identical item-output wale 20 records par expand hua. Ye 20 independent
unique-answer judgments nahi hain.

| Measure | Result |
|---|---:|
| Human correct | 20/20 records, 7/7 unique |
| Checker pass on sample | 5/20 |
| Contains-expected on sample | 20/20 |
| Human-checker agreement | 5/20 |
| Checker false-negative | 15/20 |
| Checker false-positive | 0/20 |

15 disagreement saare exact-match false-negative hain: H01-H15 ke jawab
human ke hisaab se sahi the, checker ne format ki wajah se fail kiya.
H16-H20 required-terms par human aur checker dono pass par agree hue.

## Verdict

Deterministic checker reproducible hai, lekin exact-match quality rate
is sentence-answer RAG workload par semantic quality ka sahi headline
nahi hai. **72/300 recorded pass** ko akela padhne se lagega quality
kharab hai, jabki human sample **20/20**, contains **300/300**, aur
unique outputs sirf wording me alag hain.

Recommendation: exact-match sirf wahan headline banao jahan output
contract short exact answer enforce karta ho. Sentence RAG ke liye
checker type, contains/required-terms, unique outputs aur human audit
saath report karo. Contains substring diagnostic hai, general semantic
quality proof nahi; expected term galat ya negated context me bhi aa
sakta hai.

Quant verdict B9 se badla nahi: is bank par Q4/Q5/Q8 quality barabar
measured hui, isliye B9 ka Q4 speed/VRAM advantage hi decision raha.

## Limitations

- B1 raw outputs were not available locally, so B1 is a recorded-summary audit only: no deterministic rerun and no human sample for B1.
- Config describes a 20-sample human spot check on B1 and B9 outputs; executed human sample is B9-only because B1 raw outputs were unavailable.
- B9 RAG bank has only 4 items and temperature-0 repeats produced only 7 unique item-output pairs across 300 records.
- Human judgment was made on 7 grouped unique outputs and expanded to 20 sampled records; it is not 20 independent unique-answer judgments.
- Single human rater, reference answer shown, checker result hidden in the printed sample, no inter-rater agreement measured.
- Contains-expected is a substring diagnostic. It can false-positive when the expected term appears in a wrong or negated context, so it is not a general semantic quality proof.
- Exact-match false-negatives here are format failures: full-sentence answers contain the expected short answer but do not equal it.
- Chat long output quality_pass_rate is interpreted over n_ok=48, giving 48 derived passes from 50 requests; denominator is not separately recorded in the summary.

## Files aur hashes

- Summary: `docs/b16_lite_quality_summary.json`
- Manifest: `docs/b16_lite_quality_manifest.json`
- Human sample local file: `results/b16_human_spot_check_sample.jsonl`
  sha256 `1ac61767ecfcc69509244c623849aefdc89889a4b465dd34425d76a32036a372`.
  `results/*` gitignored hai, sample aur raw records GitHub par nahi jate.
- Config sha256: `d8cc528b0c61b8ce52bcff7c47c7c5cb8fd4bfc98f4985c82027a1c4c239e9d0`
- Checker sha256: `d52b09ec07c7315cfa50f9ea524654447002779507b00fee83126127e9685d05`
- Item bank sha256: `731c895e8e947730226b5a9f2966778ae141156699d25845b078140ac16eadad`
- B9 raw cell hashes aur B1 summary hashes manifest me hain.
