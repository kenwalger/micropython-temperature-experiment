# ADR-0007: Persistent observation identity

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Physical identity, supervised interruption and continuation verified\
**Scope:** Post 3  
**Related ADRs:** 0002, 0003, 0005  
**Related experiments:** 3C, 3D, 3H

## Context and constraints

RTC accuracy cannot be assumed. Identity must survive restart and later transfer.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Timestamp: simple but clock resets/collisions. Random ID per record: distributed uniqueness but more storage and no ordering. Durable attempt counter: better attempt accounting but another crash-sensitive write.

## Reference decision

Use (journal_id, committed sequence). Descriptor JNL3 version 1, nonzero random 16-byte ID, slot size/count, CRC over bytes 0–24 and 29–254, zero padding, ready marker 0x3F. Immutable; new ID after destructive reinitialization. All committed types share sequence space, starts at 1; refuse uint32 exhaustion. Pending attempts may share later committed sequence.

## Consequences and limitations

Stable committed identity independent of clock; does not identify every lost attempt. Descriptor loss blocks normal operation.

## Verification criteria

Validate descriptor and interrupted initialization in isolated fixture; verify IDs across restart and committed-but-unacknowledged case; reject duplicates, gaps and exhaustion.

## Evidence and results

2026-12-11: 3C.2 established journal ID 8c2ec099120c4d7c881d83b56ad0b7e3. 3D committed sequences 1–3 and 3E recovered the same IDs. Host fault fixtures cover acknowledgement ambiguity; actual interrupted-write continuation remains 3H. [Evidence](../../evidence/experiment-3e/verified/verification.json).

## Conditions for reconsideration

Need attempt-level accounting, distributed identity or descriptor redundancy.

## Production engineering parallels

Idempotency keys, event IDs and replay reconciliation.

## Constraint Curriculum notes

Distinguish measurement time, attempt identity and committed identity. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Journal ID remained unchanged; sequences 4–5 are synthetic diagnostics with unavailable reset cause. Announced sequence 6 attempt left its slot empty; next actual observation committed at sequence 6. Committed sequence is not a persistent attempt count. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
