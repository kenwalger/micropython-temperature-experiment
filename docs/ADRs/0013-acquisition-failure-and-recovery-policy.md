# ADR-0013: Acquisition Failure and Recovery Policy

**Decision status:** Reference policy adopted in part; formal owner acceptance pending.  
**Verification status:** Bounded acquisition policy and selected physical failures verified; unattended recovery deferred\
**Original date:** 2026-12-09

Separate acquisition validity from record integrity. Require fresh conversion, inspect actual driver CRC/error behavior, and use bounded retries for suspect readings or failures. Current schema rejects 85°C under application policy; retain that policy until reviewed, noting that 85°C can be a legitimate physical value. Preserve unresolved acquisition failure evidence externally until a diagnostic schema is explicitly approved. Do not silently invent observations or timestamps.

Before any battery-backed power-cut test, verify RTC breakout battery chemistry and charging circuit; unresolved compatibility requires leaving the holder empty. Verify RTC continuity independently when assessing time retention. Battery-free storage tests can proceed without a trusted backup clock; do not infer clock continuity from storage persistence. Before unattended deployment test I2C timeouts, bus recovery and watchdog behavior separately; a processor reset need not release a peripheral-held bus. Avoid automatic reboot loops and blind append retries. No watchdog enabled in 3C.1a.

Alternatives: silently discard failures (unexplained gaps); unconditional retry (unbounded blocking); immediate schema expansion (premature). No format change proposed.

Verification: 3C.3 acquisition fault cases; 3F.1 RTC backup checks; later watchdog and bus recovery experiments. 3C.3 completed; remaining gates pending.

## Evidence and results — 2026-12-11

3C.3: 11 host tests; normal acquisition accepted, absent sensor rejected after three attempts, restored sensor accepted in a separate execution. Full FRAM image matched initialization baseline. Driver CRC behavior, conversion completion, RTC continuity, bus recovery and watchdog remain unverified. [Evidence](../../evidence/experiment-3c3/verified-preservation/verification.json).

## Post 4 evidence amendment — 2026-12-18

A plain driver CRC exception caused two aborts; after the loose wire was corrected, matching scratchpad CRCs supported restored communication. The exact generic exception at the sensor read boundary was translated into a retryable failure, with host tests; the physical CRC fault was not reintroduced. Invalid RTC calendar rejected in both original and corrected bundles. Clock was invalid before and after cut (OSF set); battery comparison deferred while compatibility unresolved. RTC explicitly restored and clock verified before a new guarded observation. Do not infer missed samples or exact time loss. Watchdog and bus recovery remain untested. See the [verification report](../post04-verification-report.md). Prior results describe their historical dates; no new owner acceptance is asserted.
