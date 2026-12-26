import json

import httpx
import pytest

from serveverdict.client.base import InferenceRequest
from serveverdict.client.ollama_client import OllamaClient
from serveverdict.client.vllm_client import VLLMClient


def _mock_http(monkeypatch, handler):
    real_client = httpx.AsyncClient
    transport = httpx.MockTransport(handler)

    def factory(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", factory)


def _request(prompt="  exact prompt  "):
    return InferenceRequest(request_id="r1", prompt=prompt, max_tokens=2)


@pytest.mark.asyncio
async def test_vllm_usage_chunk_with_empty_choices_emits_metadata(monkeypatch):
    seen = {}

    def handler(request):
        seen["payload"] = json.loads(request.content)
        rows = [
            {"choices": [{"text": "", "finish_reason": None}]},
            {"choices": [{"text": "hello", "finish_reason": None}]},
            {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 2}},
        ]
        content = "\n".join(f"data: {json.dumps(row)}" for row in rows) + "\n\ndata: [DONE]\n\n"
        return httpx.Response(200, content=content)

    _mock_http(monkeypatch, handler)
    client = VLLMClient(model_id="model")
    chunks = [chunk async for chunk in client.stream_generate(_request())]
    assert seen["payload"]["prompt"] == "  exact prompt  "
    assert seen["payload"]["stream_options"] == {"include_usage": True}
    assert chunks[1].is_first_content_token is True
    assert chunks[-1].text == ""
    assert chunks[-1].engine_metadata["input_tokens"] == 7
    assert chunks[-1].engine_metadata["output_tokens"] == 2
    assert chunks[-1].engine_metadata["token_source"] == "engine_api"


@pytest.mark.asyncio
async def test_vllm_check_health_uses_base_contract(monkeypatch):
    def handler(request):
        assert request.url.path == "/health"
        return httpx.Response(200)

    _mock_http(monkeypatch, handler)
    assert await VLLMClient().check_health() is True


@pytest.mark.asyncio
async def test_ollama_request_has_num_ctx_and_final_native_metadata(monkeypatch):
    seen = {}

    def handler(request):
        if request.method == "GET":
            return httpx.Response(200, json={"models": []})
        seen["payload"] = json.loads(request.content)
        rows = [
            {"response": "", "done": False},
            {"response": "hello", "done": False},
            {
                "response": "", "done": True, "done_reason": "stop",
                "prompt_eval_count": 7, "eval_count": 2,
                "load_duration": 1, "prompt_eval_duration": 2,
                "eval_duration": 3, "total_duration": 6,
            },
        ]
        return httpx.Response(200, content="\n".join(json.dumps(row) for row in rows) + "\n")

    _mock_http(monkeypatch, handler)
    client = OllamaClient(num_ctx=4534)
    assert await client.check_health() is True
    chunks = [chunk async for chunk in client.stream_generate(_request())]
    payload = seen["payload"]
    assert payload["raw"] is True
    assert payload["stream"] is True
    assert payload["prompt"] == "  exact prompt  "
    assert payload["options"]["num_ctx"] == 4534
    assert payload["options"]["num_predict"] == 2
    final = chunks[-1].engine_metadata
    assert final["input_tokens"] == 7
    assert final["output_tokens"] == 2
    assert final["token_source"] == "engine_api"
    assert final["eval_duration_ns"] == 3


@pytest.mark.asyncio
async def test_vllm_fallback_metadata_is_explicit(monkeypatch):
    def handler(request):
        return httpx.Response(
            200,
            content='data: {"choices": [{"text": "x", "finish_reason": "stop"}]}\n\ndata: [DONE]\n\n',
        )

    _mock_http(monkeypatch, handler)
    chunks = [chunk async for chunk in VLLMClient().stream_generate(_request())]
    # The finish chunk has fallback counts and a clear fallback source.
    metadata = chunks[-1].engine_metadata
    assert metadata["token_source"] == "tokenizer_fallback"
    assert metadata["token_counts_missing"] is True
