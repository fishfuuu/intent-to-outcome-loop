# Intent to Outcome Loop

Four independent skills for ambiguous requirements, important-change review,
explicit outcome evaluation, and handoff. Ordinary development proceeds under
the agent's global and project instructions. Load a skill when its method helps.

## Skills

| Skill | When it helps |
| --- | --- |
| `shape` | Unclear goals, business rules, acceptance, or investment decisions |
| `reviewed-change` | Independent final review of important changes, with plan review when warranted |
| `evaluate` | Explicit user-requested judgment of an observed outcome |
| `coordinate` | Explicit handoff to a receiver who lacks context |

The previous `task-router`, `quick-change`, and `bounded-change` entry points
are retired. Implementation agents choose the sufficient approach and
verification under existing project rules. Existing project review requirements
continue to apply. Review versions and blockers remain explicit.

## Install

The installer copies the four core packages and their supporting files.

```bash
python scripts/install.py --target codex --scope user
python scripts/install.py --target claude --scope user
python scripts/install.py --target pi --scope user
python scripts/install.py --target opencode --scope user
python scripts/install.py --target antigravity --scope user
```

- Codex and Pi use the shared `.agents/skills` directory under the user home.
- Claude uses `.claude/skills`, OpenCode uses `.config/opencode/skills`, and Antigravity uses `.gemini/config/skills` under the user home.
- `--scope project` selects the current project's host directory. Codex, Pi, and Antigravity use `.agents/skills`, Claude uses `.claude/skills`, and OpenCode uses `.opencode/skills`.
- `--dry-run` reports writes. `--destination <dir>` installs directly into that directory.
- `--target both --destination <dir>` creates separate `codex` and `claude` views.

Back up existing installations before migration. Inspect every active discovery
root and link source, remove retired ITOL entry points, and update any external
skill-library registration that would recreate them. The installer writes the
current manifest and preserves other installed files, so migration cleanup is
an explicit operation. Keep independent host copies only where host metadata
requires them. See [compatibility](docs/compatibility.md).

## Optional methods

The [companion guide](docs/companion-skills.md) describes four on-demand
engineering skills, four business fieldwork and validation skills, and the
Windows safety pair. `code-review` has been absorbed into independent review.
`codebase-design` is an architecture reference, `worth-building-now` is in
`shape`, and `bounded-validation` is in `smallest-real-deployment`.

The core installer installs the core manifest. Optional pack contents and
licenses are recorded in each pack's manifest. Knowledge-work skills retain
their existing separate packaging.

See the [changelog](CHANGELOG.md) for version 0.5.0 and companion pack changes.

## Validate

```bash
python scripts/validate.py
python -m unittest discover -s tests -v
```

The validator checks frontmatter, manifest consistency, word budgets, host
policy, links, and portable paths. Tests exercise installation and malformed
inputs in temporary directories. Runtime discovery and reviewer invocation
need checks in the installed host as well.

See [concepts](docs/concepts.md), the optional
[change record](docs/reviewed-change-record.md), and [contribution rules](AGENTS.md).

## License

MIT. See [LICENSE](LICENSE).
