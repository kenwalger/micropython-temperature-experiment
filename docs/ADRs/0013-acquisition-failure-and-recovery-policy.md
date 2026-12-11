# ADR-0013: Acquisition Failure and Recovery Policy

**Decision status:** Reference policy adopted in part; formal owner acceptance pending.  
**Verification status:** Host acquisition and selected physical failures verified  
**Original date:** 2026-12-09

Separate acquisition validity from record integrity. Require fresh conversion, inspect actual driver CRC/error behavior, and use bounded retries for suspect readings or failures. Current schema rejects 85°C under application policy; retain that policy until reviewed, noting that 85°C can be a legitimate physical value. Preserve unresolved acquisition failure evidence externally until a diagnostic schema is explicitly approved. Do not silently invent observations or timestamps.

Before power cuts verify RTC breakout battery chemistry and charging circuit; do not charge a non-rechargeable cell. Verify RTC continuity independently. Before unattended deployment test I2C timeouts, bus recovery and watchdog behavior separately; a processor reset need not release a peripheral-held bus. Avoid automatic reboot loops and blind append retries. No watchdog enabled in 3C.1a.

Alternatives: silently discard failures (unexplained gaps); unconditional retry (unbounded blocking); immediate schema expansion (premature). No format change proposed.

Verification: 3C.3 acquisition fault cases; 3F.1 RTC backup checks; later watchdog and bus recovery experiments. 3C.3 completed; remaining gates pending.

## Evidence and results — 2026-12-11

3C.3: 11 host tests; normal acquisition accepted, absent sensor rejected after three attempts, restored sensor accepted in a separate execution. Full FRAM image matched initialization baseline. Driver CRC behavior, conversion completion, RTC continuity, bus recovery and watchdog remain unverified. [Evidence](../../evidence/experiment-3c3/verified-preservation/verification.json).
