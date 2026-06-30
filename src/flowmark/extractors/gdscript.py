from __future__ import annotations

import re
from pathlib import Path

from flowmark.levels import apply_inferred_levels, normalize_level
from flowmark.model import GraphFlow, GraphItem, SourceSpan, TerminalOutcome, location_from_offsets

FUNCTION_PATTERN = re.compile(r"(?m)^(?P<indent>[ \t]*)func\s+(?P<target>[A-Za-z_]\w*)\s*\(")
FLOW_PATTERN = re.compile(
    r"\bFlowmark\.flow\(\s*(['\"])(?P<label>.*?)\1\s*(?:,\s*(?P<metadata>\{.*?\}))?\s*\)",
    re.DOTALL,
)
STEP_PATTERN = re.compile(
    r"\bFlowmark\.step\(\s*(['\"])(?P<label>.*?)\1\s*,\s*(['\"])(?P<target>.*?)\3(?P<rest>.*?)\)",
    re.DOTALL,
)
BRANCH_PATTERN = re.compile(r"\bFlowmark\.branch\(\s*(['\"])(?P<label>.*?)\1\s*,(?P<rest>.*?)\)", re.DOTALL)
LOOP_PATTERN = re.compile(r"\bFlowmark\.loop\(\s*(['\"])(?P<label>.*?)\1\s*,(?P<rest>.*?)\)", re.DOTALL)


def extract_flows(source: str, source_path: str | None = None) -> list[GraphFlow]:
    function_matches = list(FUNCTION_PATTERN.finditer(source))
    flows: list[GraphFlow] = []

    for index, match in enumerate(function_matches):
        body_start = match.end()
        body_end = (
            function_matches[index + 1].start()
            if index + 1 < len(function_matches)
            else len(source)
        )
        body = source[body_start:body_end]
        flow_match = FLOW_PATTERN.search(body)

        if flow_match is None:
            continue

        body_offset = body_start
        flow_metadata = _metadata_from_object(flow_match.group("metadata") or "")
        flow = GraphFlow(
            label=_clean_label(flow_match.group("label")),
            target=match.group("target"),
            language="gdscript",
            source_path=source_path,
            level=flow_metadata.level or "core",
            tags=flow_metadata.tags,
            location=location_from_offsets(source, source_path, match.start(), match.end()),
        )

        ordered_matches = sorted(
            [("step", step_match) for step_match in STEP_PATTERN.finditer(body)]
            + [("branch", branch_match) for branch_match in BRANCH_PATTERN.finditer(body)]
            + [("loop", loop_match) for loop_match in LOOP_PATTERN.finditer(body)],
            key=lambda item: item[1].start(),
        )

        for kind, item_match in ordered_matches:
            start = body_offset + item_match.start()
            call_end = _call_end(body, item_match.start()) or item_match.end()
            end = body_offset + call_end

            if kind == "step":
                step_rest = item_match.group("rest") + body[item_match.end(): call_end - 1]
                step_metadata = _metadata_from_call_rest(step_rest)
                flow.items.append(
                    GraphItem(
                        kind="step",
                        label=_clean_label(item_match.group("label")),
                        target=item_match.group("target"),
                        level=step_metadata.level or "support",
                        tags=step_metadata.tags,
                        span=SourceSpan(start=start, end=end),
                        location=location_from_offsets(source, source_path, start, end),
                    )
                )
                continue

            if kind == "loop":
                call_end = _call_end(body, item_match.start()) or item_match.end()
                loop_rest = item_match.group("rest") + body[item_match.end(): call_end - 1]
                loop_metadata = _metadata_from_call_rest(loop_rest)
                body_start, body_end, after_end = _loop_scope(body, item_match.start())
                body_span = (
                    SourceSpan(start=body_offset + body_start, end=body_offset + body_end)
                    if body_start is not None and body_end is not None
                    else None
                )
                end = body_offset + call_end
                flow.items.append(
                    GraphItem(
                        kind="loop",
                        label=_clean_label(item_match.group("label")),
                        target=_loop_target_from_rest(loop_rest),
                        level=loop_metadata.level or "support",
                        tags=loop_metadata.tags,
                        span=SourceSpan(start=start, end=end),
                        location=location_from_offsets(source, source_path, start, end),
                        body_span=body_span,
                        after_body=body_offset + after_end if after_end is not None else None,
                    )
                )
                continue

            yes_start, yes_end, after_end = _if_scope_for_branch(body, item_match.start())
            yes_span = (
                SourceSpan(start=body_offset + yes_start, end=body_offset + yes_end)
                if yes_start is not None and yes_end is not None
                else None
            )
            branch_rest = item_match.group("rest") + body[item_match.end(): call_end - 1]
            branch_metadata = _metadata_from_call_rest(branch_rest)
            flow.items.append(
                GraphItem(
                    kind="branch",
                    label=_clean_label(item_match.group("label")),
                    level=branch_metadata.level or "support",
                    tags=branch_metadata.tags,
                    span=SourceSpan(start=start, end=end),
                    location=location_from_offsets(source, source_path, start, end),
                    yes_span=yes_span,
                    after_yes=body_offset + after_end if after_end is not None else None,
                    yes_terminal=_branch_terminal(body, yes_start, yes_end),
                )
            )

        flows.append(flow)

    return apply_inferred_levels(flows)


def extract_flows_from_path(source_path: Path) -> list[GraphFlow]:
    return extract_flows(source_path.read_text(), str(source_path))


def _clean_label(value: str) -> str:
    return " ".join(value.split())


