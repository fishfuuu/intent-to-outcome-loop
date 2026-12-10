---
name: "reviewed-change"
description: "Use for important changes that need independent final review. Add plan review when a design error could cause major harm or rework. Covers exact review scope, verification evidence, and closing blockers."
---

# Reviewed Change

## Purpose

Obtain independent review where the stakes warrant it, and tie the decision to the result and version actually reviewed.

## Use when

An important change needs independent final review under the project's rules or because of its impact. Consider plan review before implementation for consequential architecture, business semantics, financial calculations, permissions, migrations, or other decisions costly to reverse. Follow explicit project review requirements.

## Do not use when

Routine changes can be implemented, verified, and self-checked under project instructions.

## Required inputs

An intended outcome, relevant source requirements and preserved behavior, the risk and acceptance checks, and an available independent reviewer. Use an existing reviewer in a separate context with read-only access to the review target. Share the evidence and task context without the implementer's deliberation. Use an existing cross-model channel for high risk, disputed judgments, or insufficient evidence when available.

## Procedure

1. Set a short acceptance baseline with the intended behavior, applicable project rules, and evidence needed. If a design mistake would materially change the outcome or cause substantial rework, have an independent reviewer challenge the approach and proposed verification before implementation. Fix blockers and get confirmation before proceeding where plan review is required. Revisit affected decisions if the plan or business outcome materially changes.
2. Implement and verify in proportion to risk. Test observable results directly when the claim is about a running system or a real user workflow. For failure-sensitive behavior, exercise meaningful counterexamples or failure points and state what the evidence covers. Use the existing automated, runtime, or manual checks that match each claim.
3. Give the final reviewer a self-contained brief with the requirements and their sources, repository, exact base and target, included paths, verification evidence and gaps, and requested verdict. For a PR, pin the head SHA and effective diff base. For a working tree, include in-scope staged, unstaged, and untracked files. Read [review discipline](references/review-discipline.md) when preparing or checking the review scope.
4. Independently check the result against both the requested behavior and the repository's standards and engineering risks. Close blocking findings through fixes, relevant verification, and independent confirmation. Re-review material changes against the updated target, including changes after approval. Continue as the evidence requires.

## Stop conditions

Finish when the applicable reviews approve the verified version and blockers are closed. Report a required independent review as blocked when its channel or evidence is unavailable. Same-context self-review is supplemental evidence. The user owns final acceptance and any separate deployment decision.

## Output contract

Report the reviewed version and scope, evidence and remaining gaps, reviewer verdict and blocker status, and any manual business acceptance still due. Use existing project records where required. When a durable record is explicitly requested, use the existing `.agent-delivery/changes/<change-id>/record.md` convention where applicable. Put a proven recurring issue into an existing regression test, lint rule, or project document when that is useful and in scope.
