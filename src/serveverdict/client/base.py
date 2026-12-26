"""base.py -- Abstract base class and data containers for inference clients."""

from __future__ import annotations

import abc
from typing import Any, AsyncIterator, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class InferenceRequest(BaseModel):
    """Standardized client request payload sent to engine backends."""
    model_config = ConfigDict(frozen=True)

    request_id: str
    prompt: str
    max_tokens: int
    min_tokens: Optional[int] = None
    temperature: float = 0.0
    seed: Optional[int] = None
    stop: List[str] = Field(default_factory=list)
    raw: bool = True
    extra_params: Dict[str, Any] = Field(default_factory=dict)


class InferenceChunk(BaseModel):
    """A single streaming chunk emitted by an inference engine."""
    model_config = ConfigDict(frozen=True)

    text: str
    is_first_content_token: bool = False
    finish_reason: Optional[str] = None
    engine_metadata: Dict[str, Any] = Field(default_factory=dict)


class InferenceResponse(BaseModel):
    """Completed response container collecting full stream metadata."""
    model_config = ConfigDict(frozen=True)

    request_id: str
    full_text: str
    input_tokens: int
    output_tokens: int
    token_source: str
    finish_reason: Optional[str] = None
    engine_native: Dict[str, Any] = Field(default_factory=dict)


class BaseInferenceClient(abc.ABC):
    """Abstract interface for all engine clients."""

    def __init__(self, base_url: str, timeout_s: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    @abc.abstractmethod
    async def stream_generate(
        self, request: InferenceRequest
    ) -> AsyncIterator[InferenceChunk]:
        """Stream chunks from engine. Must accurately flag the first non-empty content token."""
        pass

    @abc.abstractmethod
    async def check_health(self) -> bool:
        """Poll server health endpoint."""
        pass
