# Post 3 experimental test plan

**Status:** 3A–3E complete (Post 3). Post 4 executed the revised 3F/3G.1/3H procedure, not the entire original matrix. The original test design below is retained for context; the [Post 4 plan and results](post04-experimental-plan.md) take precedence for actual execution.

## Execution gates

Review the specification and decision log first. No commands or destructive operations are authorized by this plan alone. Implement and review one experiment at a time. Before any write, complete 3A, verify host backups, confirm allowed addresses, and review the exact script. Freeze format after 3B.1. Keep normal journal and fault-fixture operations separate; never run fault injection against valuable records. Do not rerun Post 2 writers to verify evidence. Stop on unexpected output, I/O error, backup mismatch or reserved-region change.

## Experiments

| ID | Procedure | Acceptance / evidence |
|---|---|---|
| 3A | Read-only I²C scan; RTC verify; export full 32,768-byte FRAM twice to host using bounded reads; compare bytes and SHA-256; separately hash first 1,280 bytes. Record firmware, wiring, host UTC and heap baseline. | Two identical complete images, saved outside device; original Post 2 payload and fixture read-only validation. If different, investigate before writes. |
| 3B | Host-side encode representative observations with JSON and compact binary; compare fixed/variable allocation. Test boundary lengths, invalid types, timestamps, CRC, marker, version, padding, sequence and address limits. | Exact byte accounting; chosen format documented; tests pass; oversized record refused before mutation. |
| 3B.1 | Host-only framing, descriptor and simulated storage tests; exercise all fault boundaries, partial writes, read errors, exact CRC, schema, padding, marker, sequence and address limits. | All tests pass; reserved bytes unchanged; full journal refuses mutation; invalid descriptor blocks append; no hardware access. |
| 3C | Explicitly authorized initialization of new region only; verify descriptor and all empty slots; compare reserved bytes to baseline. | Valid descriptor, 488 empty slots for selected format; unchanged Post 2 region. Interrupted initialization tested on isolated fixture or host model, not by overwriting live journal. |
| 3D | Append three actual observations; independently inspect each and export bytes. | Valid IDs 1–3, original bytes unchanged after each append; compare expected and actual CRC. |
| 3E | Run read-only scan twice; host fixtures for valid, pending, unknown, invalid, unreadable, duplicate, gaps and invalid descriptor. | Same classifications for unchanged bytes; scan reports valid records beyond damage; unsafe states block append. |
| 3F | Inject deterministic software resets at defined boundaries (matrix below). Preserve pre/post images and raw logs. | Prior committed bytes unchanged; expected classification or documented discrepancy; no automatic retry. |
| 3G | Manual power cuts during deliberately announced pauses before and after commit. Disconnect external power; reconnect and run inspector only before any append. | Record actual procedure and timing limits; compare with 3F. No claim of cutting inside an I²C transaction. |
| 3H | After recovery from pending slot and separately after committed-but-unacknowledged reset, append new observation. | Correct next committed sequence; no reuse of occupied slots; stable prior IDs and bytes. |
| 3I | Fill remaining slots with explicitly labeled synthetic test records in an isolated journal session, after exporting prior evidence. Host model first. Attempt one extra append. | FULL; before/after images identical on refused append. Pending slots count against capacity. No live observations mislabeled as measurements. |
| 3J | Measure encoded bytes, slot overhead, heap before/after controlled GC, write/validation/scan latency at several occupancies. | Raw measurements, sample counts, min/median/max, firmware and method; report limitations and actual capacity. |

For 3I use a separately authorized new journal identity and preserve previous full images; do not erase or reuse the active journal without explicit review. Host fixture records can use a separate test namespace; hardware synthetic records must be clearly distinguished in experiment metadata and never mixed with a real observation archive. Final test implementation must specify how this isolation is enforced before execution.

## Completed gates and evidence

| Gate | Outcome | Evidence |
|---|---|---|
| 3A | Two identical full images | [Artifact](../evidence/experiment-3a/verified/verification.json) |
| 3B | Device encoding benchmark; six host tests reported | [Artifact](../evidence/experiment-3b/encoding-analysis.txt) |
| 3B.1 | 15 → 28 → 32 journal tests; 20 fault scenarios | [Artifact](../evidence/experiment-3b/host-test-results-3b1c.txt) |
| 3C.1a | RAM-only MicroPython bundle passed | [Artifact](../evidence/experiment-3c1a/device-compatibility.txt) |
| 3C.1b | Read-only physical adapter matched baseline | [Artifact](../evidence/experiment-3c1b/verified/verification.json) |
| 3C.2 | Authorized initialization; 488 empty slots | [Artifact](../evidence/experiment-3c2/verified-readonly/verification.json) |
| 3C.3 | Normal, absent, restored sensor; FRAM unchanged | [Artifact](../evidence/experiment-3c3/verified-preservation/verification.json) |
| 3D | Three actual observations committed | [Artifact](../evidence/experiment-3d/verified/verification.json) |
| 3E | Two matching read-only scans | [Artifact](../evidence/experiment-3e/verified/verification.json) |

