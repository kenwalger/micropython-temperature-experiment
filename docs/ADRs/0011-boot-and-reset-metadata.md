# ADR-0011: Boot and reset metadata

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Diagnostic codec and synthetic physical diagnostic records verified; reset correlation deferred\
**Scope:** Post 3  
**Related ADRs:** 0005, 0007, 0009  
**Related experiments:** 3A, 3F, 3G, 3H

## Context and constraints

Reset cause may be useful diagnostic evidence but does not establish precise outage timing or lost measurement count.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Persistent boot counter: stronger correlation but introduces crash-sensitive metadata. Volatile boot ID: useful within a session but not durable. No reset metadata: simpler but less diagnostic context.

## Reference decision

Capture raw reset cause with host UTC, procedure and run ID. Optional explicit type-2 diagnostic payload >BBI: schema 1, availability bit, uint32 raw cause (zero when unavailable). No automatic boot append or durable boot counter; never use as recovery authority.

## Consequences and limitations

Limited boot correlation; reset cause may be ambiguous or platform-dependent.

## Verification criteria

Record actual reported values for controlled resets and manual cuts; compare with known procedures without inferring exact cause or duration. Recovery must work independently of metadata.

## Evidence and results

2026-12-11: 3A reported raw reset cause 5, interpretation unconfirmed. Host and 3C.1a diagnostic codec round trips passed. 3E recovery required no boot record. No physical type-2 append, durable boot counter or controlled reset correlation established. [Evidence](../../evidence/experiment-3c1a/device-compatibility.txt).

## Conditions for reconsideration

Long-duration scheduling or attempt-level accounting requires durable boot identity.

## Production engineering parallels

Operational telemetry, incident correlation and observability limits.

## Constraint Curriculum notes

Explain why diagnostic metadata is not proof of what happened during an outage. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Sequences 4 and 5 are type 2 with null reset cause and no timestamp. Synthetic workload metadata is external. No reset-cause correlation or persistent boot counter established, and these records must not be interpreted as boot events. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
