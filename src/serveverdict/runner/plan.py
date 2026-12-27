"""plan.py -- Deterministic traffic planning for runner phases.

Internal runner module (tree grows plan.py + core.py; no locked decision
changed). Labels: nothing here is measured. Item selection is a pure,
seeded, index-deterministic function that cycles when requests exceed the
bank size. Engine-reported tokens remain the measured truth (D10).

Prompt rendering: a renderer maps PreparedItem -> raw prompt string.
simple_prompt_renderer is for pipeline debugging and mock dry runs only
(simulated). Real runs must inject Part 5 src/serveverdict/prompting.py
(D12: single shared template path, chat template applied client-side).
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Protocol

import yaml

PromptRenderer = Callable[["PreparedItem"], str]


@dataclass(frozen=True)
class PreparedItem:
    request_index: int
    item_id: Optional[str]
    item: Optional[dict]
    workload_id: str
    template_id: str
    slo_key: Optional[str]
    max_tokens: int
    min_tokens: Optional[int] = None
    output_tokens_target: Optional[int] = None
    prefix_text: Optional[str] = None


class WorkloadPlanner(Protocol):
    def prepare(self, i: int) -> PreparedItem: ...

    @property
    def items_by_id(self) -> Dict[str, dict]: ...

    @property
    def slo_key_by_workload(self) -> Dict[str, Optional[str]]: ...


def load_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at top level")
    return data


def load_bank(path: Path) -> Dict[str, dict]:
    """Load one JSONL item bank as an ordered id -> item mapping."""
    items: Dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        items[item["id"]] = item
    return items


def simple_prompt_renderer(prepared: PreparedItem) -> str:
    """Pipeline-debug / mock-dry-run renderer ONLY (simulated, not D12)."""
    parts: List[str] = []
    if prepared.prefix_text:
        parts.append(prepared.prefix_text)
    if prepared.item and prepared.item.get("input"):
        parts.append(prepared.item["input"])
    return "\n\n".join(parts)


class SingleWorkloadPlanner:
    """Seeded, index-deterministic selection over one item bank (cycles)."""

    def __init__(
        self,
        workload_cfg: dict,
        repo_root: Path,
        seed: int,
        max_tokens_override: Optional[int] = None,
        force_length: bool = False,
        output_tokens_target: Optional[int] = None,
        min_tokens_override: Optional[int] = None,
        prefix_file_override: Optional[str] = None,
    ):
        self.workload_id = workload_cfg["workload_id"]
        self.slo_key: Optional[str] = workload_cfg.get("slo_key")
        self.template_id: str = workload_cfg.get("template_id") or ""
        self._bank = load_bank(Path(repo_root) / workload_cfg["item_bank"])
        if not self._bank:
            raise ValueError(f"empty item bank: {workload_cfg['item_bank']}")
        order = list(self._bank)
        random.Random(seed).shuffle(order)
        self._order = order
        self.max_tokens: int = (
            max_tokens_override if max_tokens_override is not None
            else workload_cfg["max_tokens"])
        self.min_tokens: Optional[int] = (
            self.max_tokens
            if force_length
            else (
                min_tokens_override
                if min_tokens_override is not None
                else workload_cfg.get("min_tokens")
            )
        )
        self.output_tokens_target: Optional[int] = (
            output_tokens_target if output_tokens_target is not None
            else (self.max_tokens if force_length else None))
        prefix_file = (
            prefix_file_override if prefix_file_override is not None
            else workload_cfg.get("prefix_file"))
        self.prefix_file: Optional[str] = prefix_file
        self.prefix_text: Optional[str] = (
            (Path(repo_root) / prefix_file).read_text(encoding="utf-8")
            if prefix_file else None)

    @property
    def items_by_id(self) -> Dict[str, dict]:
        return dict(self._bank)

    @property
    def slo_key_by_workload(self) -> Dict[str, Optional[str]]:
        return {self.workload_id: self.slo_key}

    def prepare(self, i: int) -> PreparedItem:
        item_id = self._order[i % len(self._order)]
        return PreparedItem(
            request_index=i,
            item_id=item_id,
            item=self._bank[item_id],
            workload_id=self.workload_id,
            template_id=self.template_id,
            slo_key=self.slo_key,
            max_tokens=self.max_tokens,
            min_tokens=self.min_tokens,
            output_tokens_target=self.output_tokens_target,
            prefix_text=self.prefix_text,
        )


class MixedPlanner:
    """Mixed traffic (B13): per-index seeded short/long draw at ratio_short,
    item cycling, per-item routing map, SLO resolved per routed workload's
    slo_key. prepare(i) is a pure function of i (call order irrelevant)."""

    def __init__(self, mixed_cfg: dict, repo_root: Path, seed: int):
        self.workload_id = mixed_cfg["workload_id"]
        self._repo_root = Path(repo_root)
        self._seed = seed
        seed_data = json.loads(
            (self._repo_root / mixed_cfg["seed_file"]).read_text(encoding="utf-8"))
        self.short_pool: List[str] = list(seed_data["short_pool"])
        self.long_pool: List[str] = list(seed_data["long_pool"])
        self.ratio_short: float = mixed_cfg.get(
            "ratio_short", seed_data.get("ratio_short", 0.7))
        self.routing: Dict[str, dict] = mixed_cfg["item_routing_map"]
        self._workload_cfgs: Dict[str, dict] = {}
        self._banks: Dict[str, dict] = {}
        for route in self.routing.values():
            wl = route["workload"]
            if wl not in self._workload_cfgs:
                cfg = load_yaml(
                    self._repo_root / "configs" / "workloads" / f"{wl}.yaml")
                self._workload_cfgs[wl] = cfg
                bank = cfg.get("item_bank")
                if bank:
                    self._banks.update(load_bank(self._repo_root / bank))
        missing = (set(self.short_pool) | set(self.long_pool)) - set(self._banks)
        if missing:
            raise ValueError(
                f"mixed pools reference unknown item ids: {sorted(missing)}")
        self._prefix_cache: Dict[str, str] = {}

    @property
    def items_by_id(self) -> Dict[str, dict]:
        return dict(self._banks)

    @property
    def slo_key_by_workload(self) -> Dict[str, Optional[str]]:
        return {wl: cfg.get("slo_key")
                for wl, cfg in self._workload_cfgs.items()}

    def _prefix_text(self, prefix_file: Optional[str]) -> Optional[str]:
        if not prefix_file:
            return None
        if prefix_file not in self._prefix_cache:
            self._prefix_cache[prefix_file] = (
                self._repo_root / prefix_file).read_text(encoding="utf-8")
        return self._prefix_cache[prefix_file]

    def prepare(self, i: int) -> PreparedItem:
        rng = random.Random(f"{self._seed}:{i}")
        pool = self.short_pool if rng.random() < self.ratio_short else self.long_pool
        item_id = pool[i % len(pool)]
        route = self.routing[item_id]
        wl = route["workload"]
        cfg = self._workload_cfgs[wl]
        prefix_file = route.get("prefix_file") or cfg.get("prefix_file")
        return PreparedItem(
            request_index=i,
            item_id=item_id,
            item=self._banks[item_id],
            workload_id=wl,
            template_id=route.get("template_id") or cfg.get("template_id") or "",
            slo_key=cfg.get("slo_key"),
            max_tokens=route.get("max_tokens", cfg.get("max_tokens", 16)),
            min_tokens=route.get("min_tokens", cfg.get("min_tokens")),
            output_tokens_target=None,
            prefix_text=self._prefix_text(prefix_file),
        )


def build_planner(
    workload_cfg: dict,
    repo_root: Path,
    seed: int,
    *,
    max_tokens_override: Optional[int] = None,
    force_length: bool = False,
    output_tokens_target: Optional[int] = None,
    min_tokens_override: Optional[int] = None,
    prefix_file_override: Optional[str] = None,
) -> WorkloadPlanner:
    """Dispatch single-workload vs mixed (presence of item_routing_map)."""
    if "item_routing_map" in workload_cfg:
        if prefix_file_override is not None:
            raise ValueError("prefix_file_override is single-workload only")
        return MixedPlanner(workload_cfg, repo_root, seed)
    return SingleWorkloadPlanner(
        workload_cfg, repo_root, seed,
        max_tokens_override=max_tokens_override,
        force_length=force_length,
        output_tokens_target=output_tokens_target,
        min_tokens_override=min_tokens_override,
        prefix_file_override=prefix_file_override)
