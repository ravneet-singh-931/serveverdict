### ServeVerdict Part 5 Chunk 1 of 2: Prompting + Clients

```python
# src/serveverdict/prompting.py
from __future__ import annotations

from typing import Any, Mapping

from serveverdict.runner.plan import PreparedItem


def format_chatml(system: str, user: str) -> str:
    parts = []
    if system.strip():
        parts.append(f"<|im_start|>system\n{system.strip()}<|im_end|>")
    parts.append(f"<|im_start|>user\n{user.strip()}<|im_end|>")
    parts.append("<|im_start|>assistant\n")
    return "\n".join(parts)


def render_prompt(prepared: PreparedItem) -> str:
    """Canonical prompt renderer (D12).

    Applies template client-side once; same raw prompt fed to both backends.
    Canonical item dict keys: id, input, quality_type, quality_params, expected.
    """
    item: Mapping[str, Any] = prepared.item
    user_input = str(item.get("input", "")).strip()
    prefix = (prepared.prefix_text or "").strip()
    tpl = (prepared.template_id or "default").lower()

    if tpl == "raw":
        return f"{prefix}\n\n{user_input}".strip() if prefix else user_input

    if tpl == "context_in_user":
        user_body = f"{prefix}\n\n{user_input}".strip() if prefix else user_input
        return format_chatml(system="You are a helpful assistant.", user=user_body)

    # default / qwen / chatml
    sys_content = prefix if prefix else "You are a helpful assistant."
    return format_chatml(system=sys_content, user=user_input)
```

```python
# src/serveverdict/client/vllm_client.py
from __future__ import annotations

import json
import logging
from typing import Any, AsyncIterator, Dict, Optional

import httpx

from serveverdict.client.base import (
    BaseInferenceClient,
    InferenceChunk,
    InferenceRequest,
)

logger = logging.getLogger(__name__)


class VLLMClient(BaseInferenceClient):
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        model_id: Optional[str] = None,
        timeout_s: float = 120.0,
    ) -> None:
        super().__init__(base_url=base_url, timeout_s=timeout_s)
        self.model_id = model_id

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/health")
                if resp.status_code == 200:
                    return True
                resp_models = await client.get(f"{self.base_url}/v1/models")
                return resp_models.status_code == 200
        except Exception:
            return False

    async def stream_generate(
        self, req: InferenceRequest
    ) -> AsyncIterator[InferenceChunk]:
        payload: Dict[str, Any] = {
            "prompt": req.prompt,
            "max_tokens": req.max_tokens,
            "temperature": req.temperature,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if self.model_id:
            payload["model"] = self.model_id
        if req.min_tokens is not None:
            payload["min_tokens"] = req.min_tokens
        if req.seed is not None:
            payload["seed"] = req.seed
        if req.stop:
            payload["stop"] = req.stop
        if req.extra_params:
            payload.update(req.extra_params)

        url = f"{self.base_url}/v1/completions"
        first_content_emitted = False
        input_tokens: Optional[int] = None
        output_tokens: Optional[int] = None
        token_source: str = "tokenizer_fallback"
        generated_chunks = 0

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            async with client.stream("POST", url, json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data_str = line[len("data:") :].strip()
                    if data_str == "[DONE]":
                        break

                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    usage = data.get("usage")
                    if usage:
                        input_tokens = usage.get("prompt_tokens")
                        output_tokens = usage.get("completion_tokens")
                        token_source = "engine_api"

                    choices = data.get("choices", [])
                    if not choices:
                        continue

                    choice = choices[0]
                    text = choice.get("text", "")
                    finish_reason = choice.get("finish_reason")

                    is_first = False
                    if text.strip() and not first_content_emitted:
                        is_first = True
                        first_content_emitted = True

                    if text:
                        generated_chunks += 1

                    meta: Dict[str, Any] = {}
                    if finish_reason is not None:
                        meta = {
                            "input_tokens": input_tokens
                            if input_tokens is not None
                            else max(1, len(req.prompt.split())),
                            "output_tokens": output_tokens
                            if output_tokens is not None
                            else generated_chunks,
                            "token_source": token_source,
                        }

                    yield InferenceChunk(
                        text=text,
                        is_first_content_token=is_first,
                        finish_reason=finish_reason,
                        engine_metadata=meta,
                    )
```

