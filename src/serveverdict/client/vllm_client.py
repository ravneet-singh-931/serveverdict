"""Streaming vLLM completions client."""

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

    async def check_health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/health")
                if resp.status_code == 200:
                    return True
                resp_models = await client.get(f"{self.base_url}/v1/models")
                return resp_models.status_code == 200
        except Exception:
            return False

    @staticmethod
    def _metadata(
        *,
        prompt: str,
        input_tokens: Optional[int],
        output_tokens: Optional[int],
        generated_chunks: int,
        engine_counts: bool,
    ) -> Dict[str, Any]:
        missing_input = input_tokens is None
        missing_output = output_tokens is None
        return {
            "input_tokens": (
                input_tokens if input_tokens is not None else max(1, len(prompt.split()))
            ),
            "output_tokens": output_tokens if output_tokens is not None else generated_chunks,
            "token_source": "engine_api" if engine_counts else "tokenizer_fallback",
            **({"token_counts_missing": True} if missing_input or missing_output else {}),
        }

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

        first_content_emitted = False
        input_tokens: Optional[int] = None
        output_tokens: Optional[int] = None
        engine_counts = False
        generated_chunks = 0
        metadata_emitted = False

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            async with client.stream(
                "POST", f"{self.base_url}/v1/completions", json=payload
            ) as resp:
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
                        engine_counts = (
                            input_tokens is not None and output_tokens is not None
                        )

                    choices = data.get("choices") or []
                    if not choices:
                        # vLLM sends the final usage chunk with choices: [].
                        # It must not be dropped: the runner needs final counts.
                        if usage:
                            yield InferenceChunk(
                                text="",
                                engine_metadata=self._metadata(
                                    prompt=req.prompt,
                                    input_tokens=input_tokens,
                                    output_tokens=output_tokens,
                                    generated_chunks=generated_chunks,
                                    engine_counts=engine_counts,
                                ),
                            )
                            metadata_emitted = True
                        continue

                    choice = choices[0]
                    text = choice.get("text", "") or ""
                    finish_reason = choice.get("finish_reason")
                    is_first = False
                    if text.strip() and not first_content_emitted:
                        is_first = True
                        first_content_emitted = True
                    if text:
                        generated_chunks += 1

                    meta: Dict[str, Any] = {}
                    if finish_reason is not None or usage:
                        meta = self._metadata(
                            prompt=req.prompt,
                            input_tokens=input_tokens,
                            output_tokens=output_tokens,
                            generated_chunks=generated_chunks,
                            engine_counts=engine_counts,
                        )
                        metadata_emitted = True
                    yield InferenceChunk(
                        text=text,
                        is_first_content_token=is_first,
                        finish_reason=finish_reason,
                        engine_metadata=meta,
                    )

        # Some compatible servers omit usage entirely.  Emit one explicit
        # fallback metadata chunk rather than silently losing token counts.
        if not metadata_emitted:
            yield InferenceChunk(
                text="",
                engine_metadata=self._metadata(
                    prompt=req.prompt,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    generated_chunks=generated_chunks,
                    engine_counts=False,
                ),
            )
