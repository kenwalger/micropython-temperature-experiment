# ADR-0012: Measurement Fidelity and Uncertainty

**Decision status:** Reference policy adopted in part; formal owner acceptance pending.  
**Verification status:** Lossless representation implemented; characterization deferred  
**Original date:** 2026-12-09

Retain exact sensor-reported sixteenths of a degree in the existing observation schema. Resolution is not accuracy; the manufacturer's ±0.5°C specification in the stated −10 to +85°C range is not an experimentally established uncertainty interval for this probe. The ice bath was a plausibility check, not traceable calibration. Round only at presentation, with appropriate metadata. Keep sensor characterization metadata separately, keyed by sensor identity and characterization revision. Do not infer uncertainty or drift from resolution alone.

Alternatives: round at acquisition (loses evidence); embed static metadata in every record (costs capacity). No record format change proposed.

Verification: confirm configured resolution, repeated stable-environment and ice-bath readings, comparison against a suitable reference, response time, before/after interruption and deployment checks. Record reference uncertainty and environmental limitations. Formal characterization remains pending.

## Evidence and results — 2026-12-11

3D preserved exact sensor-reported 16.0625 C in three records. This demonstrates representation, not accuracy or environmental stability. Configured resolution verification, reference comparison and characterization metadata remain open. [Evidence](../../evidence/experiment-3d/verified/verification.json).
