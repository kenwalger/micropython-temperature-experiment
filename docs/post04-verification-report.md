# Post 04 verification report — What Survives When the Power Goes Out?

**Experiment date:** December 15, 2026\
**Closeout review:** December 18, 2026\
**Source snapshot:** repository archive with local and origin/main refs at `d9538041bc8dd85cc1d832a7a8c5379912872c2d`. This identifies the archived source snapshot, not the exact Git revision at each device invocation.\
**Status:** Bounded, supervised experimental objectives met. Specific electrical write-boundary coverage, backup-clock continuity and unattended operation remain unestablished.

## Evidence chain

The known complete [Post 03 FRAM image](../evidence/experiment-3d/verified/read.bin) is 32,768 bytes. It is the reconstruction starting point, not a fresh read. The Post 04 device emitted full-image SHA-256 fingerprints and complete recovery summaries before and after each scan. The offline verifier reconstructs the expected post-interruption and final images in RAM, using the reference record encoder, then reconciles the complete summaries and hashes.

| Measured boundary | Committed | Empty | Next sequence / slot | SHA-256 |
| --- | ---: | ---: | --- | --- |
| [Baseline](../evidence/experiment-3f/baseline-recovery.txt) | 3 | 485 | 4 / 3 | `d8898ad916ef16f83f74943ef342aaea5a7f8074bfa149d731be3026eed0325e` |
| [After cut](../evidence/experiment-3f/post-interruption-recovery-01.txt) | 5 | 483 | 6 / 5 | `18b7f7fe818c1aebfe573c657925fc151e2708a8f450501cde9509bf31e6cde8` |
| [Before continuation](../evidence/experiment-3f/pre-continuation-recovery.txt) | 5 | 483 | 6 / 5 | same as after cut |
| [Final recovery](../evidence/experiment-3f/final-recovery.txt) | 6 | 482 | 7 / 6 | `a5f018f1af6e115009c19b34b4720a97eaacded8394ca4472d221102fa7a6bee` |

All four reports use journal ID `8c2ec099120c4d7c881d83b56ad0b7e3`, zero recovery errors, zero pending/invalid/unknown/unreadable slots, and matching before/after fingerprints. The expected changes are limited to slots 3–4 (`0x06C0–0x073F`) during the workload and slot 5 (`0x0740–0x077F`) during continuation. Full-image fingerprint agreement supports preservation of the protected region, descriptor, original slots and unused suffix at observed boundaries. No new complete physical byte export was made in this closeout; the full-image comparison uses device-reported hashes and host reconstruction, with shared codec and scanner logic. It does not establish electrical atomicity or independent correctness of the shared implementations.

## Result and claim matrix

| Question | Disposition | Reason |
| --- | --- | --- |
| Did previously committed bytes survive? | PASS | Expected reconstructed image matches recovered device fingerprints. |
| Was the workload interrupted? | PASS | Operator removed USB during bounded appends; two commits acknowledged, sixth attempt announced, serial connection lost. Reported disconnected duration approximately 60 s. |
| Was a physical write transaction cut mid-transfer? | NOT DETERMINABLE | Slot 5 remained all FF; no partial record or precise electrical timing. |
| Did RTC retain trustworthy UTC across this interruption? | NOT DETERMINABLE | Before and after readings already had OSF set and invalid 12-hour register. No valid pre-cut time reference; no quantitative time-loss claim. |
| Were invalid observations prevented? | PASS for exercised cases | Original CRC exceptions initially aborted; calendar rejection after repair and after corrected bundle. Bounded rejection for the observed generic CRC exception demonstrated in host tests, not by deliberately recreating the physical fault. |
| Did communication recover? | PASS for observed readings | Three identical valid scratchpads after loose wire corrected, then normal acquisition following RTC restoration. Not a calibration or long-term reliability test. |
| Did continuation preserve history? | PASS | Accepted new observation at sequence 6, slot 5; final fingerprint matched expected image. |
| RTC battery-backed comparison | DEFERRED | Existing board/cell compatibility unresolved; holder empty during run. |
| Physical pending/damaged-slot recovery; forced boundary matrix | NOT EVALUATED in this run | Host fault fixtures cover modeled boundaries; no physical pending slot observed. |
| Physical full-capacity test and resource characterization | DEFERRED | No filling, erasing or additional benchmarking of live journal for this installment. |
| Automatic boot recovery, watchdog, bus recovery, scheduled gap accounting, archive custody | NOT IMPLEMENTED / NOT EVALUATED | Supervised experiment, not a deployed unattended logger. |

## Reproduction without hardware

From the repository root:

```powershell
py -m unittest discover -s tests -v
py tools/verify_post04.py
```

Before closeout the repository's 87 tests passed on the operator's machine and again from this snapshot. Five offline verification tests were added (positive evidence plus rejection of altered baseline, truncated recovery, changed payload and invented workload event). All 92 tests passed in the closeout workspace. The operator should rerun locally before committing. The emitted [verification JSON](../evidence/experiment-3f/verified/verification.json) contains the reconciled reports and input hashes; it is a new host-derived artifact, not a device transcript. The verifier never writes to a device or modifies its input files.

## Release boundary

Post 04 closes the supervised workload interruption and guarded continuation campaign; it does not close all originally proposed interruption and resource tests. See the [lab journal](post04-lab-journal.md), [run evidence index and manifest](../evidence/experiment-3f/README.md) and [revised experimental plan](post04-experimental-plan.md). Preserve the captured logs even when execution failed. Release tag `post-04` should identify the reviewed documentation/evidence commit, not a subsequent Post 05 change.
