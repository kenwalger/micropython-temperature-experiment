# Wine Storage Telemetry: MicroPython Lab Journal

**Status:** Post 2 experiments complete — FRAM completed-write retention and controlled corruption detection verified  
**Recorded through:** 2026-12-04 (RTC and host UTC timestamps, identified in the entries)  
**Platform:** ESP32-WROVER, MicroPython v1.29.0, Windows PowerShell, `mpremote` on COM5

> **Purpose.** This is an evidence-oriented account of the experiments performed so far, not a claim that the system is production-ready. It separates observations, interpretations, and limitations. The longer-term goal is a 30–60-day wine-storage telemetry experiment, including intentional interruptions and eventual off-device collection.

*Sections 1–16 preserve the November 18 lab record; sections 17–22 document the December 4 FRAM experiments.*

## 1. Why this experiment exists

A temperature graph is useful, but it does not explain missing data. The learning objective is to distinguish what a device measured, what it successfully stored, what it could not establish, and how it resumed after an interruption. This first phase uses the ESP32's internal MicroPython filesystem; microSD and a separate receiver are future phases.

## 2. Hardware and working environment

| Component | Configuration / observed fact |
| --- | --- |
| Controller | Geekworm KE32-WROVER-C20 / ESP32-WROVER, CH340 USB serial |
| Firmware | MicroPython v1.29.0, `ESP32_GENERIC-SPIRAM` |
| Storage | Approx. 4 MB flash, with approximately 2,072,576 filesystem bytes free during early journal tests |
| Memory | Approximately 4 MB PSRAM reported in bring-up |
| Temperature sensor | Waterproof DS18B20; OneWire ROM `287eeed100000063` |
| DS18B20 wiring | Black → GND; red → 3V3; yellow/data → GPIO4, via adapter with pull-up |
| RTC | DS3231: 3V3/GND, SDA GPIO21, SCL GPIO22; I²C bus 0 at 100 kHz |
| I²C discovery | `0x68` RTC; `0x57` likely onboard AT24C32 EEPROM |
| Host | Windows PowerShell, Python launcher `py`, `mpremote`, serial `COM5` |
| Working directory | `~\micro_python_experiment`; scripts in `firmware/` |

**Battery caution:** Some inexpensive DS3231 modules include a charging circuit that is inappropriate for an ordinary non-rechargeable CR2032. Battery choice and board circuitry must be assessed before installing a backup cell.

Typical command:

```powershell
py -m mpremote connect COM5 run firmware/observation_test.py
```

Other commands used:

```powershell
py -m mpremote connect COM5 fs ls
py -m mpremote connect COM5 fs cat :observations.jsonl
py -m mpremote connect COM5 fs cp :observations.jsonl observations-baseline.jsonl
py -m mpremote connect COM5 reset
```

If a serial terminal is holding COM5, close it before using `mpremote` (for Miniterm, Ctrl+]). Scripts are run explicitly; an automatic `main.py` startup has intentionally not been introduced.

## 3. Temperature-sensor bring-up

The `onewire` and `ds18x20` modules discovered the DS18B20 ROM `287eeed100000063`. Early experiments produced plausible values across different thermal conditions:

| Test context | Reported temperature |
| --- | ---: |
| Ambient | 17.25°C |
| Probe warmed | 23.5°C |
| Ice bath, after equilibration | −0.375°C |

The ice-bath result is compatible with the DS18B20's nominal accuracy envelope, but **does not establish calibration**. A waterproof probe, contact conditions, thermal equilibrium, and reference temperature all matter.

For reproducibility, the earlier exploratory checks were subsequently converted into standalone scripts, including `sensor_discover.py` and `sensor_response.py`. The scripts allow experiments to be rerun; they do not retroactively produce logs of the original tests.

## 4. RTC discovery, initialization, and time semantics

Read-only inspection of the DS3231 initially found its oscillator-stop flag (**OSF**) set. The initial time-register contents were not a trustworthy clock reading. A host-assisted synchronization procedure transferred a UTC value from Windows to the ESP32, wrote the RTC, verified that the seconds advanced, and cleared OSF only after that check.

Representative output:

```text
OSF before: True
RTC after setting: (2026, 11, 18, 19, 43, 20)
RTC after 2 seconds: (2026, 11, 18, 19, 43, 22)
OSF after: False
RTC initialization complete
```

