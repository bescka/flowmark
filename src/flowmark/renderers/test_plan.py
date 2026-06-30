from __future__ import annotations

from flowmark.levels import filter_flows_by_level
from flowmark.model import GraphFlow, GraphItem


def render_test_plan_markdown(flows: list[GraphFlow], level: str = "support") -> str:
    lines: list[str] = ["# Flowmark Test Plan", ""]

    for flow in filter_flows_by_level(flows, level):
        lines.append(f"## {flow.label}")
        lines.append("")
        lines.append(f"Target: `{flow.target}`")
        lines.append("")
        lines.append("### Main Path")
        lines.append("")

        main_steps = [item for item in flow.items if item.kind == "step"]
        if main_steps:
            for item in main_steps:
                lines.append(f"- {item.label}")
        else:
            lines.append("- No marked steps.")

        branches = [item for item in flow.items if item.kind == "branch"]
        if branches:
            lines.append("")
            lines.append("### Branch Cases")
            lines.append("")
            for branch in branches:
                lines.append(f"- {branch.label}")
                lines.append(f"  - yes: {_yes_outcome(branch)}")
                no_target = _next_item_after(flow.items, branch)
                lines.append(f"  - no: {no_target.label if no_target is not None else 'continues'}")

        loops = [item for item in flow.items if item.kind == "loop"]
        if loops:
            lines.append("")
            lines.append("### Loop Cases")
            lines.append("")
            for loop in loops:
                body_steps = _loop_body_steps(flow.items, loop)
                lines.append(f"- {loop.label}")
                if body_steps:
                    for body_step in body_steps:
                        lines.append(f"  - each: {body_step.label}")
                else:
                    lines.append("  - each: (empty body)")

        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _yes_outcome(branch: GraphItem) -> str:
    if branch.yes_terminal is not None:
        return branch.yes_terminal
    return "branch body"


def _next_item_after(items: list[GraphItem], current: GraphItem) -> GraphItem | None:
    try:
        index = items.index(current)
    except ValueError:
        return None

    next_index = index + 1
    if next_index >= len(items):
        return None
    return items[next_index]


def _loop_body_steps(items: list[GraphItem], loop: GraphItem) -> list[GraphItem]:
    if loop.body_span is None:
        return []

    return [
        item
        for item in items
        if item.kind == "step"
        and item.span is not None
        and loop.body_span.start <= item.span.start < loop.body_span.end
    ]
