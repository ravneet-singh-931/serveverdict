#!/usr/bin/env python3
"""Compatibility entry point for the installed serveverdict export module."""

from serveverdict.export_results import (
    compute_sha256,
    export_run_artifacts,
    update_sync_index,
    verify_sync_index,
)

__all__ = [
    "compute_sha256",
    "export_run_artifacts",
    "update_sync_index",
    "verify_sync_index",
]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Verify ServeVerdict result hashes")
    parser.add_argument("--results-dir", default="results")
    args = parser.parse_args()
    valid, errors = verify_sync_index(args.results_dir)
    for error in errors:
        print(error)
    raise SystemExit(0 if valid else 1)
