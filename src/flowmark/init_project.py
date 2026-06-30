from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SUPPORTED_LANGUAGES = ("python", "typescript", "gdscript")
SUPPORTED_LLM_TARGETS = ("cursor", "agents", "both", "none")


@dataclass(frozen=True)
class InitResult:
    written: list[Path]
    skipped: list[Path]


def init_project(
    target_dir: Path,
    *,
    languages: list[str] | None = None,
    llm: str = "cursor",
    force: bool = False,
) -> InitResult:
    normalized_languages = _normalize_languages(languages)
    normalized_llm = _normalize_llm(llm)
    files = _project_files(target_dir, normalized_languages, normalized_llm)
    written: list[Path] = []
    skipped: list[Path] = []

    for path, content in files:
        if path.exists() and not force:
            skipped.append(path)
            continue

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        written.append(path)

    return InitResult(written=written, skipped=skipped)


def _normalize_languages(languages: list[str] | None) -> list[str]:
    requested = languages or list(SUPPORTED_LANGUAGES)
    normalized = []

    for language in requested:
        value = language.strip().lower()
        if value == "godot":
            value = "gdscript"

        if value not in SUPPORTED_LANGUAGES:
            supported = ", ".join(SUPPORTED_LANGUAGES)
            raise ValueError(f"Unsupported language {language!r}; expected one of {supported}.")

        if value not in normalized:
            normalized.append(value)

    return normalized


def _normalize_llm(llm: str) -> str:
    value = llm.strip().lower()
    if value not in SUPPORTED_LLM_TARGETS:
        supported = ", ".join(SUPPORTED_LLM_TARGETS)
        raise ValueError(f"Unsupported LLM target {llm!r}; expected one of {supported}.")
    return value


def _project_files(target_dir: Path, languages: list[str], llm: str) -> list[tuple[Path, str]]:
    files = [
        (target_dir / "flowmark.toml", _config_template(languages)),
        (target_dir / "FLOWMARK.md", _protocol_doc(languages)),
    ]

    if llm in {"cursor", "both"}:
        files.append((target_dir / ".cursor" / "rules" / "flowmark.mdc", _cursor_rule()))

    if llm in {"agents", "both"}:
        files.append((target_dir / "AGENTS.md", _agents_doc()))

    for language in languages:
        files.append(
            (
                target_dir / "docs" / "flowmark" / "examples" / _starter_filename(language),
                _starter_template(language),
            )
        )

    return files


def _config_template(languages: list[str]) -> str:
    quoted_languages = ", ".join(f'"{language}"' for language in languages)
    return f"""# Flowmark project config.

languages = [{quoted_languages}]
source_roots = ["src", "scripts", "addons"]
output = "beside-source"

[flowmark]
mode = "relaxed"
default_level = "support"

[flowmark.hierarchy]
require_flow_level = false
require_item_level = false
infer_levels = true

[flowmark.state]
require_branch_outcomes = false
require_terminal_paths = false

[llm]
guide = "FLOWMARK.md"
instruction = "Use flow, step, and branch markers for business-significant executable paths."
"""


