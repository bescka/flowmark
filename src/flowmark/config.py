from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

FlowmarkMode = Literal["relaxed", "guided", "strict-hierarchy", "strict-state", "custom"]


@dataclass(frozen=True)
class HierarchyConfig:
    require_flow_level: bool = False
    require_item_level: bool = False
    infer_levels: bool = True


@dataclass(frozen=True)
class StateConfig:
    require_branch_outcomes: bool = False
    require_terminal_paths: bool = False


@dataclass(frozen=True)
class FlowmarkConfig:
    mode: FlowmarkMode = "relaxed"
    default_level: str = "support"
    hierarchy: HierarchyConfig = HierarchyConfig()
    state: StateConfig = StateConfig()


def config_for_mode(mode: FlowmarkMode) -> FlowmarkConfig:
    if mode == "guided":
        return FlowmarkConfig(mode=mode)

    if mode == "strict-hierarchy":
        return FlowmarkConfig(
            mode=mode,
            hierarchy=HierarchyConfig(require_flow_level=True, require_item_level=True),
        )

    if mode == "strict-state":
        return FlowmarkConfig(
            mode=mode,
            hierarchy=HierarchyConfig(require_flow_level=True, require_item_level=True),
            state=StateConfig(require_branch_outcomes=True, require_terminal_paths=True),
        )

    return FlowmarkConfig(mode=mode)
