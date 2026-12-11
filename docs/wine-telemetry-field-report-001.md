# Wine Storage Telemetry — Field Report 001

**Status:** Initial controller bring-up complete; awaiting sensors  
**Recorded:** 2026-11-13  
**Project phase:** Hardware inventory, firmware installation, and baseline verification  
**Platform:** Geekworm KE32-WROVER-C20 / ESP32-WROVER, MicroPython

## 1. Purpose

Establish a small, long-running environmental telemetry experiment around wine fermenter storage. The planned 30–60-day run will collect temperature observations, deliver them over a local network to a separate processing system, and deliberately introduce interruptions to investigate what is recorded, delayed, lost, or unknowable.

The experiment is intended to be useful for monitoring wine storage and as a practical investigation of observation provenance, local persistence, transmission reliability, and recovery. Potential documentation and articles are secondary outputs, not substitutes for measured results.

## 2. Initial architecture and scope

- **Primary observer:** ESP32-WROVER running MicroPython, with temperature probe(s), RTC, and eventually durable local buffering.
- **Secondary observer:** Existing Amica NodeMCU ESP8266 or another ESP32, independently collecting temperature readings.
- **Receiver:** Existing Raspberry Pi running a Python ingestion service and SQLite (proposed, not yet implemented).
- **Optional display:** Existing Adafruit PyPortal.
- **Optional power telemetry:** Existing INA219 DC voltage/current monitor.
- **Future transport comparison:** 915 MHz LoRa using an existing Dragino Raspberry Pi LoRa/GPS HAT and a compatible transmitter if located.

No UPS is planned. Controlled power interruptions are part of the experimental design. The experiment must distinguish a missed measurement from a measurement that was taken but not delivered.

## 3. Hardware inventory

| Item | Status | Notes |
| --- | --- | --- |
| Geekworm KE32-WROVER-C20, labeled “Easy Kit ESP32-WROVER 8MB PSRAM” | On hand; tested | Selected primary controller |
| ESP32-WROVER-B | On hand | Exact carrier/development board not yet verified |
| Amica NodeMCU ESP8266MOD (two units reported) | On hand | Potential secondary observers |
| Unidentified “RoHS WiFi+” board | On hand | Identification pending |
| Adafruit PyPortal | On hand | Optional status display |
| INA219 | On hand | DC current/voltage monitoring |
| Lux sensor | On hand | Model/interface not yet identified |
| Dragino LoRa/GPS HAT v1.4, 915 MHz | On hand | Raspberry Pi radio; not assumed to be a full LoRaWAN gateway |
| Compatible LoRa development board | Possibly on hand | Search through stored equipment pending |
| Raspberry Pis, older and newer models | On hand | Receiver hardware available |
| Breadboards, jumper wires, other supplies | Likely on hand | Verify during assembly |
| DS18B20 probes and other ordered components | Ordered | Main shipment expected Tue 2026-11-17 |
| I²C FRAM | Ordered | Expected Tue 2026-12-01 |

The exact ordered bill of materials and sensor part numbers should be confirmed against the received packages. A newer ESP32 is not currently required.

## 4. Controller identification and connection

The Geekworm board was connected to a Windows computer by USB. Device Manager reported:

```text
USB-SERIAL CH340 (COM5)
```

The installed `esptool` was v5.6.0. Initial chip identification used:

```powershell
py -m esptool --chip esp32 --port COM5 flash_id
```

The command succeeded. `flash_id` emitted a deprecation warning in favor of `flash-id`.

### Observed identification output

```text
Chip type:          ESP32-D0WDQ6 (revision v1.0)
Features:           Wi-Fi, BT, Dual Core + LP Core, 240MHz,
                    Vref calibration in eFuse, Coding Scheme None
Crystal frequency:  40MHz
Detected flash size: 4MB
Flash voltage set by a strapping pin: 1.8V
```

**Interpretation:** The USB serial interface and ESP32 bootloader communication were functional. The chip reported **4 MB flash**, which is distinct from the board's **advertised 8 MB PSRAM**. The board's label is not proof of how much PSRAM the installed firmware can address.

The chip MAC address was visible in the original console output but is intentionally omitted from this shareable report because it is unnecessary to reproduce the experiment.

