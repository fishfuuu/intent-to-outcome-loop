---
name: "coordinate"
description: "Explicit handoff for a person or agent who needs to continue work in a separate context. Use when the user invokes coordinate or asks for a handoff packet."
---

# Coordinate

## Purpose

Transfer enough verified context for the receiver to act independently. Use the same short brief for a handoff, review request, or summary of findings.

## Use when

The receiver lacks material context, or the user explicitly requests a packet.

## Do not use when

The existing conversation, issue, PR, or host handoff already gives the receiver enough to act. An independent review can receive its brief directly through the existing reviewer channel.

## Required inputs

The desired outcome, current state, relevant artifacts, and the action requested of the receiver.

## Procedure

Refresh mutable facts from the repository or other authoritative source when the next action depends on them. Mark unavailable facts as last known. Include the outcome, current state, references and exact scope, verified evidence and remaining risks, and the next action. For a review request give the exact version or working-tree scope and acceptance criteria. For findings give the blocker status and the evidence needed to close each blocker.

## Stop conditions

The receiver can act from the packet, or missing inputs are identified.

## Output contract

Return a short packet in the conversation. If explicitly asked to save it, use the requested path or the project's established location. Confirm before overwriting an existing file unless replacement was requested. Dispatch and tracking belong to the existing host tools and the user's authorization.
