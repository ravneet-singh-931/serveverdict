"""In-memory clients and planners; no sockets or GPUs are used."""

from __future__ import annotations

import asyncio

from serveverdict.client.base import (
    BaseInferenceClient,
    InferenceChunk,
    InferenceRequest,
)
from serveverdict.runner.plan import PreparedItem


def item(item_id="x", expected="billing"):
    return {
        "id": item_id,
        "input": f"input-{item_id}",
        "expected": expected,
        "quality_type": "exact_match",
        "quality_params": {"normalize": "none"},
    }


def prepared(item_id="x", workload_id="classifier", max_tokens=2):
    return PreparedItem(
        request_index=0,
        item_id=item_id,
        item=item(item_id),
        workload_id=workload_id,
        template_id="raw",
        slo_key="classifier" if workload_id == "classifier" else "rag",
        max_tokens=max_tokens,
        output_tokens_target=max_tokens,
        prefix_text=None,
    )


class FakeClient(BaseInferenceClient):
    def __init__(self, *, error=False, healthy=True, delay_s=0.0):
        super().__init__("http://mock", timeout_s=1.0)
        self.error = error
        self.healthy = healthy
        self.delay_s = delay_s

    async def check_health(self):
        return self.healthy

    async def stream_generate(self, request: InferenceRequest):
        if self.error:
            raise RuntimeError("injected client failure")
        if self.delay_s:
            await asyncio.sleep(self.delay_s)
        yield InferenceChunk(text="", is_first_content_token=False)
        yield InferenceChunk(text="bill", is_first_content_token=True)
        yield InferenceChunk(
            text="ing",
            is_first_content_token=False,
            finish_reason="stop",
            engine_metadata={
                "input_tokens": max(1, len(request.prompt.split())),
                "output_tokens": 2,
                "token_source": "mock",
            },
        )


class FakePlanner:
    def __init__(self, items=None, workload_id="classifier"):
        self._items = items or {"x": item()}
        self.workload_id = workload_id

    @property
    def items_by_id(self):
        return dict(self._items)

    @property
    def slo_key_by_workload(self):
        return {self.workload_id: "classifier" if self.workload_id == "classifier" else "rag"}

    def prepare(self, i):
        item_id = list(self._items)[i % len(self._items)]
        result = prepared(item_id, self.workload_id)
        return PreparedItem(
            request_index=i,
            item_id=item_id,
            item=self._items[item_id],
            workload_id=self.workload_id,
            template_id="raw",
            slo_key=self.slo_key_by_workload[self.workload_id],
            max_tokens=result.max_tokens,
            output_tokens_target=result.output_tokens_target,
            prefix_text=None,
        )
