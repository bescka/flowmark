from __future__ import annotations

import ast
from pathlib import Path

from flowmark.levels import apply_inferred_levels, normalize_level
from flowmark.model import FlowLevel, GraphFlow, GraphItem, SourceLocation, SourceSpan


def extract_flows(source: str, source_path: str | None = None) -> list[GraphFlow]:
    tree = ast.parse(source)
    flows: list[GraphFlow] = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        flow_label = _flow_label(node)
        if flow_label is None:
            continue

        metadata = _call_metadata(_flow_decorator(node))

        flow = GraphFlow(
            label=flow_label,
            target=node.name,
            language="python",
            source_path=source_path,
            level=metadata.level or "core",
            tags=metadata.tags,
            location=_location_for(node, source_path),
        )

        items: list[GraphItem] = []
        for child in ast.walk(node):
            item = _flowmark_item(child, source, source_path)
            if item is not None:
                items.append(item)

        items.extend(_loop_items(node, source, source_path))

        flow.items.extend(sorted(items, key=lambda item: item.span.start if item.span else 0))
        flows.append(flow)

    return apply_inferred_levels(flows)


def extract_flows_from_path(source_path: Path) -> list[GraphFlow]:
    return extract_flows(source_path.read_text(), str(source_path))


def _flow_label(function: ast.FunctionDef | ast.AsyncFunctionDef) -> str | None:
    decorator = _flow_decorator(function)
    if decorator is not None and decorator.args:
        return _string_literal(decorator.args[0])

    return None


def _flow_decorator(function: ast.FunctionDef | ast.AsyncFunctionDef) -> ast.Call | None:
    for decorator in function.decorator_list:
        if not isinstance(decorator, ast.Call):
            continue

        if _name(decorator.func) == "flow" and decorator.args:
            return decorator

    return None


def _flowmark_item(node: ast.AST, source: str, source_path: str | None) -> GraphItem | None:
    step = _step_call(node, source, source_path)
    if step is not None:
        return step

    return _branch_call(node, source, source_path)


def _step_call(node: ast.AST, source: str, source_path: str | None) -> GraphItem | None:
    if not isinstance(node, ast.Call):
        return None

    if not isinstance(node.func, ast.Call):
        return None

    step_marker = node.func

    if _name(step_marker.func) != "step" or len(step_marker.args) < 2:
        return None

    label = _string_literal(step_marker.args[0])
    target = _name(step_marker.args[1])

    if label is None or target is None:
        return None

    metadata = _call_metadata(step_marker)
    return GraphItem(
        kind="step",
        label=label,
        target=target,
        level=metadata.level or "support",
        tags=metadata.tags,
        span=_span_for(node, source),
        location=_location_for(node, source_path),
    )


def _loop_items(
    function: ast.FunctionDef | ast.AsyncFunctionDef,
    source: str,
    source_path: str | None,
) -> list[GraphItem]:
    items: list[GraphItem] = []

    for child in ast.walk(function):
        if isinstance(child, ast.For):
            item = _loop_from_for(child, source, source_path)
            if item is not None:
                items.append(item)
        elif isinstance(child, ast.While):
            item = _loop_from_while(child, source, source_path)
            if item is not None:
                items.append(item)

    return items


def _loop_from_for(for_node: ast.For, source: str, source_path: str | None) -> GraphItem | None:
    if not isinstance(for_node.iter, ast.Call):
        return None

    return _loop_item(
        for_node.iter,
        for_node.body,
        for_node,
        source,
        source_path,
    )


def _loop_from_while(while_node: ast.While, source: str, source_path: str | None) -> GraphItem | None:
    if not isinstance(while_node.test, ast.Call):
        return None

    return _loop_item(
        while_node.test,
        while_node.body,
        while_node,
        source,
        source_path,
    )


def _loop_item(
    loop_call: ast.Call,
    body: list[ast.stmt],
    container: ast.AST,
    source: str,
    source_path: str | None,
) -> GraphItem | None:
    if _name(loop_call.func) != "loop" or not loop_call.args:
        return None

    label = _string_literal(loop_call.args[0])
    if label is None:
        return None

    target = _expression_name(loop_call.args[1]) if len(loop_call.args) > 1 else None
    metadata = _call_metadata(loop_call)
    container_span = _span_for(container, source)

    return GraphItem(
        kind="loop",
        label=label,
        target=target,
        level=metadata.level or "support",
        tags=metadata.tags,
        span=container_span,
        location=_location_for(container, source_path),
        body_span=_body_span_for_suite(body, source),
        after_body=container_span.end if container_span is not None else None,
    )


def _body_span_for_suite(suite: list[ast.stmt], source: str) -> SourceSpan | None:
    if not suite:
        return None

    first_span = _span_for(suite[0], source)
    last_span = _span_for(suite[-1], source)

    if first_span is None or last_span is None:
        return None

    return SourceSpan(start=first_span.start, end=last_span.end)


def _expression_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        parent = _expression_name(node.value)

        if parent is None:
            return node.attr

        return f"{parent}.{node.attr}"

    if isinstance(node, ast.Call):
        return _name(node.func)

    return None


def _branch_call(node: ast.AST, source: str, source_path: str | None) -> GraphItem | None:
    if not isinstance(node, ast.Call):
        return None

    if _name(node.func) != "branch" or len(node.args) < 2:
        return None

    label = _string_literal(node.args[0])
    if label is None:
        return None

    metadata = _call_metadata(node)
    return GraphItem(
        kind="branch",
        label=label,
        level=metadata.level or "support",
        tags=metadata.tags,
        span=_span_for(node, source),
        location=_location_for(node, source_path),
    )


def _span_for(node: ast.AST, source: str) -> SourceSpan | None:
    if not all(
        hasattr(node, attr)
        for attr in ("lineno", "col_offset", "end_lineno", "end_col_offset")
    ):
        return None

    lines = source.splitlines(keepends=True)
    start = sum(len(line) for line in lines[: node.lineno - 1]) + node.col_offset
    end = sum(len(line) for line in lines[: node.end_lineno - 1]) + node.end_col_offset
    return SourceSpan(start=start, end=end)


def _location_for(node: ast.AST, source_path: str | None) -> SourceLocation | None:
    if not hasattr(node, "lineno"):
        return None

    return SourceLocation(
        path=source_path,
        line=getattr(node, "lineno", None),
        column=getattr(node, "col_offset", None),
        end_line=getattr(node, "end_lineno", None),
        end_column=getattr(node, "end_col_offset", None),
    )


class _Metadata:
    def __init__(self, level: FlowLevel | None = None, tags: list[str] | None = None) -> None:
        self.level = level
        self.tags = tags or []


def _call_metadata(call: ast.Call | None) -> _Metadata:
    if call is None:
        return _Metadata()

    level: FlowLevel | None = None
    tags: list[str] = []

    for keyword in call.keywords:
        if keyword.arg == "level":
            level_value = _string_literal(keyword.value)
            level = normalize_level(level_value, "support") if level_value is not None else None
        elif keyword.arg == "tags":
            tags = _string_list(keyword.value)

    return _Metadata(level=level, tags=tags)


def _string_list(node: ast.AST) -> list[str]:
    if not isinstance(node, (ast.List, ast.Tuple)):
        return []

    values: list[str] = []
    for element in node.elts:
        value = _string_literal(element)
        if value is not None:
            values.append(value)
    return values


def _name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        parent = _name(node.value)

        if parent is None:
            return node.attr

        return f"{parent}.{node.attr}"

    return None


def _string_literal(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value

    return None
