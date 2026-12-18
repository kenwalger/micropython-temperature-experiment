# FRAM journal specification

**Status:** v0.2 — implemented reference, verification record updated 2026-12-18; binary contract unchanged\
**Scope:** Post 3 — Building a Journal Worth Trusting; Post 4 — interruption verification

## 1. Purpose and boundaries

Recover independently validated observations after interrupted writes and resume appending without modifying committed evidence. FRAM is the first persistent staging tier; microSD transfer, reclamation, MQTT, automatic boot collection and long-duration deployment are out of scope. No universal power-loss guarantee is claimed.

Baseline: ESP32-WROVER, MicroPython 1.29.0, DS18B20 GPIO4, I²C0 SDA21/SCL22 at 100 kHz, FRAM 0x50, RTC 0x68, RTC EEPROM address 0x57. Verify on hardware before proceeding. Post 2 recorded 159 JSON bytes and CRC32 `5cc90e2a` at 0x0100; the separate corrupted fixture calculated `6bf9fca2`. Experiment 3A on December 7 independently confirmed both records and the scratch payload; two complete images matched.

## 2. Storage contract

| Inclusive address range | Bytes | Purpose |
|---|---:|---|
| 0x0000–0x00FF | 256 | Preserve Post 2 scratch |
| 0x0100–0x02FF | 512 | Preserve Post 2 observation |
| 0x0300–0x04FF | 512 | Preserve Post 2 corruption fixture |
| 0x0500–0x05FF | 256 | Journal descriptor |
| 0x0600–0x7FFF | 31,232 | 488 slots of 64 bytes |

Slot i begins at `0x0600 + 64*i`, for 0 <= i < 488. All writes must be bounded to the new region; validate address and length before I²C operations. Use 16-bit memory addresses. Single writer only. No automatic initialization, repair, erase, or slot reuse. A complete baseline image and host hash must be verified before any initialization. A read error is not an empty slot.

## 3. Record format (selected after 3B)

All integers big endian. Fixed-width binary selected and implemented: 18-byte observation payload, 64-byte slot, 17-byte framing overhead. Last slot begins at 0x7FC0 and ends at 0x7FFF.

| Offset (decimal) | Bytes | Field |
|---:|---:|---|
| 0 | 4 | ASCII OBS3 |
| 4 | 1 | Version 1 |
| 5 | 1 | Type: 1 observation, 2 boot diagnostic |
| 6 | 4 | Unsigned sequence, 1–4294967295 |
| 10 | 2 | Payload length, exact length for type |
| 12 | 47 | Payload followed by zero padding |
| 59 | 4 | CRC32 |
| 63 | 1 | State marker |

CRC32 (standard IEEE, unsigned, initial API seed zero) covers the 16 raw descriptor journal-ID bytes followed by slot bytes 0–58 inclusive. Excludes stored CRC and marker. Check vector `123456789` gives `cbf43926`. Binding to journal ID retains the earlier specification's protection against accidental cross-journal copying. Not authentication.

Markers: FF empty candidate, 7F pending, 3F committed. EMPTY requires all 64 bytes FF. Body padding is zero, not FF. Marker values are conventions, not atomicity guarantees.

Observation payload: `>HBBBBB8sBh` (18 bytes): year, month, day, hour, minute, second, raw eight-byte sensor ROM, flags (bit 0 RTC OSF; other bits zero), signed temperature in sixteenths of a degree C. Calendar years 2000–2199, Gregorian valid date, hour 0–23, minute/second 0–59. Timestamp basis implicit `rtc_after_conversion`. Reject nonfinite/off-grid temperatures, outside -55..125 C and exactly 85 C under project policy. OSF true retained without asserting trustworthy UTC. ROM is eight bytes, not proof of sensor identity. Decode to original five-field schema. Reject unsupported types/versions, zero sequence, wrong length, nonzero padding, invalid flags or invalid schema even if CRC matches.

Boot diagnostic payload (implemented codec, not benchmarked; physically appended as synthetic null-cause workload records in Post 4): `>BBI` (6 bytes): diagnostic schema version 1, flags bit 0 reset cause available (other bits zero), unsigned raw reset cause. If unavailable, flags and cause must be zero; if available, preserve raw value including zero. No timestamp or durable boot counter is implied; host run ID and host UTC remain external evidence. Explicit diagnostic append only, not automatic on boot. All committed record types share the same sequence space; observation IDs can therefore skip diagnostic IDs. No diagnostic is required for recovery. Synthetic capacity tests use isolated journal identity and external labeling, never a real observation archive.

## 4. Descriptor and initialization

Descriptor (256 bytes): offsets 0–3 ASCII JNL3; 4 version 1; 5–20 nonzero host-generated random 16-byte journal ID; 21–22 slot size 64; 23–24 slot count 488; 25–28 CRC32 over bytes 0–24 followed by bytes 29–254; 29–254 zero padding; 255 ready marker 3F. Validate every field and padding. Descriptor immutable after initialization. Identity `(journal_id, sequence)`; never reuse ID after destructive reinitialization.

