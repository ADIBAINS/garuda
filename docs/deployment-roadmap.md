# Deployment roadmap

Garuda today is a synthetic, simulation-calibrated localhost prototype—not certified, manufacturer-calibrated, production diagnostic software, or real-engine validated.

1. **Virtual CAN demo:** frozen configs/contracts/fixtures/models, captured fallback, measurable offline judging package.
2. **USB-CAN / real ECU adapter:** import reviewed DBC, isolate transport, authenticate device, preserve raw frames; no accuracy claim yet.
3. **Test-rig and HIL calibration:** acquire representative healthy/fault/run-to-failure data, calibrate maps/noise/limits, validate timing and failure modes independently.
4. **Edge collection:** hardened Raspberry Pi/Jetson-class collector, watchdog, bounded store-forward, signed updates, secure boot, disk endurance and thermal tests.
5. **Defence GCS integration:** formally versioned ICD, gateway isolation, RBAC, mTLS, encryption, audit retention, threat model and denied-network behavior.
6. **Fleet analytics:** tenant/airframe segregation, model monitoring, drift review, safe rollback, privacy/retention controls; no automatic maintenance action.
7. **Safety/security assurance:** hazard analysis, FMEA/STPA, cybersecurity case, key lifecycle, SBOM/vulnerability response, human factors and fail-safe degraded modes.
8. **Certification:** engage relevant aviation/defence authorities, establish design assurance, configuration/evidence control, independent V&V, hardware/environmental qualification and operational approval. Certification remains separate future work.
