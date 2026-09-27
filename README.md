# GeoAug Reference Earth

**Integrated regional 3-D geological, petrophysical, rock-physics and seismic synthetic benchmark**

Developed in the Petrobras Data Augmentation project by DeepLab — Laboratory of Geophysics, Institute of Geosciences, Unicamp, with financial support from Petrobras under Cooperation Agreement No. 0050.0126254.24.9.

> **Important:** the benchmark contains synthetic analogues. It does not reproduce proprietary field geometry and does not contain proprietary coordinates or measured Petrobras data.

## What this repository provides

GeoAug Reference Earth is a **fully observed synthetic 3-D reference Earth** designed so that geology, facies, mineralogy, pore system, porosity, fluids, diagenesis/frame state, elastic properties and seismic are mutually consistent.

The central causal sequence is:

```text
regional geology + stratigraphy
            ↓
facies + depositional elements
            ↓
mineralogy + pore system + porosity + fluids + diagenesis/frame
            ↓
matrix/fluid effective properties + independent rock-physics truth
            ↓
Kdry, Gdry, Ksat, density, Vp, Vs
            ↓
exact-Zoeppritz AVO-PP forward modelling
            ↓
PS01–PS05 + FULL stack
```

The **primary product is the Synthetic Reference Earth itself**. Benchmark experiments are optional downstream uses in which selected truth variables can be hidden, predicted, and then scored against the known reference.

## Regional domains

| Scenario | Geological analogue | Extent | Lateral grid | Native vertical sampling |
|---|---|---:|---:|---:|
| Búzios | Carbonate | 3 × 3 km | 151 × 151 | 0.30 m |
| SEAL | Deep-water siliciclastic | 5 × 5 km | 251 × 251 | 0.30 m |

Seismic products are generated on a regular absolute TWT axis at 2 ms and are also mapped back to the depth grid.

## Visual examples

The figures below are **reduced-grid quick-validation examples** generated with the same causal engine used by the full-resolution models. They are included for inspection and documentation; the scientific reference models are the full regional grids above.

### Búzios — porosity section

![Búzios porosity section](docs/figures/buzios_vertical_phi.png)

### SEAL — porosity section

![SEAL porosity section](docs/figures/seal_vertical_phi.png)

### Búzios — 3-D orthogonal porosity slices

![Búzios 3D porosity](docs/figures/buzios_3d_phi_slices.png)

### SEAL — 3-D orthogonal porosity slices

![SEAL 3D porosity](docs/figures/seal_3d_phi_slices.png)

### FULL-stack seismic examples

![Búzios full stack](docs/figures/buzios_vertical_full_stack.png)

![SEAL full stack](docs/figures/seal_vertical_full_stack.png)

Additional facies and Vp sections are available in [`docs/figures/`](docs/figures/).

## Repository structure

```text
geoaug-reference-earth/
├── README.md
├── requirements.txt
├── run_full_models.sh
├── run_full_models.bat
├── configs/
├── src/geoaug_reference/
├── scripts/
├── schemas/
├── tests/
├── examples/
├── quick_validation/
├── data/
└── docs/
    ├── User_Guide_EN.pdf
    ├── User_Guide_PT.pdf
    ├── ARCHITECTURE.md
    ├── DATA_DICTIONARY.md
    ├── RPM_INPUTS.md
    ├── VALIDATION_RULES.md
    ├── REPRODUCIBILITY.md
    ├── MODEL_LIMITATIONS.md
    ├── FIGURE_CATALOG.md
    ├── PETROBRAS_DELIVERY_NOTE.md
    └── figures/
```

## Generate the full-resolution reference models

Install the dependencies:

```bash
pip install -r requirements.txt
```

Linux/macOS:

```bash
chmod +x run_full_models.sh
./run_full_models.sh
```

Windows:

```bat
run_full_models.bat
```

Or run explicitly:

```bash
python scripts/generate_models.py \
  --scenario all \
  --profile full \
  --stage all \
  --output outputs/full_resolution_models
```

Expected model roots:

