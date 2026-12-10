---
name: "shape"
description: "Clarify ambiguous requirements, material business rules, or whether an internal problem merits investment. Use when the goal, solution, or acceptance is uncertain, or when explicitly invoked."
---

# Shape

## Purpose

Define the problem, the smallest sufficient response, and the business decisions implementation depends on.

## Use when

The request gives a symptom or proposed solution, leaves consequential choices open, or asks whether a problem is worth addressing now.

## Do not use when

The requirements and acceptance criteria are clear, or only technical design remains.

## Required inputs

The request and any accessible evidence about current work and intended outcomes.

## Procedure

1. Inspect existing behavior, source artifacts, and workarounds before asking. Identify who is affected, what they do today, and what outcome would help. Reuse confirmed answers.
2. Check whether a smaller existing mechanism serves the same job. When investment is the decision, compare the observed pain and impact with the cost of implementation, validation, maintenance, coordination, and exit. Check data access and quality and identify who can judge the business result. Recommend a small change, a real-world validation, further discovery, or deferring based on that evidence. Without a business owner who can judge results, keep the recommendation at discovery or defer. The user or accountable owner decides investment.
3. Ask only about unresolved choices that would change the solution, business behavior, permissions, or acceptance. Keep low-impact reversible assumptions explicit. Resolve or explicitly surface feasibility that could overturn the solution. For material data, judgment, or workflow, use [the delivery-ready reference](references/delivery-ready.md). Confirm material thresholds, defaults, exceptions, and data meanings. Agreement on a configurable rule leaves its initial value open.
4. Check that the agreed behavior, proposed scope, and acceptance scenarios fit together. For observable behavior, describe examples in terms of actor, action, and observable result.

## Stop conditions

Return the brief when it is usable, or name what remains unresolved and who can decide it. Explicit invocation for shaping ends with the brief. A broader request that already authorizes implementation may continue directly under project rules once material decisions are settled.

## Output contract

State the problem and evidence, intended outcome, smallest sufficient response, relevant business rules, scope, observable success criteria, and any material unresolved decision. Include an investment recommendation only when relevant. Keep the brief in the conversation unless asked to save it.
