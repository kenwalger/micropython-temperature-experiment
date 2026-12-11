# Experiment 3E: Read-only physical recovery

> **Completed — historical procedure.** Two matching scans, 3 committed, 485 empty; no power-loss test. [Recorded evidence](../../evidence/experiment-3e/verified/verification.json). The instructions below preserve the original execution gates and pre-run status; they are not current authorization. Do not rerun writers or overwrite existing captures.

Prerequisite: verified 3D image at evidence/experiment-3d/verified/read.bin. No writes or power interruptions. Run from repository root. Stop after each stage if unexpected output occurs. Preserve failed captures; use new filenames for recaptures.

1. `py -m unittest discover -s tests -p "test_journal_*.py" -v` (54 tests).
2. `py tools/build_fram_recovery.py evidence/experiment-3e/recovery-bundle.py` (exclusive output).
3. `uvx mpremote connect COM5 run evidence/experiment-3e/recovery-bundle.py | Tee-Object -FilePath evidence/experiment-3e/recovery-01.txt`
4. After reviewing first result, repeat the read-only execution with filename recovery-02.txt.
5. `py tools/verify_fram_recovery.py evidence/experiment-3d/verified/read.bin evidence/experiment-3e/recovery-01.txt evidence/experiment-3e/recovery-02.txt evidence/experiment-3e/verified`

Expected: REC_BEGIN, REC_RESULT JSON, REC_END. Both hashes match verified 3D image, 3 valid committed, 485 empty, other counts zero, errors empty, frontier 2, next sequence 4, next slot 3. Host verifier compares complete reports with reference and writes verification.json to a new directory. RECOVERY VERIFICATION PASS closes experiment. Device hash support and actual hardware execution remain untested. Hashes bracket scan; not proof of absence of transient changes. Separate invocations are not physical power-loss tests. Host and device share recovery implementation; reference image was independently verified in 3D.
