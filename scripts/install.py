#!/usr/bin/env python3
"""Install Intent to Outcome Loop skills into a host's skill directory.

Standard library only. Supports Codex, Claude Code, Pi, and Antigravity
(user/project scope), OpenCode (experimental, user/project scope),
dry-run, and an explicit destination for tests and non-standard hosts.

Usage:
    python scripts/install.py --target codex --scope user
    python scripts/install.py --target claude --scope project
    python scripts/install.py --target pi --scope user
    python scripts/install.py --target antigravity --scope user
    python scripts/install.py --target both --destination <dir>
    python scripts/install.py --target codex --scope user --dry-run
"""

import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import yaml_subset  # noqa: E402

SKILLSET = REPO_ROOT / "skillset.json"

# Skills that require host-specific frontmatter tweaks.
# evaluate must be user-only on every host that supports it. The override
# value is a real Python bool so the emitter writes the bare YAML word
# `true`, not the quoted string "true".
CLAUDE_FRONTMATTER_OVERRIDES = {
    "evaluate": {"disable-model-invocation": True},
}

# OpenCode host-specific frontmatter. evaluate must be user-only: the
# metadata.opencode/autoinvoke field (V2) hides it from automatic model
# discovery while still allowing explicit user invocation. The value is a
# JSON double-quoted string per opencode's documented form.
OPENCODE_FRONTMATTER_OVERRIDES = {
    "evaluate": {"metadata": {"opencode/autoinvoke": "false"}},
}


def load_skillset():
    with open(SKILLSET, encoding="utf-8") as f:
        return json.load(f)


def host_install_dir(host, scope, explicit_destination):
    """Resolve where a host's skills live for the given scope.

    - user scope: the current user's home skill directory.
    - project scope: the *current project's* directory (cwd), not the
      toolkit's location. We never infer the target project from the
      toolkit's parent directory.
    """
    if explicit_destination is not None:
        return Path(explicit_destination)

    home = Path(os.path.expanduser("~"))
    cwd = Path(os.getcwd())
    # Pi officially discovers the same global and project `.agents/skills`
    # locations as Codex, so the two hosts share one canonical installed
    # view instead of creating duplicate skills and collision warnings.
    if host in ("codex", "pi"):
        if scope == "user":
            return home / ".agents" / "skills"
        if scope == "project":
            return cwd / ".agents" / "skills"
    if host == "claude":
        if scope == "user":
            return home / ".claude" / "skills"
        if scope == "project":
            return cwd / ".claude" / "skills"
    if host == "opencode":
        if scope == "user":
            return home / ".config" / "opencode" / "skills"
        if scope == "project":
            return cwd / ".opencode" / "skills"
    if host == "antigravity":
        if scope == "user":
            return home / ".gemini" / "config" / "skills"
        if scope == "project":
            return cwd / ".agents" / "skills"
    raise ValueError(f"Unknown host/scope: {host}/{scope}")


def load_canonical_skill(source_rel):
    """Return (frontmatter_mapping, body) read from the canonical SKILL.md.

    Frontmatter is parsed through the strict YAML subset so that a
    host-specific field can be injected by re-emitting valid YAML, not by
    string concatenation.
    """
    path = REPO_ROOT / source_rel
    text = path.read_text(encoding="utf-8")
    fm, body = yaml_subset.parse_frontmatter(text)
    return fm, body


def build_installed_skill(host, skill_name, source_rel):
    """Produce the SKILL.md text for an install, applying host tweaks.

    For Claude, host-specific frontmatter fields are added by re-emitting
    the parsed mapping as valid YAML, so the result is always real YAML
    regardless of quoting in the canonical file.
    """
    fm, body = load_canonical_skill(source_rel)
    if host == "claude" and skill_name in CLAUDE_FRONTMATTER_OVERRIDES:
        for k, v in CLAUDE_FRONTMATTER_OVERRIDES[skill_name].items():
            fm[k] = v
    if host == "opencode" and skill_name in OPENCODE_FRONTMATTER_OVERRIDES:
        for k, v in OPENCODE_FRONTMATTER_OVERRIDES[skill_name].items():
            fm[k] = v
    return yaml_subset.emit_frontmatter(fm) + body


