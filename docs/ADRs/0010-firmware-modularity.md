# ADR-0010: Firmware modularity

**Date:** 2026-12-07  
**Decision status:** Adopted in reference implementation; formal owner acceptance pending  
**Verification status:** Host modules and bundled device execution verified  
**Scope:** Post 3  
**Related ADRs:** 0003, 0005, 0009  
**Related experiments:** 3B–3J

## Context and constraints

Existing standalone Post 1/2 scripts are reproducible historical experiments. MicroPython imports and deployment differ from host Python.

## Decision drivers

Preserve evidence, maintain bounded and reproducible behavior, and avoid claims beyond observed results. Evaluate the specific costs and failure modes below.

## Alternatives considered

Continue standalone scripts: simple execution but duplicated logic. Single monolith: fewer imports but weaker isolation and testability. Shared package: reusable contracts but deployment complexity.

## Reference decision

Preserve existing scripts; introduce journal modules in `firmware/journal/` layout, storage, record, journal, recovery and separate experiment entry points. Keep pure logic host-testable; isolate hardware I/O. Explicit deployment; no automatic boot collector in Post 3.

## Consequences and limitations

Requires device import verification and explicit file deployment; host success is not device success.

## Verification criteria

Host tests for encoding/recovery and bounds; verify package imports and execution on actual firmware before writes; record deployed revision and heap costs.

## Evidence and results

2026-12-11: Implementation resides in firmware/journal/ with separate experiment entry points and builders. 3C.1a passed RAM-only MicroPython compatibility; 3C.1b–3E used reviewed standalone bundles. Original package imports on device remain unverified. Heap snapshots are not peak usage. [Evidence](../../evidence/experiment-3c1a/device-compatibility.txt).

## Conditions for reconsideration

Device import limitations, measured memory overhead or deployment friction.

## Production engineering parallels

Ports and adapters, modular testing and reproducible releases.

## Constraint Curriculum notes

Explain which tests require hardware and which do not. Assess justified alternatives against the same correctness invariants; AI assistance is permitted, but reasoning and evidence are required.

## Decision history

- 2026-12-07: Expanded proposed decision from the Post 3 architectural decision log; awaiting explicit acceptance.

- 2026-12-11: Reconciled with implemented reference and observed evidence; formal owner acceptance remains pending.

## Source documents

- [Architectural decision log](../architectural-decision-log.md)
- [FRAM journal specification](../fram-journal-specification.md)
- [Experimental test plan](../experimental-test-plan.md)