A subsequent read-only verification reported:

```text
RTC UTC: 2026-11-18T19:44:30Z
Oscillator-stop flag: False
Clock status: NO STOP FLAG
```

**Interpretation:** `rtc_osf: false` means no oscillator-stop condition was flagged since the flag was cleared. It is **not** independent proof that the RTC is synchronized to exact UTC. Manual host-to-device transfer also introduces synchronization uncertainty.

## 5. First combined observation

The initial combined script read the sensor and RTC and emitted a structured observation:

```json
{"read_at_utc": "2026-11-18T19:45:29Z", "timestamp_basis": "rtc_after_conversion", "rtc_osf": false, "clock_status": "no_stop_flag", "sensor_rom": "287eeed100000063", "temperature_c": 19.5}
```

The `timestamp_basis` field is deliberate: the RTC is read **after** the DS18B20 conversion. The timestamp should not be represented as the precise instant at which the physical temperature was sampled.

## 6. First persistent journal and a checksum bug

The first journal prototype used newline-delimited JSON (`observations.jsonl`) and a CRC32 checksum. It initially failed its own readback check:

```text
ValueError: Journal checksum mismatch
```

The record had been written, but its checksum was computed over one JSON serialization order while validation reconstructed the object and serialized it again. The inspected record reported:

```text
Stored CRC: 66027344
Recalculated CRC: bca2dfd5
Match: False
Reserialized payload: {"seq": 1, "temperature_c": 19.5625, "read_at_utc": "2026-11-18T19:48:51Z", "sensor_rom": "287eeed100000063", "rtc_osf": false}
```

The evidence strongly implicated **serialization-dependent checksumming**, rather than flash corruption. JSON object key ordering is not a safe byte-level checksum contract.

### Revised record format

The revised journal checksums the exact `payload_json` string stored inside its envelope, instead of reconstructing and reserializing the object for verification:

```json
{"version": 1, "payload_json": "{\"seq\": 4, ...}", "crc32": "4b752e08"}
```

The original failed-format journal was preserved as `observations-v0.jsonl`. The new format's CRC32 detects accidental changes under its serialization contract; it is **not** a cryptographic signature or proof of authenticity.

## 7. Milestone 4: Controlled-reset persistence

Two runs of `journal_test.py` succeeded:

```text
Appended sequence: 1
Journal records: 1
Observation: {"rtc_osf": false, "sensor_rom": "287eeed100000063", "seq": 1, "temperature_c": 19.75, "read_at_utc": "2026-11-18T19:53:26Z"}
Free filesystem bytes: 2072576

Appended sequence: 2
Journal records: 2
Observation: {"rtc_osf": false, "sensor_rom": "287eeed100000063", "seq": 2, "temperature_c": 19.75, "read_at_utc": "2026-11-18T19:53:33Z"}
Free filesystem bytes: 2072576
```

After `py -m mpremote connect COM5 reset`, both lines remained readable, and the next run appended sequence **3**:

```text
Appended sequence: 3
Journal records: 3
Observation: {"rtc_osf": false, "sensor_rom": "287eeed100000063", "seq": 3, "temperature_c": 19.8125, "read_at_utc": "2026-11-18T19:54:43Z"}
```

**Proven:** valid journal entries persisted across a controlled software reset, and the script recovered the next sequence number from storage. **Not proven:** power-loss durability during an in-progress append.

## 8. Milestone 5: Synthetic interrupted-write detection

A dedicated test file, `observations-recovery-test.jsonl`, was created so that the actual `observations.jsonl` would remain unchanged. A deliberately truncated fourth line was appended. The inspector reported:

```text
INVALID line 4: line missing terminating newline
VALID prefix records: 3
Last valid sequence: 3
Append allowed: NO
```

The invalid tail begins:

```text
{"version":1,"payload_json":"{\"seq\":4
```

The bytes suggest an attempted fourth record, but do not establish a complete committed observation or even that a real measurement occurred. The reader recovered the **validated prefix**, refused to append, and left the damaged file intact. A newline-terminated invalid record in the middle of a file would require a different policy from an incomplete final tail.

## 9. Milestone 6: Prepare a successor generation

`journal_recover.py` independently inspected the damaged test file and created a new empty journal and a recovery manifest:

