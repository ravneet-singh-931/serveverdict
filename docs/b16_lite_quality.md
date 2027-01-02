# B16-Lite Quality Audit: Deterministic Checker Rerun + Human Spot-Check

Date: 2026-12-27. Experiment: b16_lite_quality.
Source experiments: b1_prefill_vs_decode, b9_ollama_quant.
Git commit before B16 files: 57d8e91f84edfabe71192a052dbb274c75820373.
Status: measured audit. No new inference run.

## Question

How trustworthy are the recorded quality numbers? Does rerunning
the deterministic checker give the same result, and does human
judgment agree with the checker?

## Scope and deviation

Config `configs/experiments/b16_lite_quality.yaml` calls for
deterministic quality evaluation and a 20-sample human spot-check
on B1+B9 outputs. Executed scope differed slightly, and that
deviation is not hidden:

- B9: deterministic checker rerun on 300 raw records plus a
  20-record human spot-check. Raw records came from local
  `results/b9_*/records.raw.jsonl`.
- B1: recorded summary audit only. B1 raw outputs were not
  available locally, so there was no B1 checker rerun and no B1
  human sample.
- The human sample is therefore B9-only, not B1+B9.

## B1 recorded quality audit

| Cell | Run | Requests | OK | Recorded quality rate | Derived pass over OK |
|---|---|---:|---:|---:|---:|
| classifier_original | b1_classifier_asconfig | 50 | 50 | 0.0 | 0/50 |
| classifier_label_fix_validation | b1_classifier_label_fix_validation | 50 | 50 | 1.0 | 50/50 |
| agent_json | b1_agent_json_asconfig | 50 | 50 | 0.24 | 12/50 |
| chat_long_output | b1_chat_long_output_asconfig | 50 | 48 | 1.0 | 48/48 |
| rag_long_input | b1_rag_long_input_asconfig | 50 | 50 | 0.24 | 12/50 |

Classifier label-fix validation is a separate addendum; the
original classifier 0/50 was not replaced by it. Chat long output
recorded 48 ok from 50 requests and quality rate 1.0; derived pass
is 48/48 ok. The denominator is not separately recorded in the
summary.

## B9 deterministic rerun

Checker: `src/serveverdict/quality/checks.py`, item bank:
`prompts/questions_rag.jsonl`. Each raw record `output_text` was
checked again and compared with recorded `quality.passed`.

| Cell | N | OK | Recorded pass | Rerun pass | Mismatch | Contains-expected |
|---|---:|---:|---:|---:|---:|---:|
| b9_q4_k_m_repeat0 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q4_k_m_repeat1 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q5_k_m_repeat0 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q5_k_m_repeat1 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q8_0_repeat0 | 50 | 50 | 12 | 12 | 0 | 50 |
| b9_q8_0_repeat1 | 50 | 50 | 12 | 12 | 0 | 50 |
| **Total** | **300** | **300** | **72** | **72** | **0** | **300** |

The checker was fully reproducible on this rerun: **0 mismatch /
300**. Recorded pass was only **72/300**, while contains-expected
was **300/300**. The difference is scorer format, not answer fact.

### Per item

| Item | Checker | Expected / terms | N | Rerun pass | Contains | Unique outputs |
|---|---|---|---:|---:|---:|---:|
| rag-001 | exact_match | 2011 | 72 | 0 | 72 | 1 |
| rag-002 | exact_match | dortmund | 78 | 0 | 78 | 1 |
| rag-003 | exact_match | vectra | 78 | 0 | 78 | 2 |
| rag-004 | required_terms | firmware + update | 72 | 72 | 72 | 3 |

`rag-001`, `rag-002`, and `rag-003` are exact-match. The model
gives a full sentence while expected is only a short answer, so
exact-match stayed at 0. `rag-004` is required-terms, so it passed
72/72.

### Per quant

