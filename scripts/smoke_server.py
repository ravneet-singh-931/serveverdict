#!/usr/bin/env python3
"""Smoke-server helper skeleton; real GPU sessions use the CLI smoke gate."""

from __future__ import annotations

import argparse


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["vllm", "ollama"], required=True)
    parser.add_argument("--help-output", action="store_true", help="print launch help only")
    args = parser.parse_args()
    if args.help_output:
        print(f"{args.backend}: use scripts/serve_{args.backend}.sh after Day-1 pin verification")
        return 0
    parser.error("starting a real server is intentionally outside the CI-safe helper")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