```text
Valid prefix records: 3
Last valid sequence: 3
Damaged final line: 4
Invalid tail bytes: 39
Original preserved: observations-recovery-test.jsonl
New empty generation: observations-0002.jsonl
Next sequence reserved: 4
Manifest: recovery-0002.json
Status: PREPARED; no production writer has been switched
```

The actual manifest:

```json
{"source_journal": "observations-recovery-test.jsonl", "new_journal": "observations-0002.jsonl", "invalid_tail_bytes": 39, "validated_prefix_records": 3, "source_preserved": true, "status": "recovery_prepared_not_committed", "last_valid_sequence": 3, "format_version": 1, "next_sequence": 4, "reason": "unterminated_invalid_final_line"}
```

**Design decision:** preserve the original damaged generation rather than truncating it in place. The new generation starts empty, and sequence 4 is eligible to be used for a **new** observation, not treated as the missing observation's recovery.

## 10. Milestone 7: Explicit activation

`journal_activate.py` checked the recovery evidence and created `active-generation.json`:

```text
Valid prefix records: 3
Last valid sequence: 3
Damaged final line: 4
Invalid tail bytes: 39
Source CRC32 at activation: 71ab59f5
Manifest CRC32 at activation: a0b15f7b
Active journal: observations-0002.jsonl
Next sequence: 4
Pointer: active-generation.json
Status: ACTIVATED FOR TEST; no observation appended
NOTE: Source CRC32 was first captured at activation, not preparation
```

Pointer contents:

```json
{"recovery_manifest": "recovery-0002.json", "manifest_crc32_at_activation": "a0b15f7b", "next_sequence": 4, "format_version": 1, "status": "activated_for_test", "source_crc32_at_activation": "71ab59f5", "source_journal": "observations-recovery-test.jsonl", "active_journal": "observations-0002.jsonl"}
```

The checksum timing matters. The activation-time source CRC can detect later changes, but **cannot retrospectively prove** that the source was unchanged between preparation and activation. Creation of the pointer and other files has not been shown to be crash-atomic or power-loss durable.

## 11. Milestone 8: Resume observations in generation 2

`journal_observe.py` read the active pointer and evidence, validated the active journal, measured temperature, and appended records with CRC32-protected payloads. Two runs followed by a controlled reset and a third run produced:

| Sequence | RTC timestamp (UTC) | Temperature | Context |
| ---: | --- | ---: | --- |
| 4 | 2026-11-18T20:28:26Z | 20.5625°C | First append to generation 2 |
| 5 | 2026-11-18T20:28:47Z | 16.4375°C | Second append |
| 6 | 2026-11-18T20:30:04Z | 0.3125°C | Append after `mpremote ... reset` |

Observed outputs:

```text
Appended sequence: 4
Active journal: observations-0002.jsonl
Journal records: 1
Observation: {"seq": 4, "read_at_utc": "2026-11-18T20:28:26Z", "sensor_rom": "287eeed100000063", "temperature_c": 20.5625, "timestamp_basis": "rtc_after_conversion", "rtc_osf": false}
Source and recovery evidence: unchanged by this script

Appended sequence: 5
Active journal: observations-0002.jsonl
Journal records: 2
Observation: {"seq": 5, "read_at_utc": "2026-11-18T20:28:47Z", "sensor_rom": "287eeed100000063", "temperature_c": 16.4375, "timestamp_basis": "rtc_after_conversion", "rtc_osf": false}
Source and recovery evidence: unchanged by this script

Appended sequence: 6
Active journal: observations-0002.jsonl
Journal records: 3
Observation: {"seq": 6, "read_at_utc": "2026-11-18T20:30:04Z", "sensor_rom": "287eeed100000063", "temperature_c": 0.3125, "timestamp_basis": "rtc_after_conversion", "rtc_osf": false}
Source and recovery evidence: unchanged by this script
```

The final `fs cat :observations-0002.jsonl` displayed three complete v1 envelopes, with CRC32 values `4b752e08`, `406d2cd6`, and `5a42059a` for sequences 4, 5, and 6 respectively.

**Proven:** the activated generation can accept real sensor observations with uninterrupted sequence numbering, and the writer can resume after a controlled reset. The temperature values vary markedly, but the precise environmental conditions of those three readings were not recorded and should not be inferred.

