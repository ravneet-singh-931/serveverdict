
import pytest
from serveverdict.client.base import InferenceRequest
from serveverdict.client.mock_client import MockInferenceClient


@pytest.mark.asyncio
async def test_mock_streaming_first_chunk_empty_handling():
    client = MockInferenceClient(
        prefill_ms_per_token=0.01,
        decode_tps=500.0,
        emit_empty_first_chunk=True,
    )
    req = InferenceRequest(
        request_id="mock-1",
        prompt="Sample input text containing six words here.",
        max_tokens=5,
    )

    chunks = []
    async for chunk in client.stream_generate(req):
        chunks.append(chunk)

    assert len(chunks) == 6
    # Chunk 0 should be empty role announcement (is_first_content_token = False per D18)
    assert chunks[0].text == ""
    assert chunks[0].is_first_content_token is False

    # Chunk 1 is the first actual content token
    assert chunks[1].text != ""
    assert chunks[1].is_first_content_token is True

    # Remaining chunks are subsequent content tokens
    for c in chunks[2:]:
        assert c.is_first_content_token is False


@pytest.mark.asyncio
async def test_mock_streaming_error_simulation():
    client = MockInferenceClient(simulate_error=True)
    req = InferenceRequest(
        request_id="mock-err",
        prompt="Short prompt",
        max_tokens=4,
    )
    with pytest.raises(RuntimeError, match="simulated backend engine failure"):
        async for _ in client.stream_generate(req):
            pass
