# Petrobras delivery note — GeoAug Reference Earth

## Purpose

This repository is a reproducible technical delivery of the GeoAug Reference Earth synthetic regional reference Earths developed in the Data Augmentation project under Petrobras–UNICAMP Cooperation Agreement No. 0050.0126254.24.9.

## What is delivered

- reproducible model-generation code;
- Búzios and SEAL regional configurations;
- independent rock-physics ground truth;
- exact-Zoeppritz PS01–PS05 and FULL-stack generation;
- physical-consistency validation;
- virtual-well extraction;
- English and Portuguese user guides;
- visual examples and quick-validation artifacts.

## What is not delivered

The repository does not contain proprietary Petrobras measurements, proprietary field coordinates, or a reconstruction of a real reservoir model. The Búzios and SEAL models are synthetic geological analogues designed for methodological experiments.

## Recommended review path

1. Read `README.md`.
2. Inspect the visual examples in `docs/figures/`.
3. Review `docs/User_Guide_PT.pdf` or `docs/User_Guide_EN.pdf`.
4. Run the quick validation.
5. Generate the full-resolution models if desired.
6. Extract one or more virtual wells and compare causal inputs, elastic truth and seismic response.

## Distribution status

This repository is maintained as a **private institutional delivery**. Access should be limited to the project team and the designated Petrobras technical reviewers until an explicit decision is made regarding licensing and public release.
