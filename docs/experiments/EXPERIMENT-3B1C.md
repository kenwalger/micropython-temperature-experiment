# Experiment 3B.1c — Fault injection

> **Completed — historical procedure.** 32 journal tests reported passing; 20 deterministic fault scenarios. [Recorded evidence](../../evidence/experiment-3b/host-test-results-3b1c.txt). The instructions below preserve the original execution gates and pre-run status; they are not current authorization. Do not rerun writers or overwrite existing captures.

Host only. Requires the previously installed 3B.1a and 3B.1b packages. No existing files are replaced. No hardware access. Run from repository root after checking filename collisions:

```powershell
py -m unittest discover -s tests -p "test_journal_*.py" -v
```

Expected: 32 tests, OK, including four new test methods with 20 fault scenarios (9 append interruptions, 3 unsafe slot fixtures, 2 read failure modes, 6 initialization interruptions). Stop on failure. Capture output as evidence; the included evidence/experiment-3b/host-test-results-3b1c.txt is the development environment run, not Windows evidence.

Each append interruption starts with a synthetic diagnostic record already committed. The fault adapter raises an OSError before or after persisting a specified prefix, or fails a selected read. A new backend is constructed from the resulting byte snapshot. Recovery is checked twice, then a new append is tested. Pending slots are preserved; only committed sequence numbers advance. Corruption fixtures bypass normal writes deliberately. Read failures and short reads block append. Interrupted initialization blocks recovery unless the ready marker and complete descriptor persisted; a failure before any bytes change leaves the initial region blank. No automatic initialization retry is exercised.

The fault model assumes exact prefix persistence and deterministic read failures, not electrical behavior, arbitrary torn bits, or actual processor resets. All data are synthetic diagnostic fixtures. No physical FRAM access, no MicroPython runtime verification, no exhaustive fault coverage. The test for a failed final read targets the fourth 64-byte read of the target slot (scan, target check, pending validation, final validation). The implementation modules are unchanged. Physical initialization remains gated on review and device-specific checks.