def _call_end(source: str, call_start: int) -> int | None:
    open_index = source.find("(", call_start)
    if open_index == -1:
        return None

    close_index = _find_matching(source, open_index, "(", ")")
    if close_index is None:
        return None

    return close_index + 1


def _find_matching(source: str, start: int, open_char: str, close_char: str) -> int | None:
    if start < 0 or start >= len(source) or source[start] != open_char:
        return None

    depth = 0
    quote: str | None = None
    escaped = False
    index = start

    while index < len(source):
        char = source[index]

        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue

        if char in {"'", '"'}:
            quote = char
            index += 1
            continue

        if char == open_char:
            depth += 1
        elif char == close_char:
            depth -= 1
            if depth == 0:
                return index

        index += 1

    return None


class _Metadata:
    def __init__(self, level: str | None = None, tags: list[str] | None = None) -> None:
        self.level = normalize_level(level, "support") if level is not None else None
        self.tags = tags or []


def _metadata_from_call_rest(rest: str) -> _Metadata:
    metadata_match = re.search(r",\s*(\{.*\})\s*$", rest, re.DOTALL)
    if metadata_match is None:
        return _Metadata()
    return _metadata_from_object(metadata_match.group(1))


def _metadata_from_object(source: str) -> _Metadata:
    if not source:
        return _Metadata()

    level_match = re.search(r"['\"]level['\"]\s*:\s*(['\"])(?P<level>.*?)\1", source)
    tags_match = re.search(r"['\"]tags['\"]\s*:\s*\[(?P<tags>.*?)\]", source, re.DOTALL)
    tags: list[str] = []

    if tags_match is not None:
        tags = [
            match.group("tag")
            for match in re.finditer(r"(['\"])(?P<tag>.*?)\1", tags_match.group("tags"))
        ]

    return _Metadata(
        level=level_match.group("level") if level_match is not None else None,
        tags=tags,
    )


def _loop_scope(source: str, loop_start: int) -> tuple[int | None, int | None, int | None]:
    for for_match in reversed(list(re.finditer(r"\bfor\s+", source[:loop_start]))):
        line_start = source.rfind("\n", 0, for_match.start()) + 1
        line_end = source.find("\n", loop_start)
        if line_end == -1:
            line_end = len(source)

        line = source[line_start:line_end]
        if " in " not in line or not line.rstrip().endswith(":"):
            continue

        for_indent = len(line) - len(line.lstrip(" \t"))
        body_start = line_end + 1
        body_end = _block_end(source, body_start, for_indent)

        if body_start >= body_end:
            continue

        return body_start, body_end, body_end

    for while_match in reversed(list(re.finditer(r"\bwhile\s+", source[:loop_start]))):
        line_start = source.rfind("\n", 0, while_match.start()) + 1
        line_end = source.find("\n", loop_start)
        if line_end == -1:
            line_end = len(source)

        line = source[line_start:line_end]
        if not line.rstrip().endswith(":"):
            continue

        while_indent = len(line) - len(line.lstrip(" \t"))
        body_start = line_end + 1
        body_end = _block_end(source, body_start, while_indent)

        if body_start >= body_end:
            continue

        return body_start, body_end, body_end

    return None, None, None


def _block_end(source: str, body_start: int, parent_indent: int) -> int:
    body_end = body_start

    while body_end < len(source):
        next_line_end = source.find("\n", body_end)
        if next_line_end == -1:
            next_line_end = len(source)

        next_line = source[body_end:next_line_end]
        stripped = next_line.strip()
        if stripped:
            indent = len(next_line) - len(next_line.lstrip(" \t"))
            if indent <= parent_indent:
                break

        body_end = next_line_end + 1

    return body_end


def _loop_target_from_rest(rest: str) -> str | None:
    trimmed = rest.strip()
    metadata_match = re.search(r",\s*(\{.*\})\s*$", trimmed, re.DOTALL)
    if metadata_match is not None:
        trimmed = trimmed[: metadata_match.start()].rstrip().rstrip(",")

    target_match = re.match(r"\s*(?P<target>[A-Za-z_]\w*)", trimmed)
    if target_match is None:
        return None

    return target_match.group("target")


def _if_scope_for_branch(source: str, branch_start: int) -> tuple[int | None, int | None, int | None]:
    line_start = source.rfind("\n", 0, branch_start) + 1
    line_end = source.find("\n", branch_start)
    if line_end == -1:
        line_end = len(source)

    line = source[line_start:line_end]
    if "if" not in line or not line.rstrip().endswith(":"):
        return None, None, None

    branch_indent = len(line) - len(line.lstrip(" \t"))
    body_start = line_end + 1
    body_end = body_start

    while body_end < len(source):
        next_line_end = source.find("\n", body_end)
        if next_line_end == -1:
            next_line_end = len(source)

        next_line = source[body_end:next_line_end]
        stripped = next_line.strip()
        if stripped:
            indent = len(next_line) - len(next_line.lstrip(" \t"))
            if indent <= branch_indent:
                break

        body_end = next_line_end + 1

    if body_start >= body_end:
        return None, None, None

    return body_start, body_end, body_end


def _branch_terminal(source: str, start: int | None, end: int | None) -> TerminalOutcome | None:
    if start is None or end is None:
        return None

    body = source[start:end]

    if re.search(r"\breturn\b", body):
        return "returns"

    if re.search(r"\bcontinue\b", body):
        return "continues"

    if not STEP_PATTERN.search(body) and not BRANCH_PATTERN.search(body):
        return "branch body"

    return None
