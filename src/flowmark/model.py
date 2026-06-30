from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Literal

GraphItemKind = Literal["step", "branch", "loop"]
TerminalOutcome = Literal["throws", "returns", "continues", "branch body"]
FlowLevel = Literal["core", "support", "detail", "utility", "external"]
LEVELS: tuple[FlowLevel, ...] = ("core", "support", "detail", "utility", "external")


@dataclass(frozen=True)
class SourceSpan:
    """Character offsets for a Flowmark item in the source file."""

    start: int
    end: int


@dataclass(frozen=True)
class SourceLocation:
    path: str | None = None
    line: int | None = None
    column: int | None = None
    end_line: int | None = None
    end_column: int | None = None


@dataclass
class GraphItem:
    kind: GraphItemKind
    label: str
    target: str | None = None
    id: str | None = None
    level: FlowLevel = "support"
    tags: list[str] = field(default_factory=list)
    parent_id: str | None = None
    span: SourceSpan | None = None
    location: SourceLocation | None = None
    yes_span: SourceSpan | None = None
    after_yes: int | None = None
    yes_terminal: TerminalOutcome | None = None
    body_span: SourceSpan | None = None
    after_body: int | None = None

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = stable_id(self.target or self.label)


@dataclass
class GraphFlow:
    label: str
    target: str
    language: str
    id: str | None = None
    level: FlowLevel = "core"
    tags: list[str] = field(default_factory=list)
    parent_id: str | None = None
    source_path: str | None = None
    location: SourceLocation | None = None
    items: list[GraphItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.id is None:
            self.id = stable_id(self.target or self.label)

    @property
    def steps(self) -> list[GraphItem]:
        return [item for item in self.items if item.kind == "step"]

    @property
    def branches(self) -> list[GraphItem]:
        return [item for item in self.items if item.kind == "branch"]

    @property
    def loops(self) -> list[GraphItem]:
        return [item for item in self.items if item.kind == "loop"]


def stable_id(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower()).strip("_")
    return normalized or "flowmark_item"


def location_from_offsets(
    source: str,
    path: str | None,
    start: int,
    end: int,
) -> SourceLocation:
    start_line, start_column = _line_column(source, start)
    end_line, end_column = _line_column(source, end)
    return SourceLocation(
        path=path,
        line=start_line,
        column=start_column,
        end_line=end_line,
        end_column=end_column,
    )


def _line_column(source: str, offset: int) -> tuple[int, int]:
    prefix = source[:offset]
    line = prefix.count("\n") + 1
    line_start = prefix.rfind("\n")
    column = offset + 1 if line_start == -1 else offset - line_start
    return line, column
