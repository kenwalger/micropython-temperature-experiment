# ADR-0006: Append-only capacity policy

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Host capacity refusal; physical frontier verified  
**Scope:** Post 3  
**Related ADRs:** 0001, 0005, 0007  
**Related experiments:** 3D, 3H, 3I

## Context and constraints

Post 3 has no verified archive or reclamation contract. Preserve committed and pending evidence.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Overwrite oldest: continuous collection but destroys unarchived evidence. Throttle: delays exhaustion but changes sampling. Emergency archive: requires a verified destination and transfer protocol.

## Reference decision

Append only at next never-used slot after highest occupied slot; require all-FF slot. No hole filling or reuse. Return FULL without mutation when exhausted; ambiguous state blocks append.

## Consequences and limitations

Finite availability; pending slots reduce usable capacity. FULL does not prove how many measurements were missed.

## Verification criteria

Fill isolated synthetic journal after explicit authorization and backup; extra append returns FULL with identical before/after images. Distinguish synthetic data from observations.

## Evidence and results

2026-12-11: 3B.1b seeded 488 valid synthetic records directly and tested full refusal; this was not 488 staged writes. 3D/3E verified frontier after three appends. Physical exhaustion remains 3I; no reclamation. [Evidence](../../evidence/experiment-3b/demonstration-results-3b1b.txt).

## Conditions for reconsideration

Post 5 verified custody transfer and reclamation or changed availability requirements.

## Production engineering parallels

Backpressure, bounded queues and retention policies.

## Constraint Curriculum notes

Choose a full-buffer policy and explain data loss, availability and use-case consequences. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Workload and guarded continuation left 482 empty slots. No overwrites or reclamation were authorized. Physical full-capacity run deferred; Post 5 must define archival acceptance before reuse. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
