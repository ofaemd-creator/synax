---
name: synax-biomed-autocal
description: Research-only simulation and prototype DSP study for Contractive Lyapunov-Kalman drift compensation (`V_{k+1} < V_k`) and IEEE-754 NaN/Inf healing across synthetic ECG, IBP, Ventilator, and SpO2 signals. Not a medical device; see MEDICAL_RESEARCH_DISCLAIMER.md.
---

# SYNAX Biomedical Autonomic Zero-Drift Calibrator (`synax-biomed-autocal`)

Use this skill for **non-clinical research simulations, signal-processing prototypes, and synthetic benchmark verification** (ECG, IBP/ICP, ventilator flow, optical $\text{SpO}_2$ testbeds). Does **not** replace regulatory validation, periodic physical sensor calibration, or certified clinical device software (see `MEDICAL_RESEARCH_DISCLAIMER.md`).

## How Contractive Zero-Drift Self-Calibration Works

1. **Quiescent Reference Manifold Locking:**
   Samples the sensor at physiological quiescent anchors (e.g., ECG isoelectric TP-segment, ventilator end-expiratory zero-flow pause, or dark-current LED-off chopper pulse).
2. **Contractive Lyapunov-Kalman Servo Reset (`reset_and_contract`):**
   Updates internal offset/gain drift compensation AND monotonically increases restoration stiffness $\kappa_{k+1} = 1 + 0.65(k+1)$, shrinking posterior variance $P_{k+1} = \gamma P_k / (1 + 0.35 k)$ in synthetic drift benchmarks.
3. **Research Prototype Firmware & Host Wrapper:**
   - **Embedded C99 + Float-Free `Q16.16` Header (`synax_autocal_firmware.h`):** Zero heap allocation, 24-byte state struct for ARM Cortex-M0/M4, STM32, MSP430, and RISC-V research testbeds.
   - **Host Software Decorator (`@synax_zero_drift_calibrated`):** Applies prototype drift compensation and `NaN/Inf` healing on Python/C-ABI signal streams.

## Research-Only Scope, Limits & Verification

- **Trigger:** Synthetic biomedical signal simulation or `biomedical_autocal.py` prototype verification.
- **Preconditions:** Python >= 3.10; valid quiescent anchor assumptions in input signals.
- **Limits:** Research/educational prototype only — not FDA/CE cleared, not for patient care or clinical decision-making.
- **Verification:** `PYTHONPATH=src python3 -m unittest tests/test_biomedical_autocal.py`

## Quick CLI Commands

```bash
# 1. Run 16-cycle contractive convergence simulation + formal verification (ecg, ibp, ventilator, spo2)
python3 src/synax/biomedical_autocal.py --profile ecg

# 2. Export standalone ANSI C99 + Float-Free Q16.16 MCU firmware header for target hardware
python3 src/synax/biomedical_autocal.py --profile ibp --export-firmware include/synax_autocal_firmware.h
```
