# Post 3 verification addendum — 2026-12-09

Append to the existing lab journal and test plan; do not replace prior evidence. User confirmed six encoding tests, fifteen foundation tests, 28 combined operations tests and 32 combined journal tests (including 20 deterministic fault scenarios) passed on Windows. Reference frame matched CRC a1fd0201; lifecycle demonstration passed. Counts overlap: 38 distinct test methods across encoding and journal suites. Raw Windows test logs were not supplied for all runs. Host results do not establish physical durability.

ADR 0002–0008 and 0010: host implementation evidence now available; physical verification pending. ADR 0009: deterministic host fault suite reported passing. ADR 0011: diagnostic codec host-tested; actual reset behavior pending. ADR 0001: archival tier not implemented. All decisions remain proposed pending review; add ADR 0012 and 0013 to index. No changes to binary format.

Next gates: 3C.1a RAM-only MicroPython compatibility smoke test; 3C.1b read-only physical adapter and baseline comparison; 3C.2 separately authorized initialization; 3C.3 acquisition failure handling; 3D–3F as planned; 3F.1 RTC backup verification before physical cuts; 3G–3J as planned. Sensor characterization and watchdog/bus recovery before unattended deployment.

3C.1a acceptance: known payload/frame/CRC, descriptor and diagnostic round trips, 488 empty slots in RAM, append, reconstruct state with pending slot, append without reusing pending slot, protected RAM bytes unchanged, COMPAT_PASS. Bundled source tests runtime operations, not package import behavior. Actual package imports remain a separate gate before physical initialization. No I2C or physical FRAM access.

## 2026-12-11 — superseding progress update

The above is historical planning and status as of December 9. 3C.1a through 3E subsequently passed their bounded gates. The [test plan](experimental-test-plan.md) and [ADR index](ADRs/README.md) now record current status. The original package import gate was not exercised: reviewed standalone bundles were used instead. Initial serial captures in 3C.2 and 3D contained malformed chunks; both were retained and read-only recaptures verified expected images. No writer was repeated to repair capture evidence. The operator reported 71 passing host tests after repository migration. Physical interruption, RTC continuity, continuation, capacity and resource measurements remain Post 4 work.
