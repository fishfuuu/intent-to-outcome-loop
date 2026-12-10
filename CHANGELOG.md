# Changelog

## 0.5.0

- Routine development follows the agent's global and project instructions. The
  `task-router`, `quick-change`, and `bounded-change` skills are retired.
- The four Core skills are `shape` for requirements and investment decisions,
  `reviewed-change` for important changes, `evaluate` for explicit outcome
  evaluation, and `coordinate` for explicit handoff.
- Important changes get an independent final review. Add plan review or
  cross-model review when the risk warrants it. Review the precise PR revision
  and comparison base or the relevant staged, unstaged, and untracked files.
  Close blockers against the updated revision. Project review rules still apply.
- Engineering companion 0.2.0 moves `code-review` into independent reviewer
  profiles and moves `codebase-design` into the architecture skill's references.
  TDD is optional and keeps independently derived expectations and meaningful
  failing tests. `grilling` and architecture diagnosis are shorter, and domain
  modeling remains available.
- Internal enterprise companion 0.3.0 folds `worth-building-now` into `shape`
  and `bounded-validation` into `smallest-real-deployment`. It retains fieldwork,
  business contract discovery, real deployment validation, and adoption assessment.
- Knowledge-work companion 0.1.1 directs engineering review to the existing
  independent reviewer or team review channel.
- The installer applies host-specific invocation metadata for `evaluate` and
  checks both destinations for conflicts before writing a dual-host install.
  Upgrading an existing installation requires explicit cleanup of the retired
  ITOL entries. See [migration and host compatibility](docs/compatibility.md).
