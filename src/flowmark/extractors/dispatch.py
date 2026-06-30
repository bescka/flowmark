from __future__ import annotations

from pathlib import Path

from flowmark.model import GraphFlow


def extract_flows_from_path(source_path: Path) -> list[GraphFlow]:
    suffix = source_path.suffix.lower()

    if suffix == ".py":
        from flowmark.extractors.python import extract_flows_from_path as extract_python

        return extract_python(source_path)

    if suffix in {".ts", ".tsx"}:
        from flowmark.extractors.typescript import extract_flows_from_path as extract_typescript

        return extract_typescript(source_path)

    if suffix == ".gd":
        from flowmark.extractors.gdscript import extract_flows_from_path as extract_gdscript

        return extract_gdscript(source_path)

    supported = ".py, .ts, .tsx, .gd"
    raise ValueError(f"Unsupported source extension {source_path.suffix!r}; expected one of {supported}.")
