---
name: tdd
description: Test-first development when requested or when a focused regression benefits from a failing example. Derive expected behavior from the requirement and verify the failure before implementing.
---

# TDD

## Purpose

Use a meaningful failing test to guide a small behavior change.

## Use when

The user or project requires test-first work, or a focused failure example will resolve uncertainty about the intended behavior.

## Do not use when

Existing verification already establishes the needed evidence, or another verification method better observes the result.

## Required inputs

A behavior to establish and a practical test entry point. Derive expected results from the requirement, business rule, or known counterexample independently of the implementation.

## Procedure

1. Inspect the existing test conventions and relevant behavior. Write the smallest test of the intended observable result through an existing supported interface.
2. Run it and confirm it fails for the intended behavioral reason. Fix broken setup or an invalid expectation before changing implementation. When the baseline cannot produce the failure, record the limitation and use an explicit counterexample or other relevant evidence.
3. Make the smallest sufficient correction, run the focused test, then the relevant existing checks. Refactor when useful while keeping the evidence green. For multiple behaviors proceed in small testable increments.
4. Use [tests.md](tests.md) and [mocking.md](mocking.md) when test design needs more detail. Prefer actual boundaries where practical and exercise important failure paths. Report exactly what ran and its result.

## Stop conditions

The requested behavior and relevant preserved behaviors are verified, or a missing requirement or unavailable environment prevents a reliable result.

## Output contract

State the independent expected result, meaningful failure observed, correction, and checks that ran. State evidence limits for claims the tests cannot establish.
