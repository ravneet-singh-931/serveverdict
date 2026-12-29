# Build-pack conflicts found during assembly

The root `ASSEMBLY_PROMPT.md` is the assembly authority. Where its corrections conflict
with an older pack passage, the correction is applied and the conflict is recorded
here rather than silently guessing at an experiment or schema redesign.

| Conflict | Assembly handling | Owner decision / status |
|---|---|---|
| Part 1/Part 3 use `calculated`, `explained`, `derived`, and `high/medium/low/inconclusive` confidence values; the root correction permits only `measured`, `simulated`, `theoretical`, `shakedown`. | Schemas and verdict code use the four allowed values; formula/simulator evidence remains separately described in prose. | Pack owner may revise the older schema passages. |
| The root correction says “B16 speculative decoding is vLLM work”; Part 1 defines B16-lite as deterministic quality checks on both backends and defines B18 as vLLM n-gram speculative decoding. Part 6C’s draft runbook also mislabels B16 as speculative. | No experiment IDs were renumbered. The vLLM B18 config and compatibility simulator remain vLLM-only; B16-lite remains quality-only in the assembled configs/docs. | Confirm whether the correction intended to rename B18 to B16 or merely to prohibit an Ollama speculative arm. |
| The embedded Part 6C assembly draft describes the queue-cap fix as open-loop; the root correction explicitly assigns `max_queue_len=0` to the continuous-batching simulator. | `continuous_batching.py` treats zero as explicitly unbounded and has a regression test. Open-loop shed behavior is tested separately. | None for this assembly; follow the root correction. |
| The embedded Part 6C export snippet resets a corrupt `SYNC_INDEX.json`; the root correction requires fail-closed behavior. | Export verifies before mutation, returns errors, and the CLI exits nonzero on corruption. | None for this assembly. |
| The embedded Part 6C draft allows an expected effect to be upgraded when directly computed from measured summaries; the root correction/user constraint keeps `expected_effect` theoretical until an A/B rerun. | Verdict expected effects are always prefixed `[theoretical]`; tests cover this. | None for this assembly. |
| Part 1 lists four prefix files, while Part 2 adds the required B8 3K file. Part 3 also permits pre-Day-1 artifact tests to skip. | The builder targets all five files (512, 2k, 3k, 4k, 8k), but no unverified stub artifacts are committed. | Prefix files and report are now committed; verify current artifacts with `python scripts/build_prompts.py check`. |