# Exact files from v0.4 for the three active skills whose content changed.
# These recognize upgradable copies without authorizing changes to user edits.
PREVIOUS_CORE_FILES = {
    "coordinate/SKILL.md": "35bc42ee111038b10b25c89882c3854dbabb938bd97e0055f0a2bf749a06e4ba",
    "reviewed-change/SKILL.md": "ef2260c7e9bd15ca09d273e053634857ba8e871a10b6eb768cb83e7012f757e0",
    "reviewed-change/references/review-discipline.md": "d53ec2ec64acfd238a78c321cc8daeb48f40a8e1a449080ebb19144cd651a684",
    "shape/SKILL.md": "3ce3695bd9fcc1882865e0f7d1b7065a19e37d86dcb331aa48b0bcd197f3ee01",
    "shape/references/delivery-ready.md": "b67b957ff6e8572fa1ba75669950aa85f493989358724c399ccc41db6cde81e3",
}


def install_one_skill(host, install_dir, skill_entry, dry_run):
    """Install a single skill directory into install_dir. Returns a report."""
    skill_name = skill_entry["name"]
    source_rel = skill_entry["source"]
    source_dir = (REPO_ROOT / source_rel).parent
    dest_dir = install_dir / skill_name
    entrypoint = Path("SKILL.md")
    canonical_text = (source_dir / entrypoint).read_text(encoding="utf-8")
    installed_text = build_installed_skill(host, skill_name, source_rel)
    needs_host_copy = skill_name in (
        CLAUDE_FRONTMATTER_OVERRIDES if host == "claude" else
        OPENCODE_FRONTMATTER_OVERRIDES if host == "opencode" else {}
    )
    files = sorted(path.relative_to(source_dir)
                   for path in source_dir.rglob("*") if path.is_file())
    written = []
    overwritten = []
    materialize = False

    if same_file(source_dir, dest_dir):
        if needs_host_copy:
            if not is_link(dest_dir):
                raise ValueError(f"Host policy needs a separate install directory: {dest_dir}")
            materialize = True
            written = files
            overwritten = files
    else:
        check_destination(dest_dir, directory=True)
        marker = dest_dir / entrypoint
        check_destination(marker, directory=False)
        owns_existing = marker.exists() and matches_itol_file(
            marker, f"{skill_name}/SKILL.md", canonical_text, installed_text
        )
        if marker.exists() and not owns_existing:
            raise ValueError(f"Refusing to overwrite existing skill content: {marker}")
        if not owns_existing and dest_dir.exists() and any(dest_dir.iterdir()):
            raise ValueError(f"Refusing to write into an unrecognized skill: {dest_dir}")

        for rel in files:
            dest = dest_dir / rel
            for parent in reversed(rel.parents):
                check_destination(dest_dir / parent, directory=True)
            check_destination(dest, directory=False)
            if dest.exists():
                if not owns_existing:
                    raise ValueError(
                        f"Refusing to add files to an unrecognized skill: {dest_dir}"
                    )
                if rel == entrypoint:
                    if dest.read_text(encoding="utf-8-sig") == installed_text:
                        continue
                else:
                    source = source_dir / rel
                    if source.read_bytes() == dest.read_bytes():
                        continue
                    if not matches_itol_file(dest, f"{skill_name}/{rel.as_posix()}",
                                             source.read_text(encoding="utf-8")):
                        raise ValueError(f"Refusing to overwrite existing skill content: {dest}")
                overwritten.append(rel)
            written.append(rel)

    if not dry_run and materialize:
        # Prepare the full host copy before moving the existing directory link.
        with tempfile.TemporaryDirectory(dir=install_dir) as temp_dir:
            staged = Path(temp_dir) / "skill"
            old_link = Path(temp_dir) / "old-link"
            shutil.copytree(source_dir, staged)
            (staged / entrypoint).write_text(installed_text, encoding="utf-8")
            dest_dir.rename(old_link)
            try:
                staged.rename(dest_dir)
            except OSError:
                old_link.rename(dest_dir)
                raise
    elif not dry_run:
        for rel in written:
            dest = dest_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if rel == entrypoint:
                dest.write_text(installed_text, encoding="utf-8")
            else:
                shutil.copy2(source_dir / rel, dest)

    return {
        "skill": skill_name,
        "dest": str(dest_dir),
        "written": [str(rel) for rel in written],
        "overwritten": [str(rel) for rel in overwritten],
        "materialized": materialize,
    }


def check_destination(path, *, directory):
    if is_link(path):
        raise ValueError(f"Refusing to overwrite through a linked path: {path}")
    if path.exists() and not (path.is_dir() if directory else path.is_file()):
        raise ValueError(f"Refusing to overwrite an unexpected file type: {path}")
    if not directory and path.exists() and path.stat().st_nlink > 1:
        raise ValueError(f"Refusing to overwrite a hard-linked file: {path}")


