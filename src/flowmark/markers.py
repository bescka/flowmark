from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import wraps
from typing import ParamSpec, TypeVar

from flowmark.model import FlowLevel

P = ParamSpec("P")
R = TypeVar("R")


@dataclass(frozen=True)
class StepTrace:
    label: str
    target: str


@dataclass(frozen=True)
class BranchTrace:
    label: str
    result: bool


@dataclass(frozen=True)
class LoopTrace:
    label: str
    target: str | None = None


@dataclass
class FlowTrace:
    label: str
    target: str
    steps: list[StepTrace] = field(default_factory=list)
    branches: list[BranchTrace] = field(default_factory=list)
    loops: list[LoopTrace] = field(default_factory=list)


_active_trace: ContextVar[FlowTrace | None] = ContextVar("active_trace", default=None)


def flow(
    label: str,
    *,
    level: FlowLevel | None = None,
    tags: list[str] | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorate(function: Callable[P, R]) -> Callable[P, R]:
        @wraps(function)
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
            return function(*args, **kwargs)

        wrapped.__flow_label__ = label  # type: ignore[attr-defined]
        wrapped.__flow_level__ = level  # type: ignore[attr-defined]
        wrapped.__flow_tags__ = tags or []  # type: ignore[attr-defined]
        return wrapped

    return decorate


def step(
    label: str,
    target: Callable[P, R],
    *,
    level: FlowLevel | None = None,
    tags: list[str] | None = None,
) -> Callable[P, R]:
    @wraps(target)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
        trace = _active_trace.get()

        if trace is not None:
            trace.steps.append(StepTrace(label=label, target=_target_name(target)))

        return target(*args, **kwargs)

    wrapped.__step_label__ = label  # type: ignore[attr-defined]
    wrapped.__step_target__ = target  # type: ignore[attr-defined]
    wrapped.__step_level__ = level  # type: ignore[attr-defined]
    wrapped.__step_tags__ = tags or []  # type: ignore[attr-defined]
    return wrapped


def branch(
    label: str,
    condition: object,
    *,
    level: FlowLevel | None = None,
    tags: list[str] | None = None,
) -> bool:
    result = bool(condition)
    trace = _active_trace.get()

    if trace is not None:
        trace.branches.append(BranchTrace(label=label, result=result))

    return result


def loop(
    label: str,
    iterable: object,
    *,
    level: FlowLevel | None = None,
    tags: list[str] | None = None,
) -> object:
    trace = _active_trace.get()

    if trace is not None:
        trace.loops.append(
            LoopTrace(label=label, target=_loop_target_name(iterable)),
        )

    return iterable


def trace_flow(function: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> tuple[R, FlowTrace]:
    label = getattr(function, "__flow_label__", function.__name__)
    trace = FlowTrace(label=label, target=function.__name__)
    token = _active_trace.set(trace)

    try:
        result = function(*args, **kwargs)
    finally:
        _active_trace.reset(token)

    return result, trace


def _target_name(target: Callable[..., object]) -> str:
    return getattr(target, "__qualname__", getattr(target, "__name__", repr(target)))


def _loop_target_name(value: object) -> str | None:
    if value is None:
        return None

    if callable(value):
        return _target_name(value)

    return repr(value)