## 5. Existing firmware investigation

Before flashing MicroPython, a serial terminal was opened:

```powershell
py -m serial.tools.miniterm COM5 115200
```

At 115200 baud, the ESP32 ROM startup text was legible, including:

```text
rst:0x1 (POWERON_RESET),boot:0x33 (SPI_FAST_FLASH_BOOT)
mode:DIO, clock div:1
entry 0x400806f8
```

Output following the bootloader was unreadable. Further attempts at **74880** and **9600** baud also produced unreadable characters.

**Observed:** The ROM boot sequence could be read at 115200 baud and execution reached an application entry point.

**Not established:** The identity or health of the original application firmware. Garbled output could have been produced by a different serial speed, binary output, or another application behavior; it is not conclusive evidence of firmware corruption.

A full-flash backup was recommended before replacement:

```powershell
py -m esptool --chip esp32 --port COM5 read-flash 0x0 0x400000 geekworm-original-flash.bin
```

**Backup status: unconfirmed.** The conversation records successful flashing but does not contain confirmation that this backup command was run or that a backup file exists. Do not represent the original firmware as preserved without checking.

## 6. MicroPython installation

MicroPython was successfully flashed onto the Geekworm ESP32-WROVER. The exact flashing command and firmware filename used were not captured in the final console transcript; the following is a **reproduction outline**, not a claim about the exact commands executed:

1. Download the official **ESP32_GENERIC-SPIRAM** firmware for the classic ESP32/WROVER from <https://micropython.org/download/ESP32_GENERIC/>.
2. Close any serial terminal using COM5.
3. If replacing firmware, erase flash (destructive):

   ```powershell
   py -m esptool --chip esp32 --port COM5 erase-flash
   ```

4. Write the downloaded ESP32 SPIRAM firmware (replace the filename):

   ```powershell
   py -m esptool --chip esp32 --port COM5 --baud 460800 write-flash 0x1000 firmware.bin
   ```

5. Reconnect to the serial REPL at 115200 baud:

   ```powershell
   py -m serial.tools.miniterm COM5 115200
   ```

The resulting console showed:

```text
MicroPython v1.29.0 on 2026-08-24; Generic ESP32 module with SPIRAM with ESP32
Type "help()" for more information.
>>>
```

**Result:** Firmware installation and interactive MicroPython REPL confirmed.

## 7. Runtime verification

### Firmware and interpreter

```python
import sys
import gc
import esp32

print(sys.implementation)
print(sys.version)
print("Free heap:", gc.mem_free())
print("PSRAM:", esp32.idf_heap_info(esp32.HEAP_DATA))
```

Selected observed output:

```text
(name='micropython', version=(1, 29, 0, ''),
 _machine='Generic ESP32 module with SPIRAM with ESP32',
 _mpy=11014, _build='ESP32_GENERIC-SPIRAM', _thread='GIL')
3.4.0; MicroPython v1.29.0 on 2026-08-24
Free heap: 4181856
PSRAM: [(32767, 32031, 31744, 32031),
        (4194304, 4134464, 4128768, 4134464),
        ...]
```

The reported **4,194,304-byte** heap region strongly indicates that external RAM is initialized and exposed to the firmware. This does **not** establish that the entire advertised 8 MB PSRAM is usable. The approximately 4.18 MB free heap reported by `gc.mem_free()` should not be added to the PSRAM region as if they were independent pools; these figures may overlap.

### Filesystem

```python
import os
print(os.listdir())
print(os.statvfs("/"))
```

Observed:

```text
['boot.py']
(4096, 4096, 512, 509, 509, 0, 0, 0, 0, 255)
```

At the time of the test, **509 free blocks × 4096 bytes = 2,084,864 bytes**, approximately **1.99 MiB** free. The filesystem was readable and no user application scripts were listed beyond `boot.py`.

### Wi-Fi interface

```python
import network
wlan = network.WLAN(network.STA_IF)
print("Wi-Fi active:", wlan.active())
```

Observed:

```text
Wi-Fi active: False
```

The station interface could be instantiated. **A Wi-Fi connection was not tested**; `False` only indicates that the interface was inactive at the time.

## 8. Findings and boundaries

