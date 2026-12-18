# Wine storage telemetry lab journal — Post 04

**Date of device work:** 2026-12-15\
**Purpose:** Find what survives removal of power during an active append workload, then establish whether it is safe to resume recording.\
**Hardware:** Existing ESP32-WROVER, MicroPython 1.29.0 (ESP32_GENERIC-SPIRAM), DS18B20, DS3231 and 32 KiB FRAM. Same wiring as Post 03. RTC battery absent; no soldering, new modules or changes to storage format.

## 1. Baseline and workload preparation (3F)

The 71-test Post 03 suite was reported passing. Five workload tests brought the count to 76. The bounded workload checks the exact preimage before writing and after every completed append; it may attempt at most 12 diagnostic records. Diagnostic type 2 with null reset cause is explicitly synthetic workload evidence, not an observation or an asserted reset.

The device baseline reproduced the 3D/3E journal identity, three observations and full-image fingerprint. The RTC was already untrusted: status `0x8b` before and after reading, OSF true, control `0x1c`, raw calendar `20104001010100`. The hour byte `0x40` describes 12-hour mode with invalid hour zero. No clock setting or OSF clearing occurred before the cut.

## 2. Manual power interruption (3G.1)

The operator launched the reviewed workload over COM5, removed USB power while it was running and reported about 60 seconds disconnected. Host transcript brackets (15:44:00.8364062–15:44:37.5948516 UTC) describe the command, not the disconnected interval. Sequences 4 and 5 were acknowledged, and the attempt at sequence 6 was announced before the serial error. The read-only recovery scan identified five committed records and 483 all-FF slots, with the attempted slot still empty. No pending slot resulted. The fingerprint matched the expected image with two added diagnostics and no other changes at the measured boundaries. This was not a confirmed cut in the middle of an individual write transaction.

RTC raw calendar following the cut: `21084001010100`, status `0x8b` and control `0x1c`, OSF true. The clock was invalid before and after; the experiment cannot isolate the specific outage's effect on its time. The compatible-battery comparison was deferred.

## 3. Acquisition troubleshooting

The original acquisition bundle twice aborted with a plain `Exception: CRC error` from MicroPython's DS18x20 driver. A host inline diagnostic command also failed due to quoting/syntax; this failure is retained separately from sensor errors. The standalone diagnostic showed intermittent CRC errors, 94.5 °C and later out-of-range values (-115.9375, -99.3125, -102.25 °C). None were accepted as observations. Three raw scratchpads showed unequal stored/calculated CRCs: 00/70, 00/25, 00/b2.

The operator found and corrected a loose wire. The next three scratchpad reads were identical: `f9007f807fff07102a`, CRC 2a/2a, configuration 0x7f, decoded temperature 15.5625 °C. This supports a communication repair, not sensor calibration or proof that every corrupted reading will be detected.

The original bundle then rejected all three attempts at the clock stage with `12 hour range`; these observations were not stored. Acquisition was amended to translate only the observed plain `Exception("CRC error")` raised at the sensor read boundary into a bounded retryable failure. Unexpected exceptions still propagate. Five new host tests brought the suite to 81. The corrected bundle again rejected the invalid calendar after three attempts. The physical CRC fault was not deliberately repeated.

## 4. Clock restoration and continuation (3H)

The host generated a fresh UTC timestamp (16:20:41Z) and passed it to the RTC-setting bundle, avoiding the historical timestamp in `rtc_config.py`. The first read matched the requested date/minute, and after two seconds the calendar advanced to 16:20:43Z. OSF was cleared only after the advance check. A separate read at approximately 16:21:27 host UTC returned 16:21:26Z with no stop flag. This supported a usable time reference at that moment, not precise synchronization or backup continuity.

A read-only acquisition returned 15.4375 °C, timestamp 16:22:05Z, first attempt, OSF false. The pre-continuation scan matched the five-record post-interruption image. Six host tests for the guarded continuation took the suite to 87. The continuation bundle checked the exact expected preimage, scanned the journal, acquired one fresh observation, checked the preimage again, appended once and verified the expected postimage.

The new record was 15.625 °C at 16:28:01Z (RTC read after conversion), sequence 6 / slot 5. No previous record was changed at the measured boundaries. The final read-only recovery returned six committed records, 482 empty slots, next sequence 7 / slot 6, and the expected final hash. The RTC battery remained absent throughout.

## 5. Data management lesson

There are four genuine observations and two synthetic diagnostics in the final journal. The durable sequence orders committed records; it is not an acquisition-attempt counter or a duration measurement. The six-record sequence is continuous even though the environmental time series is not. The four-day interval between the older observations and the new one is not a measured power outage. Neither diagnostic has a timestamp or an asserted reset cause. The system cannot reconstruct a temperature that it never sampled, count missed scheduled observations precisely, or determine the exact outage gap from these records.

Continuation was supervised. A future autonomous collector needs explicit startup, clock qualification, attempted/missed-sample accounting, recovery and archival policies. Preserve the present journal and its identity for Post 05; do not initialize or erase it to obtain a cleaner demonstration.

See the [verification report](post04-verification-report.md) for claim boundaries and the [evidence index](../evidence/experiment-3f/README.md) for commands and raw artifacts.
