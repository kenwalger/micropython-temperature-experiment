# Experiment 3C.1a — RAM-only MicroPython compatibility

> **Completed — historical procedure.** Device COMPAT_PASS; RAM-only bundle, not package import verification. [Recorded evidence](../../evidence/experiment-3c1a/device-compatibility.txt). The instructions below preserve the original execution gates and pre-run status; they are not current authorization. Do not rerun writers or overwrite existing captures.

Extract into repository root after checking collisions. Requires existing 3B.1a/b modules. No replacements. The host builder reads those exact files, removes relative imports and concatenates modules in dependency order. This is a temporary smoke-test bundle, not production packaging. It does not validate package imports on device. No machine import, I2C access, device file installation or physical FRAM writes. mpremote run may soft-reset the processor; ensure no autonomous writer is running and close serial monitors. If uncertain, stop before connecting.

From PowerShell in repo root, generate a fresh local bundle (refuses overwrite):

    py tools/run_journal_compatibility.py --output evidence/experiment-3c1a/compatibility-bundle.py

Then run host smoke test:

    py evidence/experiment-3c1a/compatibility-bundle.py

Require COMPAT_PASS and all 14 PASS lines before device run. On failure stop. Device command for the subsequent gate:

    uvx mpremote connect COM5 run evidence/experiment-3c1a/compatibility-bundle.py | Tee-Object -FilePath evidence/experiment-3c1a/device-compatibility.txt

Require COMPAT_PASS, all 14 checks and MicroPython platform metadata; share complete output including errors. Heap values are snapshots, not peak. No physical initialization or Git operations. Host smoke results included; device execution not performed here. If MicroPython rejects a feature, preserve the traceback and investigate before modifying core modules.

Documentation addendum and two proposed ADRs are included separately; reconcile with existing docs rather than overwrite the lab journal or index.
