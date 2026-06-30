from __future__ import annotations

from flowmark.levels import filter_flows_by_level
from flowmark.model import GraphFlow, GraphItem, SourceSpan


def render_mermaid(flows: list[GraphFlow], level: str = "all") -> str:
    flows = filter_flows_by_level(flows, level)
    lines = ["flowchart TD"]

    for flow_index, flow in enumerate(flows, start=1):
        flow_id = f"flow_{flow_index}"
        item_ids = {
            index: f"{flow_id}_item_{index}"
            for index, _item in enumerate(flow.items, start=1)
        }
        terminal_ids = {
            index: f"{flow_id}_terminal_{index}"
            for index, item in enumerate(flow.items, start=1)
            if item.kind == "branch" and item.yes_terminal is not None
        }

        lines.append(f'  {flow_id}["{_escape(flow.label)}\\n{_escape(flow.target)}"]')

        for item_index, item in enumerate(flow.items, start=1):
            item_id = item_ids[item_index]

            if item.kind == "branch":
                lines.append(f'  {item_id}{{"{_escape(item.label)}"}}')
            elif item.kind == "loop":
                target_text = f"\\n{_escape(item.target)}" if item.target else ""
                lines.append(f"  {item_id}{{{{{_escape(item.label)}{target_text}}}}}")
            else:
                lines.append(f'  {item_id}["{_escape(item.label)}\\n{_escape(item.target or "")}"]')

        for item_index, terminal_id in terminal_ids.items():
            terminal_label = flow.items[item_index - 1].yes_terminal or "branch body"
            lines.append(f'  {terminal_id}(["{_escape(terminal_label)}"])')

        if flow.items:
            lines.append(f"  {flow_id} --> {item_ids[1]}")

        for item_index, item in enumerate(flow.items, start=1):
            item_id = item_ids[item_index]

            if item.kind == "branch":
                _render_branch_edges(lines, flow.items, item_index, item_id, item_ids, terminal_ids)
                continue

            if item.kind == "loop":
                _render_loop_edges(lines, flow.items, item_index, item_id, item_ids)
                continue

            loop_index = _containing_loop_index(flow.items, item_index)
            if loop_index is not None:
                if item_index == _last_loop_body_item_index(flow.items, loop_index):
                    lines.append(f"  {item_id} -->|next| {item_ids[loop_index]}")
                    continue

                next_in_body = _next_item_index_in_loop_body(flow.items, item_index, loop_index)
                if next_in_body is not None:
                    lines.append(f"  {item_id} --> {item_ids[next_in_body]}")
                continue

            terminal_branch_index = _terminal_branch_index_for_item(flow.items, item_index)
            if terminal_branch_index is not None:
                lines.append(f"  {item_id} --> {terminal_ids[terminal_branch_index]}")
                continue

            next_index = _next_item_index_outside_containers(flow.items, item_index)
            if next_index is not None:
                lines.append(f"  {item_id} --> {item_ids[next_index]}")

    return "\n".join(lines) + "\n"


def render_markdown(mermaid_graph: str, title: str) -> str:
    return f"""# {title}

```mermaid
{mermaid_graph}```
"""


def _render_branch_edges(
    lines: list[str],
    items: list[GraphItem],
    item_index: int,
    item_id: str,
    item_ids: dict[int, str],
    terminal_ids: dict[int, str],
) -> None:
    item = items[item_index - 1]
    yes_index = _first_item_index_in_range(items, item.yes_span)
    no_index = _first_item_index_after(items, item.after_yes)

    if yes_index is not None:
        lines.append(f"  {item_id} -->|yes| {item_ids[yes_index]}")
    elif item_index in terminal_ids:
        lines.append(f"  {item_id} -->|yes| {terminal_ids[item_index]}")

    if no_index is not None:
        lines.append(f"  {item_id} -->|no| {item_ids[no_index]}")

    if yes_index is None and no_index is None:
        next_index = _next_item_index_outside_containers(items, item_index)
        if next_index is not None:
            lines.append(f"  {item_id} --> {item_ids[next_index]}")