Historical proposal 3F.1: verify RTC board charging circuit and compatible battery chemistry, then independently verify RTC continuity before 3G. This prerequisite was superseded by the approved battery-free scope; compatibility remains unresolved. No battery or power-cut authorization is implied. Sensor characterization and watchdog/bus recovery precede unattended deployment. Original package imports remain unverified; reviewed standalone bundles were used.

## Fault matrix

| Case | Stop point | Expected recovery |
|---|---|---|
| F1 | Before pending marker | Empty slot; no evidence of attempted capture |
| F2 | After pending marker | Pending, invalid/incomplete body |
| F3 | After first body chunk | Pending, incomplete body |
| F4 | After complete body, before validation | Pending; body may validate |
| F5 | After validation, before commit | Pending, valid body |
| F6 | After commit marker, before acknowledgement | Committed-valid if all checks pass |
| F7 | After acknowledgement | Committed-valid |
| F8 | Deliberate payload/header corruption in isolated fixture | Committed-invalid; append blocked |
| F9 | Unknown marker or invalid descriptor in fixture | Unknown / descriptor failure; append blocked |
| F10 | Simulated read error or write error | No false empty classification; stop and rescan |

Use host fixtures for destructive corruption and error injection first. Hardware fault tests consume new slots; never mutate earlier committed observations. Software resets between completed writes do not model all possible torn transactions. Manual cuts should repeat selected F2/F5/F6 boundaries (proposed three repetitions each, subject to capacity and review); capture actual counts, not assumed counts. Exact electrical outage timing is unknown without instrumentation.

## Evidence record template

For each run record: experiment ID and run ID; date/host UTC; code revision or file hashes; hardware and firmware; journal ID; preconditions; expected result; exact command/procedure; raw terminal output; pre/post image hashes; reserved-region comparison; slot classifications and reasons; reset cause as reported; actual outcome; pass/fail/not determinable; deviations and limitations; next decision. Keep raw evidence separate from interpretation. Record any initialization or fixture creation explicitly.

## Measurement protocol

Use `gc.mem_free()` and `gc.mem_alloc()` after consistent GC conditions; distinguish managed heap from total RAM/PSRAM. Use `time.ticks_us()` and `time.ticks_diff()` for elapsed durations; avoid including serial output unless measuring end-to-end latency. Proposed ten repetitions per timing condition; record actual counts and whether writes consume slots. Scan at empty, partially occupied and full states where feasible. Do not reset/erase valuable records merely to obtain benchmarks. Report payload bytes, header, padding, marker, descriptor overhead and remaining slots separately.

## Completion gates

For Post 3, document the bounded evidence for each invariant and explicitly defer interruption, full physical capacity and resource measurements to Post 4; failures documented rather than hidden; reserved-region bytes verified; actual physical and synthetic tests distinguished; no claim of long-term reliability or SD durability. Update lab journal and README, then article and metadata. Only after final repository review and commit should the post-03 tag be created. No Git commands are included here.

## Post 4 closeout — updated 2026-12-18

| Gate | Evidence |
| --- | --- |
| 3F | [Baseline match](../evidence/experiment-3f/baseline-recovery.txt); bounded workload host-tested |
| 3G.1 | [Interrupted workload](../evidence/experiment-3f/power-interruption-01.txt), [recovery](../evidence/experiment-3f/post-interruption-recovery-01.txt); two new diagnostic records retained, next target empty |
| 3G.2 | Battery-backed comparison deferred |
| 3H | [Guarded continuation](../evidence/experiment-3f/continuation-01.txt), [final recovery](../evidence/experiment-3f/final-recovery.txt); one new observation and history preserved |
| 3I / 3J | Physical capacity and additional resource tests deferred |
| Closeout | [Host reconciliation](../evidence/experiment-3f/verified/verification.json); physical suite ended at 87 host tests, plus five new offline evidence-verifier tests |

See [verification report](post04-verification-report.md) for scope and claim boundaries. No confirmed intra-transaction cut or physical pending slot; original F1–F10 hardware coverage is not implied. Post 05 requires a separately reviewed archive contract and test plan before storage transfer or reclamation.