```text
outputs/full_resolution_models/buzios/Buzios_3x3km/
outputs/full_resolution_models/seal/SEAL_5x5km/
```

## Quick validation

For a fast end-to-end QA run:

```bash
python scripts/generate_models.py \
  --scenario all \
  --profile quick \
  --stage all \
  --output outputs/quick_validation
```

Quick validation is a reduced-grid implementation test. It does **not** replace validation of the full-resolution regional models.

## Virtual wells

A virtual well is a vertical column extracted from the common 0.30 m property grid.

```bash
python scripts/extract_virtual_wells_npy.py \
  outputs/full_resolution_models/buzios/Buzios_3x3km \
  --x-m 1200 --y-m 1800 \
  --well-name BUZ_W01 \
  --output wells/BUZ_W01.csv
```

See [`docs/GUIA_1P_EXTRACAO_POCOS_VIRTUAIS.pdf`](docs/GUIA_1P_EXTRACAO_POCOS_VIRTUAIS.pdf).

## What is ground truth?

The model explicitly stores independent reference quantities such as:

```text
Kdry, Gdry, Ksat, rho_sat, Vp, Vs, Ip, Is, Vp/Vs
```

alongside causal inputs such as:

```text
facies, mineral fractions, porosity, pore fractions, pore aspect ratios,
fluid saturations, Kmatrix, Gmatrix, rho_matrix, Kfluid, rho_fluid,
diagenesis/cementation/compaction variables
```

Candidate methods such as DEM, soft-sand or constant-cement can therefore be evaluated **without using the truth variables as inputs**.

## Possible benchmark experiments

The reference Earth can support multiple experimental designs without changing the underlying synthetic Earth:

- rock-physics forward-model comparison;
- inversion versus known truth;
- data augmentation versus no augmentation;
- well-based blind validation;
- spatial ID/OOD tests;
- geological/petrophysical OOD tests;
- uncertainty and calibration studies.

These are **optional experimental layers**. They are not required to construct the Reference Earth.

## QA status

The institutional v1.0.0 delivery has passed deterministic reduced-grid end-to-end QA for both Búzios and SEAL, including NPY and HDF5 validation, seismic generation and virtual-well extraction. See the [technical QA report](QA_REPORT.md) for the tested scope and limitations.

## Documentation

- [English Design and User Guide](docs/User_Guide_EN.pdf)
- [Guia de Projeto e Usuário — Português](docs/User_Guide_PT.pdf)
- [Architecture](docs/ARCHITECTURE.md)
- [Data dictionary](docs/DATA_DICTIONARY.md)
- [RPM / DEM inputs](docs/RPM_INPUTS.md)
- [Validation rules](docs/VALIDATION_RULES.md)
- [Reproducibility](docs/REPRODUCIBILITY.md)
- [Model limitations](docs/MODEL_LIMITATIONS.md)
- [Technical QA report](QA_REPORT.md)

## Dataset distribution

The full-resolution volumes are multi-gigabyte and should **not** be committed to GitHub. The recommended release architecture is:

- **GitHub:** source code, documentation, tests, examples and small quick-validation artifacts;
- **Zenodo:** immutable release archive and DOI, including selected datasets or dataset manifests;
- **large full-resolution volumes:** Zenodo record when size permits, or an institutional/project data repository linked from the DOI record.

See [`data/README.md`](data/README.md) and [`docs/GITHUB_ZENODO_RELEASE_PLAN.md`](docs/GITHUB_ZENODO_RELEASE_PLAN.md).

## Citation

A draft citation file is provided in [`CITATION.cff`](CITATION.cff).

## Institutional delivery, access and release status

This repository is the **private institutional v1.0.0 delivery** prepared for Petrobras under Cooperation Agreement No. 0050.0126254.24.9. External access is restricted to designated Petrobras technical reviewers.

**No public reuse license is asserted here.** Licensing, authorship, dataset terms and any later public GitHub/Zenodo release must be confirmed separately.

See [`LICENSE_STATUS.md`](LICENSE_STATUS.md).

## Acknowledgment

This work was supported by Petrobras under Cooperation Agreement No. 0050.0126254.24.9.
