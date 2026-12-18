# Post 3 architectural decision log

**Status:** Reference implementation reconciled through Post 4 supervised recovery; formal owner acceptance pending. See [ADR index](ADRs/README.md) for verification scope.

| ID | Decision and alternatives | Rationale / costs | Revisit when |
|---|---|---|---|
| ADR-01 | FRAM staging, SD archive later; alternatives internal flash only, SD only, direct network | Separates immediate persistence from archival availability; adds custody transfer and finite buffer | Post 5 transfer tests |
| ADR-02 | Preserve Post 2 regions; reserve 256-byte descriptor | Reproducible evidence and stable journal identity; costs 256 bytes | New deployment layout |
| ADR-03 | Proposed fixed 64-byte binary slots after 3B | Easy bounded scan and inspection; padding overhead, payload limit. Binary saves space but needs explicit schema; variable length complicates resynchronization | 3B.1 framing validation; freeze before 3C |
| ADR-04 | Pending marker, body verification, commit marker last; alternatives checksum-only or redundant metadata | Distinguishes valid bytes from protocol completion; extra I²C operations, no atomicity guarantee | Fault tests show ambiguity |
| ADR-05 | Full read-only scan; alternative persistent head pointer or checkpoint | Avoids mutable pointer as sole authority; O(n) recovery | Measured scan latency unacceptable |
| ADR-06 | Append-only, no reuse, stop when full; alternatives overwrite oldest, throttle, emergency archive | Preserves evidence, sacrifices new observations | Post 5 verified custody transfer |
| ADR-07 | Journal ID plus committed sequence; alternatives timestamp, random ID per record, persistent attempt counter | Independent of RTC accuracy; cannot identify every lost attempt; requires immutable descriptor | Need attempt-level accounting or distributed identity |
| ADR-08 | CRC32 over metadata and exact stored body, strict schema; alternatives payload-only CRC, stronger hash | Detects many accidental errors with modest overhead; not cryptographic authentication | Threat model changes |
| ADR-09 | Host tests plus physical tests; neither substitutes for other | Reproducible logic and actual device evidence; manual cuts cannot locate electrical transaction boundaries | Instrumentation available |
| ADR-10 | Keep standalone Post 2 scripts; new reusable modules and explicit deployment | Preserves tagged experiments; adds import/deployment complexity | Device package tested |
| ADR-11 | Optional explicit boot diagnostic record; defer durable boot counter | Avoids another crash-sensitive mutable counter; less boot correlation | Long-duration scheduling design |

| ADR-12 | Preserve exact sensor values; characterize separately | Resolution is not accuracy | Reference characterization |
| ADR-13 | Bounded acquisition retries and explicit rejection | No fabricated observations; unresolved failures external | RTC continuity, bus recovery and watchdog |

## Deferred archival policies (not ranked)

| Policy | Suitable use case | Tradeoff |
|---|---|---|
| Time-based | Periodic environmental reports | Predictable cadence, variable batch size |
| Count-based | Fixed-size ingestion batches | Predictable work, variable delay |
| Capacity-based | Bursty collection | Efficient buffering, reduced headroom |
| Hybrid | Mixed latency and capacity requirements | More policy complexity |
| Manual | Lab export or supervised collection | Simple control, depends on operator |

All policies require stable IDs, reconciliation, verified archival criteria and safe reclamation. Flush/readback alone does not prove SD power-loss durability. Prefer retaining duplicates to silently losing unarchived data; this is a proposed project policy, not a universal requirement.

## Constraint Curriculum notes

Assess reasoning rather than matching the reference solution. Ask learners to state constraints, compare alternatives, justify their choice, identify pros/cons and a production use case, predict failure behavior, demonstrate results, and identify evidence limits. AI assistance is permitted; learners must explain and verify their implementation. Do not grade a justified alternative as wrong solely because it differs from ours. Correctness invariants still apply.

Record decisions before experiments, then append dated amendments with evidence, changed assumptions, and implications for later stages. Keep the $50 kit as a target, not a verified bill of materials.

## Post 4 decision amendment — 2026-12-18

Use battery-free hardware while compatibility is unresolved; no new board or soldering required for this campaign. Preserve raw failed runs and refuse automatic repair. A successful committed-prefix recovery does not imply valid acquisition or trustworthy time. Require read-only recovery before clock correction and a separately authorized single continuation after validated fresh acquisition. Retain exact committed identity and bytes; diagnostic workload records do not represent observed temperatures or missed sampling events. Reconcile [actual evidence and deferred gates](post04-verification-report.md) before designing Post 5 archival custody. No change to prior on-media design decisions; no new owner acceptance is asserted.
