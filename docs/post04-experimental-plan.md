# Post 04 — What Survives When the Power Goes Out?

Revision 2 | 2026-12-14 | Historical approved-scope proposal; closeout appended 2026-12-18. The outcome section below supersedes earlier planned statuses.

## Scope and decision

Supersedes revision 1. Use existing ESP32, DS18B20, DS3231 ZS-042 and FRAM. No purchases, soldering or hardware modifications required. Remove the CR2032 with external power disconnected; battery compatibility remains unresolved. The RTC battery does not power FRAM or ESP32. Battery-backed comparison is deferred, not a publication gate. Prior completed-write retention is not evidence of interrupted-write durability.

## Reference baseline

Post-03 journal ID `8c2ec099120c4d7c881d83b56ad0b7e3`; SHA-256 `d8898ad916ef16f83f74943ef342aaea5a7f8074bfa149d731be3026eed0325e`; 32768 bytes; three committed observations, 485 empty slots, frontier 2, next sequence 4, next slot 3. Confirm actual Git revision and read-only physical baseline before any writes. Preserve protected bytes 0x0000–0x04FF, descriptor and all existing occupied slots. No initialization, erasure or automatic retries.

| Stage | Method | Gate |
|---|---|---|
| 3F | Read-only baseline and host-tested bounded workload | Exact baseline match; reviewed bundle and expected byte changes |
| 3G.1 | Manual power removal during repeated diagnostic appends, battery absent | Recover read-only; account for all changed bytes and RTC state |
| 3G.2 | Same workload with documented compatible battery | Deferred; no unsafe cell installation |
| 3H | Inspect acquisition policy, restore RTC if needed, append after review | Existing records preserved; valid time reference and correct identity/frontier |
| 3I | Capacity behavior | Optional; host evidence already exists; no filling or erasing live medium for this purpose |
| 3J | Resource characterization | Optional; measure on available medium without destructive preparation |

## Workload design

Use existing journal append implementation with valid diagnostic records (type 2, subject to codec review), not invented temperature observations. Record the test purpose, run ID and intended sequence range externally in the manifest. Do not change the on-media schema. Proposed maximum 12 appends per run, with a reviewed limit and no wraparound. Use repeated appends rather than deliberately lengthening a single I2C transaction. Record start and acknowledgment events; a missing acknowledgment does not imply missing persistence. If no cut occurs before the limit, record a completed workload, not a successful interruption. Stop on unexpected state or I/O failure. No automatic startup writes.

## Hypotheses and verification

Committed prefix should survive. An interrupted target may remain empty, pending or valid committed depending on persisted bytes. Unknown, unreadable or invalid committed states block continuation. Pending slots remain occupied; sequence advances only for valid committed records. Compare full pre/post images, expected diagnostic frames, unchanged historical bytes and untouched suffix. Preserve raw captures and distinguish serial loss from storage loss. If the cut occurs between appends, do not claim a mid-write interruption. A controlled pause at a commit boundary is an optional follow-up if no pending record is observed; it does not simulate arbitrary electrical interruption.

Capture RTC raw calendar/status and host UTC brackets before and after outage, without clearing OSF or setting time. OSF clear alone does not establish continuity; compare elapsed time and disclose uncertainty. RTC loss is an expected possible outcome, not journal failure. Keep persistence, interruption-boundary evidence, and clock continuity verdicts separate. No battery-backed claim without a tested compatible configuration.

## Execution and publication

Review host tests, bundle hash and baseline before authorizing a bounded write. Disconnect all external power during cut; record actual observed timing, not inferred electrical instant. Restore power and inspect read-only before any write or clock correction. Preserve failed/inconclusive runs; no blind reruns. Use [3F procedure](experiments/EXPERIMENT-3F.md), [hardware findings](experiments/RTC-HARDWARE-INSPECTION.md) and [manifest](templates/experiment-run-manifest.md). Later execution commands require review. Reconcile ADRs, lab journal, README and article after evidence. Tag post-04 only after final review. No arbitrary power-loss guarantee or unattended reliability claim. microSD and MQTT remain out of scope.

## Execution disposition — 2026-12-18

| Gate | Outcome |
| --- | --- |
| 3F | PASS: baseline matched; bounded 12-append workload prepared and host-tested. |
| 3G.1 | PASS for committed-prefix persistence after manual interruption during active workload; electrical transaction boundary NOT DETERMINABLE. Full-image hashes matched expected reconstruction, not a new raw post-cut byte export. |
| 3G.2 | DEFERRED: no compatible battery configuration established; no backup comparison. |
| 3H | PASS for one supervised continuation after correcting loose sensor wiring and restoring RTC. The invalid RTC was present before the cut; attributable time loss cannot be determined. |
| 3I | Host full-journal refusal exists; physical capacity run deferred. |
| 3J | Deferred; no additional rigorous resource measurements. |

See the [verification report](post04-verification-report.md), [lab journal](post04-lab-journal.md) and [run manifest](../evidence/experiment-3f/README.md). The supervised experiment supports publication without falsely claiming completion of the original boundary matrix. Post 5 archival work remains separate; do not reinitialize the verified journal.
