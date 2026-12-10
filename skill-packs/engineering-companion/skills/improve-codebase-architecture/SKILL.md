---
name: improve-codebase-architecture
description: Investigate a codebase for concrete architecture improvements, including deleting unnecessary layers, consolidating duplicated behavior, and deepening interfaces. Use when an architecture assessment is requested.
---

# Improve codebase architecture

## Purpose

Find changes whose reduction in maintenance cost justifies their migration and regression risk.

## Use when

The user requests architecture diagnosis or identifies repeated changes spanning too many places.

## Do not use when

A local defect can be corrected directly or an existing focused audit already answers the question.

## Required inputs

The relevant repository and the pain or area to inspect.

## Procedure

Read project rules and domain vocabulary. Trace real callers, data ownership, dependencies, and existing tests before recommending changes. Identify concrete coupling, duplication, pass-through layers, or hidden knowledge. Check whether deleting a layer removes complexity or spreads it into callers. Compare the smallest local correction with interface or ownership changes and seek evidence against your preferred option.

Use the [design reference](references/codebase-design/README.md) only when its interface and testability methods help. Preserve project terminology. Existing audit and reviewer tools can supply evidence. Choose additional design exploration only when it can resolve an actual trade-off.

## Stop conditions

The findings have enough concrete evidence for the user to choose a change, or evidence is insufficient and its gap is named.

## Output contract

Rank findings by observed impact. For each give the affected callers, present cost, proposed simplification, migration risk, and verification needed. Use a concise conversation report. Produce diagrams or a saved report when requested or when they materially clarify the decision.
