#!/usr/bin/env python3
"""build_prompts.py -- Build and verify ServeVerdict prompt prefix files.

Subcommands:
  prefixes  Build prompts/rag_prefix_*.txt from prompts/sources/ and verify.
  check     Validate committed prompt artifacts (item banks, mixed seed,
            prefix build report). No network needed; --recount re-verifies
            token counts with the real tokenizer (network required).

Labels: every token count produced here is "theoretical" (computed with the
model tokenizer). Nothing in this script is "measured".

Rules (Part 2 spec):
- Prefixes are built from synthetic source text only (prompts/sources/).
- Prefix targets: 512, 2048, 3072, 4096, 8192 tokens, tolerance +/- 50.
  (3072 exists for B8 per D21; see decision log.)
- Prefixes must be built with the real model tokenizer. Stub builds are
  refused unless --force-stub is given, and stub artifacts FAIL `check`,
  so they cannot be committed unnoticed.
- Item JSONL banks are hand-maintained sample banks; this script validates
  them, it does not generate them. The 190-item batch plan is Part 6.

Exit codes: 0 ok, 1 validation/build failure, 2 usage error.
Run from anywhere; paths resolve relative to this file's location.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PROMPTS_DIR = REPO_ROOT / "prompts"
SOURCES_DIR = PROMPTS_DIR / "sources"
SEED_FILE = SOURCES_DIR / "synthetic_kb_seed.md"
MODELS_YAML = REPO_ROOT / "configs" / "models.yaml"
BUILD_REPORT = PROMPTS_DIR / "prefix_build_report.json"

PREFIX_TARGETS = [
    ("rag_prefix_512.txt", 512),
    ("rag_prefix_2k.txt", 2048),
    ("rag_prefix_3k.txt", 3072),   # for B8 per D21
    ("rag_prefix_4k.txt", 4096),
    ("rag_prefix_8k.txt", 8192),
]
PREFIX_TOLERANCE = 50
MAX_SENTENCE_WORDS = 30
PARAGRAPH_SENTENCES = 4
COMPOSE_SEED = 20240601

QUALITY_TYPES = ("exact_match", "json_schema", "required_terms", "regex_fields")
ITEM_BANKS = [
    "questions_rag.jsonl",
    "questions_chat.jsonl",
    "tasks_classifier.jsonl",
    "tasks_agent_json.jsonl",
]
MIXED_SEED_FILE = "mixed_seed.json"


class BuildError(Exception):
    """Any build or validation failure (exit code 1)."""


# --------------------------------------------------------------------------
# Seed parsing and prefix composition (pure, testable)
# --------------------------------------------------------------------------

def parse_seed(text: str):
    """Parse the seed markdown. Returns (core_bullets, filler_paragraphs).

    CORE section: lines starting with "- " are bullets, copied verbatim.
    FILLER section: plain paragraphs separated by blank lines.
    Everything else (title, intro) is ignored.
    """
    section = None
    core: list[str] = []
    filler: list[str] = []
    current: list[str] = []

    def flush():
        nonlocal current
        if current and section == "filler":
            filler.append(" ".join(current))
        current = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            flush()
            name = stripped[3:].strip().lower()
            if name.startswith("core"):
                section = "core"
            elif name.startswith("filler"):
                section = "filler"
            else:
                section = None
            continue
        if section == "core":
            if stripped.startswith("- "):
                core.append(stripped[2:].strip())
        elif section == "filler":
            if not stripped:
                flush()
            elif not stripped.startswith("#"):
                current.append(stripped)
    flush()

    if not core:
        raise BuildError("no CORE bullets found in seed file")
    if not filler:
        raise BuildError("no FILLER paragraphs found in seed file")
    return core, filler


def sentences_from_paragraphs(paragraphs):
    """Split filler paragraphs into sentences at period boundaries."""
    out = []
    for para in paragraphs:
        for sent in re.split(r"(?<=[.])\s+", para.strip()):
            sent = sent.strip()
            if sent:
                out.append(sent)
    return out


def _render_head(core_bullets):
    lines = ["Meridian Controls product and operations reference.", "",
             "Core facts:"]
    lines += [f"- {b}" for b in core_bullets]
    lines += ["", "Operations notes:", ""]
    return "\n".join(lines)


def _render_body(sentences):
    paras = []
    for j in range(0, len(sentences), PARAGRAPH_SENTENCES):
        paras.append(" ".join(sentences[j:j + PARAGRAPH_SENTENCES]))
    return "\n\n".join(paras)


def compose_prefix(core_bullets, filler_paragraphs, target_tokens, count_fn,
                   seed=COMPOSE_SEED):
    """Return (text, counted_tokens) with |counted - target| <= tolerance.

    Deterministic for a given seed. count_fn: str -> int (tokenizer length).
    Raises BuildError if the seed cannot satisfy the target.
    """
    sentences = sentences_from_paragraphs(filler_paragraphs)
    if not sentences:
        raise BuildError("no filler sentences parsed from seed")
    for sent in sentences:
        if len(sent.split()) > MAX_SENTENCE_WORDS:
            raise BuildError(
                f"filler sentence exceeds {MAX_SENTENCE_WORDS} words "
                f"(tolerance risk): {sent[:70]!r}"
            )
    head = _render_head(core_bullets)
    head_count = count_fn(head)
    if head_count > target_tokens - PREFIX_TOLERANCE:
        raise BuildError(
            f"core block alone is {head_count} tokens; target "
            f"{target_tokens} too small (need target - tolerance >= head)"
        )
    rng = random.Random(seed)
    pool = list(sentences)
    rng.shuffle(pool)

    # Fast approximate fill using per-sentence counts...
    approx = head_count
    body: list[str] = []
    i = 0
    while approx < target_tokens:
        sent = pool[i % len(pool)]
        i += 1
        body.append(sent)
        approx += count_fn(sent)

    # ...then exact fix-up using full-text counts (tokenizers are not
    # additive across joins). Sentence size <= ~40 tokens and the window is
    # 100 tokens wide, so this loop always terminates.
    while True:
        text = head + "\n" + _render_body(body) if body else head
        n = count_fn(text)
        if n > target_tokens + PREFIX_TOLERANCE:
            if not body:
                raise BuildError("cannot shrink below tolerance; head too large")
            body.pop()
            continue
        if n < target_tokens - PREFIX_TOLERANCE:
            body.append(pool[i % len(pool)])
            i += 1
            continue
        return text, n


# --------------------------------------------------------------------------
# Tokenizer loading
# --------------------------------------------------------------------------

def stub_count_fn(text: str) -> int:
    """Deterministic word-count approximation. NOT a tokenizer."""
    return len(text.split())


def _read_models_yaml():
    if not MODELS_YAML.exists():
        return {}
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise BuildError(
            "pyyaml is required to read configs/models.yaml "
            "(see requirements.txt)"
        ) from exc
    with open(MODELS_YAML, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}


def resolve_tokenizer_spec(cli_value):
    """Return (model_id, revision, note). cli_value: auto | stub | HF id.

    'auto' reads configs/models.yaml. Canonical keys (locked by this part,
    Part 3 will use the same): models.primary.id, models.primary.revision,
    models.primary.tokenizer_revision. Revision values starting with TODO
    (TODO_VERIFY_DAY1) fall back to the default branch with a warning.
    """
    if cli_value == "stub":
        return None, None, "stub (word-count approximation; NOT tokenizer-verified)"
    if cli_value and cli_value != "auto":
        return cli_value, None, f"explicit id from --tokenizer {cli_value}"
    cfg = _read_models_yaml()
    primary = (cfg.get("models") or {}).get("primary") or {}
    model_id = primary.get("id")
    revision = primary.get("tokenizer_revision") or primary.get("revision")
    if not model_id:
        raise BuildError(
            "could not resolve tokenizer id from configs/models.yaml; "
            "pass --tokenizer <hf-model-id> explicitly"
        )
    note = f"configs/models.yaml primary: {model_id}"
    if not revision or str(revision).startswith("TODO"):
        revision = None
        note += (" (revision TODO_VERIFY_DAY1: using default branch; "
                 "counts provisional until pinned)")
    else:
        note += f" (tokenizer revision {revision})"
    return model_id, revision, note


def load_real_count_fn(model_id, revision):
    """Load the model tokenizer; returns count_fn: str -> int.

    Convention: add_special_tokens=False. The prefix target refers to the
    raw prefix file content only; chat-template tokens are added later by
    src/serveverdict/prompting.py (Part 5) and engine-reported input_tokens
    are the measured truth (D10).
    """
    try:
        from transformers import AutoTokenizer  # type: ignore
    except ImportError as exc:
        raise BuildError(
            "transformers is required for real tokenizer verification "
            "(see requirements.txt)"
        ) from exc
    tok = AutoTokenizer.from_pretrained(model_id, revision=revision)

    def count(text: str) -> int:
        return len(tok.encode(text, add_special_tokens=False))

    return count


# --------------------------------------------------------------------------
# Item bank and mixed-seed validation (pure, testable)
# --------------------------------------------------------------------------

def validate_item(item, source):
    """Validate one item dict. Returns a list of error strings (empty = ok)."""
    if not isinstance(item, dict):
        return [f"{source}: item is not a JSON object"]
    errors = []
    for field in ("id", "input", "expected", "quality_type", "quality_params"):
        if field not in item:
            errors.append(f"{source}: missing field {field!r}")
    if errors:
        return errors
    iid = item["id"]
    if not isinstance(iid, str) or not iid:
        errors.append(f"{source}: id must be a non-empty string")
    if not isinstance(item["input"], str) or not item["input"].strip():
        errors.append(f"{source}[{iid}]: input must be a non-empty string")
    qt = item["quality_type"]
    if qt not in QUALITY_TYPES:
        errors.append(
            f"{source}[{iid}]: quality_type {qt!r} not in {QUALITY_TYPES}")
        return errors
    params = item["quality_params"]
    if not isinstance(params, dict):
        errors.append(f"{source}[{iid}]: quality_params must be an object")
        return errors
    expected = item["expected"]
    if qt == "exact_match":
        if not isinstance(expected, str) or not expected:
            errors.append(
                f"{source}[{iid}]: exact_match requires a non-null string expected")
        normalize = params.get("normalize", "none")
        if normalize not in ("none", "lower_strip_punct"):
            errors.append(
                f"{source}[{iid}]: normalize must be 'none' or 'lower_strip_punct'")
    else:
        if expected is not None:
            errors.append(
                f"{source}[{iid}]: expected must be null for quality_type {qt}")
        if qt == "json_schema":
            schema = params.get("schema")
            if not isinstance(schema, dict) or "type" not in schema:
                errors.append(
                    f"{source}[{iid}]: json_schema requires a schema object "
                    "with a 'type' key")
        elif qt == "required_terms":
            terms = params.get("terms")
            if (not isinstance(terms, list) or not terms
                    or not all(isinstance(t, str) and t for t in terms)):
                errors.append(
                    f"{source}[{iid}]: required_terms requires a non-empty "
                    "list 'terms' of non-empty strings")
            mode = params.get("mode", "all")
            if mode not in ("all", "any"):
                errors.append(f"{source}[{iid}]: mode must be 'all' or 'any'")
            if not isinstance(params.get("case_sensitive", False), bool):
                errors.append(f"{source}[{iid}]: case_sensitive must be a boolean")
        elif qt == "regex_fields":
            fields = params.get("fields")
            if not isinstance(fields, dict) or not fields:
                errors.append(
                    f"{source}[{iid}]: regex_fields requires a non-empty "
                    "'fields' object")
            else:
                for key, pattern in fields.items():
                    if not isinstance(key, str) or not key:
                        errors.append(
                            f"{source}[{iid}]: field name must be a non-empty string")
                    if not isinstance(pattern, str) or not pattern:
                        errors.append(
                            f"{source}[{iid}]: pattern for {key!r} must be a "
                            "non-empty string")
                        continue
                    try:
                        re.compile(pattern)
                    except re.error as exc:
                        errors.append(
                            f"{source}[{iid}]: invalid regex for field {key!r}: {exc}")
    return errors


def load_bank(path: Path):
    """Load one JSONL bank. Returns (items, errors)."""
    errors = []
    items = []
    text = path.read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        source = f"{path.name}:{lineno}"
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{source}: invalid JSON ({exc})")
            continue
        items.append(item)
        errors.extend(validate_item(item, source))
    if not items:
        errors.append(f"{path.name}: no items found")
    return items, errors


def validate_banks(bank_paths):
    """Validate item banks together. Returns (known_ids, quality_types_seen,
    per_file_counts, errors). Item ids must be globally unique across banks."""
    errors = []
    known_ids = set()
    quality_types_seen = set()
    counts = {}
    for path in bank_paths:
        if not path.exists():
            errors.append(f"missing item bank: {path}")
            continue
        items, errs = load_bank(path)
        errors.extend(errs)
        counts[path.name] = len(items)
        for item in items:
            if not isinstance(item, dict):
                continue
            iid = item.get("id")
            if isinstance(iid, str):
                if iid in known_ids:
                    errors.append(f"duplicate item id: {iid!r}")
                known_ids.add(iid)
            qt = item.get("quality_type")
            if qt in QUALITY_TYPES:
                quality_types_seen.add(qt)
    return known_ids, quality_types_seen, counts, errors


def validate_mixed_seed(data, known_ids, source=MIXED_SEED_FILE):
    """Validate the mixed workload seed object against known item ids."""
    if not isinstance(data, dict):
        return [f"{source}: not a JSON object"]
    errors = []
    for field in ("version", "seed", "ratio_short", "short_pool", "long_pool"):
        if field not in data:
            errors.append(f"{source}: missing field {field!r}")
    if errors:
        return errors
    ratio = data["ratio_short"]
    if not isinstance(ratio, (int, float)) or not (0.0 < float(ratio) <= 1.0):
        errors.append(f"{source}: ratio_short must be a number in (0, 1]")
    if not isinstance(data["seed"], int) or isinstance(data["seed"], bool):
        errors.append(f"{source}: seed must be an integer")
    short = data["short_pool"]
    long_pool = data["long_pool"]
    for name, pool in (("short_pool", short), ("long_pool", long_pool)):
        if not isinstance(pool, list) or not pool:
            errors.append(f"{source}: {name} must be a non-empty list")
        elif not all(isinstance(x, str) for x in pool):
            errors.append(f"{source}: {name} must contain only strings")
    if isinstance(short, list) and isinstance(long_pool, list):
        overlap = set(short) & set(long_pool)
        if overlap:
            errors.append(f"{source}: pools overlap: {sorted(overlap)}")
        for name, pool in (("short_pool", short), ("long_pool", long_pool)):
            for iid in pool:
                if iid not in known_ids:
                    errors.append(
                        f"{source}: {name} references unknown item id {iid!r}")
    return errors


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def cmd_prefixes(args) -> int:
    if not SEED_FILE.exists():
        raise BuildError(f"missing seed source: {SEED_FILE}")
    core, filler = parse_seed(SEED_FILE.read_text(encoding="utf-8"))

    if args.tokenizer == "stub":
        if not args.force_stub:
            raise BuildError(
                "refusing stub-mode prefix build: prefixes must be "
                "tokenizer-verified. Use --force-stub ONLY for local pipeline "
                "debugging; stub-built files must never be committed "
                "(check mode will fail on them)."
            )
        mode = "stub"
        count_fn = stub_count_fn
        tokenizer_meta = {"id": None, "revision": None,
                          "note": "stub word-count approximation"}
        note = "STUB MODE -- not tokenizer-verified"
    else:
        mode = "real"
        model_id, revision, note = resolve_tokenizer_spec(args.tokenizer)
        count_fn = load_real_count_fn(model_id, revision)
        tokenizer_meta = {"id": model_id, "revision": revision or "default",
                          "add_special_tokens": False}

    files_report = []
    for fname, target in PREFIX_TARGETS:
        text, n = compose_prefix(core, filler, target, count_fn)
        out = PROMPTS_DIR / fname
        out.write_text(text, encoding="utf-8")
        disk_n = count_fn(out.read_text(encoding="utf-8"))
        if disk_n != n:
            raise BuildError(f"{fname}: re-count from disk mismatch "
                             f"{disk_n} != {n}")
        files_report.append({
            "file": f"prompts/{fname}",
            "target_tokens": target,
            "counted_tokens": n,
            "tolerance_tokens": PREFIX_TOLERANCE,
            "sha256": _sha256(out),
        })
        print(f"[built] prompts/{fname}: {n} tokens "
              f"(target {target} +/- {PREFIX_TOLERANCE}) [{mode}]")

    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "tokenizer": tokenizer_meta,
        "tokenizer_source_note": note,
        "label": "theoretical",
        "compose_seed": COMPOSE_SEED,
        "files": files_report,
    }
    if mode == "stub":
        report["warning"] = ("stub mode: NOT tokenizer-verified; "
                             "do not commit these artifacts")
    BUILD_REPORT.write_text(json.dumps(report, indent=2) + "\n",
                            encoding="utf-8")
    print(f"[report] {BUILD_REPORT.relative_to(REPO_ROOT)}")
    print(f"[note] tokenizer: {note}")
    print("[note] token counts above are theoretical (tokenizer), not measured")
    print("[next] run: python scripts/build_prompts.py check")
    print("[next] commit prompts/rag_prefix_*.txt and "
          "prompts/prefix_build_report.json together")
    return 0


def check_prefix_artifacts(recount: bool):
    """Structural validation of committed prefix artifacts.

    No tokenizer is loaded unless recount=True (network needed).
    """
    errors = []
    if not BUILD_REPORT.exists():
        return ["missing prompts/prefix_build_report.json "
                "(run: python scripts/build_prompts.py prefixes)"]
    try:
        report = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"prefix_build_report.json: invalid JSON ({exc})"]
    if report.get("mode") != "real":
        errors.append(
            "prefix artifacts were built in stub mode: stub-built files must "
            "never be committed. Rebuild with the real tokenizer: "
            "python scripts/build_prompts.py prefixes")
    files = report.get("files") or []
    if not files:
        errors.append("prefix_build_report.json: no files recorded")
    count_fn = None
    if recount:
        model_id, revision, _note = resolve_tokenizer_spec("auto")
        count_fn = load_real_count_fn(model_id, revision)
    for entry in files:
        if not isinstance(entry, dict):
            errors.append("prefix_build_report.json: malformed file entry")
            continue
        rel = entry.get("file", "")
        path = REPO_ROOT / rel
        if not path.exists():
            errors.append(f"missing prefix file: {rel}")
            continue
        if _sha256(path) != entry.get("sha256"):
            errors.append(f"{rel}: sha256 mismatch vs build report "
                          "(file edited after build?)")
        target = entry.get("target_tokens")
        counted = entry.get("counted_tokens")
        if not isinstance(target, int) or not isinstance(counted, int):
            errors.append(f"{rel}: malformed target/counted tokens in report")
            continue
        if abs(counted - target) > PREFIX_TOLERANCE:
            errors.append(f"{rel}: recorded {counted} tokens outside target "
                          f"{target} +/- {PREFIX_TOLERANCE}")
        if count_fn is not None:
            live = count_fn(path.read_text(encoding="utf-8"))
            if live != counted:
                errors.append(f"{rel}: live recount {live} != recorded {counted}")
            else:
                print(f"[ok] {rel}: recount {live} tokens (target {target})")
    expected_files = {f"prompts/{fname}" for fname, _t in PREFIX_TARGETS}
    reported_files = {e.get("file") for e in files if isinstance(e, dict)}
    for missing in sorted(expected_files - reported_files):
        errors.append(f"prefix_build_report.json: missing entry for {missing}")
    return errors


def cmd_check(args) -> int:
    errors = []

    bank_paths = [PROMPTS_DIR / b for b in ITEM_BANKS]
    known_ids, quality_types_seen, counts, bank_errors = validate_banks(bank_paths)
    errors.extend(bank_errors)
    for bank, n in counts.items():
        if n and not any(e.startswith(bank) for e in bank_errors):
            print(f"[ok] prompts/{bank}: {n} items valid")

    missing_types = set(QUALITY_TYPES) - quality_types_seen
    if missing_types:
        errors.append(f"quality types not represented across banks: "
                      f"{sorted(missing_types)}")

    ms_path = PROMPTS_DIR / MIXED_SEED_FILE
    if not ms_path.exists():
        errors.append(f"missing mixed seed file: prompts/{MIXED_SEED_FILE}")
    else:
        try:
            data = json.loads(ms_path.read_text(encoding="utf-8"))
            ms_errors = validate_mixed_seed(data, known_ids)
        except json.JSONDecodeError as exc:
            ms_errors = [f"{MIXED_SEED_FILE}: invalid JSON ({exc})"]
        errors.extend(ms_errors)
        if not ms_errors:
            print(f"[ok] prompts/{MIXED_SEED_FILE}: valid "
                  f"(ratio_short={data['ratio_short']})")

    if not SEED_FILE.exists():
        errors.append("missing seed source: prompts/sources/synthetic_kb_seed.md")

    errors.extend(check_prefix_artifacts(recount=args.recount))

    if errors:
        print("\n[FAIL] prompt integrity check failed:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("\n[ok] prompt integrity check passed")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify ServeVerdict prompt artifacts.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_pre = sub.add_parser(
        "prefixes",
        help="build prefix .txt files from the synthetic seed "
             "(tokenizer-verified)")
    p_pre.add_argument(
        "--tokenizer", default="auto",
        help="'auto' (configs/models.yaml), an explicit HF model id, or 'stub'")
    p_pre.add_argument(
        "--force-stub", action="store_true",
        help="allow a stub build for local pipeline debugging only "
             "(never commit stub artifacts)")
    p_pre.set_defaults(func=cmd_prefixes)

    p_chk = sub.add_parser(
        "check", help="validate committed prompt artifacts")
    p_chk.add_argument(
        "--recount", action="store_true",
        help="re-count prefix tokens with the real tokenizer (needs network)")
    p_chk.set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except BuildError as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