Initialization requires separate authorization, matching baseline backups, and explicit new ID. Refuse an existing valid descriptor or unexpected initial bytes; this first initialization expects the observed all-FF new region. Invalidate descriptor marker to 7F and verify; explicitly write FF to slot region and verify all slots; write descriptor body and verify exact bytes and CRC with pending marker; write ready marker last and independently validate. Do not overwrite the marker while clearing slots. Any interruption or invalid descriptor blocks normal operation; preserve image and investigate, no automatic retry. This is not an atomicity guarantee.

## 5. Append protocol

1. Validate descriptor; scan all slots. Refuse append if recovery reports ambiguity or I/O error.
2. Choose the next never-used slot after the highest occupied slot. Do not fill holes or reclaim pending slots. Require full-FF slot. If none, report FULL without changing storage.
3. Construct and validate complete record in RAM, including sequence and checksum. Sequence = highest valid committed sequence + 1 (or 1 if none); fail at uint32 exhaustion. This orders committed records, not attempted measurements.
4. Write pending marker and read back. Write body in bounded chunks; read back and compare exact bytes, validate CRC and schema while marker remains pending.
5. Write committed marker last, then independently read and validate complete slot. Only then acknowledge success. If any I/O error occurs, outcome may be uncertain; stop and rescan before another append. Do not blindly retry a captured observation.

No multi-byte write or marker write is assumed atomic. A reset after commit but before acknowledgement can leave a valid record. A pending slot with a complete valid body is still not committed. A pending attempt may share a sequence with a later committed record; only committed IDs are published.

## 6. Recovery contract

Read-only full scan; never stop at first empty or invalid slot. Classify each slot:

| Classification | Criteria | Action |
|---|---|---|
| EMPTY | All FF | Eligible only at append frontier |
| PENDING | Pending marker, regardless of body validity | Preserve; report body validation separately |
| COMMITTED_VALID | Committed marker and all checks pass | Include in recovered journal |
| COMMITTED_INVALID | Committed marker but checks fail | Preserve; block append |
| UNKNOWN | Other marker or non-FF body with empty marker | Preserve; block append |
| UNREADABLE | I/O failure | Block append; do not infer contents |

Invalid descriptor, duplicate committed sequence, nonmonotonic committed order, missing committed sequence, or an empty hole before occupied slots blocks append pending investigation. Pending slots alone do not block append. A valid record after a damaged slot must still be reported. Recovery returns classifications, reasons, occupied frontier, valid identities and next sequence only when safe. No repairs during scanning. Boot/reset records are diagnostic only; persistent boot identity deferred.

## 7. Invariants and acceptance

- I1: Post 2 reserved bytes unchanged across all experiments.
- I2: No write outside allowed region; no write to committed slots in normal operation.
- I3: Only validated committed records are returned as committed.
- I4: Recovery is read-only and repeatable for unchanged bytes.
- I5: Successful append advances committed sequence exactly once; ambiguous acknowledgement is reconciled by scan.
- I6: Full or ambiguous journal refuses append without overwriting evidence.
- I7: Stable committed identity and exact bytes are available for future archival; no reclamation yet.

488 theoretical slots = 40 h 40 min at five-minute intervals if all slots hold observations and no pending or diagnostic slots are consumed. Measure actual encoding sizes, heap and timing; do not confuse heap with physical RAM. No claim of every scheduled measurement being accounted for: a cut before persistent evidence may leave no trace. See experimental test plan for verification gates.

## 8. Verification boundary (2026-12-11)

Normal physical initialization, acquisition, three appends and repeatable read-only recovery are verified. Host fault models do not establish electrical interruption behavior. See [test plan](experimental-test-plan.md) and [verification addendum](post03-verification-addendum.md). Acquisition rejects OSF true even though the codec can represent it. Invalid descriptor raises an error before slot scanning. The physical adapter defaults to read-only; explicit authorization is enforced by experiment builders, not by the generic journal class.

## 9. Post 4 verification boundary (2026-12-18)

No on-media format or journal protocol changed. Physical recovery after supervised workload interruption matched the expected five-record image; a later guarded single append produced six valid committed records. Exact device-reported full-image hashes matched host reconstruction from the 3D reference. Two type-2 records with unavailable reset cause were externally labeled as synthetic workload records, not boot records or measurements. The attempted sequence 6 slot was empty after interruption and later used for the new observation; no pending slot was physically observed. This does not prove a cut inside a transaction or universal durability. Acquisition rejects invalid clock readings and translates the observed generic sensor CRC exception at the read boundary into bounded retry handling. Archive, reclamation and unattended boot policies remain out of scope. See [verification report](post04-verification-report.md).