def is_link(path):
    """Recognize symlinks and Windows reparse points without following them."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def same_file(left, right):
    try:
        return left.samefile(right)
    except FileNotFoundError:
        return False


def same_location(left, right):
    return os.path.normcase(str(left.resolve())) == os.path.normcase(
        str(right.resolve())
    )


def validate_install_directory(path):
    current = path
    while True:
        try:
            current.lstat()
        except (FileNotFoundError, NotADirectoryError):
            parent = current.parent
            if parent == current:
                return
            current = parent
            continue
        if not current.is_dir():
            raise ValueError(f"Install path component is not a directory: {current}")
        return


def matches_itol_file(path, key, *current):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeError:
        return False
    return (text in current or
            hashlib.sha256(text.encode("utf-8")).hexdigest() == PREVIOUS_CORE_FILES.get(key))


def install_target(host, scope, dry_run, explicit_destination, subdir=None):
    if host not in ("codex", "claude", "pi", "opencode", "antigravity"):
        raise ValueError(f"Unsupported host for install: {host}. "
                         "Grok is documented-experimental and is "
                         "not a valid --target value.")
    base_dir = host_install_dir(host, scope, explicit_destination)
    install_dir = base_dir / subdir if subdir else base_dir
    validate_install_directory(install_dir)
    skillset = load_skillset()
    # Install only for hosts whose support level is supported or
    # experimental. OpenCode and Antigravity are experimental but have
    # native adapters and are valid --target values; Grok is experimental
    # with no native installer target yet. The manifest records all
    # levels for documentation.
    entries = [entry for entry in skillset["skills"] if host in entry.get("hosts", {})]
    reports = [install_one_skill(host, install_dir, entry, True) for entry in entries]
    if not dry_run:
        reports = [install_one_skill(host, install_dir, entry, False) for entry in entries]
    return install_dir, reports


def main(argv=None):
    p = argparse.ArgumentParser(description="Install Intent to Outcome Loop skills.")
    p.add_argument("--target", choices=["codex", "claude", "pi", "opencode", "antigravity", "both"], required=True,
                   help="Which host to install for. 'both' installs Codex + Claude only.")
    p.add_argument("--scope", choices=["user", "project"], default="user",
                   help="Install scope. Ignored when --destination is set.")
    p.add_argument("--dry-run", action="store_true",
                   help="Report the installation without writing files.")
    p.add_argument("--destination", metavar="DIR",
                   help="Explicit install directory. Used for tests and "
                        "non-standard hosts; overrides scope-based resolution.")
    args = p.parse_args(argv)

    # When installing both hosts into a single explicit destination, give
    # each host its own subdirectory so the two views never overwrite each
    # other (no "Claude-last-wins"). Single-target installs write directly
    # into the destination, preserving the "install exactly here" meaning.
    use_subdirs = args.target == "both" and args.destination is not None

    hosts = ["codex", "claude"] if args.target == "both" else [args.target]
    all_reports = {}
    final_dirs = {}
    for host in hosts:
        subdir = host if use_subdirs else None
        base_dir = host_install_dir(host, args.scope, args.destination)
        final_dirs[host] = base_dir / subdir if subdir else base_dir

    if len(final_dirs) == 2:
        first, second = final_dirs.values()
        if same_location(first, second):
            raise ValueError(
                "Codex and Claude install directories must resolve to different paths."
            )

    for host in hosts:
        subdir = host if use_subdirs else None
        _, reports = install_target(
            host, args.scope, True, args.destination, subdir=subdir
        )
        all_reports[host] = reports

    if not args.dry_run:
        for host in hosts:
            subdir = host if use_subdirs else None
            install_dir, reports = install_target(
                host, args.scope, False, args.destination, subdir=subdir
            )
            all_reports[host] = reports
            final_dirs[host] = install_dir

    if args.dry_run:
        print("[dry-run] No files were changed.")

    for host in hosts:
        print(f"\n# {host} -> {final_dirs[host]}")
        for r in all_reports[host]:
            print(f"  skill: {r['skill']}")
            print(f"    dest: {r['dest']}")
            if r["materialized"]:
                label = "would replace" if args.dry_run else "replaced"
                print(f"    {label} directory link with a host-specific copy")
            if r["overwritten"]:
                label = "would overwrite" if args.dry_run else "overwrote"
                print(f"    {label}: {', '.join(r['overwritten'])}")
            print(f"    files: {', '.join(r['written'])}")

    # The installer never deletes unrelated skills in the target directory.
    # It only writes the skills it owns. This is intentional and documented.
    return 0


if __name__ == "__main__":
    sys.exit(main())
