# Post 3 architecture decision records

Reconciled 2026-12-11. Reference decisions are implemented or partially implemented as described below; formal owner acceptance remains pending. Acceptance is not verification. No destructive operations are authorized.

| ADR | Decision | Verification |
|---|---|---|
| 0001 | [Tiered storage architecture](0001-tiered-storage-architecture.md) | Local staging implemented; archival deferred |
| 0002 | [FRAM memory allocation](0002-fram-memory-allocation.md) | Physical layout verified |
| 0003 | [Record encoding and slot layout](0003-record-encoding-and-slot-layout.md) | Benchmark, host framing and physical records verified |
| 0004 | [Staged record commit](0004-staged-record-commit.md) | Host fault model and normal physical commits verified |
| 0005 | [Scan-based recovery](0005-scan-based-recovery.md) | Host fault fixtures and normal physical scans verified |
| 0006 | [Append-only capacity policy](0006-append-only-capacity-policy.md) | Host capacity refusal; physical frontier verified |
| 0007 | [Persistent observation identity](0007-persistent-observation-identity.md) | Physical identity and normal recovery verified |
| 0008 | [Record integrity validation](0008-record-integrity-validation.md) | Host integrity checks and normal physical records verified |
| 0009 | [Experimental verification](0009-experimental-verification.md) | Applied through 3E; interruption and resource gates deferred |
| 0010 | [Firmware modularity](0010-firmware-modularity.md) | Host modules and bundled device execution verified |
| 0011 | [Boot and reset metadata](0011-boot-and-reset-metadata.md) | Diagnostic codec tested; reset correlation deferred |
| 0012 | [Measurement Fidelity and Uncertainty](0012-measurement-fidelity-and-uncertainty.md) | Lossless representation implemented; characterization deferred |
| 0013 | [Acquisition Failure and Recovery Policy](0013-acquisition-failure-and-recovery-policy.md) | Host acquisition and selected physical failures verified |

## Review and execution gates

3A–3E complete. Post 4 covers 3F–3J, including RTC continuity before physical cuts. Post 5 covers archival custody. Review exact scripts and preserve evidence before any new write. See [test plan](../experimental-test-plan.md).

## Curriculum

Use context and constraints as learner prompts; withhold reference decisions until appropriate. Grade reasoning, correctness, evidence and limitations rather than conformity.

[Reusable ADR template](template.md)
