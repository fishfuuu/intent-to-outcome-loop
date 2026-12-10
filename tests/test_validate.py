"""Tests for scripts/validate.py. Standard library only, temp dirs only."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import validate  # noqa: E402
import yaml_subset  # noqa: E402


def run_validate():
    """Run validate.main() and return its exit code."""
    return validate.main()


class TestValidate(unittest.TestCase):

    def setUp(self):
        # The validator appends to module-level lists; clear them so one
        # test's errors do not leak into another.
        validate.errors = []
        validate.warnings = []

    def test_validate_passes_on_clean_repo(self):
        code = run_validate()
        self.assertEqual(code, 0,
                         "validator failed on a clean repo; errors: "
                         + "; ".join(validate.errors))

    def test_skillset_parseable_and_four_skills(self):
        data = json.loads((REPO_ROOT / "skillset.json")
                          .read_text(encoding="utf-8"))
        self.assertIn("skills", data)
        self.assertEqual(len(data["skills"]), 4)
        # New schema: per-skill hosts map + top-level hosts map.
        self.assertIn("hosts", data)
        self.assertEqual(data["hosts"].get("pi", {}).get("support"),
                         "supported")
        for s in data["skills"]:
            self.assertIn("hosts", s)
            self.assertEqual(s["hosts"].get("pi"), "supported")
            self.assertNotIn("supported_hosts", s)

    def test_word_budgets(self):
        total = 0
        for skill in (REPO_ROOT / "skills").iterdir():
            if not skill.is_dir():
                continue
            text = (skill / "SKILL.md").read_text(encoding="utf-8")
            lines = text.split("\n")
            words = sum(len(line.split()) for line in lines)
            self.assertLessEqual(words, validate.MAX_WORDS_PER_SKILL,
                                 f"{skill.name}: {words} words")
            total += words
            # Check per-line density.
            for i, line in enumerate(lines, 1):
                line_words = len(line.split())
                self.assertLessEqual(line_words, validate.MAX_WORDS_PER_LINE,
                                     f"{skill.name} line {i}: {line_words} words")
        self.assertLessEqual(total, validate.MAX_TOTAL_SKILL_WORDS,
                             f"total {total} words")

    def test_canonical_frontmatter_exactly_name_description(self):
        for skill in (REPO_ROOT / "skills").iterdir():
            if not skill.is_dir():
                continue
            text = (skill / "SKILL.md").read_text(encoding="utf-8")
            fm, _ = yaml_subset.parse_frontmatter(text)
            self.assertEqual(set(fm.keys()),
                             validate.CANONICAL_FRONTMATTER_KEYS,
                             f"{skill.name}: frontmatter keys {set(fm.keys())}")
            for key in validate.HOST_SPECIFIC_FRONTMATTER_KEYS:
                self.assertNotIn(key, fm,
                                 f"{skill.name}: canonical file has {key}")

    def test_evaluate_policy_structure(self):
        # The validator must check structure and hierarchy, not a string.
        policy = (REPO_ROOT / "skills" / "evaluate" / "agents"
                  / "openai.yaml")
        self.assertTrue(policy.exists(), "missing evaluate Codex policy")
        parsed = validate.parse_policy_yaml(policy.read_text(encoding="utf-8"))
        self.assertIsInstance(parsed, dict)
        self.assertIsInstance(parsed.get("policy"), dict)
        self.assertIs(parsed["policy"]["allow_implicit_invocation"], False)

    def test_no_machine_paths_in_shipped_markdown(self):
        for rel, path in validate.iter_shipped_markdown():
            text = path.read_text(encoding="utf-8")
            for pat in validate.LOCAL_PATH_PATTERNS:
                self.assertIsNone(pat.search(text),
                                  f"{rel}: machine path {pat.pattern}")

    def test_manifest_matches_disk(self):
        data = json.loads((REPO_ROOT / "skillset.json")
                          .read_text(encoding="utf-8"))
        declared = {s["name"] for s in data["skills"]}
        on_disk = {p.name for p in (REPO_ROOT / "skills").iterdir()
                   if p.is_dir()}
        self.assertEqual(declared, on_disk)


class TestIndependentCapabilities(unittest.TestCase):
    def _skill(self, name):
        return (REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")

    def test_current_entry_points_and_sections(self):
        data = json.loads((REPO_ROOT / "skillset.json").read_text(encoding="utf-8"))
        self.assertEqual(data["version"], "0.5.0")
        self.assertEqual({s["name"] for s in data["skills"]},
                         {"shape", "evaluate", "reviewed-change", "coordinate"})
        for entry in data["skills"]:
            text = self._skill(entry["name"])
            for heading in ("Purpose", "Use when", "Do not use when", "Required inputs",
                            "Procedure", "Stop conditions", "Output contract"):
                self.assertIn("## " + heading, text)

    def test_active_skills_have_no_retired_routing_dependency(self):
        for path in (REPO_ROOT / "skills").rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            for name in ("task-router", "quick-change", "bounded-change"):
                self.assertNotIn(name, text, str(path))

    def test_review_scope_covers_working_tree_and_pr_versions(self):
        text = (REPO_ROOT / "skills/reviewed-change/references/review-discipline.md").read_text(encoding="utf-8")
        for command in ("git status --short --untracked-files=all", "git diff --cached", "git diff"):
            self.assertIn(command, text)
        for term in ("untracked", "merge base", "head SHA", "hashes", "BLOCKED"):
            self.assertIn(term, text)

    def test_evaluate_checks_evidence_fitness(self):
        text = self._skill("evaluate")
        self.assertIn("Check evidence fitness before judging", text)
        self.assertIn("baseline or control", text)
        self.assertIn("counterexample or failure case", text)
        self.assertIn("metric be satisfied without the outcome", text)


    def test_evaluate_materiality_requires_authoritative_basis(self):
        # An explicit evaluation anchor may settle materiality without a
        # business role; authority is needed only for unsettled stakeholder
        # judgment, and a missing required basis blocks the verdict.
        text = self._skill("evaluate")
        self.assertIn("evaluation anchor or another authoritative constraint", text)
        self.assertIn("not already settled by the evaluation anchor", text)
        self.assertIn("relevant role or authority", text)
        self.assertIn(
            "If the required basis is missing and that gap prevents a verdict, "
            "return INSUFFICIENT_EVIDENCE.",
            text,
        )
        self.assertNotIn("business anchor or constraint", text)


    def test_no_governance_infrastructure_files(self):
        """A real repository-structure check, not a keyword scan.

        The repository contract forbids state machines, gates, boards,
        daemons, databases, and extra runtime scripts. Assert by
        directory/file structure, not by absence of forbidden words.
        """
        self.assertEqual(len(json.loads((REPO_ROOT / "skillset.json").read_text(encoding="utf-8"))["skills"]), 4)

        # No governance state/lifecycle directories exist in the repo.
        forbidden_paths = [
            "state", "task-board", "delivery-state", "change-state",
            "global", "handoffs", "projects", "reviews", "archives",
        ]
        for p in forbidden_paths:
            self.assertFalse(
                (REPO_ROOT / p).exists(),
                f"forbidden governance path exists: {p}")

        # No database or daemon files.
        for bad in ("*.db", "*.sqlite", "*.sqlite3", "daemon.py",
                    "lifecycle.py", "state_machine.py", "gate.py"):
            matches = [m for m in REPO_ROOT.glob(f"**/{bad}")
                       if ".git" not in m.parts]
            self.assertEqual(matches, [],
                             f"forbidden governance file exists: {bad}")

        # The only Python runtime scripts are the installer, validator,
        # and their shared subset module; no extra runtime scripts.
        scripts = sorted(p.name for p in (REPO_ROOT / "scripts").glob("*.py"))
        self.assertEqual(scripts, ["install.py", "validate.py",
                                   "yaml_subset.py"])


class TestValidatorFailureCases(unittest.TestCase):
    """Exercise the validator against intentionally-bad temp repos."""

    def setUp(self):
        validate.errors = []
        validate.warnings = []
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "skills" / "bad").mkdir(parents=True)
        (self.root / "docs").mkdir()
        self._write_good_skillset()

    def _write_good_skillset(self):
        (self.root / "skillset.json").write_text(json.dumps({
            "name": "x", "version": "0.1.0",
            "hosts": {"codex": {"support": "supported"}},
            "skills": [
                {"name": "bad", "display_name": "Bad",
                 "invocation_mode": "user",
                 "hosts": {"codex": "supported"},
                 "source": "skills/bad/SKILL.md"},
                {"name": "evaluate", "display_name": "Evaluate",
                 "invocation_mode": "user-only",
                 "hosts": {"codex": "supported"},
                 "source": "skills/evaluate/SKILL.md"}
            ]
        }), encoding="utf-8")
        (self.root / "skills" / "evaluate" / "agents").mkdir(parents=True)
        (self.root / "skills" / "evaluate" / "agents"
         / "openai.yaml").write_text(
            "policy:\n  allow_implicit_invocation: false\n", encoding="utf-8")
        (self.root / "skills" / "evaluate" / "SKILL.md").write_text(
            '---\nname: "evaluate"\ndescription: "ok"\n---\n', encoding="utf-8")

    def _run_patched(self):
        validate.errors = []
        validate.warnings = []
        with mock.patch.object(validate, "REPO_ROOT", self.root), \
             mock.patch.object(validate, "SKILLS_DIR",
                               self.root / "skills"), \
             mock.patch.object(validate, "SKILLSET",
                               self.root / "skillset.json"):
            return validate.main()

    def _write_skill(self, frontmatter, body="body\n"):
        (self.root / "skills" / "bad" / "SKILL.md").write_text(
            frontmatter + body, encoding="utf-8")

    def _good_fm(self, description='"ok"'):
        return f'---\nname: "bad"\ndescription: {description}\n---\n'

    def test_invalid_colon_in_plain_description_rejected(self):
        # An unquoted value is rejected by the typed scalar parser.
        self._write_skill('---\nname: "bad"\ndescription: a: b\n---\n')
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("frontmatter" in e for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_angle_brackets_in_description_rejected(self):
        # Quoted description with angle brackets is still rejected to
        # match the Codex official validator's rule.
        self._write_skill('---\nname: "bad"\ndescription: "uses <id>"\n---\n')
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("angle bracket" in e for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_description_boolean_rejected(self):
        self._write_skill('---\nname: "bad"\ndescription: true\n---\n')
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(
            any("description" in e and ("string" in e or "frontmatter" in e)
                for e in validate.errors),
            f"errors: {validate.errors}")

    def test_description_number_rejected(self):
        self._write_skill('---\nname: "bad"\ndescription: 123\n---\n')
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("frontmatter" in e for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_description_bad_json_escape_rejected(self):
        self._write_skill('---\nname: "bad"\ndescription: "bad\\q"\n---\n')
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("invalid double-quoted" in e for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_description_single_quoted_rejected(self):
        self._write_skill("---\nname: \"bad\"\ndescription: 'bad q'\n---\n")
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("single-quoted" in e for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_extra_frontmatter_field_rejected(self):
        self._write_skill(
            '---\nname: "bad"\ndescription: "ok"\nextra: "field"\n---\n')
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("extra keys" in e for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_skill_word_budget_rejected(self):
        body = (("word " * 20).rstrip() + "\n") * 101
        self._write_skill(self._good_fm(), body)
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("bad:" in e and "words exceeds budget" in e
                            for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_per_line_word_density_rejected(self):
        body = ("word " * (validate.MAX_WORDS_PER_LINE + 1)).rstrip() + "\n"
        self._write_skill(self._good_fm(), body)
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("per-line limit" in e for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_root_level_machine_path_rejected(self):
        # A machine path in a root-level markdown file (README) is caught.
        (self.root / "README.md").write_text(
            "see D:\\agent-workflow for context\n", encoding="utf-8")
        self._write_skill(self._good_fm())
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("README" in e and "machine-specific" in e
                            for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_root_level_broken_link_rejected(self):
        (self.root / "README.md").write_text(
            "broken [link](does-not-exist.md)\n", encoding="utf-8")
        self._write_skill(self._good_fm())
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("README" in e and "broken doc link" in e
                            for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_nested_doc_machine_path_rejected(self):
        # A nested markdown file under docs/ must not bypass validation.
        nested = self.root / "docs" / "subdir" / "bad.md"
        nested.parent.mkdir(parents=True)
        nested.write_text("see C:\\Users\\Administrator\\secret\n",
                          encoding="utf-8")
        self._write_skill(self._good_fm())
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("subdir" in e and "machine-specific" in e
                            for e in validate.errors),
                        f"errors: {validate.errors}")

    def test_nested_doc_broken_link_rejected(self):
        nested = self.root / "docs" / "subdir" / "bad.md"
        nested.parent.mkdir(parents=True)
        nested.write_text("broken [link](../nope.md)\n", encoding="utf-8")
        self._write_skill(self._good_fm())
        self.assertNotEqual(self._run_patched(), 0)
        self.assertTrue(any("subdir" in e and "broken doc link" in e
                            for e in validate.errors),
                        f"errors: {validate.errors}")


if __name__ == "__main__":
    unittest.main()
