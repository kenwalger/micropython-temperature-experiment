# ADR-0003: Record encoding and slot layout

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Benchmark, host framing and physical records verified  
**Scope:** Post 3  
**Related ADRs:** 0002, 0004, 0008  
**Related experiments:** 3B, 3C, 3J

## Context and constraints

Bounded recovery and actual storage costs matter. Existing 159-byte JSON observation is historical evidence, not a maximum size.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Fixed JSON: inspectable but padding and variable payload size. Fixed binary: compact and predictable but explicit schema and tooling needed. Variable-length: efficient packing but harder resynchronization after damage.

## Reference decision

Select fixed binary 18-byte observation payload, 64-byte slots, big endian, 12-byte header, 47-byte payload area including zero padding, CRC at 59–62, marker at 63. See specification for exact schema.

## Consequences and limitations

488 theoretical slots, 2440 minutes at five-minute intervals before pending-slot losses. Reject oversized payload before mutation; no truncation.

## Verification criteria

Measure representative and boundary encodings, total allocation and overhead; test invalid types, length, padding, version and bounds. Document actual results and update specification before 3C.

## Evidence and results

2026-12-11: 3B measured JSON 154–160 B, compact JSON 82–88 B, fixed binary 18 B and variable binary 17–18 B. Fixture 0 median batch-average encode time was 6.946 ms JSON versus 9.157 ms fixed. Fixed yields 488 versus 122 candidate slots; variable saves no slots. Host encoding tests and framing tests passed; 3D verified three physical records. No peak heap or worst-case timing claim. [Evidence](../../evidence/experiment-3b/encoding-analysis.txt).

## Conditions for reconsideration

Measured size, heap, recovery complexity or schema evolution changes the tradeoff.

## Production engineering parallels

Serialization contracts, page layouts and capacity planning.

## Constraint Curriculum notes

Compare actual byte counts and explain why a different format could be appropriate. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)
