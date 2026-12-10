"""Tests for scripts/install.py. Standard library only, temp dirs only."""

import io
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import install  # noqa: E402

ALL_SKILLS = ("shape", "evaluate", "reviewed-change", "coordinate")


class TestInstall(unittest.TestCase):

    def setUp(self):
        # Run everything in a temp dir; never touch the real user home.
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dest = Path(self.tmp.name) / "skills"

    def _run(self, *argv):
        buf = io.StringIO()
        code = None
        with redirect_stdout(buf):
            code = install.main(list(argv))
        return code, buf.getvalue()

    def test_codex_install_to_destination(self):
        code, out = self._run("--target", "codex", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        # Single-target + destination installs directly; no host subdir.
        for name in ALL_SKILLS:
            self.assertTrue((self.dest / name / "SKILL.md").exists(),
                            f"missing {name}")
        # evaluate keeps its Codex policy file.
        self.assertTrue((self.dest / "evaluate" / "agents"
                        / "openai.yaml").exists())
        # No host subdirectory for a single-target install.
        self.assertFalse((self.dest / "codex").exists())
        self.assertFalse((self.dest / "claude").exists())

    def test_claude_evaluate_has_disable_model_invocation(self):
        code, out = self._run("--target", "claude", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        text = (self.dest / "evaluate" / "SKILL.md").read_text(
            encoding="utf-8")
        self.assertIn("disable-model-invocation: true", text)

    def test_claude_disable_model_invocation_is_bare_yaml_bool(self):
        # The override must be the bare YAML word `true`, not the quoted
        # string "true". Round-trip the installed frontmatter and confirm
        # the value parses as a real Python bool.
        code, out = self._run("--target", "claude", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        import yaml_subset
        fm, _ = yaml_subset.parse_frontmatter(
            (self.dest / "evaluate" / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIs(fm["disable-model-invocation"], True)
        # And the literal text must not quote it.
        text = (self.dest / "evaluate" / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn('"true"', text)

    def test_codex_evaluate_has_no_disable_model_invocation(self):
        code, out = self._run("--target", "codex", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        text = (self.dest / "evaluate" / "SKILL.md").read_text(
            encoding="utf-8")
        self.assertNotIn("disable-model-invocation", text)

    def test_pi_install_to_destination(self):
        code, out = self._run("--target", "pi", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        for name in ALL_SKILLS:
            self.assertTrue((self.dest / name / "SKILL.md").exists(),
                            f"missing {name}")
        self.assertTrue((self.dest / "shape" / "references"
                         / "delivery-ready.md").exists(),
                        "shape reference not copied")

    def test_pi_installed_skills_match_canonical(self):
        import yaml_subset
        code, out = self._run("--target", "pi", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        for name in ALL_SKILLS:
            repo = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(
                encoding="utf-8")
            inst = (self.dest / name / "SKILL.md").read_text(
                encoding="utf-8")
            repo_fm, repo_body = yaml_subset.parse_frontmatter(repo)
            inst_fm, inst_body = yaml_subset.parse_frontmatter(inst)
            self.assertEqual(repo_fm, inst_fm,
                             f"frontmatter drift: {name}")
            self.assertEqual(repo_body, inst_body, f"body drift: {name}")

    def test_dry_run_writes_nothing(self):
        code, out = self._run("--target", "codex", "--destination",
                              str(self.dest), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("[dry-run]", out)
        # Destination must not exist after a dry run (nothing was written).
        self.assertFalse(self.dest.exists(),
                         "dry-run wrote files into the destination")

    def test_both_uses_separate_subdirs_no_overwrite(self):
        # both + destination must NOT let one host overwrite the other.
        code, out = self._run("--target", "both", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        codex_eval = self.dest / "codex" / "evaluate" / "SKILL.md"
        claude_eval = self.dest / "claude" / "evaluate" / "SKILL.md"
        self.assertTrue(codex_eval.exists(), "codex view missing")
        self.assertTrue(claude_eval.exists(), "claude view missing")
        # The two views must differ: codex has no marker, claude does.
        self.assertNotIn("disable-model-invocation",
                         codex_eval.read_text(encoding="utf-8"))
        self.assertIn("disable-model-invocation: true",
                      claude_eval.read_text(encoding="utf-8"))
        # All four skills present under each host subdir.
        for name in ALL_SKILLS:
            self.assertTrue((self.dest / "codex" / name / "SKILL.md").exists())
            self.assertTrue((self.dest / "claude" / name / "SKILL.md").exists())

    def test_canonical_frontmatter_is_generic(self):
        # The source-of-truth SKILL.md must not contain host-specific keys.
        text = (REPO_ROOT / "skills" / "evaluate"
                / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("disable-model-invocation", text)

    def test_install_does_not_delete_unrelated_skills(self):
        # Pre-create an unrelated skill in the destination.
        other = self.dest / "some-other-skill" / "SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("---\nname: some-other-skill\n---\n", encoding="utf-8")
        code, out = self._run("--target", "codex", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        self.assertTrue(other.exists(), "installer deleted an unrelated skill")

    def test_install_reports_overwritten_files(self):
        # Existing non-canonical content is protected from overwrite.
        ev = self.dest / "evaluate" / "SKILL.md"
        ev.parent.mkdir(parents=True)
        ev.write_text("old", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "existing skill content"):
            self._run("--target", "codex", "--destination",
                      str(self.dest), "--dry-run")
        self.assertEqual(ev.read_text(encoding="utf-8"), "old")

    def test_install_handles_canonical_skill_links(self):
        self.dest.mkdir(parents=True)
        try:
            for name in ALL_SKILLS:
                (self.dest / name).symlink_to(
                    REPO_ROOT / "skills" / name,
                    target_is_directory=True,
                )
        except (OSError, NotImplementedError):
            self.skipTest("directory symlinks are unavailable on this Windows host")

        code, out = self._run("--target", "codex", "--destination",
                              str(self.dest))

        self.assertEqual(code, 0, out)
        for name in ALL_SKILLS:
            self.assertTrue((self.dest / name / "SKILL.md").exists(),
                            f"linked skill was damaged: {name}")

    def test_install_applies_host_overlay_to_canonical_evaluate_link(self):
        source_root = Path(self.tmp.name) / "source"
        source = source_root / "skills" / "evaluate"
        shutil.copytree(REPO_ROOT / "skills" / "evaluate", source)
        source_bytes = (source / "SKILL.md").read_bytes()

        for host, marker in (
            ("claude", "disable-model-invocation: true"),
            ("opencode", 'opencode/autoinvoke: "false"'),
        ):
            with self.subTest(host=host), mock.patch.object(install, "REPO_ROOT", source_root):
                host_dir = self.dest / host
                host_dir.mkdir(parents=True)
                link = host_dir / "evaluate"
                try:
                    link.symlink_to(source, target_is_directory=True)
                except (OSError, NotImplementedError):
                    self.skipTest("directory symlinks are unavailable on this host")
                entry = next(item for item in install.load_skillset()["skills"]
                             if item["name"] == "evaluate")
                plan = install.install_one_skill(host, host_dir, entry, dry_run=True)
                self.assertTrue(plan["materialized"])
                self.assertTrue(link.is_symlink())
                self.assertIn(str(Path("agents/openai.yaml")), plan["written"])

                result = install.install_one_skill(host, host_dir, entry, dry_run=False)
                self.assertEqual(result, plan)
                self.assertFalse(link.is_symlink())
                self.assertIn(marker, (link / "SKILL.md").read_text(encoding="utf-8"))
                self.assertEqual((source / "SKILL.md").read_bytes(), source_bytes)
                self.assertEqual((link / "agents/openai.yaml").read_bytes(),
                                 (source / "agents/openai.yaml").read_bytes())

    def test_install_rejects_conflicting_same_named_skill(self):
        skill = self.dest / "shape"
        skill.mkdir(parents=True)
        marker = skill / "SKILL.md"
        marker.write_text("third-party skill", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
            install.main(["--target", "codex", "--destination", str(self.dest)])
        self.assertEqual(marker.read_text(encoding="utf-8"), "third-party skill")

    def test_install_rejects_linked_skill_file(self):
        skill = self.dest / "shape"
        skill.mkdir(parents=True)
        target = Path(self.tmp.name) / "linked-skill.md"
        target.write_text("third-party target", encoding="utf-8")
        marker = skill / "SKILL.md"
        try:
            marker.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("file symlinks are unavailable on this host")
        with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
            install.main(["--target", "codex", "--destination", str(self.dest)])
        self.assertEqual(target.read_text(encoding="utf-8"), "third-party target")

    def test_install_rejects_linked_support_file_directory(self):
        skill = self.dest / "evaluate"
        linked_agents = Path(self.tmp.name) / "linked-agents"
        linked_agents.mkdir()
        (linked_agents / "openai.yaml").write_text(
            "third-party target", encoding="utf-8"
        )
        skill.mkdir(parents=True)
        shutil.copy2(
            REPO_ROOT / "skills" / "evaluate" / "SKILL.md",
            skill / "SKILL.md",
        )
        junction = skill / "agents"
        if os.name != "nt":
            self.skipTest("directory junctions are Windows-only")
        result = subprocess.run(
            [
                "cmd.exe", "/d", "/c",
                "mklink", "/J", str(junction), str(linked_agents),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            self.fail(f"could not create Windows junction: {result.stderr}")

        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run):
                args = ["--target", "codex", "--destination", str(self.dest)]
                if dry_run:
                    args.append("--dry-run")
                with self.assertRaisesRegex(ValueError, r"linked path:.*agents"):
                    install.main(args)
        self.assertEqual(
            (linked_agents / "openai.yaml").read_text(encoding="utf-8"),
            "third-party target",
        )

    def test_install_materializes_canonical_junction_for_host_overlay(self):
        if os.name != "nt":
            self.skipTest("directory junctions are Windows-only")
        source_root = Path(self.tmp.name) / "source"
        source = source_root / "skills" / "evaluate"
        shutil.copytree(REPO_ROOT / "skills" / "evaluate", source)
        host_dir = self.dest / "claude"
        host_dir.mkdir(parents=True)
        junction = host_dir / "evaluate"
        result = subprocess.run(
            [
                "cmd.exe", "/d", "/c",
                "mklink", "/J", str(junction), str(source),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            self.fail(f"could not create Windows junction: {result.stderr}")

        entry = next(item for item in install.load_skillset()["skills"]
                     if item["name"] == "evaluate")
        with mock.patch.object(install, "REPO_ROOT", source_root):
            result = install.install_one_skill("claude", host_dir, entry, False)
        self.assertTrue(result["materialized"])
        self.assertFalse(junction.is_symlink())
        self.assertIn(
            "disable-model-invocation: true",
            (junction / "SKILL.md").read_text(encoding="utf-8"),
        )
        self.assertNotIn(
            "disable-model-invocation",
            (source / "SKILL.md").read_text(encoding="utf-8"),
        )
        self.assertFalse(install.is_link(junction))

    def test_both_preflights_both_hosts_before_writing(self):
        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run):
                destination = self.dest / ("dry-run" if dry_run else "install")
                marker = destination / "claude" / "shape" / "SKILL.md"
                marker.parent.mkdir(parents=True)
                marker.write_text("third-party skill", encoding="utf-8")
                args = ["--target", "both", "--destination", str(destination)]
                if dry_run:
                    args.append("--dry-run")

                with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
                    install.main(args)

                self.assertFalse(
                    (destination / "codex").exists(),
                    "Codex files were written before Claude preflight completed",
                )
                self.assertEqual(
                    marker.read_text(encoding="utf-8"), "third-party skill"
                )

    def test_both_rejects_host_directories_with_same_junction_target(self):
        if os.name != "nt":
            self.skipTest("directory junctions are Windows-only")
        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run):
                destination = self.dest / ("dry-run" if dry_run else "install")
                destination.mkdir(parents=True)
                shared = Path(self.tmp.name) / (
                    "shared-dry-run" if dry_run else "shared-install"
                )
                shared.mkdir()
                for host in ("codex", "claude"):
                    junction = destination / host
                    result = subprocess.run(
                        [
                            "cmd.exe", "/d", "/c",
                            "mklink", "/J", str(junction), str(shared),
                        ],
                        capture_output=True,
                        text=True,
                    )
                    if result.returncode != 0:
                        self.fail(f"could not create Windows junction: {result.stderr}")

                args = ["--target", "both", "--destination", str(destination)]
                if dry_run:
                    args.append("--dry-run")
                with self.assertRaisesRegex(ValueError, "resolve to different paths"):
                    install.main(args)
                self.assertEqual(list(shared.iterdir()), [])

    def test_both_rejects_file_in_install_directory_path_before_writing(self):
        for dry_run in (True, False):
            for blocked_path in ("claude", "ancestor"):
                with self.subTest(dry_run=dry_run, blocked_path=blocked_path):
                    root = self.dest / f"{dry_run}-{blocked_path}"
                    root.mkdir(parents=True)
                    if blocked_path == "claude":
                        destination = root
                        blocker = root / "claude"
                    else:
                        blocker = root / "ancestor"
                        destination = blocker / "skills"
                    blocker.write_bytes(b"keep this file")
                    args = ["--target", "both", "--destination", str(destination)]
                    if dry_run:
                        args.append("--dry-run")

                    with self.assertRaisesRegex(
                        ValueError, rf"not a directory:.*{blocked_path}$"
                    ):
                        install.main(args)

                    self.assertEqual(list(root.iterdir()), [blocker])
                    self.assertEqual(blocker.read_bytes(), b"keep this file")

    def test_install_preserves_legacy_directories(self):
        legacy = self.dest / "codebase-design"
        legacy.mkdir(parents=True)
        (legacy / "SKILL.md").write_text("old skill", encoding="utf-8")
        (legacy / "DEEPENING.md").write_text("user notes", encoding="utf-8")
        code, out = self._run("--target", "codex", "--destination", str(self.dest))
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(p.name for p in legacy.iterdir()),
                         ["DEEPENING.md", "SKILL.md"])
        self.assertEqual((legacy / "DEEPENING.md").read_text(encoding="utf-8"), "user notes")

    def test_install_updates_exact_previous_core_copy(self):
        skill = self.dest / "shape"
        skill.mkdir(parents=True)
        marker = skill / "SKILL.md"
        marker.write_text("previous ITOL version", encoding="utf-8")
        old_hash = hashlib.sha256(
            marker.read_text(encoding="utf-8").encode("utf-8")
        ).hexdigest()
        key = "shape/SKILL.md"

        with mock.patch.dict(install.PREVIOUS_CORE_FILES, {key: old_hash}):
            code, out = self._run(
                "--target", "codex", "--destination", str(self.dest)
            )

        self.assertEqual(code, 0, out)
        self.assertEqual(
            marker.read_text(encoding="utf-8"),
            (REPO_ROOT / "skills" / "shape" / "SKILL.md").read_text(
                encoding="utf-8"
            ),
        )

    def test_grok_target_rejected(self):
        # Grok is experimental with no native installer target.
        with self.assertRaises(ValueError):
            install.install_target("grok", "user", True, None)

    def test_opencode_install_to_destination(self):
        code, out = self._run("--target", "opencode", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        # All four skills install, and the full package recurses (the
        # shape reference must be carried, not just SKILL.md).
        for name in ALL_SKILLS:
            self.assertTrue((self.dest / name / "SKILL.md").exists(),
                            f"missing {name}")
        self.assertTrue((self.dest / "shape" / "references"
                         / "delivery-ready.md").exists(),
                        "shape reference not copied")

    def test_opencode_evaluate_has_autoinvoke_metadata(self):
        code, out = self._run("--target", "opencode", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        text = (self.dest / "evaluate" / "SKILL.md").read_text(
            encoding="utf-8")
        self.assertIn("metadata:", text)
        self.assertIn('opencode/autoinvoke: "false"', text)

    def test_opencode_non_evaluate_has_no_metadata(self):
        code, out = self._run("--target", "opencode", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        text = (self.dest / "shape" / "SKILL.md").read_text(
            encoding="utf-8")
        self.assertNotIn("metadata:", text)
        self.assertNotIn("opencode/autoinvoke", text)

    def test_opencode_installed_body_matches_canonical(self):
        # Host metadata is added only to evaluate's frontmatter; every
        # installed skill body must otherwise equal the canonical body.
        # Compare the body after the frontmatter, not via the strict parser,
        # because evaluate's installed copy carries a nested metadata block.
        def body_only(text):
            _, _, b = text.partition("---\n\n") if "\n\n" in text \
                else text.partition("---")
            return b
        code, out = self._run("--target", "opencode", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        for name in ALL_SKILLS:
            repo = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(
                encoding="utf-8")
            inst = (self.dest / name / "SKILL.md").read_text(
                encoding="utf-8")
            self.assertEqual(body_only(repo), body_only(inst),
                             f"body drift: {name}")

    def test_antigravity_user_scope_is_gemini_config_skills(self):
        home = Path(os.path.expanduser("~"))
        d = install.host_install_dir("antigravity", "user", None)
        self.assertEqual(d, home / ".gemini" / "config" / "skills")

    def test_antigravity_project_scope_is_cwd_agents_skills(self):
        # project scope must resolve to <cwd>/.agents/skills, never the
        # user home or the toolkit's own location.
        home = Path(os.path.expanduser("~"))
        d = install.host_install_dir("antigravity", "project", None)
        self.assertEqual(d, Path(os.getcwd()) / ".agents" / "skills")
        self.assertNotEqual(d, home / ".agents" / "skills",
                            "antigravity project scope must not use "
                            "the codex user path")
        self.assertNotEqual(d, home / ".gemini" / "config" / "skills",
                            "antigravity project scope must not use "
                            "the antigravity user path")

    def test_antigravity_install_to_destination(self):
        code, out = self._run("--target", "antigravity", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        # Four core install, with the full package recursed (references
        # must be carried, not just SKILL.md).
        for name in ALL_SKILLS:
            self.assertTrue((self.dest / name / "SKILL.md").exists(),
                            f"missing {name}")
        self.assertTrue((self.dest / "shape" / "references"
                         / "delivery-ready.md").exists(),
                        "shape reference not copied")
        self.assertTrue((self.dest / "reviewed-change" / "references"
                         / "review-discipline.md").exists(),
                        "reviewed-change reference not copied")
        # evaluate keeps its Codex policy file (canonical supporting file).
        self.assertTrue((self.dest / "evaluate" / "agents"
                         / "openai.yaml").exists())

    def test_antigravity_installed_body_matches_canonical(self):
        # Antigravity has no host-specific frontmatter: installed SKILL.md
        # bodies must equal the canonical bodies exactly.
        def body_only(text):
            _, _, b = text.partition("---\n\n") if "\n\n" in text \
                else text.partition("---")
            return b
        code, out = self._run("--target", "antigravity", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        for name in ALL_SKILLS:
            repo = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(
                encoding="utf-8")
            inst = (self.dest / name / "SKILL.md").read_text(
                encoding="utf-8")
            self.assertEqual(body_only(repo), body_only(inst),
                             f"body drift: {name}")

    def test_antigravity_no_host_specific_frontmatter(self):
        # No Claude disable-model-invocation, no OpenCode
        # metadata.opencode/autoinvoke, no invented Antigravity metadata.
        code, out = self._run("--target", "antigravity", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        for name in ALL_SKILLS:
            text = (self.dest / name / "SKILL.md").read_text(
                encoding="utf-8")
            self.assertNotIn("disable-model-invocation", text,
                             f"{name}: claude overlay leaked")
            self.assertNotIn("opencode/autoinvoke", text,
                             f"{name}: opencode overlay leaked")
            self.assertNotIn("metadata:", text,
                             f"{name}: unexpected metadata block")

    def test_both_still_excludes_antigravity(self):
        # 'both' remains codex + claude only; no antigravity view.
        code, out = self._run("--target", "both", "--destination",
                              str(self.dest))
        self.assertEqual(code, 0, out)
        self.assertTrue((self.dest / "codex").exists())
        self.assertTrue((self.dest / "claude").exists())
        self.assertFalse((self.dest / "antigravity").exists(),
                         "both must not install an antigravity view")
        self.assertFalse((self.dest / "pi").exists(),
                         "both must not install a Pi view")


class TestProjectScope(unittest.TestCase):
    """--scope project resolves against the current project (cwd), not the
    toolkit's location, and not the user home."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name) / "my-project"
        self.project.mkdir()

    def _run_in(self, cwd, *argv):
        # Run install.main with the cwd set to the fake project.
        orig_cwd = os.getcwd()
        os.chdir(cwd)
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = install.main(list(argv))
            return code, buf.getvalue()
        finally:
            os.chdir(orig_cwd)

    def test_codex_project_scope_is_cwd_agents_skills(self):
        code, out = self._run_in(
            self.project, "--target", "codex", "--scope", "project", "--dry-run")
        self.assertEqual(code, 0, out)
        expected = str(self.project / ".agents" / "skills")
        self.assertIn(expected, out,
                      "codex project scope must resolve to <project>/.agents/skills")

    def test_claude_project_scope_is_cwd_claude_skills(self):
        code, out = self._run_in(
            self.project, "--target", "claude", "--scope", "project", "--dry-run")
        self.assertEqual(code, 0, out)
        expected = str(self.project / ".claude" / "skills")
        self.assertIn(expected, out,
                      "claude project scope must resolve to <project>/.claude/skills")

    def test_opencode_project_scope_is_cwd_opencode_skills(self):
        code, out = self._run_in(
            self.project, "--target", "opencode", "--scope", "project", "--dry-run")
        self.assertEqual(code, 0, out)
        expected = str(self.project / ".opencode" / "skills")
        self.assertIn(expected, out,
                      "opencode project scope must resolve to <project>/.opencode/skills")

    def test_project_scope_not_inferred_from_toolkit_parent(self):
        # The project dir is unrelated to the repo where the toolkit lives.
        # Confirm resolution uses cwd, not REPO_ROOT.parent.
        self.assertNotEqual(
            (self.project / ".agents" / "skills"),
            (REPO_ROOT.parent / ".agents" / "skills"),
            "test setup would not distinguish cwd from toolkit-parent")

    def test_project_scope_not_user_home(self):
        home = Path(os.path.expanduser("~"))
        code, out = self._run_in(
            self.project, "--target", "codex", "--scope", "project", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertNotIn(str(home / ".agents" / "skills"), out,
                         "project scope must not resolve to the user home")

    def test_opencode_user_scope_is_config_dir(self):
        # user scope must resolve under ~/.config/opencode/skills (not a
        # temp dir, but host_install_dir itself is pure path resolution).
        home = Path(os.path.expanduser("~"))
        d = install.host_install_dir("opencode", "user", None)
        self.assertEqual(d, home / ".config" / "opencode" / "skills")

    def test_pi_user_scope_is_shared_agents_skills(self):
        home = Path(os.path.expanduser("~"))
        d = install.host_install_dir("pi", "user", None)
        self.assertEqual(d, home / ".agents" / "skills")

    def test_pi_project_scope_is_cwd_agents_skills(self):
        d = install.host_install_dir("pi", "project", None)
        self.assertEqual(d, Path(os.getcwd()) / ".agents" / "skills")


if __name__ == "__main__":
    unittest.main()
