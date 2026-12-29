# Prompt artifacts

The four JSONL banks and `mixed_seed.json` are committed sample data (four items per
workload). The P0 target of 190 items is not represented as complete.

`rag_prefix_512.txt`, `rag_prefix_2k.txt`, `rag_prefix_3k.txt`, `rag_prefix_4k.txt`, and
`rag_prefix_8k.txt` are generated artifacts, not hand-written placeholders. Build them
with a real model tokenizer using `python scripts/build_prompts.py prefixes`; then run
`python scripts/build_prompts.py check`. Stub builds are refused by default and fail
integrity checks. Prefix files and `prefix_build_report.json` are committed; run `python scripts/build_prompts.py check` to verify them.
