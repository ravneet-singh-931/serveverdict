# Prefix source plan (prompts/sources)

This file is the prefix source plan required by the Part 2 build pack.

## Policy (locked for P0)

- Every token of prefix text is synthetic: it is either written directly for
  this project (the seed file below) or composed procedurally from that seed
  by scripts/build_prompts.py.
- No Wikipedia, no scraped web pages, no books, no third-party corpora of
  any kind.
- Because we use only text written for this project, we make no licensing
  claims and we need none. We also claim nothing about the license status of
  corpora we did not use.
- If a public-domain source is ever added later, it must carry a provenance
  note in this file (source, retrieval date, license basis) and a
  decision-log entry. Until then there are none.

## Why synthetic is enough

Prefixes exist to control input length and prefix-cache behavior, not to
test world knowledge. RAG questions are grounded in the CORE facts that
appear at the start of every prefix, so answers stay checkable while the
prefix text is fully ours.

## The seed file

- synthetic_kb_seed.md is the only source text. It describes a fictional
  company, Meridian Controls. All facts in it are invented.
- ## CORE — facts copied verbatim into every prefix, so RAG answers hold at
  every prefix size.
- ## FILLER — paragraphs composed by seeded permutation and repetition to
  reach each token target. Repetition is intentional and harmless.
- Parser rules: CORE uses "- " bullets; FILLER uses plain paragraphs
  separated by blank lines.
- Keep sentences short (under about 25 words). The builder trims prefixes at
  sentence boundaries to land within target +/- 50 tokens, so long sentences
  can break the tolerance and the build fails loudly on purpose.

## Generated files (build artifacts — do not hand-edit)

prompts/rag_prefix_512.txt, rag_prefix_2k.txt, rag_prefix_3k.txt,
rag_prefix_4k.txt, rag_prefix_8k.txt.

- The _3k file exists for B8 (decision D21 asks for a 3K prefix) even though
  the v1 tree listed only four sizes; record this in docs/decision_log.md
  when that file is created (Part 3 or Part 6).
- Build (Day 1, needs network for the tokenizer):
  python scripts/build_prompts.py prefixes
- Re-verify: python scripts/build_prompts.py check
- Prefix files must only be built with the real model tokenizer
  (--tokenizer auto). Stub-mode builds are refused unless explicitly forced,
  and stub-built files must never be committed.

## Tokenizer

- Prefixes are verified with the model tokenizer at build time. Token counts
  printed by the builder are labeled theoretical (computed, not measured).
- Model id and revision come from configs/models.yaml; the revision is
  TODO_VERIFY_DAY1 until pinned on Day 1. Until then the builder uses the
  default branch revision and says so in its output.
- Prefix size is the prefix file itself. Total input tokens per request also
  include the question wrapper added by prompting.py; run manifests record
  engine-reported input_tokens (decision D10).
