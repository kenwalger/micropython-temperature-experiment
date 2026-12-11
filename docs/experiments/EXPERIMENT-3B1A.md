# Experiment 3B.1a — Record and descriptor foundations

> **Completed — historical procedure.** 15 foundation tests reported passing; reference CRC a1fd0201 matched. [Recorded evidence](../../evidence/experiment-3b/reference-record.txt). The instructions below preserve the original execution gates and pre-run status; they are not current authorization. Do not rerun writers or overwrite existing captures.

Implements proposed FRAM journal specification v0.2. No storage adapter, hardware access, initialization, or recovery scan is included. The inspection fixture is synthetic framing of the historical observation, not a new measurement. Its journal ID is a test constant, never a deployment ID.

Extract into the repository root after checking for filename collisions. From the root on Windows, run `py -m unittest discover -s tests -p "test_journal_*.py" -v`. Expect 15 new test methods (additional existing matching tests may increase the count). Stop on failure. The existing Experiment 3B tests are separate and still require confirmation on your host.

The optional host inspector is `py tools/inspect_journal_record.py`. It prints a reference record or accepts `--hex` and `--journal-id`. No files or hardware are written by the inspector.

Known answers: historical payload 07ea0c04142735287eeed10000006300012e; fixture ID 0102030405060708090a0b0c0d0e0f10; descriptor CRC 35636aff; sequence 1 observation CRC a1fd0201. CRC constants independently calculated using CPython zlib with manually assembled byte fields. The marker is outside CRC coverage by design.

Codec validation is adapted from the benchmark with the specified 2000–2199 calendar restriction. CPython tests pass; MicroPython runtime compatibility is not yet verified. UNREADABLE is represented by a missing or short read supplied by the caller; actual I/O error handling and write enforcement belong to later stages. Pending records may expose decoded body diagnostics but are not committed. No physical durability claims follow from these tests.
