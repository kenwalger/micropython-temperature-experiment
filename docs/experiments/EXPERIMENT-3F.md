# Experiment 3F — baseline and workload preparation

Status: proposed. First gate only; no physical write authorized.

1. Confirm RTC battery absent with external power disconnected. Check existing wiring and ensure no automatic journal writer runs at startup. Record actual hardware and firmware revision.
2. Run existing host regression suite. Expected historical count 71; investigate differences before proceeding.
3. Review existing read-only recovery bundle and verifier. Reuse the Post 03 recovery path, not initialization or append tools. Capture a new read-only recovery report and compare both fingerprints, journal ID, three committed records, 485 empty slots, next sequence 4 and next slot 3 to the Post 03 reference. Stop on discrepancy. Retain raw output under evidence/experiment-3f/.
4. Prepare bounded diagnostic append harness and host tests: baseline mismatch refusal, limit enforcement, valid diagnostic encoding, preservation of existing bytes, failure stops without retry, no automatic startup writes. Review exact expected frames and bundle before device execution. Maximum proposed 12 appends per run. Use the existing journal API and no new on-media format.
5. Review a separate 3G.1 execution procedure before authorizing physical writes. Capture pre/post RTC state and host brackets as part of that procedure. Do not clear OSF or set time before recording post-outage state.

PASS for 3F requires verified baseline and reviewed/tested workload; a host regression pass alone is not a physical baseline pass. No physical interruption is authorized here. Use the [manifest](../templates/experiment-run-manifest.md).
