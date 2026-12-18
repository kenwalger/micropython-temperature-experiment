# ADR-0004: Staged record commit

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Host fault model, physical commits and workload interruption verified; exact cut boundary unknown\
**Scope:** Post 3  
**Related ADRs:** 0003, 0005, 0008  
**Related experiments:** 3D, 3F, 3G, 3H

## Context and constraints

Valid bytes do not establish completion of the write protocol. No marker or multi-byte write is assumed atomic.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Checksum-only: fewer writes but cannot distinguish validated pending body from committed. Redundant metadata: may improve recovery but adds ordering and consistency complexity.

## Reference decision

Validate descriptor and scan; select all-FF frontier slot; construct record in RAM; write and verify pending 0x7F; write body in bounded chunks; read back exact bytes and validate; write 0x3F last; independently validate before acknowledgement. Empty marker 0xFF requires entire slot FF. Stop and rescan after uncertain I/O; no blind retry.

## Consequences and limitations

Extra I²C operations and pending slots consume capacity. Commit before acknowledgement may leave a valid record despite caller uncertainty.

## Verification criteria

F1–F7 and F10: compare classifications and prior bytes; manual cuts at announced pauses. A pending valid body must not be published. No claim of intra-transaction interruption coverage.

## Evidence and results

2026-12-11: 3B.1c exercised 20 deterministic fault scenarios, including partial writes and acknowledgement ambiguity. 3D verified three normal staged commits against a read-only recapture. Physical interrupted writes remain 3F–3H work; no atomicity claim. [Evidence](../../evidence/experiment-3b/host-test-results-3b1c.txt).

## Conditions for reconsideration

Unexpected classifications, ambiguous marker behavior or unacceptable measured latency.

## Production engineering parallels

Transaction commit, acknowledgement ambiguity and crash consistency.

## Constraint Curriculum notes

Predict state at each interruption boundary and reconcile predictions with evidence. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Two acknowledged diagnostic records survived the physical cut; announced third target was all FF. No physical pending record observed, and no claim of a cut within a write transaction or of marker atomicity. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
