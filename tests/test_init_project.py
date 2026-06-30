import tempfile
import unittest
from pathlib import Path

from flowmark.cli import main
from flowmark.init_project import init_project


class InitProjectTest(unittest.TestCase):
    def test_creates_default_project_starter_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)

            result = init_project(target)

            self.assertEqual(result.skipped, [])
            self.assertTrue((target / "flowmark.toml").exists())
            self.assertTrue((target / "FLOWMARK.md").exists())
            self.assertTrue((target / ".cursor" / "rules" / "flowmark.mdc").exists())
            self.assertTrue((target / "docs" / "flowmark" / "examples" / "starter_flow.py").exists())
            self.assertTrue((target / "docs" / "flowmark" / "examples" / "starter_flow.ts").exists())
            self.assertTrue((target / "docs" / "flowmark" / "examples" / "starter_flow.gd").exists())
            self.assertIn("start player session", (target / "FLOWMARK.md").read_text())
            self.assertIn("Abstraction Levels", (target / "FLOWMARK.md").read_text())
            self.assertIn('mode = "relaxed"', (target / "flowmark.toml").read_text())
            self.assertIn("Metadata is not required", (target / "FLOWMARK.md").read_text())

    def test_skips_existing_files_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            config = target / "flowmark.toml"
            config.write_text("existing = true\n")

            result = init_project(target, languages=["python"])

            self.assertIn(config, result.skipped)
            self.assertEqual(config.read_text(), "existing = true\n")

    def test_force_overwrites_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            config = target / "flowmark.toml"
            config.write_text("existing = true\n")

            result = init_project(target, languages=["python"], force=True)

            self.assertIn(config, result.written)
            self.assertIn('languages = ["python"]', config.read_text())

    def test_accepts_godot_language_alias(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)

            result = init_project(target, languages=["godot"], llm="none")

            self.assertEqual(result.skipped, [])
            self.assertTrue((target / "docs" / "flowmark" / "examples" / "starter_flow.gd").exists())
            self.assertFalse((target / ".cursor" / "rules" / "flowmark.mdc").exists())

    def test_cli_init_creates_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            exit_code = main(["init", directory, "--languages", "python", "--llm", "agents"])
            target = Path(directory)

            self.assertEqual(exit_code, 0)
            self.assertTrue((target / "AGENTS.md").exists())
            self.assertFalse((target / ".cursor" / "rules" / "flowmark.mdc").exists())


if __name__ == "__main__":
    unittest.main()
