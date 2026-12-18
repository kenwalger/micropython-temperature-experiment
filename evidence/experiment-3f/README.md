# Post 04 evidence index and run manifest

All original captures and executed bundles remain in this directory, including failed and inconclusive runs. Text captures may be UTF-16 because of Windows PowerShell redirection. Do not normalize or overwrite them. Paths below are relative to this directory unless indicated.

## Shared context

- Operator: Ken; device work on 2026-12-15; COM5 on Windows, `uvx mpremote`.
- Hardware and firmware: ESP32-WROVER, MicroPython 1.29.0 as previously identified; DS18B20 GPIO4, I²C0 GPIO21/22 at 100 kHz, FRAM 0x50, RTC 0x68. RTC battery absent, confirmed by operator; exact electrical rail timing and reset cause not instrumented.
- Journal ID: `8c2ec099120c4d7c881d83b56ad0b7e3`. Post 03 reference: [read.bin](../experiment-3d/verified/read.bin). Exact per-invocation Git revision/dirty state and exit codes were not recorded. Bundles preserved instead; the closeout snapshot identity is in the [verification report](../../docs/post04-verification-report.md).
- Authorization: operator explicitly launched one bounded workload and later one guarded continuation; no automatic initialization, recovery repair or write retry.

## Run 3F — baseline and preparation

| Item | Evidence |
| --- | --- |
| Baseline read-only recovery | [baseline-recovery.txt](baseline-recovery.txt) |
| Actual workload bundle | [workload-bundle.py](workload-bundle.py) (12 diagnostic appends maximum, sequences 4–15 if uninterrupted) |
| Pre-cut host and RTC reads | [rtc-before.txt](rtc-before.txt) |

Read-only baseline used `uvx mpremote connect COM5 run evidence/experiment-3e/recovery-bundle.py`. The expected preimage matched: three committed, 485 empty, next sequence 4 and next slot 3. 76 host tests passed as reported. Clock had OSF already set with invalid calendar. Verdict: baseline and workload preparation PASS; RTC continuity not established.

## Run 3G.1 — battery-free workload interruption

| Item | Evidence |
| --- | --- |
| Interrupted command, attempts and serial disconnect | [power-interruption-01.txt](power-interruption-01.txt) |
| After interruption, read-only | [post-interruption-recovery-01.txt](post-interruption-recovery-01.txt) |
| Post-cut clock inspection | [rtc-after.txt](rtc-after.txt) |

Actual workload command: `uvx mpremote connect COM5 run evidence/experiment-3f/workload-bundle.py`. Capture was bracketed with host UTC prints and stderr merged into the transcript. User removed power and reported approximately 60 seconds disconnected. Recovery reused the 3E bundle; the read-only RTC command captured raw calendar bytes and status/control without correction. Expected persistent change: only complete or incomplete records in the announced new slots; observed changes: two valid type-2 records, no change to attempted slot 5, five valid committed, 483 empty. Before and after recovery hashes matched reconstructed image. Verdict: PASS for retained committed history; intra-transaction timing and attributable RTC time loss NOT DETERMINABLE. No battery comparison performed.

## Acquisition and clock investigation

| Item | Evidence |
| --- | --- |
| Two initial acquisition aborts | [first](acquisition-invalid-clock.txt), [second](acquisition-invalid-clock-02.txt) |
| Failed inline diagnostic | [sensor-crc-diagnostic.txt](sensor-crc-diagnostic.txt) |
| Standalone sensor diagnostic | [script](sensor-crc-diagnostic.py), [run 2](sensor-crc-diagnostic-02.txt), [run 3](sensor-crc-diagnostic-03.txt) |
| Raw scratchpad checks before and after correcting loose wire | [script](sensor-scratchpad-diagnostic.py), [before](sensor-scratchpad-diagnostic.txt), [after](sensor-scratchpad-diagnostic02.txt) |
| Invalid calendar rejected by original acquisition | [acquisition-invalid-clock-03.txt](acquisition-invalid-clock-03.txt) |
| Corrected acquisition bundle and rejection | [script](acquisition-bundle.py), [output](acquisition-corrected-invalid-clock.txt) |
| Explicit host-sourced clock restoration | [bundle](rtc-restore-bundle.py), [output](rtc-restore.txt) |
| Separate clock verification and read-only acquisition | [rtc-restored-verification.txt](rtc-restored-verification.txt), [acquisition-restored-clock.txt](acquisition-restored-clock.txt) |

Commands: `uvx mpremote connect COM5 run` followed by the indicated diagnostic, acquisition or RTC restoration bundle path (original acquisition used `evidence/experiment-3c3/acquisition-bundle.py`; independent RTC verification used `firmware/rtc_verify.py`). The historical clock restore bundle contains the then-current time: **do not rerun it**. See the [lab journal](../../docs/post04-lab-journal.md) for ordering, measurements, and correction. Verdict: diagnostic failures preserved; restored communication and calendar rejection demonstrated; clock usable after explicit setting. Generic driver CRC retry tested on host, not re-injected on device.

## Run 3H — guarded continuation

| Item | Evidence |
| --- | --- |
| Pre-continuation recovery | [pre-continuation-recovery.txt](pre-continuation-recovery.txt) |
| Executed guarded continuation | [continuation-bundle.py](continuation-bundle.py) |
| Acquisition, attempt and commit confirmation | [continuation-01.txt](continuation-01.txt) |
| Independent final scan | [final-recovery.txt](final-recovery.txt) |

Actual command: `uvx mpremote connect COM5 run evidence/experiment-3f/continuation-bundle.py`, bracketed by host UTC 16:27:51.5132309Z and 16:28:21.7597658Z. Expected change limited to slot 5; observed sequence 6 committed after one accepted acquisition and full-image verification. Final scan matched the reconstructed final image, six valid committed (four observations, two diagnostics), 482 empty; next sequence 7 / slot 6. Host suite reported 87 passing tests. Verdict: PASS for reviewed single continuation, not unattended recovery.

## Derived closeout outputs

- [Verification JSON](verified/verification.json): generated December 18 by the host-only `tools/verify_post04.py`; includes the input capture hashes used in verification. This is not a new physical capture.
- [Verification report](../../docs/post04-verification-report.md): findings and limitations.
- [Original evidence SHA-256 inventory](original-evidence-sha256.json): hashes of all 26 original files in this directory, computed from the supplied archive at closeout. These are preservation checks, not acquisition-time signatures.