## 12. Storage and evidence model at this point

```text
observations-v0.jsonl               Original failed checksum-format artifact
observations.jsonl                  Three-record original valid journal
observations-recovery-test.jsonl    Copy with valid prefix + truncated fourth line
recovery-0002.json                 Prepared recovery metadata
active-generation.json             Activated generation pointer
observations-0002.jsonl            New valid records: sequences 4, 5, 6
```

The synthetic damaged source is **not** the original production journal. The exercise establishes the recovery workflow under test conditions, not an actual power-failure history. The pointer's initial `next_sequence` is a starting boundary; subsequent sequence state must come from the validated active journal rather than blindly incrementing a pointer value.

## 13. MicroPython learning note: docstrings and type hints

MicroPython accepts ordinary Python function docstrings in source:

```python
def read_temperature():
    """Return a DS18B20 reading in degrees Celsius."""
    ...
```

However, MicroPython builds may omit docstrings from compiled bytecode, so runtime access through `__doc__` should not be assumed.

Some annotation syntax is supported, depending on MicroPython version and build, but the full CPython `typing` ecosystem and recent Python annotation features should not be assumed. Annotations are not runtime validation. For this lab, prefer readable docstrings that describe hardware and storage contracts, and test any proposed type-hint syntax on the actual firmware before standardizing it.

## 14. What we know versus what remains open

| Claim | Evidence status |
| --- | --- |
| DS18B20 responds and returns plausible changing temperatures | Demonstrated |
| DS3231 can advance after initialization; OSF can be cleared and checked | Demonstrated |
| RTC absolute accuracy / synchronization precision | Not independently established |
| CRC32 detects modified bytes under the v1 payload-string contract | Demonstrated through journal validation; not cryptographic authenticity |
| Journal survives controlled software reset | Demonstrated |
| Incomplete final record can be detected and preserved | Demonstrated synthetically |
| New generation can be prepared and explicitly activated | Demonstrated in controlled test |
| New generation can append sequences 4–6 across a reset | Demonstrated |
| Filesystem append is atomic under sudden power removal | Not demonstrated |
| Activation is crash-atomic and durable | Not demonstrated |
| Every physical measurement is represented in the journal | Not demonstrated |
| Automatic unattended recovery after an outage | Not implemented / not demonstrated |
| Long-running flash endurance and bounded journal growth | Not tested |

## 15. Recommended next experiments

1. **Capture boot metadata:** log a per-boot identifier and reset cause, while carefully separating reset-cause reporting from a proven explanation of the outage.
2. **Define crash-consistency behavior:** model interruption points during append, pointer activation, and manifest creation. Decide how to resume without rewriting or erasing evidence.
3. **Test real power interruptions safely:** distinguish loss before measurement, after measurement but before append, during append, and after verified append. Capture host-side logs and independent time references where practical.
4. **Bound storage use:** estimate record size and write cadence for a 30–60-day run; introduce journal rotation, capacity checks, and flash-wear considerations.
5. **Compare media and receivers:** evaluate microSD as a separate storage layer, then integrate the Raspberry Pi receiver and explicitly track missing, delayed, or recovered transmissions.
6. **Improve test reproducibility:** add environmental context for probe changes, repeatable scripts, expected outcomes, and dated run logs.

## 16. Lessons learned so far

- A checksum needs a **byte-level serialization contract**, not merely a logically equivalent JSON object.
- A successful readback is evidence that bytes can be read now; it is not a guarantee against sudden power loss.
- A missing or incomplete record is not evidence that the underlying physical observation occurred.
- Recovering a valid prefix and restoring service are different operations. Keeping them separate makes both easier to audit.
- A false RTC oscillator-stop flag is useful status evidence, but not a substitute for a time-synchronization proof.
- Test files and production files should remain separate, especially when deliberately injecting corruption.
- The most valuable output of this lab is not only a temperature series; it is an account of what the system can and cannot substantiate.

---

*This notebook reflects the commands and results shared during the MicroPython bring-up through sequence 6. It is a working lab record and should be updated as new experiments produce evidence.*

## 17. December 4, 2026 — FRAM bring-up (Post 2)

