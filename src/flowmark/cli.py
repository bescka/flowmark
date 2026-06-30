from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from flowmark.extractors import extract_flows_from_path
from flowmark.levels import filter_flows_by_level
from flowmark.init_project import init_project
from flowmark.renderers import (
    render_markdown,
    render_mermaid,
    render_outline_json,
    render_outline_markdown,
    render_test_plan_markdown,
)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "graph":
        return _graph(args)

    if args.command == "init":
        return _init(args)

    if args.command == "outline":
        return _outline(args)

    if args.command == "test-plan":
        return _test_plan(args)

    parser.print_help(sys.stderr)
    return 2


def _graph(args: argparse.Namespace) -> int:
    source_path = Path(args.source)

    if not source_path.exists():
        print(f"flowmark: source file does not exist: {source_path}", file=sys.stderr)
        return 1

    try:
        flows = extract_flows_from_path(source_path)
    except ValueError as error:
        print(f"flowmark: {error}", file=sys.stderr)
        return 2

    output_format = args.format
    if output_format == "json":
        json_path = _output_path(source_path, args.output, ".flow.json")
        filtered_flows = filter_flows_by_level(flows, args.level)
        json_path.write_text(json.dumps([asdict(flow) for flow in filtered_flows], indent=2) + "\n")
        print(json_path)
        return 0

    mermaid_graph = render_mermaid(flows, level=args.level)

    if output_format in {"mermaid", "both"}:
        mermaid_path = _output_path(source_path, args.output, ".flow.mmd")
        mermaid_path.write_text(mermaid_graph)
        print(mermaid_path)

    if output_format in {"markdown", "both"}:
        markdown_path = _output_path(source_path, args.output, ".flow.md")
        markdown_path.write_text(render_markdown(mermaid_graph, f"{source_path.name} flow"))
        print(markdown_path)

    return 0


def _outline(args: argparse.Namespace) -> int:
    source_path = Path(args.source)
    if not source_path.exists():
        print(f"flowmark: source file does not exist: {source_path}", file=sys.stderr)
        return 1

    try:
        flows = extract_flows_from_path(source_path)
    except ValueError as error:
        print(f"flowmark: {error}", file=sys.stderr)
        return 2

    if args.format == "json":
        output = render_outline_json(flows, level=args.level)
        suffix = ".flow.outline.json"
    else:
        output = render_outline_markdown(flows, level=args.level)
        suffix = ".flow.outline.md"

    output_path = _output_path(source_path, args.output, suffix)
    output_path.write_text(output)
    print(output_path)
    return 0


def _test_plan(args: argparse.Namespace) -> int:
    source_path = Path(args.source)
    if not source_path.exists():
        print(f"flowmark: source file does not exist: {source_path}", file=sys.stderr)
        return 1

    try:
        flows = extract_flows_from_path(source_path)
    except ValueError as error:
        print(f"flowmark: {error}", file=sys.stderr)
        return 2

    output_path = _output_path(source_path, args.output, ".flow.test-plan.md")
    output_path.write_text(render_test_plan_markdown(flows, level=args.level))
    print(output_path)
    return 0


def _init(args: argparse.Namespace) -> int:
    languages = [language for language in args.languages.split(",") if language.strip()]

    try:
        result = init_project(
            Path(args.target),
            languages=languages,
            llm=args.llm,
            force=args.force,
        )
    except ValueError as error:
        print(f"flowmark: {error}", file=sys.stderr)
        return 2

    for path in result.written:
        print(f"created {path}")

    for path in result.skipped:
        print(f"skipped {path}")

    if result.skipped and not args.force:
        print("Use --force to overwrite skipped files.", file=sys.stderr)

    return 0


def _output_path(source_path: Path, output: str | None, suffix: str) -> Path:
    if output is not None:
        output_path = Path(output)
        if output_path.is_dir():
            return output_path / f"{source_path.stem}{suffix}"
        return output_path

    return source_path.with_suffix(suffix)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="flowmark")
    subparsers = parser.add_subparsers(dest="command")

    graph = subparsers.add_parser("graph", help="Extract Flowmark markers and write graph output.")
    graph.add_argument("source", help="Source file to scan.")
    graph.add_argument(
        "--format",
        choices=["both", "mermaid", "markdown", "json"],
        default="both",
        help="Output format to write.",
    )
    graph.add_argument(
        "--level",
        choices=["core", "support", "detail", "utility", "external", "all"],
        default="all",
        help="Maximum abstraction level to include.",
    )
    graph.add_argument(
        "-o",
        "--output",
        help="Output file or directory. Defaults to files beside the source.",
    )

    outline = subparsers.add_parser("outline", help="Write Flowmark outline output.")
    outline.add_argument("source", help="Source file to scan.")
    outline.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="json",
        help="Outline output format.",
    )
    outline.add_argument(
        "--level",
        choices=["core", "support", "detail", "utility", "external", "all"],
        default="all",
        help="Maximum abstraction level to include.",
    )
    outline.add_argument("-o", "--output", help="Output file or directory.")

    test_plan = subparsers.add_parser("test-plan", help="Write a Flowmark test-plan outline.")
    test_plan.add_argument("source", help="Source file to scan.")
    test_plan.add_argument(
        "--level",
        choices=["core", "support", "detail", "utility", "external", "all"],
        default="support",
        help="Maximum abstraction level to include.",
    )
    test_plan.add_argument("-o", "--output", help="Output file or directory.")

    init = subparsers.add_parser("init", help="Add Flowmark starter files to a project.")
    init.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Project directory to initialize. Defaults to the current directory.",
    )
    init.add_argument(
        "--languages",
        default="python,typescript,gdscript",
        help="Comma-separated languages to scaffold: python, typescript, gdscript.",
    )
    init.add_argument(
        "--llm",
        choices=["cursor", "agents", "both", "none"],
        default="cursor",
        help="LLM guidance files to create.",
    )
    init.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing Flowmark starter files.",
    )

    return parser


if __name__ == "__main__":
    raise SystemExit(main())
