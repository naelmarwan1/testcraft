"""Structural checks for the eval suite under evals/ (no model calls)."""
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals"
SKILLS = ROOT / "plugins" / "testcraft" / "skills"
EXAMPLES = ROOT / "examples"
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}
JUDGED = {"llm", "baseline"}


def cases():
    return sorted(p for p in EVALS.iterdir() if (p / "case.yaml").is_file())


def frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    return match.group(1) if match else ""


def field(block, key):
    match = re.search(rf"^{key}:\s*(.*)$", block, re.M)
    return match.group(1).strip() if match else None


class EvalSuiteTest(unittest.TestCase):
    def test_every_skill_has_an_eval(self):
        skills = {p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()}
        self.assertEqual(skills, {p.name for p in cases()})

    def test_case_files(self):
        for case in cases():
            with self.subTest(case=case.name):
                text = (case / "case.yaml").read_text(encoding="utf-8")
                self.assertIn('schema_version: "1.1"', text)
                self.assertIn(f"name: {case.name}\n", text)
                self.assertIn('plugins: ["../../plugins/testcraft"]', text)
                self.assertIn("prompt: |", text)
                self.assertNotIn("testcraft:", text.split("prompt: |", 1)[1].split("context:", 1)[0].replace("<plugin>:<skill>", ""),
                                 "prompts must not name testcraft skills")

    def test_scaffolds_copy_an_existing_example(self):
        for case in cases():
            text = (case / "case.yaml").read_text(encoding="utf-8")
            if "scaffold_script:" not in text:
                continue
            with self.subTest(case=case.name):
                script = case / "scaffold.sh"
                self.assertIn("scaffold_script: scaffold.sh", text)
                self.assertTrue(os.access(script, os.X_OK), "scaffold.sh must be executable")
                match = re.search(r"copy-example\.sh\" (\S+)", script.read_text(encoding="utf-8"))
                self.assertIsNotNone(match)
                self.assertTrue((EXAMPLES / match.group(1) / "README.md").is_file())

    def test_copy_script_hides_planted_answers(self):
        script = EVALS / "lib" / "copy-example.sh"
        self.assertTrue(os.access(script, os.X_OK))
        self.assertIn("rm -rf PLANTED.md", script.read_text(encoding="utf-8"))

    def test_graders(self):
        for case in cases():
            with self.subTest(case=case.name):
                graders = sorted((case / "graders").glob("*.md"))
                self.assertGreaterEqual(len(graders), 2)
                kinds = []
                for grader in graders:
                    text = grader.read_text(encoding="utf-8")
                    block = frontmatter(text)
                    kind = field(block, "type")
                    self.assertIn(kind, GRADER_TYPES, grader.name)
                    kinds.append(kind)
                    if kind == "regex":
                        pattern = field(block, "pattern")
                        self.assertTrue(pattern and pattern.startswith("'") and pattern.endswith("'"),
                                        f"{grader.name}: quote regex patterns with single quotes")
                        re.compile(pattern[1:-1].replace("''", "'"))
                    if kind in JUDGED:
                        self.assertTrue(text[len(block) + 8:].strip(), f"{grader.name}: criteria body is empty")
                self.assertTrue(set(kinds) - JUDGED, "every case needs at least one deterministic grader")


if __name__ == "__main__":
    unittest.main()
