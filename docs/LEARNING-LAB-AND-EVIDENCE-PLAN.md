# Wine Storage Telemetry: Learning Lab and Evidence Capture Plan

**Status:** Planning document  
**Created:** 2026-11-13  
**Scope:** ESP32/MicroPython temperature monitoring, Python ingestion, controlled failures, and evidence-based analysis  
**Related record:** Field Report 001 (initial controller bring-up)

## Purpose

Turn a practical wine-storage temperature monitoring experiment into a reproducible, evidence-grounded developer learning lab. The project should demonstrate the full progression **learn → build → investigate → verify → teach → improve**, without allowing educational packaging to distort the underlying experiment.

The physical system is the project. The lab, documentation, and articles are outputs derived from what was actually implemented and observed.

## Intended audience and professional signal

- **Beginning hardware developers:** MicroPython setup, basic wiring, sensor reads, and troubleshooting.
- **Python developers:** Structured observations, HTTP ingestion, persistence, and automated tests.
- **Platform and distributed-systems developers:** Delivery semantics, sequence numbers, timestamps, offline buffering, idempotency, and fault recovery.
- **Developer education and DevRel reviewers:** A complete, reproducible instructional experience with verifiable outcomes and real troubleshooting history.

The project does **not** claim to establish deep embedded-systems expertise or to prove the performance of an untested architecture.

## Learning experience design

Each lab should contain:

1. **Learning objectives:** Observable skills or conclusions.
2. **Prerequisites:** Required hardware, firmware, software, and prior labs.
3. **Estimated time:** Updated after a real dry run.
4. **Build steps:** Reproducible instructions and versioned source references.
5. **Expected observations:** Example terminal output and clearly labeled illustrative values.
6. **Verification:** A test or inspection that establishes what worked.
7. **Troubleshooting:** Real failures and remedies, not invented problems.
8. **Evidence boundary:** What the result establishes and what it does not.
9. **Reflection or extension:** A question or optional experiment.

### Proposed lab sequence

| Lab | Working title | Core activity | Evidence of completion |
| --- | --- | --- | --- |
| 01 | Bring Up the ESP32 | Identify hardware, flash MicroPython, inspect REPL, memory, and filesystem | Recorded firmware identity and successful REPL interaction |
| 02 | Collect Observations | Wire DS18B20 and DS3231; generate structured temperature observations | Sensor discovery, temperature readings, time-source checks |
| 03 | Transmit and Persist | Send readings to a Raspberry Pi Python receiver and persist receipts | Matching device sequence and server receipt records |
| 04 | Break the System | Interrupt Wi-Fi and power under a written test protocol; evaluate buffering and recovery | Fault timeline, before/after records, documented losses or delays |
| 05 | Analyze the Evidence | Reconcile observed, sent, received, delayed, and missing events | Reproducible analysis with explicit unknowns and limitations |
| 06 (optional) | Alternative Transport | Evaluate LoRa only if hardware and a useful research question justify it | Comparison bounded by measured behavior, not assumptions |

**Instructional technique:** In Lab 04, start with a simple sender, demonstrate the consequences of an interruption, then design and implement buffering or other recovery behavior. Do not present the improved implementation as necessary before learners can observe the failure mode.

## Two complementary documentation tracks

### Learner track

Clean, tested, versioned instructions that a new developer can follow. Show the successful path, expected results, and concise troubleshooting guidance. Do not preserve every exploratory detour in the main lesson.

### Engineering field reports

Chronological records of what actually happened: hardware labels, commands, terminal output, incorrect assumptions, failed attempts, architectural decisions, and unresolved questions. These are evidence and historical context, not polished tutorials.

A lab may link to the relevant field report. A field report should not be retroactively rewritten to make the process look smoother than it was; append corrections with dates instead.

## Evidence capture plan

Capture evidence at the moment of work rather than reconstructing it for publication.

