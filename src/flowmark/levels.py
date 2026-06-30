from __future__ import annotations

from copy import deepcopy

from flowmark.model import FlowLevel, GraphFlow, GraphItem, LEVELS

LEVEL_ALIASES = {
    "all": "all",
    "core": "core",
    "support": "support",
    "detail": "detail",
    "utility": "utility",
    "external": "external",
}


def normalize_level(value: str | None, default: FlowLevel = "support") -> FlowLevel:
    if value is None:
        return default

    normalized = value.strip().lower()
    if normalized not in LEVELS:
        return default

    return normalized  # type: ignore[return-value]


def level_included(item_level: FlowLevel, selected_level: str) -> bool:
    if selected_level == "all":
        return True

    selected = normalize_level(selected_level, "detail")
    return LEVELS.index(item_level) <= LEVELS.index(selected)


def filter_flows_by_level(flows: list[GraphFlow], selected_level: str) -> list[GraphFlow]:
    if selected_level == "all":
        return deepcopy(flows)

    filtered: list[GraphFlow] = []
    for flow in flows:
        if not level_included(flow.level, selected_level):
            continue

        flow_copy = deepcopy(flow)
        flow_copy.items = [
            item for item in flow_copy.items if level_included(item.level, selected_level)
        ]
        filtered.append(flow_copy)

    return filtered


def infer_item_level(item: GraphItem) -> FlowLevel:
    if item.level != "support":
        return item.level

    target = (item.target or item.label).lower()

    if any(token in target for token in ("log", "format", "encode", "decode", "to_", "from_")):
        return "utility"

    if any(token in target for token in ("validate", "check", "guard")):
        return "support"

    if any(token in target for token in ("fetch", "load", "save", "store", "query")):
        return "support"

    if item.kind == "branch" and item.yes_terminal is not None:
        return "support"

    return "support"


def apply_inferred_levels(flows: list[GraphFlow]) -> list[GraphFlow]:
    for flow in flows:
        for item in flow.items:
            item.level = infer_item_level(item)
    return flows