```python
# src/serveverdict/client/ollama_client.py
from __future__ import annotations

import json
import logging
from typing import Any, AsyncIterator, Dict, Optional, Tuple

import httpx

from serveverdict.client.base import (
    BaseInferenceClient,
    InferenceChunk,
    InferenceRequest,
)

logger = logging.getLogger(__name__)


class OllamaClient(BaseInferenceClient):
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        model_id: str = "qwen2.5:7b-instruct-q4_K_M",
        timeout_s: float = 120.0,
    ) -> None:
        super().__init__(base_url=base_url, timeout_s=timeout_s)
        self.model_id = model_id

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False

    async def check_canary(
        self,
        prompt_tokens_target: int = 512,
        min_ratio: float = 0.95,
    ) -> Tuple[bool, int, str]:
        """Canary context length verification (D13)."""
        prompt = "test " * prompt_tokens_target
        num_ctx = prompt_tokens_target + 128 + 256
        payload = {
            "model": self.model_id,
            "prompt": prompt,
            "stream": False,
            "raw": True,
            "options": {"num_ctx": num_ctx, "num_predict": 1},
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(f"{self.base_url}/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
                eval_count = data.get("prompt_eval_count", 0)
                threshold = int(min_ratio * prompt_tokens_target)
                passed = eval_count >= threshold
                msg = (
                    f"canary pass: {eval_count} >= {threshold}"
                    if passed
                    else f"canary FAIL: {eval_count} < {threshold}"
                )
                return passed, eval_count, msg
        except Exception as exc:
            return False, 0, f"canary exception: {exc}"

    async def stream_generate(
        self, req: InferenceRequest
    ) -> AsyncIterator[InferenceChunk]:
        options: Dict[str, Any] = {
            "num_predict": req.max_tokens,
            "temperature": req.temperature,
        }
        if req.seed is not None:
            options["seed"] = req.seed
        if req.stop:
            options["stop"] = req.stop
        if req.extra_params:
            options.update(req.extra_params)

        payload = {
            "model": self.model_id,
            "prompt": req.prompt,
            "stream": True,
            "raw": True,
            "options": options,
        }

        url = f"{self.base_url}/api/generate"
        first_content_emitted = False
        generated_chunks = 0

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            async with client.stream("POST", url, json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    text = data.get("response", "")
                    done = data.get("done", False)

                    is_first = False
                    if text.strip() and not first_content_emitted:
                        is_first = True
                        first_content_emitted = True

                    if text:
                        generated_chunks += 1

                    finish_reason: Optional[str] = None
                    meta: Dict[str, Any] = {}

                    if done:
                        finish_reason = data.get("done_reason") or "stop"
                        p_eval = data.get("prompt_eval_count")
                        eval_c = data.get("eval_count")
                        meta = {
                            "input_tokens": p_eval
                            if p_eval is not None
                            else max(1, len(req.prompt.split())),
                            "output_tokens": eval_c
                            if eval_c is not None
                            else generated_chunks,
                            "token_source": "engine_api"
                            if p_eval is not None
                            else "tokenizer_fallback",
                            "load_duration_ns": data.get("load_duration"),
                            "prompt_eval_duration_ns": data.get("prompt_eval_duration"),
                            "eval_duration_ns": data.get("eval_duration"),
                            "total_duration_ns": data.get("total_duration"),
                        }

                    yield InferenceChunk(
                        text=text,
                        is_first_content_token=is_first,
                        finish_reason=finish_reason,
                        engine_metadata=meta,
                    )
```

---

#### Coordination Locks for Part 5 Chunk 2
1. **`src/serveverdict/env_capture.py`**:
   - Collects GPU name, VRAM MB, driver version, CUDA version via `nvidia-smi`.
   - Collects git commit SHA (head), pip freeze SHA256 digest, pinned model revision.
   - Saves verbatim server launch command string (D27/D28).
2. **`scripts/export_results.py`**:
   - Implements D28 append-only export.
   - Writes raw JSONL records, run manifests, summaries, and updates `SYNC_INDEX.json` with per-file SHA256.
3. **`src/serveverdict/cli.py`**:
   - Full CLI replacing stub with subcommands: `smoke` (D26 gate), `canary` (D13 Ollama gate), `run` (executes experiment runner cells), `export` (syncs/verifies raw runs).

Reply CONTINUE for chunk 2.
