# Optional change record

Use a durable record when requested or required by the project. The existing
location is `.agent-delivery/changes/<change-id>/record.md` with a short stable
identifier. Existing historical records remain valid evidence of their time.

A useful current record contains the intended behavior and authoritative
requirements, scope and risk, verification evidence and limits, the plan review
when one was needed, and the independent final verdict with exact reviewed
version. Record blockers with their fixes, checks, and independent closure.

Keep the acceptance baseline before implementation. Update material decisions
and review the affected design when necessary. Later material changes require
verification and independent review of the updated version. The user's
acceptance and deployment decisions follow the project's existing rules.

[Review discipline](../skills/reviewed-change/references/review-discipline.md)
contains the working-tree and PR version checks.
