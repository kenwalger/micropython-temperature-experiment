# ADR-0008: Record integrity validation

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Host integrity checks, physical records and full-image reconciliation verified\
**Scope:** Post 3  
**Related ADRs:** 0003, 0004, 0007  
**Related experiments:** 3B, 3D, 3E, 3F

## Context and constraints

Post 2 demonstrated why exact stored bytes matter. CRC32 is accidental-error detection, not authentication.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Payload-only CRC: simpler but leaves metadata unprotected. Stronger hash: greater collision resistance with additional bytes/compute; unkeyed hash still not authentication.

## Reference decision

CRC32 over raw descriptor ID followed by slot bytes 0–58 including zero padding; exclude CRC and marker. Validate exact stored bytes and strict type-specific schema in specification. OSF true retained without claiming trustworthy time.

## Consequences and limitations

Detects many accidental errors; marker and descriptor have separate checks; cannot prove physical measurement accuracy or all corruption detection.

## Verification criteria

Boundary and malformed schema tests, exact-byte CRC comparisons, isolated header/payload corruption, unsupported version and padding rejection. Verify no mutation on invalid input.

## Evidence and results

2026-12-11: 3A confirmed historical corruption fixture. 3B.1a known reference CRC a1fd0201 and host malformed-record tests passed; 3C.1a exercised codec on MicroPython; 3D/3E validated actual records. No physical corruption injection into the new journal or authentication claim. [Evidence](../../evidence/experiment-3b/reference-record.txt).

## Conditions for reconsideration

Threat model changes, measured overhead or format changes under ADR-0003.

## Production engineering parallels

Data integrity, schema validation and trust boundaries.

## Constraint Curriculum notes

Explain checksum coverage and demonstrate a failure that parsing alone would miss. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-07: Revised proposal following 3A/3B; awaiting review and explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)

## Post 4 evidence amendment — 2026-12-18

Recovered and final device-reported full-image hashes matched host reconstructions from the 3D reference. Encoder and scanner shared with device; no independent algorithm, cryptographic authentication or universal corruption detection established. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