| Milestone | Photos / screenshots | Raw artifacts to retain | Verification question |
| --- | --- | --- | --- |
| Hardware inventory | Board front/back, markings, connectors, actual setup | Part numbers, purchase or datasheet references where available | Which physical board was tested? |
| MicroPython bring-up | Serial port and REPL, firmware banner, memory output | Exact commands, version strings, flash identification, console transcript | Which firmware and hardware were observed? |
| Temperature integration | Wiring close-up, resistor placement, sensor probe | Pin mapping, sensor IDs, raw readings, sample script | Was the sensor discovered and read reliably? |
| RTC integration | Wiring and time-read output | RTC configuration, time-source comparison, drift observations if measured | What supports each observation timestamp? |
| First observations | Device and receiver console views | Sample records, schema version, device ID, sequence values | Can one observation be traced through the system? |
| Network interruption | Before/during/after terminal or dashboard views | Fault start/end times, device logs, receipt logs, network state where measurable | Which observations were delayed, lost, or never made? |
| Power interruption | Physical setup and post-restart output | Test protocol, restart records, durable journal contents, power evidence if available | What can be established about the interruption? |
| Long-running analysis | Charts and gap visualizations | Original data exports, analysis scripts, checksums, run notes | Are conclusions reproducible from preserved records? |

### Capture conventions

- Prefer **photos of the actual assembled hardware**, not stock images or reconstructed wiring presented as a tested setup.
- Keep the **raw terminal text and machine-readable logs** alongside screenshots. Screenshots are instructional illustrations, not the sole evidence.
- Record software versions, firmware build, board revision, pin assignments, and relevant configuration with each milestone.
- Use UTC ISO 8601 timestamps when a trusted time source exists; document time-source uncertainty and never fabricate precision.
- Distinguish **observation time**, **transmission time**, and **receiver receipt time**. Never silently substitute one for another.
- Preserve device sequence numbers, sensor identifiers, schema versions, and receipt IDs where implemented.
- Label diagrams as **schematic**, **planned**, or **as built**. Update as-built diagrams only after physical verification.
- Redact Wi-Fi credentials, tokens, local network secrets, identifying location metadata, and unnecessary personal information before publication.
- Keep original captures; create separately named annotated or cropped publication versions.
- Do not infer a power outage solely from missing telemetry. Missing readings may have multiple causes.
- Mark all synthetic, simulated, or illustrative observations explicitly; keep them separate from measured results.

### Suggested asset naming

Use stable descriptive names and link each capture to a field report or lab step:

```text
docs/assets/photos/2026-11-18-esp32-ds18b20-as-built.jpg
docs/assets/screenshots/2026-11-18-sensor-discovery.png
docs/assets/diagrams/temperature-sensor-wiring-v1.svg
experiments/results/<run-id>/observations.jsonl
experiments/results/<run-id>/receipts.jsonl
experiments/results/<run-id>/protocol.md
```

Keep a small capture manifest (`docs/assets/manifest.csv` or Markdown table) with asset path, capture date, lab/field report, what it shows, and whether it is raw or annotated. Checksums are useful for archived raw experiment datasets but need not burden every photograph.

## Repository and GitHub Pages plan

```text
wine-storage-telemetry/
├── README.md
├── firmware/
│   └── esp32/
├── receiver/
│   ├── app/
│   └── tests/
├── experiments/
│   ├── protocols/
│   └── results/
├── docs/
│   ├── index.md
│   ├── labs/
│   │   ├── 01-micropython.md
│   │   ├── 02-temperature.md
│   │   ├── 03-ingestion.md
│   │   ├── 04-failures.md
│   │   └── 05-analysis.md
│   ├── field-reports/
│   └── assets/
│       ├── photos/
│       ├── screenshots/
│       └── diagrams/
└── .github/
    └── workflows/
```

Publish the learner-facing materials with GitHub Pages. **Jekyll** offers minimal setup on GitHub Pages; **MkDocs with Material** offers a more purpose-built documentation experience but typically needs a deployment workflow. Select a generator only when the first labs are ready; avoid spending the initial experiment period on site infrastructure.

