"""warmup.py -- Warmup phase.

Records carry phase="warmup" and are excluded from measured aggregates by
summarize; warmup uses the workload's own items/prefix (D21 shared-prefix
warmup comes from the workload config). Failures are recorded, not raised
(warmup problems surface in the records; measured phase decides aborts).
"""
from __future__ import annotations

import time
from typing import List

from serveverdict.client.base import BaseInferenceClient
from serveverdict.metrics.records import RequestRecord
from serveverdict.runner.core import RunIdentity, execute_request
from serveverdict.runner.plan import PreparedItem, PromptRenderer, WorkloadPlanner


async def run_warmup(
    client: BaseInferenceClient,
    planner: WorkloadPlanner,
    renderer: PromptRenderer,
    identity: RunIdentity,
    *,
    n_warmup: int,
    timeout_s: float,
) -> List[RequestRecord]:
    """Sequential warmup requests (phase='warmup')."""
    records: List[RequestRecord] = []
    for i in range(n_warmup):
        prepared: PreparedItem = planner.prepare(i)
        t_enqueue = time.monotonic()
        prompt = renderer(prepared)
        request_id = f"{identity.run_id}-w{i:04d}"
        records.append(await execute_request(
            client, prepared, prompt, identity, request_id,
            "warmup", timeout_s, t_enqueue))
    return records
