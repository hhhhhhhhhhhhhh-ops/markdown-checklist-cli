import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from md_checklist import count_tasks, summarize


class MarkdownChecklistTests(unittest.TestCase):
    def test_list_variants(self):
        self.assertEqual(
            count_tasks(["- [x] done", "  1. [ ] later", "> + [X] done", "* [ ]"]),
            (2, 2),
        )

    def test_fenced_and_inline_code(self):
        lines = [
            "````md", "- [ ] example", "```", "- [x] still example", "````",
            "> ~~~", "> 1. [ ] quote example", "> ~~~",
            "- `[ ]` inline", "`- [X] inline`", "\\- [x] escaped",
            "- [ ]joined", "- [ ] real",
        ]
        self.assertEqual(count_tasks(lines), (0, 1))

    def test_directory_and_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "sub").mkdir()
            (path / "sub" / "test.MARKDOWN").write_text("* [X] done", encoding="utf-8-sig")
            (path / "other.md").write_text("1) [ ] open", encoding="utf-8")
            (path / "skip.txt").write_text("- [ ] skip", encoding="utf-8")
            (path / ".git").mkdir()
            (path / ".git" / "skip.md").write_text("- [ ] skip", encoding="utf-8")
            try:
                (path / "linked.md").symlink_to(path / "other.md")
            except (OSError, NotImplementedError):
                pass
            self.assertEqual(
                summarize(path),
                {"files": 2, "checked": 1, "unchecked": 1, "total": 2, "percent_checked": 50.0},
            )

    def test_quote_boundaries(self):
        lines = ["> ~~~", "> - [x] hidden", "", "- [ ] outside"]
        self.assertEqual(count_tasks(lines), (0, 1))

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertIsNone(summarize(Path(temp))["percent_checked"])

    def test_cli_json_privacy(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "private-name.md"
            path.write_text("- [x] private-text", encoding="utf-8")
            result = self.run_cli(path, "--json")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["checked"], 1)
            self.assertNotIn("private", result.stdout)

    def test_cli_human_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "notes.md"
            path.write_text("- [x] done\n- [ ] open", encoding="utf-8")
            result = self.run_cli(path)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout.strip(), "1/2 checked (50.0%); 1 open across 1 file(s).")

    def test_cli_invalid_encoding(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "private-name.md"
            path.write_bytes(b"\xff")
            result = self.run_cli(path)
            self.assertEqual(result.returncode, 2)
            self.assertIn("UTF-8", result.stderr)
            self.assertNotIn("private-name", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_cli_missing_path(self):
        with tempfile.TemporaryDirectory() as temp:
            result = self.run_cli(Path(temp) / "missing.md")
            self.assertEqual(result.returncode, 2)
            self.assertIn("existing Markdown file or directory", result.stderr)

    @staticmethod
    def run_cli(path, *args):
        program = Path(__file__).with_name("md_checklist.py")
        return subprocess.run(
            [sys.executable, str(program), str(path), *args],
            text=True,
            capture_output=True,
            check=False,
        )


if __name__ == "__main__":
    unittest.main()
