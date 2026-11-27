# Data dictionary

All values describe a synthetic, simulation-calibrated four-cylinder baseline; no range or equation is manufacturer data, certification evidence, or real-engine validation.

## CAN envelope and schedule

Big-endian CAN-FD extended frames contain `version:u8`, `quality:u8`, `mission_key:u32`, `mission_time_us:u64`, global `sequence:u32`, `group:u8`, `count:u8`, scaled signed-int32 signals, and CRC-32. Mission UUID is retained in metadata and mapped to the 32-bit key. Source ordering is `(mission_time_us, sequence & 0xffffffff)`; reorder window is 250,000 µs.

| Group | CAN ID | fps | Channels |
|---|---:|---:|---|
| core | 419364865 | 50 | rpm, throttle, load |
| cylinder_thermal | 419364866 | 40 | CHT/EGT cylinders 1–4 |
| oil_fuel | 419364867 | 25 | oil pressure/temperature, fuel flow |
| vibration | 419364868 | 25 | RMS, order 1/2, broadband, bearing |
| injection | 419364869 | 40 | timing and pulse width cylinders 1–4 |
| electrical | 419364870 | 10 | battery voltage, alternator current/voltage |
| environment | 419364871 | 10 | altitude, ambient temperature/pressure |

Total: exactly 200 fps nominal; load mode is 1,000 fps.

## Units and encoded ranges

`rpm` 0–4,000 rpm; throttle 0–1; load 0–1.2; CHT 200–700 K; EGT 200–1,400 K; oil pressure 0–1,000,000 Pa; oil temperature 200–700 K; fuel flow 0–0.1 kg/s; vibration channels 0–200 m/s²; battery/alternator voltage 0–60 V; alternator current −200–300 A; injection timing −1–1 rad; pulse width 0–0.1 s; altitude −500–20,000 m; ambient temperature 200–700 K; ambient pressure 5,000–120,000 Pa. Exact scales are authoritative in `config/can/prototype-v1.yaml`.

## Equations and assumptions

- Pressure: `101325 * max(0.1, (1 - 2.25577e-5 * altitude)^5.25588)` Pa.
- Density ratio: `(pressure/101325) * (288.15/ambient_K)`.
- Target RPM: `650 + 2300 * throttle * density_ratio`; first-order update factor 0.18 per 50 ms tick.
- Healthy CHT: `390 + 85*load` K; EGT: `780 + 310*load` K.
- Fuel: `max(0, 0.002 + rpm*load*4.5e-6)` kg/s.
- Oil pressure: `120000 + 135*rpm` Pa; healthy oil temperature target `345 + 35*load` K.
- Vibration RMS baseline: `1 + 4*load` m/s²; spectral components are documented multipliers.
- These reduced-order equations are intentionally explainable approximations, not thermodynamic/manufacturer maps.

## Canonical records

`TelemetrySample` retains mission/time/sequence/CAN/channel/value/unit/quality and provenance. `ChannelState` adds measured, expected, residual, normalized residual, filtered estimate, trend, freshness, confidence, quality, and `is_estimated`. Original measurements are never silently overwritten. `HealthSnapshot` has exactly combustion, cooling, lubrication, fuel/injection, vibration, electrical, sensor/data-quality, and overall scores.

Subsystem score is `clamp(100-(.35 residual_severity + .25 anomaly_persistence + .25 fault_probability + .15 trend_severity),0,100)`; overall is `min(mean, .65*minimum + .35*mean)`. `RulEstimate` is synthetic and emitted only after history/monotonicity/fit/horizon/model/channel gates; otherwise a typed suppression reason is mandatory.

Accounted frames are `persisted + duplicate + quarantined + explicitly late-rejected`. Produced/received/valid/reordered/streamed/replayed/stream-failed are separately auditable and are not substituted into that reconciliation.
