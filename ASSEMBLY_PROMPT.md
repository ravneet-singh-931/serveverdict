# ServeVerdict Assembly Prompt

> Historical assembly record from 2026-12-26. TBD/no-push/prefix statements below describe assembly time, not the current repo. Current proof status is in the README proof index.

Read this file first.
Then read docs/build-pack/part1_brief.md to part6c_docs.md in order.
Assemble the ServeVerdict repo from the build pack.

## Corrections

- Follow Part 1 repo tree exactly, including src layout and prompt bank paths.
- CLI flags and runbook examples must match exactly.
- B16 speculative decoding is vLLM work, not Ollama.
- Confidence labels only: measured, simulated, theoretical, shakedown.
- max_queue_len=0 fix is in continuous_batching simulator.
- Verify prefix caching default in smoke. Record actual server behavior.
- Failure journal dates must be real or marked pre-GPU unknown.
- Do not include rejected Part 4 chunk 3 v1 or v2.
- Use corrected prefill_saturation.py only.

## Hard Rules

- Do not delete main files.
- Do not redesign the project.
- Do not invent measured results.
- README measured tables stay TBD.
- Never upgrade confidence labels.
- Simulator output stays simulated.
- Verdict expected effect stays theoretical until A/B rerun.
- Tests must be CI-safe: no GPU, no network, no real servers.
- Stop and report conflicts instead of guessing.

## Build Order

1. Package scaffold and configs from Part 1.
2. Dataset and prompt banks from Part 2.
3. Scaffold patch and base interfaces from Part 3.
4. Metrics and quality from Part 4A.
5. Runner from Part 4B.
6. Prompting and clients from Part 5A.
7. Env capture, CLI, export from Part 5B.
8. Verdict and calculators from Part 6A.
9. Simulators from Part 6B.
10. Docs, runbook, failure journal, README from Part 6C.

## Fix List

Close each fix with a test:

1. RunResult.raw_records semantics correct.
2. Per-workload quality_pass_rate correct.
3. Client health method name is check_health().
4. vLLM final usage metadata emitted even with empty choices.
5. Ollama num_ctx set on actual requests.
6. Prompt renderer preserves exact prefix and input. Unknown template_id fails.
7. Export import path works after pip install -e .
8. Rate sweep exports every cell, not only last cell.
9. Corrupt SYNC_INDEX.json fails closed.
10. Verdict expected_effect labeled theoretical.
11. Blended cost formula correct, no hardcoded prices.
12. KV calculator signature verified from Part 3.
13. Continuous batching max_queue_len=0 bug fixed.

## Deferred Tests To Write

Write tests from actual assembled code:

- Percentiles, stats, bootstrap CI
- Output length compliance and TPS caveat
- Goodput and SLO gates
- Counter deltas and gauge sampling
- Timestamps and empty first chunk
- Budget, rolling timeout, session clock
- Workload planner and mixed planner
- Smoke config gates
- Open loop shed and steady window
- Closed loop, warmup separation, error records
- Client contention check
- Finalize run quality denominator
- vLLM and Ollama client mocked HTTP
- Verdict rules and inconclusive paths
- Calculators latency, cost, GPU fit
- All six simulators determinism and invalid inputs
- Export append-only and tampered index

## Run Commands

Run in this order:

pip install -e .
ruff check .
pytest -q

## Final Report Required

1. Files created
2. Fix list status with test names
3. Tests passed and failed count
4. Ruff result
5. Install result
6. Remaining risks
7. Pack conflicts found