The README should state the project's purpose, experimental status, hardware/software prerequisites, current progress, links to labs and field reports, and a clearly labeled header illustration. The site should make it easy to distinguish completed lessons from planned ones.

## Editorial reuse

Potential articles, subject to actual findings:

1. **Building a MicroPython Temperature Monitor with ESP32 and Raspberry Pi** — practical setup and reproducibility.
2. **The Sensor Was Working. The Network Wasn't.** — transport failures, buffering, and receipt semantics.
3. **Thirty Days of Measurements, and What We Cannot Know** — evidence gaps, provenance, and the limits of inference.

Use captured artifacts in the blog posts, but do not treat publication as evidence that a lab has been validated. If possible, ask a second learner to follow the instructions without verbal assistance and record where the instructions fail.

## Near-term checklist: next hardware session

- [ ] Photograph the ESP32 and DS18B20 before wiring.
- [ ] Verify the actual probe pinout against the supplied documentation.
- [ ] Wire the DS18B20 at 3.3 V with the appropriate data-line pull-up.
- [ ] Save the exact MicroPython script and sensor discovery output.
- [ ] Connect and verify the DS3231 RTC if time permits.
- [ ] Capture the first structured observation, clearly noting the time source.
- [ ] Save terminal transcripts and at least one clear as-built wiring photograph.
- [ ] Open **Field Report 002** and record surprises or unresolved questions.
- [ ] Do **not** add receiver, FRAM, LoRa, and power monitoring to the same initial debugging session.

## Project boundaries and success criteria

**Scope discipline:** Build the smallest functioning system first, run the observation period mostly unattended, and add components only to answer a concrete question. A dashboard, cloud deployment, AI layer, or LoRa extension is optional, not required for a successful lab.

**Minimum success:** A working monitor, documented implementation, preserved observations, and at least one reproducible learning lab.

**Stronger success:** End-to-end receipts, controlled failure results, a repeatable reconciliation analysis, and several tested labs.

**Educational success:** At least one independent learner can follow the instructions, verify their own results, and identify what those results do and do not establish.

## README header illustration brief

A header image is a **conceptual illustration**, not evidence of the actual tested wiring. It should complement, never replace, authentic hardware photos and screenshots in the lab.

**Suggested dimensions:** Wide 16:9 or approximately 2.5:1 crop-safe composition, with important subjects inside the central area. Prefer little or no text in the generated artwork; put the title in README Markdown for accessibility and editing.

**Generation prompt:**

> Create a sophisticated, wide editorial hero illustration for an open-source developer learning lab called *Wine Storage Telemetry*. Show a realistic ESP32 development board on a small workbench, connected to a waterproof stainless-steel temperature probe and a compact clock module, with a Raspberry Pi or small receiving computer nearby. In the background, suggest a quiet home winemaking storage area with a glass fermentation vessel and warm wood shelving. A restrained, elegant telemetry visualization travels from the sensor toward the receiver: a fine line of discrete measurement points with a deliberate gap, then later recovered points shown as a second subtle trace. The imagery should evoke observation, missing data, evidence, and recovery, not futuristic AI magic. Style: precise technical editorial illustration, tactile materials, natural low-key lighting, muted burgundy, deep slate, copper, and cream accents, sophisticated but approachable. Leave generous negative space for a Markdown title overlay or cropping. Wide landscape composition, sharp detail, no labels, no legible screen text, no logos, no watermarks, no floating code, no exaggerated glowing circuitry. Hardware should look plausible but the illustration must not imply an exact verified wiring diagram.

**Alt-text starting point:** “Illustration of a microcontroller temperature-monitoring setup beside winemaking equipment, with a telemetry trace showing a gap and subsequent recovery.” Update the description to match the final image.

---

*This is a planning document. Revise lab details and claims only as the hardware, code, and experiment produce supporting evidence.*
