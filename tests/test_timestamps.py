import asyncio

import pytest

from serveverdict.client.base import BaseInferenceClient, InferenceChunk
from serveverdict.metrics.records import MetricStatus
from serveverdict.runner.core import execute_request
from tests.fakes import FakeClient, prepared
from tests.helpers import make_identity


@pytest.mark.asyncio
async def test_empty_first_chunk_does_not_set_ttft_and_length_hit_is_exact():
    client = FakeClient()
    record = await execute_request(
        client, prepared(max_tokens=3), "hello world", make_identity(),
        "req-1", "measured", 1.0, 0.0,
    )
    assert record.t_first_token is not None
    assert record.t_first_token >= record.t_send
    assert record.ttft_s == pytest.approx(record.t_first_token - record.t_send)
    assert record.decode_s == pytest.approx(record.t_end - record.t_first_token)
    assert record.output_len_hit is False  # mock emits two tokens against target three
    assert record.decode_tps is not None


class _TimeoutClient(BaseInferenceClient):
    async def check_health(self):
        return True

    async def stream_generate(self, request):
        await asyncio.sleep(1.0)
        yield InferenceChunk(text="late")


class _ErrorClient(BaseInferenceClient):
    async def check_health(self):
        return True

    async def stream_generate(self, request):
        raise RuntimeError("boom")
        yield InferenceChunk(text="unreachable")


@pytest.mark.asyncio
async def test_timeout_and_error_are_recorded():
    timeout = await execute_request(
        _TimeoutClient("http://mock"), prepared(), "hello", make_identity(),
        "timeout", "measured", 0.001, 0.0,
    )
    assert timeout.status == MetricStatus.TIMEOUT
    error = await execute_request(
        _ErrorClient("http://mock"), prepared(), "hello", make_identity(),
        "error", "measured", 1.0, 0.0,
    )
    assert error.status == MetricStatus.ERROR
    assert "boom" in error.error
