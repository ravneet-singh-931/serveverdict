# Coverage matrix

| Area | Implementation | Evidence label | Artifact / test |
|---|---|---|---|
| Schemas and raw records | `metrics/records.py`, `runner/core.py` | measured when from real runs | `tests/test_schemas.py`, `tests/test_runner.py` |
| Aggregation and goodput | `metrics/aggregate.py` | measured or theoretical evidence | `tests/test_goodput.py`, `tests/test_runner.py` |
| Quality checks | `quality/checks.py` | measured when evaluated on run output | `tests/test_runner.py`, `tests/test_output_len.py` |
| Closed/open runners | `runner/` | measured or simulated by caller | `tests/test_runner.py`, `tests/test_open_loop.py` |
| vLLM and Ollama clients | `client/` | simulated contract tests; real server behavior unverified | `tests/test_clients.py` |
| Verdict rules | `verdict/rules.py` | theoretical expected effects | `tests/test_verdict_rules.py` |
| Calculators | `calculators/` | theoretical | `tests/test_calculators.py` |
| Simulators | `simulators/` | simulated | `tests/test_simulators.py` |
| Export integrity | `export_results.py`, `scripts/export_results.py` | measured file hashes | `tests/test_export.py` |
| Smoke and prefix defaults | `configs/smoke.yaml`, `configs/engines/` | static config; actual server behavior `TODO_VERIFY_DAY1` | `tests/test_smoke_config.py`, `docs/smoke_verification.md` |
| Prompt artifacts | `scripts/build_prompts.py`, `prompts/` | theoretical token counts when built | `tests/test_prompt_integrity.py` |

The matrix describes implementation coverage, not measured experimental completion.
P0 GPU experiments and their measured tables remain pending.
