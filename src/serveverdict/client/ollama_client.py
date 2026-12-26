"""Ollama native /api/generate streaming client (D11, D13, D17)."""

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
        num_ctx: Optional[int] = None,
    ) -> None:
        super().__init__(base_url=base_url, timeout_s=timeout_s)
        self.model_id = model_id
        self.num_ctx = num_ctx

    async def check_health(self) -> bool:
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
        max_output_tokens: int = 128,
        num_ctx: Optional[int] = None,
    ) -> Tuple[bool, int, str]:
        """Verify Ollama context length with the D13 safety margin."""
        if prompt_tokens_target <= 0:
            raise ValueError("prompt_tokens_target must be > 0")
        if not 0.0 <= min_ratio <= 1.0:
            raise ValueError("min_ratio must be in [0, 1]")
        context = num_ctx or self.num_ctx or (
            prompt_tokens_target + max_output_tokens + 256
        )
        prompt = "test " * prompt_tokens_target
        payload = {
            "model": self.model_id,
            "prompt": prompt,
            "stream": False,
            "raw": True,
            "options": {"num_ctx": context, "num_predict": 1},
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(f"{self.base_url}/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
            eval_count = data.get("prompt_eval_count", 0) or 0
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
        # num_ctx is a real request option, not just a canary option.
        if self.num_ctx is not None:
            options["num_ctx"] = self.num_ctx
        if req.seed is not None:
            options["seed"] = req.seed
        if req.stop:
            options["stop"] = req.stop
        if req.extra_params:
            nested_options = req.extra_params.get("options")
            if isinstance(nested_options, dict):
                options.update(nested_options)
            for key, value in req.extra_params.items():
                if key != "options":
                    options[key] = value

        payload = {
            "model": self.model_id,
            "prompt": req.prompt,
            "stream": True,
            "raw": True,
            "options": options,
        }

        first_content_emitted = False
        generated_chunks = 0
        metadata_emitted = False

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            async with client.stream(
                "POST", f"{self.base_url}/api/generate", json=payload
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    text = data.get("response", "") or ""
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
                        engine_counts = p_eval is not None and eval_c is not None
                        meta = {
                            "input_tokens": (
                                p_eval
                                if p_eval is not None
                                else max(1, len(req.prompt.split()))
                            ),
                            "output_tokens": (
                                eval_c if eval_c is not None else generated_chunks
                            ),
                            "token_source": (
                                "engine_api" if engine_counts else "tokenizer_fallback"
                            ),
                            "load_duration_ns": data.get("load_duration"),
                            "prompt_eval_duration_ns": data.get("prompt_eval_duration"),
                            "eval_duration_ns": data.get("eval_duration"),
                            "total_duration_ns": data.get("total_duration"),
                        }
                        if not engine_counts:
                            meta["token_counts_missing"] = True
                        metadata_emitted = True

                    yield InferenceChunk(
                        text=text,
                        is_first_content_token=is_first,
                        finish_reason=finish_reason,
                        engine_metadata=meta,
                    )

        if not metadata_emitted:
            yield InferenceChunk(
                text="",
                engine_metadata={
                    "input_tokens": max(1, len(req.prompt.split())),
                    "output_tokens": generated_chunks,
                    "token_source": "tokenizer_fallback",
                    "token_counts_missing": True,
                },
            )
