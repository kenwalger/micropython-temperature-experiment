# ADR-0005: Scan-based recovery

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Host fault fixtures and supervised physical recovery verified\
**Scope:** Post 3  
**Related ADRs:** 0004, 0006, 0007  
**Related experiments:** 3E, 3F, 3H, 3J

## Context and constraints

Recovery must not depend on a mutable head pointer or stop at first damage. Single writer; bounded region.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Persistent head pointer: fast lookup but crash-sensitive authority. Checkpoint plus scan: faster on larger journals but requires checkpoint validation and fallback.

## Reference decision

Validate descriptor; scan all slots read-only. EMPTY all FF; PENDING marker 0x7F with body validity separately reported; COMMITTED_VALID marker 0x3F and checks pass; COMMITTED_INVALID committed marker but checks fail; UNKNOWN other marker or non-FF body with empty marker; UNREADABLE I/O failure. Report valid records beyond damage. Block append for invalid descriptor, invalid committed record, unknown/unreadable slot, duplicate/nonmonotonic/missing committed sequence or empty hole before occupied slot. Pending alone does not block.

## Consequences and limitations

O(n) recovery; no repair or mutation; conservative refusal may reduce availability.

## Verification criteria

Repeat scan on unchanged bytes; fixtures for all classifications and sequence anomalies; verify unchanged images and valid records beyond damage; measure latency.

## Evidence and results

2026-12-11: 3E produced two matching scans of the 3D reference: 3 valid committed, 485 empty, no errors, frontier 2, next sequence 4 and slot 3. Before/after SHA-256 matched reference. Host and device share scanner logic; physical damaged-slot recovery and latency remain deferred. [Evidence](../../evidence/experiment-3e/verified/verification.json).

## Conditions for reconsideration

Measured scan time exceeds operational budget or larger storage requires checkpoints.

## Production engineering parallels

Log replay, index reconstruction and fail-closed recovery.

## Constraint Curriculum notes

Explain why unreadable is not empty and demonstrate recovery beyond a damaged slot. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Read-only recovery after interruption returned five valid records and 483 empty slots; pre-continuation scan matched. Final scan returned six valid committed and 482 empty. All before/after fingerprints matched reconstructed expected images. No physical damaged or pending slot observed. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
