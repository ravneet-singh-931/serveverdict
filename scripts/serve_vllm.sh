#!/usr/bin/env bash
set -euo pipefail

# Pins are intentionally supplied by the operator after Day-1 verification.
: "${PINNED_QWEN_AWQ_REVISION:?set PINNED_QWEN_AWQ_REVISION after Day-1 verification}"

python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen2.5-7B-Instruct-AWQ \
  --revision "$PINNED_QWEN_AWQ_REVISION" \
  --dtype float16 \
  --quantization awq \
  --enable-chunked-prefill \
  --max-num-batched-tokens 8192 \
  --max-model-len 9216 \
  --gpu-memory-utilization 0.90 \
  --host 127.0.0.1 \
  --port 8000
