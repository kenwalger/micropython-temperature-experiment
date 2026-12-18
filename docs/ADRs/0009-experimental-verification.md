# ADR-0009: Experimental verification

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Applied through Post 4 supervised interruption; specific electrical boundaries and resource gates deferred\
**Scope:** Post 3  
**Related ADRs:** 0004, 0005, 0008  
**Related experiments:** 3A–3J

## Context and constraints

Host models and real hardware answer different questions. Manual cuts cannot establish precise electrical timing.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Host-only: reproducible but misses hardware behavior. Hardware-only: realistic but harder to isolate and repeat. Instrumented automated cuts: more precise but additional equipment and design.

## Reference decision

Use deterministic host tests plus physical experiments, preserve raw outputs, pre/post images, code revision, run ID, actual counts, expected/actual outcomes and limitations. Stop on unexpected output or reserved-region change.

## Consequences and limitations

More effort; evidence supports bounded claims, not universal power-loss guarantees.

## Verification criteria

Evaluate I1–I7 in specification; 3A backup gate; F1–F10; separate software resets, physical cuts and synthetic fixtures; measure heap and timing with consistent GC and actual sample counts.

## Evidence and results

2026-12-11: 3A–3E preserved raw captures and verification artifacts. Malformed serial captures in 3C.2 and 3D were retained; read-only recaptures established expected images without repeating writes. Final local host regression: 71 tests passed, as reported by operator. 3F–3J remain open. [Evidence](../../evidence/experiment-3d/verified/verification.json).

## Conditions for reconsideration

Instrumentation becomes available or stronger reliability claims are required.

## Production engineering parallels

Test pyramids, fault injection and evidence provenance.

## Constraint Curriculum notes

State what each experiment can and cannot establish; reward documented discrepancies. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Original 87 host tests reproduced; five offline capture-verifier tests now bring closeout total to 92. Preserved all raw failures. Full-image hashes matched expected reference reconstructions, but no new raw post-cut byte images or electrical instrumentation. Single manual cut, no physical pending slot. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
