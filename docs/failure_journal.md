# ServeVerdict Failure Journal (D30)

Failures and known risks are data. No GPU failure entries exist in this assembly;
fewer than five real GPU failures have occurred. The entries below are known
build-pack issues/risks, not invented GPU outcomes. Dates that were not recorded
are explicitly marked `pre-GPU unknown` rather than assigned a fabricated date.

## Schema

| field | content |
|---|---|
| id | FJ-NNN |
| date | real date of occurrence/discovery, or `pre-GPU unknown` |
| area | module / experiment / infrastructure |
| severity | blocker | major | minor |
| status | open | resolved | blocked | wontfix |
| symptom | observed symptom or documented risk |
| evidence | paths to raw records, logs, or pack references |
| root_cause | best current understanding, or `unknown` |
| resolution | action taken or required |
| impact | claims/cells affected |

## Entries

### FJ-001 — packaging scaffold
- date: 2026-12-26 · area: packaging · severity: blocker · status: resolved
- symptom: the scaffold referenced a README that had not yet been created.
- evidence: `docs/build-pack/part3_scaffold.md`; `pyproject.toml`; `README.md`; successful `pip install -e .` during assembly.
- root_cause: missing scaffold file. resolution: created README and verified the editable install.
- impact: installation is verified; no GPU result is implied.

### FJ-002 — async test configuration
- date: 2026-12-26 · area: test configuration · severity: major · status: resolved
- symptom: async tests need strict pytest-asyncio configuration.
- evidence: `docs/build-pack/part3_scaffold.md`; `pyproject.toml`; `requirements-dev.txt`; passing async pytest tests during assembly.
- root_cause: missing async test plugin/configuration. resolution: retained strict asyncio mode and ran the suite successfully.
- impact: CI async tests are verified in the assembly environment; no GPU result is implied.

### FJ-003 — B13 config typo
- date: pre-GPU unknown · area: configs · severity: blocker · status: resolved
- symptom: the Part 3 draft contained `quantization: "aww"` for B13.
- evidence: `docs/build-pack/part3_scaffold.md`; `configs/experiments/b13_mixed_batching.yaml`.
- root_cause: draft typo. resolution: ship only `quantization: "awq"`; config integrity tests cover it.
- impact: Session C config would have been invalid without the correction.

### FJ-004 — Ollama forced length
- date: pre-GPU unknown · area: Ollama backend · severity: major · status: open (by design)
- symptom: Ollama native generation does not provide the vLLM `min_tokens` forced-length control.
- evidence: `docs/build-pack/part1_brief.md` D16; `src/serveverdict/cli.py`.
- root_cause: backend capability difference. resolution: B3 remains vLLM-only; CLI rejects unapproved Ollama forced-length requests.
- impact: forced-length cells cannot be claimed on Ollama.

### FJ-005 — Ollama engine metrics
- date: pre-GPU unknown · area: Ollama backend · severity: minor · status: open (by design)
- symptom: no Ollama Prometheus engine-metrics hook is provided.
- evidence: `docs/build-pack/part5b_cli_export.md`; `src/serveverdict/cli.py`.
- root_cause: backend instrumentation difference. resolution: attach a no-metrics caveat and degrade queueing evidence.
- impact: no server-side queue gauges or queueing claim for Ollama runs.

### FJ-006 — corrected prefill simulator
- date: pre-GPU unknown · area: simulators/prefill_saturation · severity: blocker · status: resolved
- symptom: an early draft imported a nonexistent `_unused_placeholder`.
- evidence: `docs/build-pack/part6b_simulators.md`; `src/serveverdict/simulators/prefill_saturation.py`.
- root_cause: rejected draft. resolution: ship only the corrected module importing `md1_wait_s` from `calculators.latency`.
- impact: invalid draft must not be restored.

### FJ-007 — Day-1 verification pins
- date: pre-GPU unknown · area: Day-1 verification · severity: major · status: open (config pins only)
- symptom: model/tokenizer revision fields and smoke `actual_server_behavior` still contain TODO_VERIFY_DAY1 in config, even though later B proofs ran real servers.
- evidence: `configs/models.yaml`; `configs/smoke.yaml`; `docs/decision_log.md`.
- root_cause: revision SHAs were not recorded into config. resolution: fill only from observed manifest/server evidence; do not invent pins.
- impact: later B proofs ran real servers and are documented in the README proof index; remaining risk is config-level revision pinning, not a current GPU blocker.

### FJ-008 — cross-module drift fixes
- date: 2026-12-26 · area: cross-module drift · severity: major · status: resolved
- symptom: the pack identified raw-record, quality-denominator, health-method, final-usage, num_ctx, export, sweep, index, cost, KV-signature, and queue-cap drift.
- evidence: `ASSEMBLY_PROMPT.md`; `tests/`; `src/serveverdict/`; final `pytest -q` = 144 passed, 0 failed, 1 skipped; final `ruff check .` = All checks passed.
- root_cause: chunk coordination drift. resolution: closed each item with the assembly tests and recorded remaining pack conflicts separately.
- impact: CI interface fixes are verified; later B proofs provide real GPU/server evidence.

### FJ-009 — tokenizer-verified prefix artifacts
- date: 2026-12-26 · area: prompts / prefix-dependent runs · severity: blocker · status: resolved
- symptom: at assembly time, workload configs referenced prefix files that had not been generated; no real tokenizer build was possible in that environment.
- evidence: `prompts/README.md`; `configs/workloads/rag_long_input.yaml`; `configs/workloads/rag_shared_prefix.yaml`; `docs/smoke_verification.md`.
- root_cause: the assembly environment could not build tokenizer-verified prefixes. resolution: prefix files and `prompts/prefix_build_report.json` were later generated and committed; verify current artifacts with `python scripts/build_prompts.py check`.
- impact: RAG/prefix proofs are no longer blocked by missing prefix artifacts.
