# Experiment run manifest

Copy into the run evidence directory; fill with actual values. Do not replace unknowns with guesses.

| Field | Value |
|---|---|
| Experiment / run ID | TBD |
| UTC start / end (source) | TBD |
| Operator / hardware / wiring | TBD |
| Firmware version / Git commit / dirty state | TBD |
| Bundle path / SHA-256 | TBD |
| Journal ID / medium identity | TBD or N/A |
| Preconditions / baseline evidence | TBD |
| Expected outcome / exact allowed byte changes | TBD |
| Acceptance tolerance / repetition policy | TBD |
| Authorization / stop conditions | TBD |
| Exact commands / exit status | TBD |
| Raw captures / hashes | TBD |
| Pre/post image SHA-256 | TBD or N/A |
| Protected region / descriptor / existing records comparison | TBD or N/A |
| Slot classifications / frontier / next sequence / next slot | TBD or N/A |
| Reset cause (raw) / interruption boundary | TBD or N/A |
| RTC raw status / OSF / host UTC brackets / actual outage | TBD or N/A |
| Timing / heap / operation counts | TBD or N/A |
| Verifier version / shared implementation limitations | TBD |
| Deviations / missing evidence | TBD |
| Verdict | NOT EVALUATED |
| Next action / reviewer | TBD |

## Expected versus observed

Describe hypothesis before execution. Record observations separately from interpretation. Link raw artifacts using relative paths once available. Record any malformed capture and subsequent read-only recapture separately. Verdict: PASS, FAIL, NOT DETERMINABLE, or NOT EVALUATED. Preserve original artifacts; never overwrite a failed run with a successful retry.

## Post 04 interruption supplement

Record battery absent / verified compatible / unresolved; workload record type, diagnostic meaning, maximum appends and intended sequence range; last observed start and acknowledgment; whether workload was active when power was removed; actual outage duration and uncertainty; pre/post RTC raw values and host brackets before any correction. Record separate verdicts for persistence, interruption boundary and temporal continuity. Record deferred battery comparison explicitly. A missing acknowledgment is not proof of a lost record.
