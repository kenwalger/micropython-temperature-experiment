# ADR-0002: FRAM memory allocation

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Physical layout verified  
**Scope:** Post 3  
**Related ADRs:** 0003, 0007  
**Related experiments:** 3A, 3B, 3C, 3J

## Context and constraints

Preserve the Post 2 scratch, observation and corruption fixture. All addresses are inclusive; use 16-bit addressing and bounded writes.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Reuse entire chip: more capacity but destroys evidence. External backup only: frees device space but removes in-place comparison. Separate chip: isolation at additional hardware cost.

## Reference decision

Reserve 0x0000–0x04FF (1,280 bytes); descriptor 0x0500–0x05FF (256 bytes); journal 0x0600–0x7FFF (31,232 bytes). 488 × 64-byte slots, as implemented under ADR-0003. No automatic initialization.

## Consequences and limitations

Preserves evidence at the cost of 1,536 bytes unavailable to slots. Unknown initial bytes require explicit initialization.

## Verification criteria

3A: two identical full 32,768-byte images and host SHA-256, separate reserved-region hash. 3C: verify descriptor, empty slots and unchanged reserved bytes. Reject out-of-range writes before I²C.

## Evidence and results

2026-12-11: 3A established protected bytes; 3C.2 verified descriptor and 488 empty slots; 3C.3 and 3D preserved protected bytes. Bounds enforcement tested on host; no electrical fault claim. [Evidence](../../evidence/experiment-3c2/verified-readonly/verification.json).

## Conditions for reconsideration

New deployment layout or measured capacity requirement; never silently change the existing journal layout.

## Production engineering parallels

Partitioning, migration safety and forensic baselines.

## Constraint Curriculum notes

Account for every byte and show that protected regions remain unchanged. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)
