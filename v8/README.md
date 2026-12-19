# GeoAug Benchmark v8

Software package: **GeoAug Reference Earth 1.1.0**. Benchmark implementation: **GeoAug Benchmark v8**.

Version DOI: [10.5281/zenodo.25427730](https://doi.org/10.5281/zenodo.25427730). Publication date: 2026-12-19.

## Integrated regional 3D geological-geophysical benchmark

Version 8 is the definitive benchmark architecture for the Petrobras Data Augmentation project. It corrects the artificial facies islands diagnosed in v7, adds multivariate validation of porosity, Vp, Vs and density, and was calibrated against simultaneous DT-DTS-RHOB data from 11 Búzios wells. This directory is self-contained for source generation and quick tests; the large regional arrays and PDF guides are supplied separately to the project team.

### Full-resolution domains

- **Búzios carbonate analogue:** 3 km × 3 km, 151 × 151 lateral cells, `dx = dy = 20 m`.
- **SEAL deep-water siliciclastic analogue:** 5 km × 5 km, 251 × 251 lateral cells, `dx = dy = 20 m`.
- **Native rock/property vertical grid:** `dz = 0.30 m`.
- **Native seismic domain:** regular absolute TWT, `dt = 2 ms`.

## Central design principle

The benchmark is causal rather than a collection of independently sampled volumes:

```text
regional geology + stratigraphy
            ↓
hard facies labels + continuous facies membership / depositional elements
            ↓
mineralogy + pore system + porosity + fluids + diagenesis/compaction
            ↓
matrix and fluid effective properties
            ↓
truth rock-physics operator
            ↓
Kdry, Gdry, Ksat, density, Vp, Vs
            ↓
exact-Zoeppritz AVO-PP forward modelling
            ↓
PS01–PS05 + FULL stack
```

Reference values for each facies are blended with continuous facies-membership weights and modulated by continuous geological latent fields. Hard facies labels remain available for interpretation, but no longer select independent deterministic property packages.

## What changed from v7

- removed hard `argmax -> property lookup` discontinuities;
- added `facies_confidence` and `facies_entropy` diagnostics;
- added global and within-facies validation for porosity-Vp, porosity-Vs and porosity-density;
- added Vp-Vs, Vp-density and Vs-density coherence gates;
- added diagnostics that verify whether the populated region of each crossplot is connected, without isolated clusters;
- added a facies-separability gate to detect nearly deterministic clusters;
- added a verifiable file inventory that detects missing, altered or stale source, evidence and generated-array files.

## Búzios real-log calibration

The definitive Búzios generator was checked against 16,585 simultaneous QC-valid DT-DTS-RHOB samples from 11 real wells. The reference pooled correlations are `rho-Vp = 0.844`, `rho-Vs = 0.828` and `Vp-Vs = 0.922`. The full-resolution v8 realization obtained `0.857`, `0.841` and `0.913`, respectively. The benchmark uses spatially correlated dry-frame variability to match the observed scatter while retaining exact density, Gassmann and elastic-velocity closure. The repository includes an aggregate calibration summary without raw well logs or per-well identifiers.

## Avoiding inverse crime

The exported DEM-ready variables (pore fractions and aspect ratios) are **not** used as a DEM truth generator. The truth operators are deliberately different:

- **Búzios truth:** self-consistent mineral mixture + diagenesis-dependent critical-porosity frame + patchy-saturation blend.
- **SEAL truth:** contact / constant-cement hybrid + continuous brine/oil/gas saturation + Gassmann.

This allows DEM, soft-sand, constant-cement and related candidate models to be evaluated against an independent ground truth.

## Directory layout

```text
GeoAug_Benchmark_v8/
├── README.md
├── requirements.txt
├── configs/
│   ├── buzios_3x3km.json
│   └── seal_5x5km.json
├── src/geoaug_v8/
│   ├── config.py
│   ├── constants.py
│   ├── fields.py
│   ├── generator.py
│   ├── physics.py
│   ├── seismic.py
│   └── validation.py
├── scripts/
│   ├── run_v8_regional.py
│   ├── validate_v8.py
│   ├── validate_v8_npy.py
│   ├── run_v8_npy.py
│   ├── extract_virtual_wells_npy.py
│   ├── export_npy.py
│   └── extract_virtual_wells_v8.py
├── examples/
│   ├── load_rpm_inputs.py
│   └── inspect_model.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATA_DICTIONARY.md
│   ├── RPM_INPUTS.md
│   ├── VALIDATION_RULES.md
│   ├── REPRODUCIBILITY.md
│   └── MODEL_LIMITATIONS.md
├── schemas/
│   └── variable_catalog.json
├── tests/
│   ├── test_v8_quick_validation.py
│   └── test_v8_virtual_well_extractor.py
└── outputs/
    ├── quick_validation/
    └── full_resolution_models/
```

## One-command generation

From the package root:

```bash
python scripts/run_v8_regional.py --scenario all --profile full --stage all
```

For a fast end-to-end test:

```bash
python scripts/run_v8_regional.py --scenario all --profile quick --stage all --output outputs/quick_validation
```

Individual stages can be rerun using `--stage physical`, `--stage seismic`, or `--stage validate`.

## Main output format

The **recommended full-resolution backend is an organized NPY directory tree**, because the final regional volumes are multi-gigabyte and this backend is much faster to generate and trivial to load in Python, MATLAB or other environments.

Typical full-resolution roots:

```text
outputs/full_resolution_models/buzios/Buzios_3x3km_v8/
outputs/full_resolution_models/seal/SEAL_5x5km_v8/
```

Use:

```bash
python scripts/run_v8_npy.py --scenario all --profile full --stage all
```

An HDF5 backend is retained for reduced-grid quick-validation tests, compact demonstrations and workflows that benefit from a single-file container (`scripts/run_v8_regional.py`).

## Seismic visualization convention

All seismic amplitude images must use either:

- the standard **blue-white-red** seismic scale, symmetric about zero; or
- wiggle traces when they improve interpretation.

Petrophysical and elastic properties use appropriate scientific sequential/diverging colormaps instead.


## Complete virtual-well extraction

The full-resolution NPY backend includes a complete vertical-well extractor. A virtual well is the nearest `(x,y)` grid column, sampled on the common `dz = 0.30 m` property grid.

Single well:

```bash
python scripts/extract_virtual_wells_npy.py \
  outputs/full_resolution_models/buzios/Buzios_3x3km_v8 \
  --x-m 1200 --y-m 1800 --well-name BUZ_W01 \
  --output wells/BUZ_W01.csv
```

Default `--mode complete` exports geology, mineralogy, pore-system/DEM inputs, fluids, diagenetic/frame variables, RPM inputs, independent ground truth and PS01-PS05 + FULL depth-aligned seismic in one CSV. A sidecar `*_metadata.json` records actual grid coordinates, indices, top/base, sampling, units and the role of each column.

Useful options:

- `--mode rpm`: conditioning variables and DEM/RPM inputs only (recommended for rock-physics modelling workflows);
- `--include-native-time-seismic`: also write PS01-PS05 + FULL on the native TWT axis;
- `--locations-csv ... --output-dir ...`: batch extraction using a CSV with `name,x_m,y_m`.

See the one-page guide: `docs/GUIA_1P_EXTRACAO_POCOS_VIRTUAIS.md`.

## Validation and provenance

```bash
python -m unittest discover -s tests -v
python scripts/build_v8_manifest.py
```

The original definitive package has its own checksum inventory, including arrays not committed here. Rebuild the manifest against a complete local package after generating its quick-validation arrays.

The committed evidence includes the full-resolution Búzios and SEAL validation reports (32/32 and 27/27 gates), the quick-validation summary, and the Búzios real-log calibration statistics. The raw real-well logs and the approximately 22 GB of regional synthetic arrays are not in this repository.

## Repository integration

The `v8/` prefix in the GitHub repository keeps the earlier v1.0.0 implementation and commands available at the repository root. Run commands in this document from the `v8/` directory. The software version is 1.1.0; the benchmark implementation is v8. Authorship is recorded in [AUTHORS.md](../AUTHORS.md). The source uses [BSD-3-Clause](../LICENSE); original documentation and distributed compact data use [CC BY 4.0](../LICENSES/CC-BY-4.0.txt), with [scope specified here](../LICENSES/README.md). See the [publication package](../docs/PUBLIC_RELEASE_DRAFT.md) for the archival scope.