The next storage investigation introduced a CHICIRIS breakout marked MB85RC256V, 32 KB I2C, default address `0x50`, and VCC/logic 2.7–5.5 V. The module was connected to the existing 3.3 V supply and shared I²C bus (GPIO21 SDA, GPIO22 SCL, bus 0 at 100 kHz). The DS18B20 remained on GPIO4. The 32 KB capacity is the marked device specification, not a measured capacity test.

The following commands were executed on Windows PowerShell using `uvx mpremote` on COM5. Close other serial clients before connecting. The scripts are standalone experiments, not an unattended application.

```powershell
uvx mpremote connect COM5 run firmware/fram_discover.py
```

Observed:

```text
I2C devices found: 3
0x50 FRAM
0x57 RTC module EEPROM
0x68 DS3231 RTC

FRAM address responding: True
```

The scan establishes that all three addresses responded; it does not independently identify the silicon or establish reliable communication under all conditions.

## 18. Known-payload write, read, and physical retention

**Write warning:** `fram_write_test.py` overwrites bytes beginning at `0x0000`. Preserve any existing data before running it. The reader does not write FRAM.

```powershell
uvx mpremote connect COM5 run firmware/fram_write_test.py
uvx mpremote connect COM5 run firmware/fram_read_test.py
```

Observed write:

```text
FRAM write completed
Memory address: 0x0
Bytes written: 21
Payload: b'MicroPython FRAM test'
```

Observed independent read:

```text
Memory address: 0x0
Bytes read: 21
Payload: b'MicroPython FRAM test'
Match: True
```

After a reported 60-second physical power interruption, only the reader was executed. The same four output lines were observed, including `Match: True`. The outage boundaries and supply voltage were not instrumented. This establishes retention of the completed write through the tested interruption, not retention during an interrupted write.

A subsequent RTC verification reported:

```text
RTC UTC: 2026-12-04T20:36:35Z
Oscillator-stop flag: False
Clock status: NO STOP FLAG
```

The flag was clear at verification. This does not independently establish absolute clock accuracy or the electrical behavior of the backup supply.

## 19. Structured observation record

The experiment reserved separate regions of the 32 KiB address space:

| Address range (inclusive) | Purpose | Bytes |
| --- | --- | ---: |
| `0x0000–0x00FF` | Known-payload scratch region | 256 |
| `0x0100–0x02FF` | Structured observation | 512 |
| `0x0300–0x04FF` | Controlled corruption fixture | 512 |
| `0x0500–0x7FFF` | Unallocated | 31,488 |

The observation format uses `struct.pack(">HI", len(payload), checksum)`: a two-byte unsigned length and four-byte unsigned CRC32, both big-endian, followed by UTF-8 JSON. The maximum payload is 506 bytes. CRC32 covers the exact payload bytes, not the header. This is a single overwritable slot, not a journal or commit protocol.

**Write warning:** `fram_record_write.py` replaces the historical observation at `0x0100`. Do not rerun it merely to recreate a screenshot. The reader is independent of the RTC and temperature sensor.

```powershell
uvx mpremote connect COM5 run firmware/fram_record_write.py
uvx mpremote connect COM5 run firmware/fram_record_read.py
```

Observed write:

```text
FRAM record write completed
Record address: 0x0100
Header bytes: 6
Payload bytes: 159
Total bytes: 165
CRC32: 5cc90e2a
Observation: {"temperature_c": 18.875, "sensor_rom": "287eeed100000063", "read_at_utc": "2026-12-04T20:39:53Z", "timestamp_basis": "rtc_after_conversion", "rtc_osf": false}
```

Observed independent read:

```text
Record address: 0x0100
Payload bytes: 159
Stored CRC32:     5cc90e2a
Calculated CRC32: 5cc90e2a
CRC match: True
Observation: {"read_at_utc": "2026-12-04T20:39:53Z", "timestamp_basis": "rtc_after_conversion", "rtc_osf": false, "sensor_rom": "287eeed100000063", "temperature_c": 18.875}
Record checksum and JSON validation: PASS
```

The displayed JSON key order differs between write and read. Validation succeeds because the reader checks the retrieved bytes before decoding JSON. This directly addresses the November serialization-dependent checksum bug. The reported header implies bytes `00 9f 5c c9 0e 2a`; the payload occupies `0x0106–0x01A4` inclusive. These addresses and header bytes are derived from the format and output, not an independent memory dump.

## 20. Structured observation retention and retrieval time

