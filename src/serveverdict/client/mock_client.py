"""mock_client.py -- Streaming mock client for GPU-less testing and contention checks.

Simulates realistic prefill latency (function of input tokens) and decode TPS,
supports emitting empty role chunks before first token, and can simulate server errors.
"""

from __future__ import annotations

import asyncio
from typing import AsyncIterator

from serveverdict.client.base import BaseInferenceClient, InferenceChunk, InferenceRequest


class MockInferenceClient(BaseInferenceClient):
    """Simulates LLM inference streaming with deterministic timing and tokens."""

    def __init__(
        self,
        base_url: str = "http://mock-server:8000",
        prefill_ms_per_token: float = 0.1,
        decode_tps: float = 25.0,
        emit_empty_first_chunk: bool = True,
        simulate_error: bool = False,
        error_rate: float = 0.0,
        timeout_s: float = 120.0,
    ):
        super().__init__(base_url=base_url, timeout_s=timeout_s)
        self.prefill_ms_per_token = prefill_ms_per_token
        self.decode_tps = decode_tps
        self.emit_empty_first_chunk = emit_empty_first_chunk
        self.simulate_error = simulate_error
        self.error_rate = error_rate

    async def check_health(self) -> bool:
        return not self.simulate_error

    async def stream_generate(
        self, request: InferenceRequest
    ) -> AsyncIterator[InferenceChunk]:
        if self.simulate_error:
            raise RuntimeError("Mock client simulated backend engine failure")

        input_token_count = max(1, len(request.prompt.split()))
        target_output_tokens = request.max_tokens if request.max_tokens else 16
        if request.min_tokens and request.min_tokens > target_output_tokens:
            target_output_tokens = request.min_tokens

        # Simulate prefill latency
        prefill_delay = (input_token_count * self.prefill_ms_per_token) / 1000.0
        await asyncio.sleep(prefill_delay)

        # Emit optional empty initial chunk (D18 verification)
        if self.emit_empty_first_chunk:
            yield InferenceChunk(
                text="",
                is_first_content_token=False,
                finish_reason=None,
                engine_metadata={"mock_phase": "role_announcement"},
            )

        # Emit first content token
        first_token_sent = False
        decode_delay = 1.0 / self.decode_tps if self.decode_tps > 0 else 0.04

        for token_idx in range(target_output_tokens):
            await asyncio.sleep(decode_delay)
            token_text = f"tok_{token_idx} "
            is_first = not first_token_sent
            first_token_sent = True
            is_last = token_idx == (target_output_tokens - 1)

            yield InferenceChunk(
                text=token_text,
                is_first_content_token=is_first,
                finish_reason="stop" if is_last else None,
                engine_metadata={
                    "input_tokens": input_token_count,
                    "output_tokens": token_idx + 1,
                    "token_source": "mock",
                },
            )
