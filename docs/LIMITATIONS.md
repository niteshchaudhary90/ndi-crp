# Platform & Modeling Limitations (NDI-CRP)

## 1. Educational & Operational Boundary
- **Not an Official Warning System:** NDI-CRP is an academic and analytical decision-support prototype. It must **never** be used to issue official disaster alerts, evacuation notices, or safety guarantees.
- **Authoritative Sources:** Always consult Nepal's **National Disaster Risk Reduction and Management Authority (NDRRMA)** via [BIPAD Portal](https://bipadportal.gov.np/) and the **Department of Hydrology and Meteorology (DHM)** via [dhm.gov.np](https://www.dhm.gov.np/) for live alerts and advisories.

## 2. Dataset Limitations
1. **Presence-Only Event Logs:** Historical records from BIPAD Portal represent *reported disaster occurrences*, not complete observations of non-disaster days/wards. Therefore, raw incident datasets cannot directly yield calibrated absolute probabilities of future disaster occurrence.
2. **Spatial & Reporting Completeness:** Remote mountain or rural areas may have under-reported minor incidents compared to accessible municipalities, creating geographic reporting bias.
3. **Environmental Station Sparsity:** DHM rainfall and river gauge stations are point stations; not every incident coordinate has a co-located active sensor reading at the exact hour of occurrence.
4. **Temporal Lag & Missing Values:** Some historical fields (`cause`, `titleNe`, `elevation`, `humidity`, `estimatedLoss`) may contain null or zero-defaulted values.

## 3. Machine Learning Limitations
- The active `v1.0.0` Random Forest classifier is trained on `9,240` district-month panel records (`2017–2026`) and reflects **historical seasonal/district incident patterns**, achieving `71.46%` accuracy (`0.6126` Macro-F1) on unseen `2024–2026` temporal holdout.
- The `Moderate (1–2 incidents)` intermediate tier has lower separability (`F1 = 0.3090`) than `Low` (`0.8440`) and `Elevated` (`0.6847`) due to reporting volume shifts across years and threshold boundary overlap.
- The ML model does not capture real-time rainfall forecasts, soil moisture, slope geotechnical stability, seismic precursors, or dam releases.
- Live/scenario rainfall and river water levels are handled by a separate deterministic rule-based threshold indicator rather than historical ML regression.

## 4. Infrastructure & Deployment Limitations (Current Environment)
- Local workstation verification depends on having **Node.js**, **PostgreSQL**, and **Docker Desktop** installed alongside Python 3.12 and Git.