After a second physical power-cycle test, the reader again returned the same 159-byte payload length, CRC32, temperature and observation timestamp. A later host-timestamped retrieval provided additional evidence:

```powershell
(Get-Date).ToUniversalTime().ToString("o")
uvx mpremote connect COM5 run firmware/fram_record_read.py
```

Observed:

```text
2026-12-04T20:49:39.9888026Z
Record address: 0x0100
Payload bytes: 159
Stored CRC32:     5cc90e2a
Calculated CRC32: 5cc90e2a
CRC match: True
Observation: {"read_at_utc": "2026-12-04T20:39:53Z", "timestamp_basis": "rtc_after_conversion", "rtc_osf": false, "sensor_rom": "287eeed100000063", "temperature_c": 18.875}
Record checksum and JSON validation: PASS
```

The apparent interval is approximately 9 minutes 47 seconds, comparing independent RTC and host clocks. It is not the outage duration. The host timestamp precedes the retrieval command; it is not a timestamp of completed retrieval. The second outage was not independently timed in the captured output. Historical retrieval does not create a new observation.

## 21. Controlled single-bit corruption

**Write warning:** the corruption script overwrites the reserved fixture at `0x0300`, not the original observation. Confirm the memory allocation before running it. The corrupt reader is expected to raise `ValueError`.

```powershell
uvx mpremote connect COM5 run firmware/fram_record_corrupt.py
uvx mpremote connect COM5 run firmware/fram_record_read_corrupt.py
uvx mpremote connect COM5 run firmware/fram_record_read.py
```

Observed fixture creation:

```text
Source record CRC32: 5cc90e2a
Source record validation: PASS
Fixture address: 0x0300
Modified address: 0x0306
Original byte: 0x7b
Modified byte: 0x7a
Stored checksum unchanged
Corruption fixture created
```

The script copied the original header and payload, then applied XOR `0x01` to the first payload byte. The original opening JSON brace changed from `0x7b` to `0x7a`. The checksum in the fixture header remained unchanged.

Observed fixture rejection (traceback frames omitted):

```text
Record address: 0x0300
Payload bytes: 159
Stored CRC32:     5cc90e2a
Calculated CRC32: 6bf9fca2
CRC match: False
ValueError: FRAM record checksum mismatch
```

Observed final original-record validation:

```text
Record address: 0x0100
Payload bytes: 159
Stored CRC32:     5cc90e2a
Calculated CRC32: 5cc90e2a
CRC match: True
Observation: {"read_at_utc": "2026-12-04T20:39:53Z", "timestamp_basis": "rtc_after_conversion", "rtc_osf": false, "sensor_rom": "287eeed100000063", "temperature_c": 18.875}
Record checksum and JSON validation: PASS
```

The exception was the desired outcome. The checksum rejected the modified payload before JSON parsing. The original record remained readable and passed validation. This is a controlled corruption test, not an observed hardware fault or a simulated torn write with realistic interruption timing.

## 22. Post 2 evidence boundary and next work

| Claim | Evidence status |
| --- | --- |
| Three I²C addresses respond on the shared bus | Demonstrated |
| Known payload can be written and independently retrieved | Demonstrated |
| Completed known-payload write survives reported 60-second interruption | Demonstrated under tested conditions |
| Structured observation can be stored and retrieved with matching CRC32 | Demonstrated |
| Structured observation survives physical power cycling | Demonstrated under tested conditions |
| Specific single-bit corruption is rejected before JSON decoding | Demonstrated |
| Original observation remains valid after separate fixture corruption | Demonstrated |
| Complete observation schema validation | Not implemented by these readers |
| Header integrity, atomic writes, crash-consistent recovery | Not established |
| Long-term retention, endurance, continuous operation | Not tested |
| MQTT delivery, microSD archival, bounded FRAM journal | Not implemented in this installment |

The November generation-based filesystem experiments remain relevant to future recovery work. The next investigation should define interruption points and recovery contracts before testing power removal during a write. Preserve the existing FRAM observation and fixture until their evidence is no longer needed. No automatic recovery, circular buffer, or final storage architecture has been selected.

---

*December 4 entry: experimental scope for Post 2 complete. Publication documentation and repository snapshot are separate from the hardware evidence. The exact outage boundaries, supply voltage, and independent clock synchronization were not measured.*
