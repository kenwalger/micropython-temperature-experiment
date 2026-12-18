# Architecture decision records — Posts 3 and 4

Reconciled 2026-12-18. Reference decisions are implemented or partially implemented as described below; formal owner acceptance remains pending. Acceptance is not verification. No destructive operations are authorized.

| ADR | Decision | Verification |
|---|---|---|
| 0001 | [Tiered storage architecture](0001-tiered-storage-architecture.md) | Local staging and supervised recovery verified; archival deferred |
| 0002 | [FRAM memory allocation](0002-fram-memory-allocation.md) | Physical layout verified |
| 0003 | [Record encoding and slot layout](0003-record-encoding-and-slot-layout.md) | Benchmark, host framing and physical records verified |
| 0004 | [Staged record commit](0004-staged-record-commit.md) | Host fault model, physical commits and workload interruption verified; exact cut boundary unknown |
| 0005 | [Scan-based recovery](0005-scan-based-recovery.md) | Host fault fixtures and supervised physical recovery verified |
| 0006 | [Append-only capacity policy](0006-append-only-capacity-policy.md) | Host capacity refusal; physical frontier verified |
| 0007 | [Persistent observation identity](0007-persistent-observation-identity.md) | Physical identity, supervised interruption and continuation verified |
| 0008 | [Record integrity validation](0008-record-integrity-validation.md) | Host integrity checks, physical records and full-image reconciliation verified |
| 0009 | [Experimental verification](0009-experimental-verification.md) | Applied through Post 4 supervised interruption; specific electrical boundaries and resource gates deferred |
| 0010 | [Firmware modularity](0010-firmware-modularity.md) | Host modules and bundled device execution verified |
| 0011 | [Boot and reset metadata](0011-boot-and-reset-metadata.md) | Diagnostic codec and synthetic physical diagnostic records verified; reset correlation deferred |
| 0012 | [Measurement Fidelity and Uncertainty](0012-measurement-fidelity-and-uncertainty.md) | Lossless representation implemented; characterization deferred |
| 0013 | [Acquisition Failure and Recovery Policy](0013-acquisition-failure-and-recovery-policy.md) | Bounded acquisition policy and selected physical failures verified; unattended recovery deferred |

## Review and execution gates

3A–3E complete. Post 4 completed the revised 3F, 3G.1 and supervised 3H campaign; specific transaction-boundary interruptions, battery-backed RTC continuity, physical capacity and resource tests remain deferred. The [Post 4 verification report](../post04-verification-report.md) records the boundaries. Post 5 covers archival custody. Review exact scripts and preserve evidence before any new write. See [test plan](../experimental-test-plan.md).

## Curriculum

Use context and constraints as learner prompts; withhold reference decisions until appropriate. Grade reasoning, correctness, evidence and limitations rather than conformity.

[Reusable ADR template](template.md)
