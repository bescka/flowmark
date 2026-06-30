# Flowmark

Flowmark is a lightweight convention for marking ordinary executable code with
human- and AI-readable flow, step, and branch intent. It is not a framework,
runtime, or new language—the source stays normal host-language code. Intent
labels sit beside the executable path, so humans and LLMs read purpose, control
flow, and implementation symbols in the same chunk.

Features and benefits:

- Structured semantic layer—not comments or docstrings—extractable to diagrams and layered docs.
- Process flow visible in source for human and AI review.
- Shared flow spec for prompt-to-code preserves business logic and user intent. 
- Co-located markers help keep docs aligned with implementation.

The convention is:

- mark a meaningful executable process with `flow`
- mark meaningful calls inside that process with `step`
- mark meaningful decisions with `branch`
- mark meaningful iterations with `loop`
- keep human intent and implementation symbols beside each other
- make that structure available to tools and AI agents

Flowmark may later become a formal protocol if multiple languages or tools need a stable interoperability contract.


## Abstraction Levels

Flowmark markers can optionally include abstraction metadata:

- `core` - the main reader path.
- `support` - important supporting behavior.
- `detail` - implementation detail worth showing in expanded views.
- `utility` - formatting, logging, glue, and framework plumbing.
- `external` - APIs, databases, filesystems, engines, or services.

Metadata is never required in the default mode. Use it when it helps graph filtering, IDE outlines, AI context retrieval, or stricter project checks.


## Root Package

The root of this repository is the reusable Flowmark package.

Root-level modules:

- `src/flowmark/` - Python runtime helpers, graph model, extractors, renderers, and CLI.
- `packages/typescript/` - TypeScript marker package exposing `flow`, `step`, and `branch`.
- `addons/flowmark/` - Godot/GDScript marker addon, designed to be safe in exported Android builds.
- `examples/` - small examples for Python, TypeScript, and Godot.

## Install from a local checkout (editable mode)

Flowmark is not published to PyPI/npm yet. To try it on your machine or in another project, clone this repo and install the Python CLI in **editable** mode so changes to the repo are picked up immediately.

Requirements: Python 3.11+.

```sh
git clone https://github.com/bescka/flowmark.git
cd flowmark
python -m pip install -e .
```

Verify the CLI:

```sh
flowmark graph examples/python-blog/blog.py
flowmark graph examples/typescript-replay/replay.ts
flowmark graph examples/godot-android-game/player_save_flow.gd
```

You should see `.flow.mmd` and `.flow.md` files appear beside those example sources.

### Use Flowmark in your own project

From your project directory (with the editable install still active globally or in a venv):

```sh
cd /path/to/your/project
flowmark init --llm cursor --languages python,typescript,gdscript
```

Use only the languages you need, for example Godot only:

```sh
flowmark init --llm cursor --languages gdscript
```

That adds `flowmark.toml`, `FLOWMARK.md`, Cursor rules (if requested), and starter snippets under `docs/flowmark/examples/`.

Then mark a flow in source and generate outputs:

```sh
flowmark graph path/to/your/file.py
flowmark outline path/to/your/file.py --format json
flowmark test-plan path/to/your/file.py
```

Refine the convention in your repo by editing `FLOWMARK.md` and `.cursor/rules/flowmark.mdc` as you learn what labels and levels work for your team.

### Language-specific runtime helpers

The CLI is Python; marker helpers live in each host language:

| Language   | Runtime install (for now) |
|-----------|---------------------------|
| Python    | `from flowmark import flow, step, branch` (same editable pip install) |
| TypeScript | Build locally: `cd packages/typescript && npm install && npm run build`, then depend on the folder or link `@flowmark/protocol` from your TS project |
| Godot     | Copy `addons/flowmark/Flowmark.gd` into your game as `addons/flowmark/Flowmark.gd` |

Graph extraction always runs from the **Flowmark CLI** on your dev machine or in CI; Godot/Android builds only need the tiny `Flowmark.gd` helpers if you keep markers in exported code.

### Without installing (checkout only)

From the repo root, you can run the CLI without `pip install`:

```sh
PYTHONPATH=src python -m flowmark graph examples/python-blog/blog.py
```

