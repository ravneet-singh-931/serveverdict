# ServeVerdict methodology

ServeVerdict compares a workload and serving configuration without turning simulator
output into measurements. A run records its environment, raw request records, manifest,
summary, and SHA-256 index. Closed-loop and open-loop timing use monotonic durations;
wall-clock timestamps are recorded separately.

## Evidence and confidence

- `measured`: observations from real run records.
- `simulated`: deterministic toy-model output; never a headline measurement.
- `theoretical`: formula or expected effect awaiting an A/B rerun.
- `shakedown`: non-T4 pipeline debugging, excluded from headline results.

Tokenizer counts and formula-derived values use `theoretical` artifact metadata; they
do not promote a run's confidence label. Expected effects from verdict recommendations
remain `theoretical` until a same-session A/B rerun supports a measured effect.

## Protocol

- Same-session, same-GPU A/B is the protocol target; fresh server per headline arm where required. Completed proofs that reuse earlier arms must disclose the exception in the proof doc, as B10 does.
- Temperature 0, fixed seeds, and pinned revisions where verified. Model/tokenizer
  revision fields in `configs/models.yaml` still contain `TODO_VERIFY_DAY1`; do not
  claim config-level revision pinning from those fields.
- Warmup records are separate from measured aggregates. Open-loop summaries use the
  steady window while raw records retain every measured arrival.
- Quality checks are deterministic only; no LLM judge. Quality rates use the complete
  ok-record denominator or are `None` when coverage is incomplete.
- Raw artifacts are append-only. A corrupt or tampered `SYNC_INDEX.json` stops export.
- Localhost only for self-hosted engines. No real server, GPU, or network is needed by CI.

## Reporting

Percentiles use linear interpolation over ok records. Decode TPS is
`(output_tokens - 1) / decode_s` when at least two output tokens exist. Goodput uses
the offered denominator and the workload SLO; short outputs do not apply the decode-TPS
SLO. Repeats and bootstrap intervals are reported where collected; single-run proofs are labeled as single-run evidence and do not claim repeat or bootstrap support.