| Finding | Classification | Evidence / limitation |
| --- | --- | --- |
| USB-to-serial interface functional | Observed | CH340 on COM5 |
| ESP32 responds to bootloader commands | Observed | `esptool` chip/flash identification |
| 4 MB flash detected | Observed | `flash_id` output |
| MicroPython 1.29.0 SPIRAM build boots | Observed | Boot banner and `>>>` prompt |
| External RAM accessible to firmware | Strongly supported | 4 MiB region in heap information |
| Advertised 8 MB PSRAM fully usable | Not established | Only 4 MiB region identified |
| Filesystem accessible | Observed | `os.listdir` and `os.statvfs` |
| Wi-Fi connection/transmission works | Not yet tested | Interface instantiated but inactive |
| Temperature readings accurate | Not yet tested | Sensors not connected |
| Original firmware backup exists | Not established | No successful backup output recorded |
| Long-duration stability | Not yet tested | Bring-up only |

## 9. Design principles for the experiment

1. **Separate observation from delivery.** A measurement that was never taken must not be represented as a measurement that was taken but never received.
2. **Preserve sequence and identity.** Each observer should have a stable device ID and monotonic observation sequence (with explicit reboot/epoch handling).
3. **Distinguish clocks.** Store the observation time, its source and confidence, and the receiver's receipt time.
4. **Acknowledge after durable ingestion.** The receiver should confirm delivery only after the record is committed; repeated delivery should be idempotent.
5. **Treat gaps as evidence questions.** Planned power outages, Wi-Fi interruptions, receiver outages, and buffer exhaustion produce different kinds of missing information.
6. **Keep independent test records.** Deliberate outage schedules should be logged outside the monitored device, avoiding circular explanations for missing data.
7. **Avoid overclaiming.** A recovered queue does not imply that observations were made while a sensor was unpowered.

## 10. Next session — Wednesday, 2026-11-18 (tentative)

**Goal:** Obtain the first trustworthy temperature observation from the primary ESP32.

- [ ] Inventory delivered components; record exact sensor and RTC part numbers.
- [ ] Confirm DS18B20 probe wiring from supplier documentation; do not rely on wire colors alone.
- [ ] Connect one DS18B20 to a suitable ESP32 GPIO with a **4.7 kΩ pull-up** from data to 3.3 V.
- [ ] Use MicroPython `onewire` and `ds18x20` to enumerate the probe and read a temperature.
- [ ] Confirm repeated readings, sensor identity, and error behavior.
- [ ] Connect the DS3231 over I²C; verify RTC time and battery-backed retention.
- [ ] Define an initial structured observation format, explicitly identifying unverified timestamps.
- [ ] Optionally write a short test log to internal flash; do not treat this as the final durable journal.

**Later milestones:** Raspberry Pi receiver; local queue and acknowledgments; FRAM integration after its expected December 1 delivery; INA219 power characterization; controlled outage schedule; optional LoRa transport comparison; 30–60-day observational run.

## 11. Safe stopping procedure

At the current REPL, with no application collecting data and no pending writes, exit miniterm using `Ctrl+]`, then disconnect USB power. There is no Linux-like shutdown command for the ESP32. `machine.reset()` reboots; `machine.deepsleep()` enters a low-power state rather than powering off. Once persistent logging begins, power-removal procedures must account for in-flight writes.

## 12. Open questions

- Which exact DS18B20 probes and DS3231 module were ordered?
- What GPIO assignments fit the Geekworm board's actual pinout and PSRAM reservations?
- Which Raspberry Pi will be the always-on receiver?
- What storage and atomicity strategy will be used before and after FRAM arrives?
- How will clock drift and RTC synchronization be represented?
- Is a compatible 915 MHz LoRa development board already available?
- How will an independent reference measurement validate temperature accuracy?
- When should the official 30-day observation period begin? (Recommendation: only after a stable baseline.)

---

**Report conclusion:** The existing Geekworm ESP32-WROVER is viable for the first stage of the experiment. USB serial communication, bootloader identification, MicroPython installation, interpreter execution, filesystem access, and external-memory initialization were demonstrated. Sensor integration, Wi-Fi delivery, persistent journaling, and outage recovery remain future work. No replacement microcontroller purchase is presently justified by the observed evidence.
