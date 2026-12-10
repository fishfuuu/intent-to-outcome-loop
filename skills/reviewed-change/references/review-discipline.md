# Independent review discipline

## Bind review to the target

- Committed change or PR: capture the immutable head SHA and actual comparison base (usually the merge base for a PR). Inspect that diff and corresponding file contents. If the checkout differs, read the pinned Git objects or use an isolated checkout. A branch name, PR number, or current working tree alone does not pin a version.
- Working tree: record `HEAD`, any earlier base, and the in-scope paths. Inspect `git status --short --untracked-files=all`, `git diff --cached`, and `git diff`. If there are commits after the base, also inspect that range. Read the in-scope untracked files explicitly. Identify separately staged and unstaged changes to the same path, and keep unrelated work outside the review. For a live tree, capture the scoped diff and hashes of included untracked files before review and confirm they still match afterward. An immutable snapshot with the same contents is also suitable.
- State exactly which target was reviewed. Missing files, unavailable objects, or changed contents block approval of the requested scope until the reviewer can inspect it.

## Match verification to the claim

- Check requirements against their authoritative sources and standards against project instructions. Inspect relevant tests, data handling, permissions, recovery, and integration boundaries as applicable. Review concrete differences and evidence, including omitted behavior.
- Verify rendered, interactive, or operational claims by observing the relevant result in an authorized environment. Label simulated or fixture evidence as such. For recoverability and similar claims, identify failure points covered and consequential gaps.
- Return `APPROVED`, `BLOCKING`, or `BLOCKED` with exact target and scope. For a blocker identify evidence, user or system impact, and what must be observed to close it. Distinguish missing evidence from a demonstrated defect. Re-review only affected scope plus any coupled risk, then confirm the verdict for the updated version.
- Where an existing project or reviewer needs finding labels, use `IMPLEMENTATION_DEFECT` for incorrect behavior, `TEST_DEFECT` for a check that cannot establish its claim, `SPECIFICATION_GAP` for a missing material decision, and `FUTURE_ENHANCEMENT` for a suggestion outside current acceptance.
