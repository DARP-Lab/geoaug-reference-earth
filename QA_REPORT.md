# GeoAug Reference Earth — QA report

**QA date:** 2026-09-27  
**Repository:** `DARP-Lab/geoaug-reference-earth`  
**Delivery version:** `v1.0.0`  
**Distribution status:** private institutional Petrobras–UNICAMP delivery  
**Cooperation Agreement:** 0050.0126254.24.9

## Summary

The repository was checked as an independent delivery copy. The operational project material used by the research team was not modified.

The QA focused on code integrity, deterministic quick validation, NPY/HDF5 consistency, virtual-well extraction, seismic products, documentation links and release terminology.

## Automated tests

```text
pytest -q
3 passed
```

Python source, scripts, tests and examples also passed byte-code compilation.

## NPY quick validation

Both scenarios were regenerated from the repository code using:

```bash
python scripts/generate_models.py \
  --scenario all \
  --profile quick \
  --stage all \
  --output outputs/quick_validation
```

Both validators returned **PASS**. The full 180-trace validation reproduced the packaged `quick_validation/QUICK_VALIDATION_SUMMARY.json` metrics exactly.

### Búzios

- mineral closure max error: 1.1920929e-07
- fluid closure max error: 0
- pore closure max error: 1.1920929e-07
- aspect-ratio ordering fraction: 1.0
- median within-facies corr(phi,Vp): -0.96595
- median within-facies corr(phi,rho): -0.99351
- corr(dolomite,rho_matrix): 0.81055
- seismic products PS01–PS05 + FULL: present

### SEAL

- mineral closure max error: 1.1920929e-07
- fluid closure max error: 1.1920929e-07
- pore closure max error: 1.1920929e-07
- aspect-ratio ordering fraction: 1.0
- median within-facies corr(phi,Vp): -0.90516
- median within-facies corr(phi,rho): -0.99619
- corr(cement,Kdry): 0.97592
- corr(Sg,Kfluid): -0.51467
- seismic products PS01–PS05 + FULL: present

## HDF5 backend

Reduced-grid HDF5 models were also generated and independently validated for both scenarios. Both returned **PASS**, including mineral/fluid/pore closure, elastic reconstruction, conditional physical relationships and the six seismic products.

## Seismic QA

For the regenerated quick-validation models:

- all FULL-stack samples were finite;
- Búzios FULL-stack RMS amplitude: approximately 0.103;
- SEAL FULL-stack RMS amplitude: approximately 0.145;
- FULL differs numerically from the arithmetic mean of the overlapping partial stacks, as intended;
- seismic displays use the blue-white-red convention centered at zero.

## Virtual-well extraction

The NPY extractor was tested in both modes:

- `complete`: causal inputs + truth + depth-aligned seismic;
- `rpm`: causal/RPM inputs only, without truth targets.

Native-time PS01–PS05 + FULL export was also tested successfully.

## Documentation QA

- all relative Markdown links checked in the staged repository resolved correctly;
- English and Portuguese user guides contain 9 A4 pages each;
- the one-page virtual-well guide is present;
- figure files opened successfully;
- public-facing text contains no `v7` terminology and no legacy 1 × 1 km development-history language;
- public terminology uses `v1.0.0`, `quick validation`, and `full-resolution models`.

## Corrections made during QA

- standardized the quick-validation output path to `outputs/quick_validation`;
- corrected two wording defects in the Portuguese report generator;
- corrected paths to packaged example virtual wells;
- updated release notes/checklist to describe v1.0.0 as a private institutional delivery rather than a public release;
- refreshed institutional wording and Cooperation Agreement references;
- added automated checksum regeneration.

## Scope of this QA

The reduced-grid profile uses the same causal generation and forward-modelling code as the full-resolution profile and is suitable for end-to-end reproducibility testing.

The complete 3 × 3 km Búzios and 5 × 5 km SEAL multi-gigabyte realizations were **not regenerated end-to-end during this QA session** because of their storage and runtime cost. The full-resolution scripts, configuration paths and storage layout were checked, while physical and seismic execution was exercised through the deterministic reduced-grid profile.

## Delivery status

Subject to the access permissions chosen by the project coordinator, the repository is technically suitable for private review by the designated Petrobras reviewers. Any future public GitHub/Zenodo release still requires explicit decisions on licensing, dataset terms, authors/contributors and public dissemination.
