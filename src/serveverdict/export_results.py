"""Append-only run export and SHA-256 sync-index verification (D28)."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from serveverdict.metrics.records import RequestRecord, RunManifest, Summary
from serveverdict.runner.core import RunResult


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _serialize_record(record: RequestRecord) -> str:
    if hasattr(record, "model_dump_json"):
        return record.model_dump_json()
    if hasattr(record, "to_dict"):
        return json.dumps(record.to_dict(), default=str)
    if hasattr(record, "__dict__"):
        return json.dumps(record.__dict__, default=str)
    return json.dumps(dict(record), default=str)


def _serialize_manifest(manifest: RunManifest) -> Dict[str, Any]:
    if hasattr(manifest, "model_dump"):
        return manifest.model_dump(mode="json")
    if hasattr(manifest, "__dict__"):
        return manifest.__dict__
    return dict(manifest)


def _serialize_summary(summary: Summary) -> Dict[str, Any]:
    if hasattr(summary, "model_dump"):
        return summary.model_dump(mode="json")
    if hasattr(summary, "__dict__"):
        return summary.__dict__
    return dict(summary)


def _read_index(index_file: Path) -> Dict[str, str]:
    """Read an index strictly; corrupt input is never silently reset."""
    try:
        data = json.loads(index_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"corrupt SYNC_INDEX.json: {exc}") from exc
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in data.items()
    ):
        raise ValueError("corrupt SYNC_INDEX.json: expected a string-to-string object")
    for rel, expected in data.items():
        path = Path(rel)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"unsafe path in SYNC_INDEX.json: {rel}")
        if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise ValueError(f"invalid SHA-256 for {rel}")
    return data


def _write_index(index_file: Path, data: Dict[str, str]) -> None:
    index_file.parent.mkdir(parents=True, exist_ok=True)
    # The index is mutable metadata; raw artifacts are never rewritten.  An
    # atomic replace avoids leaving a partially written JSON index.
    fd, tmp_name = tempfile.mkstemp(
        prefix=".SYNC_INDEX.", suffix=".tmp", dir=index_file.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp_name, index_file)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def export_run_artifacts(
    results_dir: Path, manifest: RunManifest, result: RunResult
) -> List[Path]:
    """Export one new run and refuse to overwrite any existing run directory."""
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    index_file = results_dir / "SYNC_INDEX.json"
    if index_file.exists():
        valid, errors = verify_sync_index(results_dir)
        if not valid:
            raise ValueError("SYNC_INDEX verification failed: " + "; ".join(errors))

    run_dir = results_dir / manifest.run_id
    if run_dir.exists() and any(run_dir.iterdir()):
        raise FileExistsError(
            f"Run directory {run_dir} already exists and contains files (D28 append-only lock)"
        )
    run_dir.mkdir(parents=True, exist_ok=True)
    written: List[Path] = []

    # raw_records, not the possibly trimmed steady-window records, is the
    # complete measured-arrival source for open-loop exports.
    raw_records = getattr(result, "raw_records", None)
    if raw_records is None:
        raw_records = result.records
    records_file = run_dir / "records.raw.jsonl"
    with records_file.open("x", encoding="utf-8") as f:
        for record in raw_records:
            f.write(_serialize_record(record) + "\n")
    written.append(records_file)

    if result.warmup_records:
        warmup_file = run_dir / "warmup_records.raw.jsonl"
        with warmup_file.open("x", encoding="utf-8") as f:
            for record in result.warmup_records:
                f.write(_serialize_record(record) + "\n")
        written.append(warmup_file)

    manifest_file = run_dir / "manifest.json"
    with manifest_file.open("x", encoding="utf-8") as f:
        json.dump(_serialize_manifest(manifest), f, indent=2, default=str)
        f.write("\n")
    written.append(manifest_file)

    summaries_file = run_dir / "summaries.json"
    sum_data = {k: _serialize_summary(v) for k, v in result.summaries.items()}
    with summaries_file.open("x", encoding="utf-8") as f:
        json.dump(sum_data, f, indent=2, default=str)
        f.write("\n")
    written.append(summaries_file)

    # Optional run-level snapshots are exported when supplied by a driver.
    for name in ("metrics_pre", "metrics_post"):
        value = getattr(result, name, None)
        if value is not None:
            snapshot_file = run_dir / f"{name}.json"
            with snapshot_file.open("x", encoding="utf-8") as f:
                json.dump(value, f, indent=2, default=str)
                f.write("\n")
            written.append(snapshot_file)

    update_sync_index(results_dir, written)
    return written


def update_sync_index(results_dir: Path, new_files: Sequence[Path]) -> Path:
    results_dir = Path(results_dir)
    index_file = results_dir / "SYNC_INDEX.json"
    if index_file.exists():
        # Verify before changing the index; a tampered old entry must stop the
        # operation rather than being overwritten with a fresh hash.
        valid, errors = verify_sync_index(results_dir)
        if not valid:
            raise ValueError("SYNC_INDEX verification failed: " + "; ".join(errors))
        data = _read_index(index_file)
    else:
        data = {}
    for path in new_files:
        path = Path(path)
        rel = str(path.relative_to(results_dir))
        data[rel] = compute_sha256(path)
    _write_index(index_file, data)
    return index_file


def verify_sync_index(results_dir: Path) -> Tuple[bool, List[str]]:
    """Return (valid, errors), failing closed on malformed or tampered input."""
    results_dir = Path(results_dir)
    index_file = results_dir / "SYNC_INDEX.json"
    if not index_file.exists():
        return False, ["SYNC_INDEX.json missing"]
    try:
        data = _read_index(index_file)
    except ValueError as exc:
        return False, [str(exc)]

    errors: List[str] = []
    for rel_path, expected_hash in data.items():
        path = results_dir / rel_path
        if not path.is_file():
            errors.append(f"Missing file: {rel_path}")
            continue
        actual_hash = compute_sha256(path)
        if actual_hash != expected_hash:
            errors.append(
                f"Hash mismatch on {rel_path}: expected {expected_hash}, got {actual_hash}"
            )
    return not errors, errors


__all__ = [
    "compute_sha256",
    "export_run_artifacts",
    "update_sync_index",
    "verify_sync_index",
]
