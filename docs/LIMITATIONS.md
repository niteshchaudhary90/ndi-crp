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
- Any experimental classifier (Decision Tree / Random Forest) built in NDI-CRP reflects patterns within historical records only.
- It does not capture real-time soil moisture, slope geotechnical stability, seismic precursors, dam releases, or real-time weather radar.
- Model performance must be evaluated with spatial and/or temporal separation to prevent inflated metrics from correlated nearby observations.

## 4. Infrastructure & Deployment Limitations (Current Environment)
- Local workstation verification depends on having **Node.js**, **PostgreSQL**, and **Docker Desktop** installed alongside Python 3.12 and Git.