def _protocol_doc(languages: list[str]) -> str:
    language_list = ", ".join(languages)
    return f"""# Flowmark

This project uses Flowmark to keep executable process intent close to the code.

Use Flowmark when a function represents a meaningful product, business, gameplay, or automation process.

## Markers

- `flow(label)` marks the process.
- `step(label, target)` marks a meaningful call and keeps a link to the implementation symbol.
- `branch(label, condition)` marks a meaningful decision while preserving normal control flow.
- `loop(label, iterable)` marks a `for`/`while` iteration while preserving normal control flow.

Enabled languages: {language_list}.

## Abstraction Levels

Use levels only when they clarify the reader path. Metadata is optional in the default relaxed mode.

- `core`: the main reader path.
- `support`: important supporting behavior.
- `detail`: implementation detail worth showing in expanded views.
- `utility`: formatting, logging, glue, and framework plumbing.
- `external`: APIs, databases, filesystems, engines, or services.

Lower-level views include higher levels. A `detail` outline includes `core`, `support`, and `detail`.

## LLM Collaboration

When expanding a Flowmark flow:

- Preserve existing flow, step, and branch labels unless the intent changes.
- Create missing helper functions for named steps instead of inlining important behavior.
- Keep labels human-readable and outcome-focused.
- Do not mark every line. Mark decisions and transformations a reviewer would ask about.
- After changing a flow, run `flowmark graph path/to/source` to refresh the diagram.
- Add `level` or `tags` only when useful, or when this project opts into stricter Flowmark modes.
- Treat trivial formatting, logging, framework glue, and simple conversions as lower-level details.

## Draft-First Workflow

It is OK to start with a skeletal flow:

```text
flow: start player session
step: loads player save
branch: has no saved game
loop: for each inventory item
step: restores player state
```

Then ask the LLM to turn the draft into host-language code that preserves those markers.

## Usage Modes

This project starts in `relaxed` mode. Metadata is not required. If the team wants stricter hierarchy or state-machine-like checks later, change `flowmark.toml` to `guided`, `strict-hierarchy`, or `strict-state`.
"""


def _cursor_rule() -> str:
    return """---
description: Use Flowmark markers for meaningful process code
alwaysApply: true
---

# Flowmark

When editing meaningful process code, use Flowmark markers:

- `flow(label)` for a function that represents a product, business, gameplay, or automation process.
- `step(label, target)` for important calls in that process.
- `branch(label, condition)` for meaningful decisions.
- `loop(label, iterable)` for meaningful `for`/`while` iterations.

Preserve labels unless the intent changes. If a requested change adds an important action, prefer creating a named helper and calling it through `step`. Do not mark every helper or trivial line.

Use abstraction levels when they help: `core`, `support`, `detail`, `utility`, `external`. Metadata is optional unless `flowmark.toml` opts into stricter modes.

When the user drafts a flow in prose, convert it into executable code with Flowmark markers and create any missing helper functions.
"""


def _agents_doc() -> str:
    return """# Agent Instructions

This project uses Flowmark.

Use `flow`, `step`, `branch`, and `loop` markers to make meaningful executable paths readable and graphable. Preserve marker labels unless intent changes, and refresh graphs with `flowmark graph` after changing marked flows. Metadata is optional in relaxed mode; stricter hierarchy or state-style checks must be enabled through project config.
"""


def _starter_filename(language: str) -> str:
    return {
        "python": "starter_flow.py",
        "typescript": "starter_flow.ts",
        "gdscript": "starter_flow.gd",
    }[language]


def _starter_template(language: str) -> str:
    return {
        "python": _python_starter,
        "typescript": _typescript_starter,
        "gdscript": _gdscript_starter,
    }[language]()


def _python_starter() -> str:
    return """from flowmark import branch, flow, step


@flow("start player session")
def start_player_session(player_id: str) -> dict:
    save = step("loads player save", load_player_save)(player_id)

    if branch("has no saved game", save is None):
        return step("creates new player session", create_new_player_session)(player_id)

    return step("restores player state", restore_player_state)(save)
"""


def _typescript_starter() -> str:
    return """import { branch, flow, step } from '@flowmark/protocol'

export const startPlayerSession = flow(
  'start player session',
  function startPlayerSession(playerId: string) {
    const save = step('loads player save', loadPlayerSave)(playerId)

    if (branch('has no saved game', save == null)) {
      return step('creates new player session', createNewPlayerSession)(playerId)
    }

    return step('restores player state', restorePlayerState)(save)
  }
)
"""


def _gdscript_starter() -> str:
    return """func start_android_session(slot_id: String) -> Dictionary:
\tFlowmark.flow("start Android game session")
\tvar save = Flowmark.step("loads player save", "load_player_save", load_player_save.bind(slot_id)).call()

\tif Flowmark.branch("has no saved game", save.is_empty()):
\t\treturn Flowmark.step("creates new player session", "create_new_player_session", create_new_player_session.bind()).call()

\treturn Flowmark.step("restores player state", "restore_player_state", restore_player_state.bind(save)).call()
"""
