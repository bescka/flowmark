from __future__ import annotations

import re
from pathlib import Path

from flowmark.levels import apply_inferred_levels, normalize_level
from flowmark.model import GraphFlow, GraphItem, SourceSpan, TerminalOutcome, location_from_offsets

FLOW_PATTERN = re.compile(
    r"\bflow\(\s*(['\"])(?P<label>.*?)\1\s*,\s*(?:async\s+)?function\s+(?P<target>[A-Za-z_$][\w$]*)",
    re.DOTALL,
)

STEP_PATTERN = re.compile(
    r"\bstep\(\s*(['\"])(?P<label>.*?)\1\s*,\s*(?P<target>[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)?)\s*(?:,\s*(?P<metadata>\{.*?\}))?\s*\)",
    re.DOTALL,
)

BRANCH_PATTERN = re.compile(
    r"\bbranch\(\s*(['\"])(?P<label>.*?)\1\s*,(?P<rest>.*?)\)",
    re.DOTALL,
)

LOOP_PATTERN = re.compile(
    r"\bloop\(\s*(['\"])(?P<label>.*?)\1\s*,(?P<rest>.*?)\)",
    re.DOTALL,
)


def extract_flows(source: str, source_path: str | None = None) -> list[GraphFlow]:
    flow_matches = list(FLOW_PATTERN.finditer(source))
    flows: list[GraphFlow] = []

    for index, match in enumerate(flow_matches):
        body_start = match.end()
        body_end = flow_matches[index + 1].start() if index + 1 < len(flow_matches) else len(source)
        body = source[body_start:body_end]
        body_offset = body_start
        flow_metadata = _metadata_from_object(_flow_metadata_source(source, match.start()) or "")
        flow = GraphFlow(
            label=_clean_label(match.group("label")),
            target=match.group("target"),
            language="typescript",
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
            end = body_offset + item_match.end()

            if kind == "step":
                metadata = _metadata_from_object(item_match.group("metadata") or "")
                flow.items.append(
                    GraphItem(
                        kind="step",
                        label=_clean_label(item_match.group("label")),
                        target=item_match.group("target"),
                        level=metadata.level or "support",
                        tags=metadata.tags,
                        span=SourceSpan(start=start, end=end),
                        location=location_from_offsets(source, source_path, start, end),
                    )
                )
                continue

            if kind == "loop":
                body_start, body_end, after_end = _loop_scope(body, item_match.start(), item_match.end())
                body_span = (
                    SourceSpan(start=body_offset + body_start, end=body_offset + body_end)
                    if body_start is not None and body_end is not None
                    else None
                )
                loop_metadata = _metadata_from_branch(item_match.group("rest"))
                flow.items.append(
                    GraphItem(
                        kind="loop",
                        label=_clean_label(item_match.group("label")),
                        target=_loop_target_from_rest(item_match.group("rest")),
                        level=loop_metadata.level or "support",
                        tags=loop_metadata.tags,
                        span=SourceSpan(start=start, end=end),
                        location=location_from_offsets(source, source_path, start, end),
                        body_span=body_span,
                        after_body=body_offset + after_end if after_end is not None else None,
                    )
                )
                continue

            yes_start, yes_end, after_end = _if_scope_for_branch(
                body,
                item_match.start(),
                item_match.end(),
            )
            yes_span = (
                SourceSpan(start=body_offset + yes_start, end=body_offset + yes_end)
                if yes_start is not None and yes_end is not None
                else None
            )
            branch_metadata = _metadata_from_branch(item_match.group("rest"))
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


def _flow_metadata_source(source: str, flow_start: int) -> str | None:
    open_index = source.find("(", flow_start)
    close_index = _find_matching(source, open_index, "(", ")")
    if close_index is None:
        return None

    call_tail = source[flow_start:close_index]
    metadata_match = re.search(r",\s*(\{[^{}]*\})\s*$", call_tail, re.DOTALL)
    if metadata_match is None:
        return None
    return metadata_match.group(1)


class _Metadata:
    def __init__(self, level: str | None = None, tags: list[str] | None = None) -> None:
        self.level = normalize_level(level, "support") if level is not None else None
        self.tags = tags or []


def _metadata_from_branch(rest: str) -> _Metadata:
    metadata_match = re.search(r",\s*(\{.*\})\s*$", rest, re.DOTALL)
    if metadata_match is None:
        return _Metadata()
    return _metadata_from_object(metadata_match.group(1))


def _metadata_from_object(source: str) -> _Metadata:
    if not source:
        return _Metadata()

    level_match = re.search(r"\blevel\s*:\s*(['\"])(?P<level>.*?)\1", source)
    tags_match = re.search(r"\btags\s*:\s*\[(?P<tags>.*?)\]", source, re.DOTALL)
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


def _loop_scope(
    source: str,
    loop_start: int,
    loop_end: int,
) -> tuple[int | None, int | None, int | None]:
    for for_match in reversed(list(re.finditer(r"\bfor\s*\(", source[:loop_start]))):
        open_index = source.find("(", for_match.start())
        close_index = _find_matching(source, open_index, "(", ")")

        if close_index is None or not (open_index < loop_start < close_index):
            continue

        header = source[open_index:close_index + 1]
        if " of " not in header and " in " not in header:
            continue

        body_start = _first_non_whitespace(source, close_index + 1)

        if body_start is None or body_start >= len(source) or source[body_start] != "{":
            continue

        body_end = _find_matching(source, body_start, "{", "}")

        if body_end is None:
            continue

        return body_start + 1, body_end, body_end + 1

    for while_match in reversed(list(re.finditer(r"\bwhile\s*\(", source[:loop_start]))):
        open_index = source.find("(", while_match.start())
        close_index = _find_matching(source, open_index, "(", ")")

        if close_index is None or not (open_index < loop_start < close_index):
            continue

        body_start = _first_non_whitespace(source, close_index + 1)

        if body_start is None or body_start >= len(source) or source[body_start] != "{":
            continue

        body_end = _find_matching(source, body_start, "{", "}")

        if body_end is None:
            continue

        return body_start + 1, body_end, body_end + 1

    return None, None, None


def _loop_target_from_rest(rest: str) -> str | None:
    trimmed = rest.strip()
    metadata_match = re.search(r",\s*(\{.*\})\s*$", trimmed, re.DOTALL)
    if metadata_match is not None:
        trimmed = trimmed[: metadata_match.start()].rstrip().rstrip(",")

    target_match = re.match(r"\s*(?P<target>[A-Za-z_$][\w$.]*)", trimmed)
    if target_match is None:
        return None

    return target_match.group("target")


def _if_scope_for_branch(
    source: str,
    branch_start: int,
    branch_end: int,
) -> tuple[int | None, int | None, int | None]:
    for if_match in reversed(list(re.finditer(r"\bif\s*\(", source[:branch_start]))):
        condition_start = source.find("(", if_match.start())
        condition_end = _find_matching(source, condition_start, "(", ")")

        if condition_end is None:
            continue

        body_start = _first_non_whitespace(source, condition_end + 1)

        if body_start is None or body_start >= len(source) or source[body_start] != "{":
            continue

        body_end = _find_matching(source, body_start, "{", "}")

        if body_end is None:
            continue

        if condition_start < branch_start < condition_end:
            return body_start + 1, body_end, body_end + 1

        if body_start < branch_start < body_end:
            return branch_end, body_end, body_end + 1

    return None, None, None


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

        if char in {"'", '"', "`"}:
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


def _first_non_whitespace(source: str, start: int) -> int | None:
    for index in range(start, len(source)):
        if not source[index].isspace():
            return index

    return None


def _branch_terminal(
    source: str,
    start: int | None,
    end: int | None,
) -> TerminalOutcome | None:
    if start is None or end is None:
        return None

    body = source[start:end]

    if re.search(r"\bthrow\b", body):
        return "throws"

    if re.search(r"\bcontinue\b", body):
        return "continues"

    if re.search(r"\breturn\b", body):
        return "returns"

    if not STEP_PATTERN.search(body) and not BRANCH_PATTERN.search(body):
        return "branch body"

    return None
