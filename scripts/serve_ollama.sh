#!/usr/bin/env bash
set -euo pipefail

export OLLAMA_NUM_PARALLEL=1
ollama serve
