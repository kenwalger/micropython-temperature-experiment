# Experiment 3C.3 — Acquisition failure handling

> **Completed — historical procedure.** Normal accepted, absent rejected after three attempts, restored accepted; FRAM unchanged. [Recorded evidence](../../evidence/experiment-3c3/verified-preservation/verification.json). The instructions below preserve the original execution gates and pre-run status; they are not current authorization. Do not rerun writers or overwrite existing captures.

Additive package; existing journal codec required. Run from repository root.

1. Host gate: `py -m unittest discover -s tests -p "test_acquisition.py" -v` (11 tests). Also rerun existing journal suite (45 tests). Stop on failure.
2. After review, build a standalone probe using tools/build_acquisition_probe.py and a new output path. It combines the existing codec with acquisition logic and device entry point. No FRAM operations.
3. After bundle review, run normal hardware acquisition, then disconnected sensor and restored sensor tests. Power off before changing wiring. Preserve separate captures. Do not alter RTC registers or battery for this experiment.
4. Verify unchanged FRAM with independent read-only capture against 3C.2 verified image.

Policy: three attempts, 750 ms conversion wait, 250 ms between attempts; expected ROM; reject 85 C on every attempt (application policy and existing codec restriction); reject invalid grid/range, invalid RTC calendar, OSF set or unavailable. RTC status sampled before and after calendar read. Errors returned with stage and reason, not persisted. No journal writes. DS18X20 driver is relied on for scratchpad CRC; actual installed driver behavior and physical conversion completion are not independently proven. Fixed wait is not proof of fresh conversion. Retry count does not guarantee bounded wall time if a peripheral blocks. Watchdog and bus recovery deferred. RTC reported UTC not independently verified. Host tests use simulated sensor and RTC; physical probe not yet run. No physical fault injection or calibration claim.