Editable install is recommended if you will use `flowmark` in other directories.

## Python CLI

After editable install:

```sh
flowmark graph examples/python-blog/blog.py
flowmark graph examples/typescript-replay/replay.ts
flowmark graph examples/godot-android-game/player_save_flow.gd
```

By default this writes files beside the source:

```text
*.flow.mmd
*.flow.md
```

JSON output is also available:

```sh
flowmark graph --format json path/to/source.py
```

Filter graphs by abstraction level:

```sh
flowmark graph path/to/source.py --level core
flowmark graph path/to/source.py --level support
```

Lower-level views include higher levels. For example, `support` includes `core` and `support`.

Flowmark can also write outline and test-plan views:

```sh
flowmark outline path/to/source.py --format json
flowmark outline path/to/source.py --format markdown --level support
flowmark test-plan path/to/source.py
```

## Start A Project With Flowmark

Use `flowmark init` at the beginning of a project to add the convention before much
code exists:

```sh
flowmark init --llm cursor --languages python,typescript,gdscript
```

This creates:

- `flowmark.toml` - project config for enabled languages and source roots.
- `FLOWMARK.md` - human and LLM guidance for writing flows, steps, and branches.
- `.cursor/rules/flowmark.mdc` - an always-on Cursor rule for Flowmark-aware agents.
- `docs/flowmark/examples/` - starter flow snippets for selected languages.

The default mode is `relaxed`: metadata is optional. Projects can opt into stricter modes later:

```toml
[flowmark]
mode = "relaxed" # guided, strict-hierarchy, strict-state, custom

[flowmark.hierarchy]
require_flow_level = false
require_item_level = false
infer_levels = true
```

Use `--llm agents` to create `AGENTS.md`, `--llm both` to create both Cursor
and agent instructions, or `--llm none` for config/docs only.

Existing files are not overwritten unless `--force` is passed:

```sh
flowmark init path/to/project --languages gdscript --llm cursor
```

Once initialized, you can draft process intent first:

```text
flow: start player session
step: loads player save
branch: has no saved game
loop: for each inventory item
step: restores player state
```

Then ask an LLM to turn the draft into executable code that preserves the Flowmark
markers and creates missing helper functions.

## Marker Shapes

Python:

```py
from flowmark import branch, flow, loop, step

@flow("publish blog post", level="core", tags=["content"])
def publish_blog_post(post_id: str) -> str:
    post = step("loads draft post", load_draft_post, level="support")(post_id)
    if branch("post is publishable", post.ready, level="core"):
        return step("publishes post", publish_post)(post)
    return "draft"
```

Loop:

```py
for subscriber in loop("each subscriber", subscribers, level="core"):
    step("sends notification", send_notification, level="support")(subscriber)
```

TypeScript:

```ts
import { branch, flow, step } from '@flowmark/protocol'

export const loadReplayInputs = flow(
  'load replay inputs',
  function loadReplayInputs(opts) {
    const artifacts = step(
      'parses saved artifacts',
      parseArtifacts,
      { level: 'support', tags: ['artifacts'] }
    )(opts.rows)
    if (branch('has no replay artifacts', artifacts.length === 0, { level: 'core' })) {
      return []
    }
    return step('builds replay inputs', buildReplayInputs)(artifacts)
  }
)
```

Godot/GDScript:

```gdscript
func start_android_session(slot_id: String) -> Dictionary:
	Flowmark.flow("start Android game session", {"level": "core", "tags": ["gameplay"]})
	var save = Flowmark.step("loads player save", "load_player_save", load_player_save.bind(slot_id), {"level": "support"}).call()

	if Flowmark.branch("has no saved game", save.is_empty(), {"level": "core"}):
		return {"ready": false}

	return Flowmark.step("restores player state", "restore_player_state", restore_player_state.bind(save)).call()
```

The Godot addon avoids editor-only APIs. It can stay in Android exports while graph extraction runs from the CLI during development or CI.

## Status

Flowmark is an early alpha (v0.1.0). The convention and CLI may change.

Feedback, issues, and PRs are welcome—especially around marker ergonomics, extractor coverage, and LLM workflow examples.

## Development

```sh
pip install -e ".[dev]"
pytest
```
