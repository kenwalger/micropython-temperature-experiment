# Experiment 3C.1b — physical adapter verification

> **Completed — historical procedure.** Read-only adapter verified against 3A baseline. [Recorded evidence](../../evidence/experiment-3c1b/verified/verification.json). The instructions below preserve the original execution gates and pre-run status; they are not current authorization. Do not rerun writers or overwrite existing captures.

Read-only device experiment. Existing 3A baseline verifier and binary, and 3B.1 journal modules required. Extract after checking collisions. No Git or physical writes. The optional writable backend is tested only against a fake bus; do not enable it on hardware.

Host gate: `py -m unittest discover -s tests -p "test_journal_*.py" -v` (41 tests expected). Then build: `py tools/run_fram_adapter_probe.py --output evidence/experiment-3c1b/adapter-bundle.py`. Stop and report results before device execution. The builder refuses overwrite. Device capture and baseline comparison will be separate gates. The bundle uses existing layout and Storage source, with relative imports removed; package import compatibility remains unverified on device. I2C reads send an address pointer, not memory payload writes. A matching image establishes observed byte equality, not proof that no transient changes occurred. No initialization authorization is included.
