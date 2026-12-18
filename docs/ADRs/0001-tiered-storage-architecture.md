# ADR-0001: Tiered storage architecture

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Local staging and supervised recovery verified; archival deferred\
**Scope:** Post 3  
**Related ADRs:** 0006, 0007, 0008  
**Related experiments:** 3D, 3G, 3H, 3I

## Context and constraints

Immediate persistence must not depend on SD or network availability. FRAM is bounded at 32 KiB; future archival is outside Post 3.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Internal flash only: fewer components, but filesystem recovery and wear considerations. SD only: greater capacity, but filesystem and card availability become immediate dependencies. Direct network: remote custody sooner, but connectivity failures require buffering.

## Reference decision

FRAM staging followed by microSD archival in Post 5; remote delivery later. Preserve exact committed bytes and stable identities.

## Consequences and limitations

Separates capture from archival availability; introduces finite buffering, transfer reconciliation and future custody checkpoints. No SD durability claim.

## Verification criteria

Demonstrate local append, retention, recovery and full refusal without SD or network. Transfer and reclamation remain unverified until Post 5.

## Evidence and results

2026-12-11: 3D verified three local appends without SD or network; 3E recovered them. Full refusal tested on host only. Transfer and reclamation remain Post 5 work. [Evidence](../../evidence/experiment-3d/verified/verification.json).

## Conditions for reconsideration

Measured buffer pressure or archival requirements change. Evaluate time, count, capacity, hybrid and manual transfer without ranking them prematurely.

## Production engineering parallels

Write-ahead logs, durable queues and storage tiers.

## Constraint Curriculum notes

Choose a tiering strategy for intermittent connectivity and justify where custody changes. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Battery-free workload interruption and guarded continuation preserved local history; no SD or MQTT used. Post 5 custody transfer and safe reclamation remain separate work. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
