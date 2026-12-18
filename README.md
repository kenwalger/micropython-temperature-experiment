# Wine Storage Telemetry

A practical MicroPython experiment using an ESP32 to observe temperature, associate readings with an external clock, and investigate what survives when data is written, interrupted, and recovered.

The motivation is a home wine-storage area. The larger goal is to collect observations over roughly 30–90 days, including deliberate interruptions, and report what the evidence actually supports. This repository is a learning project and an experimental record, **not** a validated monitoring appliance or a guarantee of data durability.

## Current status — Post 4 experimental work complete

The project accompanies **Revisiting MicroPython in the Real World**, a series about the engineering decisions behind trustworthy observations on constrained hardware. The journal is an experimental implementation, not a continuously deployed monitoring service.

| Installment | Focus | Status |
| --- | --- | --- |
| [Post 1](https://github.com/kenwalger/micropython-temperature-experiment/tree/post-01) | Temperature acquisition, clock status, observation semantics | Complete |
| [Post 2](https://github.com/kenwalger/micropython-temperature-experiment/tree/post-02) | Internal flash, FRAM retention and controlled corruption | Complete |
| [Post 3 — Building a Journal Worth Trusting](https://github.com/kenwalger/micropython-temperature-experiment/tree/post-03) | Encoding, staged commits, acquisition validation and recovery | Complete |
| Post 4 — What Survives When the Power Goes Out? | Supervised physical power interruption, recovery and guarded continuation | Experiments complete; publication staged |
| Post 5 — When Remembering Isn't Enough | microSD archival custody, identity and reconciliation | Planned |

## Safety and reproduction

**Start with host-side tests and saved evidence.** The repository contains historical scripts that overwrite FRAM regions, set the RTC, or change device files. Do not execute all scripts in sequence. Preserve existing data before any write experiment. The initialization and append bundles are specific to verified experimental preimages, not general-purpose provisioning tools.

## Hardware and runtime

| Component | Configuration in this experiment |
| --- | --- |
| Controller | Geekworm ESP32-WROVER board |
| Runtime | MicroPython 1.29.0 |
| Temperature probe | Waterproof DS18B20, OneWire data on **GPIO4** |
| Probe power | 3V3 and GND; terminal adapter supplies the OneWire pull-up resistor |
| Real-time clock | DS3231, I²C address `0x68` |
| RTC wiring | SDA on **GPIO21**, SCL on **GPIO22**, plus 3V3 and GND |
| FRAM | MB85RC256V, 32 KiB, I²C address `0x50`, shared GPIO21/22, 3V3 and GND |
| Host connection | USB serial; `COM5` on the tested Windows machine |

GPIO numbers refer to ESP32 GPIO identifiers, **not** physical header-pin positions. Check the wiring and power requirements of your specific modules before connecting them. Some DS3231 breakout boards have charging circuitry that may be unsuitable for non-rechargeable backup coin cells; verify the board design before installing a battery.

## Getting started

Install `mpremote` in a suitable host Python environment, then discover the connected serial port. The Windows workflow below was tested with this hardware.

**Windows PowerShell:**

```powershell
py -m pip install mpremote
py -m mpremote connect list
py -m mpremote connect COM5 run firmware/sensor_discover.py
py -m mpremote connect COM5 run firmware/sensor_response.py
```

**macOS:**

```bash
python3 -m pip install mpremote
python3 -m mpremote connect list
python3 -m mpremote connect /dev/cu.usbserial-XXXX run firmware/sensor_discover.py
```

**Linux:**

```bash
python3 -m pip install mpremote
python3 -m mpremote connect list
python3 -m mpremote connect /dev/ttyUSB0 run firmware/sensor_discover.py
```

The macOS and Linux port names are **examples, not verified ports**. Use the device reported by `connect list`; on Linux, serial permissions may also need configuration. A virtual environment or `uvx` can avoid modifying a system-managed Python installation.

If you use `uv`, the following commands were **verified on Windows** with the ESP32 connected on `COM5`:

```powershell
uvx mpremote connect list
uvx mpremote connect COM5 run firmware/sensor_discover.py
```

The discovery script found one DS18B20 with ROM identifier `287eeed100000063`. The separately tested annotated temperature-reading example returned **17.5 °C** on MicroPython 1.29.0. These are observations from one setup, not guaranteed outputs for other hardware.

`mpremote run` executes a local script on the device; it does not install that script as a boot program. Close any serial monitor using the port before connecting.

## Post 3 — Journal architecture

The 32 KiB FRAM serves as a bounded, append-only staging journal. Historical Post 2 evidence is protected by the new journal storage implementation. Future archival transfer to microSD is not implemented.

| Address range | Bytes | Purpose |
| --- | ---: | --- |
| `0x0000–0x00FF` | 256 | Historical known-payload experiment |
| `0x0100–0x02FF` | 512 | Historical JSON observation |
| `0x0300–0x04FF` | 512 | Historical corruption fixture |
| `0x0500–0x05FF` | 256 | Journal descriptor and persistent identity |
| `0x0600–0x7FFF` | 31,232 | 488 fixed-size, 64-byte record slots |

```mermaid
flowchart TD
    A[DS18B20 conversion] --> B[RTC read and acquisition validation]
    B -->|Rejected| C[Report acquisition failure]
    B -->|Accepted| D[Encode observation]
    D --> E[Recover journal and check target slot]
    E --> F[Write pending marker]
    F --> G[Write and validate record body]
    G --> H[Write committed marker]
    H --> I[Read back and verify]
```

The observation payload uses an 18-byte fixed binary representation: calendar fields, eight-byte sensor ROM, oscillator-stop flag and signed temperature in sixteenths of a degree Celsius. The timestamp basis is defined by the observation schema. Exact sensor output is preserved; numerical resolution is not measurement accuracy.

### Encoding tradeoffs

Four representations were benchmarked on the ESP32 using six fixtures. The following are observed payload sizes and candidate fixed-slot capacities, not universal schema bounds.

| Encoding | Tested payload bytes | Candidate slot bytes | Records |
| --- | ---: | ---: | ---: |
| JSON | 154–160 | 256 | 122 |
| Compact JSON | 82–88 | 128 | 244 |
| Fixed binary | 18 | 64 | 488 |
| Variable binary | 17–18 | 64 | 488 |

Fixed binary reduced the maximum tested payload by 88.75% and quadrupled candidate capacity relative to JSON. It was not uniformly faster: for fixture 0, median batch-average encoding time was approximately 9.16 ms versus 6.95 ms for JSON. Variable binary offered no slot-capacity advantage in these fixtures. At a hypothetical five-minute interval, 488 observation-only slots represent 40 hours and 40 minutes of sampling capacity; diagnostic records consume slots too.

See [benchmark capture](evidence/experiment-3b/encoding-benchmark.txt) and [analysis](evidence/experiment-3b/encoding-analysis.txt).

### Record format and recovery

| Byte offsets (inclusive) | Field |
| --- | --- |
| 0–3 | Magic (`OBS3`) |
| 4 | Format version |
| 5 | Record type |
| 6–9 | Sequence number |
| 10–11 | Payload length |
| 12–58 | Payload and zero padding |
| 59–62 | CRC32 |
| 63 | Commit marker |

CRC32 covers the journal identity and bytes 0–58. The marker is excluded. The descriptor establishes the persistent journal identity. The marker values are `0xFF` (empty candidate), `0x7F` (pending), and `0x3F` (committed candidate). A marker alone does not establish validity.

Recovery scans every slot, classifying it as `EMPTY`, `PENDING`, `COMMITTED_VALID`, `COMMITTED_INVALID`, `UNKNOWN`, or `UNREADABLE`. It validates records and sequence continuity, derives the next sequence and slot, and does not repair or erase evidence. Pending slots remain occupied; unsafe recovery states block appends. A full journal stops rather than overwriting records. Simulated fault tests exercise these policies, but do not establish physical interrupted-write behavior. Post 4 tested a physical interruption during an append workload; the specific electrical transaction boundary remains unestablished.

### Acquisition policy

Each acquisition makes up to three attempts, with a fresh conversion and validation of the expected sensor, temperature representation, calendar and RTC oscillator-stop status. The application rejects ambiguous 85 °C readings and retries; 85 °C can also be a legitimate temperature outside this application's intended use. Rejected acquisitions produce no observation record. The physical absent-sensor experiment demonstrated rejection and subsequent acceptance after reconnection in separate executions. Post 4 observed a generic driver CRC exception and corrected bounded retry handling for that exact failure; the correction was tested on the host. Bus-stall recovery remains unverified.

## Verified experimental results

| Stage | Result and evidence |
| --- | --- |
| 3A — Baseline | [Two identical full FRAM images and historical record checks](evidence/experiment-3a/verified/verification.json) |
| 3B — Design and simulated faults | [Encoding analysis](evidence/experiment-3b/encoding-analysis.txt), [fault procedure](docs/experiments/EXPERIMENT-3B1C.md) |
| 3C.1a — Compatibility | [MicroPython execution on simulated RAM storage](evidence/experiment-3c1a/device-compatibility.txt) |
| 3C.1b — Adapter | [Physical read-only FRAM verification](evidence/experiment-3c1b/verified/verification.json) |
| 3C.2 — Initialization | [Descriptor and 488 empty slots verified](evidence/experiment-3c2/verified-readonly/verification.json) |
| 3C.3 — Acquisition | [Normal](evidence/experiment-3c3/acquisition-normal.txt), [absent sensor](evidence/experiment-3c3/acquisition-sensor-absent.txt), [restored sensor](evidence/experiment-3c3/acquisition-sensor-restored.txt), [FRAM preservation](evidence/experiment-3c3/verified-preservation/verification.json) |
| 3D — Physical append | [Three committed observations; historical regions preserved](evidence/experiment-3d/verified/verification.json) |
| 3E — Recovery | [Two matching physical scans and host reference comparison](evidence/experiment-3e/verified/verification.json) |

On December 11, 2026, three observations of 16.0625 °C were committed with distinct RTC timestamps (17:13:03, 17:13:15 and 17:13:27 UTC). Two separate read-only executions recovered all three records, 485 empty slots, no recovery errors, next sequence 4 and next slot 3. All four device-generated SHA-256 fingerprints matched the verified 3D image:

```text
d8898ad916ef16f83f74943ef342aaea5a7f8074bfa149d731be3026eed0325e
```

The host verifier shares the recovery implementation; it is not an independent recovery algorithm. Matching fingerprints establish equality at the measured boundaries, not the absence of every possible transient change. These executions were not physical power-loss tests.

Two serial captures during the initialization and append experiments contained malformed chunks. Both were retained; read-only recaptures supplied the verified images. A malformed evidence capture was not treated as justification to repeat a physical write.

## Post 4 — Physical interruption and supervised recovery

On December 15, 2026, the operator removed USB power during a bounded append workload with the RTC backup battery absent. Two diagnostic records were committed; the third attempt was announced but its target slot remained empty. The original observation records, journal descriptor and protected regions matched the reconstructed expected image at measured boundaries.

| Boundary | Valid committed | Empty | Next sequence / slot |
| --- | ---: | ---: | --- |
| Baseline | 3 | 485 | 4 / 3 |
| After interruption | 5 | 483 | 6 / 5 |
| After troubleshooting | 5 | 483 | 6 / 5 |
| After guarded continuation | 6 | 482 | 7 / 6 |

The before/after RTC calendar was invalid and OSF already set before the cut, so the actual time loss attributable to that interruption could not be determined. A loose sensor wire was found after CRC errors and implausible readings. Correcting the connection restored valid scratchpads; invalid-calendar acquisition was rejected. The RTC was explicitly restored with current host UTC, then one fresh observation (15.625 °C at 16:28:01 UTC, December 15) was appended safely.

The final image fingerprint matched the host reconstruction:

```text
a5f018f1af6e115009c19b34b4720a97eaacded8394ca4472d221102fa7a6bee
```

There are now four actual observations and two synthetic diagnostic records. Their shared committed sequence is not a measurement-opportunity count. A missing observation is not fabricated, and an uninterrupted sequence does not prove uninterrupted environmental coverage. No intra-transaction cut, battery-backed continuity, autonomous recovery or automatic gap accounting was established.

See the [verification report](docs/post04-verification-report.md), [lab journal](docs/post04-lab-journal.md), [run manifest and raw evidence](evidence/experiment-3f/README.md), and [reconciled report](evidence/experiment-3f/verified/verification.json).

## Explore Posts 3 and 4 without hardware

See the [reconciled ADR index](docs/ADRs/README.md), [journal specification](docs/fram-journal-specification.md) and [test plan](docs/experimental-test-plan.md) for decision and verification boundaries. The operator reported 71 passing host tests after repository migration.

From the repository root, with host Python available, run the host tests:

```powershell
py -m unittest discover -s tests -v
```

Post 4 ended with 87 passing host tests (operator-reported and reproduced against the archived snapshot). Five additional host-only evidence-verification tests bring the closeout suite to 92 passing tests in the review workspace. To reconcile the saved Post 4 evidence without device access, run:

```powershell
py tools/verify_post04.py
```

The journal regression suite had 54 passing tests at 3E; the acquisition suite had 11 passing tests at 3C.3. These counts refer to their respective recorded runs, not a newly executed combined suite. Encoding tests are separate.

Read the [recovery verifier](tools/verify_fram_recovery.py), [reference image](evidence/experiment-3d/verified/read.bin), [first scan](evidence/experiment-3e/recovery-01.txt), [second scan](evidence/experiment-3e/recovery-02.txt) and [verification report](evidence/experiment-3e/verified/verification.json). To reproduce the host comparison, choose a new output directory that does not already exist:

```powershell
py tools/verify_fram_recovery.py evidence/experiment-3d/verified/read.bin evidence/experiment-3e/recovery-01.txt evidence/experiment-3e/recovery-02.txt evidence/recovery-recheck
```

For physical procedures, consult [3C.2 initialization](docs/experiments/EXPERIMENT-3C2.md), [3C.3 acquisition](docs/experiments/EXPERIMENT-3C3.md), [3D append](docs/experiments/EXPERIMENT-3D.md) and [3E recovery](docs/experiments/EXPERIMENT-3E.md). The saved bundles and captures document the actual runs. Do not rerun initialization or append bundles against an existing journal.

## Repository guide

| Location | Contents |
| --- | --- |
| [`firmware/journal/`](firmware/journal/) | Record codec, layout, descriptor, storage, append and recovery |
| [`firmware/experiments/`](firmware/experiments/) | Device probes and encoding benchmark |
| [`firmware/`](firmware/) | Historical sensor, RTC, flash and FRAM scripts |
| [`tests/`](tests/) | Host tests and simulated storage/faults |
| [`tools/`](tools/) | Bundle builders, analyzers and verifiers |
| [`evidence/`](evidence/) | Raw captures, executed bundles and verified artifacts |
| [`docs/`](docs/) | Design documentation, ADRs and experiment procedures |

Experiment procedures are collected in [`docs/experiments/`](docs/experiments/). Run commands from the repository root unless otherwise specified.

> **Historical procedures:** The following write commands document Posts 1 and 2. They can overwrite preserved evidence on the current device. Use only on a deliberately prepared test setup, not the verified Post 3 journal.

## Historical experiments (Posts 1 and 2)

The scripts are small, separate investigations rather than one continuously deployed application.

1. **Discover and read the sensor:** `sensor_discover.py`, `sensor_response.py`, and `temperature_read_test.py` explore OneWire identification, conversion delays, and reading validation.
2. **Inspect and initialize the clock:** `rtc_inspect.py`, `rtc_set.py`, and `rtc_verify.py` explore I²C discovery, calendar-register values, and the DS3231 oscillator-stop flag. **Do not rerun clock-setting scripts casually**; they change the clock state.
3. **Combine an observation:** `observation_test.py` records the temperature, sensor identifier, clock status, and timestamp basis. `rtc_after_conversion` means the RTC was read *after* the temperature conversion, not at the exact physical sampling instant.
4. **Investigate storage and recovery:** The journal and recovery scripts explore serialized JSONL observations, checksums, incomplete lines, and generation-based continuation. These are historical internal-flash experiments, separate from the FRAM journal described above.

5. **Explore FRAM:** Run the experiments below to investigate completed-write retention and payload integrity.

Example observation shape (from the experiment):

```json
{
  "read_at_utc": "2026-11-18T19:45:29Z",
  "timestamp_basis": "rtc_after_conversion",
  "rtc_osf": false,
  "sensor_rom": "287eeed100000063",
  "temperature_c": 19.5
}
```

A plausible timestamp and a clear oscillator-stop flag do not independently establish clock accuracy.

## Interrupted-write simulation

**These commands are for a controlled test fixture, not the primary journal.** Read the scripts and preserve existing device data before running any file-writing experiment. The original `observations.jsonl` is not modified by the *test scripts described here*, but other scripts in the repository may write state.

First, save an off-device copy of the original journal, if it exists:

```powershell
py -m mpremote connect COM5 fs cp :observations.jsonl observations-baseline.jsonl
```

Inspect the original read-only using a temporary copy under the test name, or inspect the original by changing `PATH` in the inspector to `observations.jsonl`. The default inspector expects `observations-recovery-test.jsonl`.

Create and inspect the damaged test journal **once**:

```powershell
py -m mpremote connect COM5 run firmware/journal_inject_tail.py
py -m mpremote connect COM5 run firmware/journal_recovery_test.py
```

Expected result for this controlled fixture: **three valid prefix records, last valid sequence 3, invalid line 4, and append not allowed**. The injection script refuses to overwrite an existing test journal. Preserve the damaged file as evidence; the inspector is read-only.

The journal writer should refuse to append when validation fails. Do not point it at a damaged test file without deliberate configuration. Recovery and generation-activation scripts can change device files; they are **not** part of the beginner setup steps.

## FRAM experiments (Post 2)

The MB85RC256V shares the 100 kHz I²C bus with the RTC. Discovery returned `0x50`, `0x57` (RTC module EEPROM), and `0x68`. These are responding addresses, not independent chip identification.

The following commands were tested on Windows with `uvx` and COM5. The write scripts overwrite their designated regions; preserve existing data before running them.

```powershell
uvx mpremote connect COM5 run firmware/fram_discover.py
uvx mpremote connect COM5 run firmware/fram_write_test.py
uvx mpremote connect COM5 run firmware/fram_read_test.py
```

The 21-byte payload `MicroPython FRAM test` matched after an independent read and a reported 60-second physical power interruption. To repeat retention testing, disconnect all external power to the ESP32 and FRAM, wait, reconnect, and run only the reader.

### Structured observation

```powershell
uvx mpremote connect COM5 run firmware/rtc_verify.py
uvx mpremote connect COM5 run firmware/fram_record_write.py
uvx mpremote connect COM5 run firmware/fram_record_read.py
```

The writer captures one observation and overwrites a single record. The reader does not require a live sensor or RTC. The format uses a six-byte big-endian header (`>HI`: two-byte payload length and four-byte CRC32), followed by UTF-8 JSON. Payload length is bounded to 506 bytes and CRC32 covers the original serialized payload, not the header.

| Reserved region | Purpose |
| --- | --- |
| `0x0000–0x00FF` | Known-payload experiment |
| `0x0100–0x02FF` | Structured observation |
| `0x0300–0x04FF` | Corruption fixture |
| `0x0500–0x7FFF` | Unallocated at the end of Post 2; now occupied by the Post 3 journal |

On December 4, 2026, the observation was 18.875 °C at `2026-12-04T20:39:53Z`, with `rtc_osf: false`, a 159-byte payload and CRC32 `5cc90e2a`. The total record occupied 165 bytes. The same observation and checksum were retrieved after physical power interruption. A later host timestamp immediately before retrieval was `2026-12-04T20:49:39.9888026Z`; this is not the outage duration.

### Controlled corruption

```powershell
uvx mpremote connect COM5 run firmware/fram_record_corrupt.py
uvx mpremote connect COM5 run firmware/fram_record_read_corrupt.py
uvx mpremote connect COM5 run firmware/fram_record_read.py
```

The first script validates and copies the source record into the reserved fixture region, then flips one bit at `0x0306` (`0x7B` to `0x7A`). It overwrites that fixture region. The second command is expected to raise `ValueError: FRAM record checksum mismatch`: the stored CRC was `5cc90e2a` and the calculated CRC was `6bf9fca2`. The final command confirmed that the original observation remained valid.

## What the experiment does not establish

- FRAM completed-write retention and the single interrupted workload recovery do not establish interrupted-write atomicity, coverage of specific electrical write boundaries, long-term retention, or unattended reliability.
- The historical Post 2 FRAM reader validates payload CRC and JSON syntax, not a full observation schema or every possible corruption. The Post 3 journal adds structural and observation validation, but does not detect every possible corruption.
- An ice-bath reading is a plausibility check, **not sensor calibration**.
- The RTC's oscillator-stop flag is evidence of a possible interruption, **not proof of absolute clock accuracy**.
- CRC32 can detect some accidental corruption; it is **not authentication or tamper resistance**.
- A deliberately truncated JSONL line tests logical validation; it does **not** establish sudden-power-loss durability, flash atomicity, or crash-atomic recovery.
- Successful execution after a software reset is **not** the same as a test involving unexpected loss of power.
- macOS and Linux command examples have not been tested on the physical setup used here.

The longer-duration run and microSD comparisons will be documented only as they are performed.

Instrumented or explicitly controlled interruptions at specific commit boundaries, RTC backup continuity, physical capacity/resource characterization, archival custody transfer, bus recovery and unattended operation remain future work.

## Writing and references

This repository is the experimental companion to **Revisiting MicroPython in the Real World**. Earlier snapshots preserve the state of the project at each publication milestone.

- [Post 1 repository snapshot](https://github.com/kenwalger/micropython-temperature-experiment/tree/post-01)
- [Post 2 repository snapshot](https://github.com/kenwalger/micropython-temperature-experiment/tree/post-02)

- [Post 3 repository snapshot](https://github.com/kenwalger/micropython-temperature-experiment/tree/post-03)

Post 4 publication links and the release tag can be added after final review. Post 5 will explore custody transfer to microSD without assuming that a successful write or readback alone authorizes FRAM reclamation.

## License

[MIT License](LICENSE).