def _render_loop_edges(
    lines: list[str],
    items: list[GraphItem],
    item_index: int,
    item_id: str,
    item_ids: dict[int, str],
) -> None:
    body_indices = _loop_body_item_indices(items, item_index)

    if body_indices:
        lines.append(f"  {item_id} -->|each| {item_ids[body_indices[0]]}")
        last_body = body_indices[-1]
        if last_body != item_index:
            lines.append(f"  {item_ids[last_body]} -->|next| {item_id}")

    after_index = _first_item_index_after_loop(items, item_index)
    if after_index is not None:
        lines.append(f"  {item_id} -->|done| {item_ids[after_index]}")


def _loop_body_item_indices(items: list[GraphItem], loop_index: int) -> list[int]:
    loop_item = items[loop_index - 1]
    if loop_item.body_span is None:
        return []

    return [
        index
        for index, item in enumerate(items, start=1)
        if index != loop_index and _item_in_span(item, loop_item.body_span)
    ]


def _last_loop_body_item_index(items: list[GraphItem], loop_index: int) -> int | None:
    body_indices = _loop_body_item_indices(items, loop_index)
    return body_indices[-1] if body_indices else None


def _next_item_index_in_loop_body(
    items: list[GraphItem],
    current_index: int,
    loop_index: int,
) -> int | None:
    body_indices = _loop_body_item_indices(items, loop_index)

    try:
        position = body_indices.index(current_index)
    except ValueError:
        return None

    next_position = position + 1
    if next_position >= len(body_indices):
        return None

    return body_indices[next_position]


def _first_item_index_after_loop(items: list[GraphItem], loop_index: int) -> int | None:
    loop_item = items[loop_index - 1]
    if loop_item.after_body is None:
        return _next_item_index(items, loop_index)

    for index, item in enumerate(items, start=1):
        if index <= loop_index:
            continue

        if item.span is not None and item.span.start >= loop_item.after_body:
            if loop_item.body_span is None or not _item_in_span(item, loop_item.body_span):
                return index

    return None


def _containing_loop_index(items: list[GraphItem], item_index: int) -> int | None:
    item = items[item_index - 1]
    if item.span is None:
        return None

    match: int | None = None
    match_size: int | None = None

    for loop_index, loop_item in enumerate(items, start=1):
        if loop_item.kind != "loop" or loop_item.body_span is None:
            continue

        if not _item_in_span(item, loop_item.body_span):
            continue

        body_size = loop_item.body_span.end - loop_item.body_span.start
        if match is None or (match_size is not None and body_size < match_size):
            match = loop_index
            match_size = body_size

    return match


def _next_item_index_outside_containers(items: list[GraphItem], current_index: int) -> int | None:
    next_index = current_index + 1

    while next_index <= len(items):
        if _containing_loop_index(items, next_index) is None:
            return next_index
        next_index += 1

    return None


def _item_in_span(item: GraphItem, span: SourceSpan) -> bool:
    if item.span is None:
        return False

    return span.start <= item.span.start < span.end


def _first_item_index_in_range(items: list[GraphItem], span: object) -> int | None:
    if span is None or not hasattr(span, "start") or not hasattr(span, "end"):
        return None

    for index, item in enumerate(items, start=1):
        if item.span is not None and span.start <= item.span.start < span.end:
            return index

    return None


def _first_item_index_after(items: list[GraphItem], start: int | None) -> int | None:
    if start is None:
        return None

    for index, item in enumerate(items, start=1):
        if item.span is not None and item.span.start >= start:
            return index

    return None


def _terminal_branch_index_for_item(items: list[GraphItem], item_index: int) -> int | None:
    item = items[item_index - 1]
    if item.span is None:
        return None

    for branch_index, branch in enumerate(items, start=1):
        if branch.kind != "branch" or branch.yes_terminal is None or branch.yes_span is None:
            continue

        if not (branch.yes_span.start <= item.span.start < branch.yes_span.end):
            continue

        later_item_in_branch = any(
            later.span is not None and branch.yes_span.start <= later.span.start < branch.yes_span.end
            for later in items[item_index:]
        )

        if not later_item_in_branch:
            return branch_index

    return None


def _next_item_index(items: list[GraphItem], current_index: int) -> int | None:
    next_index = current_index + 1

    if next_index > len(items):
        return None

    return next_index


def _escape(value: str) -> str:
    return value.replace('"', '\\"')
