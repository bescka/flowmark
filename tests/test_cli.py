import tempfile
import unittest
from pathlib import Path

from flowmark.cli import main


SOURCE = """
from flowmark import flow, step


@flow("publish blog post")
def publish_blog_post(post_id: str) -> str:
    draft = step("loads draft post", load_draft_post, level="support")(post_id)
    return step("formats notification", format_notification, level="utility")(draft)
"""

TYPESCRIPT_SOURCE = """
import { flow, step } from '@flowmark/protocol'

export const loadReplayInputs = flow(
  'load replay inputs',
  function loadReplayInputs(opts: Options) {
    return step('parses saved artifacts', parseArtifacts)(opts.rows)
  }
)
"""

GDSCRIPT_SOURCE = """
extends Node

func start_android_session(slot_id: String) -> Dictionary:
\tFlowmark.flow("start Android game session")
\treturn Flowmark.step("loads player save", "load_player_save", load_player_save.bind(slot_id)).call()
"""


class CliTest(unittest.TestCase):
    def test_writes_mermaid_and_markdown_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "blog.py"
            source_path.write_text(SOURCE)

            exit_code = main(["graph", str(source_path)])

            self.assertEqual(exit_code, 0)
            self.assertTrue(source_path.with_suffix(".flow.mmd").exists())
            self.assertTrue(source_path.with_suffix(".flow.md").exists())
            self.assertIn("flowchart TD", source_path.with_suffix(".flow.mmd").read_text())

    def test_writes_json_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "blog.py"
            source_path.write_text(SOURCE)

            exit_code = main(["graph", "--format", "json", str(source_path)])

            self.assertEqual(exit_code, 0)
            self.assertIn("publish blog post", source_path.with_suffix(".flow.json").read_text())

    def test_filters_graph_by_level(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "blog.py"
            source_path.write_text(SOURCE)

            exit_code = main(["graph", "--level", "support", str(source_path)])

            self.assertEqual(exit_code, 0)
            graph = source_path.with_suffix(".flow.mmd").read_text()
            self.assertIn("loads draft post", graph)
            self.assertNotIn("formats notification", graph)

    def test_writes_outline_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "blog.py"
            source_path.write_text(SOURCE)

            exit_code = main(["outline", str(source_path)])

            self.assertEqual(exit_code, 0)
            self.assertIn("publish blog post", source_path.with_suffix(".flow.outline.json").read_text())

    def test_writes_test_plan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "blog.py"
            source_path.write_text(SOURCE)

            exit_code = main(["test-plan", str(source_path)])

            self.assertEqual(exit_code, 0)
            self.assertIn("Flowmark Test Plan", source_path.with_suffix(".flow.test-plan.md").read_text())

    def test_writes_typescript_graph_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "replay.ts"
            source_path.write_text(TYPESCRIPT_SOURCE)

            exit_code = main(["graph", str(source_path)])

            self.assertEqual(exit_code, 0)
            self.assertIn("load replay inputs", source_path.with_suffix(".flow.mmd").read_text())

    def test_writes_gdscript_graph_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source_path = Path(directory) / "player_save_flow.gd"
            source_path.write_text(GDSCRIPT_SOURCE)

            exit_code = main(["graph", str(source_path)])

            self.assertEqual(exit_code, 0)
            self.assertIn("start Android game session", source_path.with_suffix(".flow.mmd").read_text())


if __name__ == "__main__":
    unittest.main()