| Quant | N | OK | Recorded pass | Rerun pass | Mismatch | Contains | Unique outputs |
|---|---:|---:|---:|---:|---:|---:|---:|
| q4_k_m | 100 | 100 | 24 | 24 | 0 | 100 | 4 |
| q5_k_m | 100 | 100 | 24 | 24 | 0 | 100 | 4 |
| q8_0 | 100 | 100 | 24 | 24 | 0 | 100 | 4 |

Checker pass and contains were equal across all three quants. On
this 4-item RAG bank, no quant quality difference was measured;
only wording differed.

### Unique outputs

There were only 7 unique item-output pairs across 300 records.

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

Selection rule: 5 records from each RAG item, total 20.
Deterministic rotation over sorted B9 cells, taking the first
occurrence of the item from each selected cell. Checker result was
hidden in the printed sample and the reference answer was shown.
All 7 unique outputs were covered in the 20 sample records. The
owner judged the 7 grouped unique outputs A-G, all correct, and
the judgment was expanded to the 20 records with identical
item-output. These are not 20 independent unique-answer judgments.

| Measure | Result |
|---|---:|
| Human correct | 20/20 records, 7/7 unique |
| Checker pass on sample | 5/20 |
| Contains-expected on sample | 20/20 |
| Human-checker agreement | 5/20 |
| Checker false-negative | 15/20 |
| Checker false-positive | 0/20 |

All 15 disagreements were exact-match false-negatives: H01-H15
answers were correct by human judgment, and the checker failed
them because of format. On H16-H20 required-terms, human and
checker both agreed on pass.

## Verdict

The deterministic checker is reproducible, but exact-match quality
rate is not the right headline for semantic quality on this
sentence-answer RAG workload. Reading **72/300 recorded pass**
alone would suggest quality is poor, while the human sample was
**20/20**, contains was **300/300**, and unique outputs differed
only in wording.

Recommendation: headline exact-match only where the output
contract enforces a short exact answer. For sentence RAG, report
checker type, contains/required-terms, unique outputs, and human
audit together. Contains is a substring diagnostic, not general
semantic quality proof; the expected term can also appear in a
wrong or negated context.

The quant verdict from B9 did not change: Q4/Q5/Q8 quality measured
equal on this bank, so the B9 Q4 speed/VRAM advantage remained the
decision.

## Limitations

- B1 raw outputs were not available locally, so B1 is a recorded-summary audit only: no deterministic rerun and no human sample for B1.
- Config describes a 20-sample human spot check on B1 and B9 outputs; executed human sample is B9-only because B1 raw outputs were unavailable.
- B9 RAG bank has only 4 items and temperature-0 repeats produced only 7 unique item-output pairs across 300 records.
- Human judgment was made on 7 grouped unique outputs and expanded to 20 sampled records; it is not 20 independent unique-answer judgments.
- Single human rater, reference answer shown, checker result hidden in the printed sample, no inter-rater agreement measured.
- Contains-expected is a substring diagnostic. It can false-positive when the expected term appears in a wrong or negated context, so it is not a general semantic quality proof.
- Exact-match false-negatives here are format failures: full-sentence answers contain the expected short answer but do not equal it.
- Chat long output quality_pass_rate is interpreted over n_ok=48, giving 48 derived passes from 50 requests; denominator is not separately recorded in the summary.

## Files and hashes

- Summary: `docs/b16_lite_quality_summary.json`
- Manifest: `docs/b16_lite_quality_manifest.json`
- Human sample local file: `results/b16_human_spot_check_sample.jsonl`
  sha256 `1ac61767ecfcc69509244c623849aefdc89889a4b465dd34425d76a32036a372`.
  `results/*` is gitignored, so the sample and raw records do not
  go to GitHub.
- Config sha256: `d8cc528b0c61b8ce52bcff7c47c7c5cb8fd4bfc98f4985c82027a1c4c239e9d0`
- Checker sha256: `d52b09ec07c7315cfa50f9ea524654447002779507b00fee83126127e9685d05`
- Item bank sha256: `731c895e8e947730226b5a9f2966778ae141156699d25845b078140ac16eadad`
- B9 raw cell hashes and B1 summary hashes are in the manifest.
