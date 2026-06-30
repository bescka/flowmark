from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from flowmark.levels import filter_flows_by_level
from flowmark.model import GraphFlow, GraphItem


def render_outline_json(flows: list[GraphFlow], level: str = "all") -> str:
    return json.dumps({"flows": [_flow_outline(flow) for flow in filter_flows_by_level(flows, level)]}, indent=2) + "\n"


def render_outline_markdown(flows: list[GraphFlow], level: str = "all") -> str:
    lines = ["# Flowmark Outline", ""]

    for flow in filter_flows_by_level(flows, level):
        lines.append(f"## {flow.label}")
        lines.append("")
        lines.append(f"- target: `{flow.target}`")
        lines.append(f"- level: `{flow.level}`")

        if flow.tags:
            lines.append(f"- tags: {', '.join(flow.tags)}")

        if flow.items:
            lines.append("")
            for item in flow.items:
                target = f" -> `{item.target}`" if item.target else ""
                lines.append(f"- {item.kind}: {item.label}{target} (`{item.level}`)")

        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _flow_outline(flow: GraphFlow) -> dict[str, Any]:
    return {
        "id": flow.id,
        "kind": "flow",
        "label": flow.label,
        "target": flow.target,
        "level": flow.level,
        "tags": flow.tags,
        "location": asdict(flow.location) if flow.location is not None else None,
        "children": [_item_outline(item) for item in flow.items],
    }


def _item_outline(item: GraphItem) -> dict[str, Any]:
    return {
        "id": item.id,
        "kind": item.kind,
        "label": item.label,
        "target": item.target,
        "level": item.level,
        "tags": item.tags,
        "location": asdict(item.location) if item.location is not None else None,
        "yes_terminal": item.yes_terminal,
    }
