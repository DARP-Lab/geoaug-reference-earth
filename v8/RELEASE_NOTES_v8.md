# GeoAug Benchmark v8.0 — definitive release

Software package: **GeoAug Reference Earth 1.1.0**. Benchmark implementation: **GeoAug Benchmark v8**.

Version DOI: [10.5281/zenodo.25427730](https://doi.org/10.5281/zenodo.25427730). Publication date: 2026-12-19.

## Purpose

v8 corrects the artificial facies islands identified in the v7 porosity-velocity-density crossplots and makes preservation of the joint porosity, Vp, Vs and density structure an explicit release requirement.

## Generator changes

- Hard facies labels are retained for interpretation.
- Facies-conditioned reference values are blended using continuous soft membership weights.
- Búzios dry-frame variability was recalibrated against 16,585 simultaneous DT-DTS-RHOB samples from 11 real wells.
- Three spatially correlated frame fields now represent common, bulk-specific and shear-specific unresolved pore/diagenetic variability.
- Porosity, saturation, mineralogy, cement, pore-family fractions and aspect ratios remain modulated by continuous geological latent fields.
- `geology/facies_confidence` and `geology/facies_entropy` are exported as diagnostics.
- SEAL facies proportions were rebalanced so that all five facies are represented in quick validation.

## New scientific gates

- global porosity-Vp, porosity-Vs and porosity-density trends;
- global Vp-Vs, Vp-density and Vs-density coherence;
- worst represented-facies porosity-Vp, porosity-Vs and porosity-density trends;
- absence of isolated clusters in the three principal porosity crossplots;
- held-out nearest-centroid facies separability from porosity, Vp, Vs and density;
- soft-transition and facies-entropy diagnostics.

## Reproducibility changes

- one-command quick generation and validation;
- built-in `unittest` regression suite without a mandatory HDF5 dependency;
- verifiable file inventory covering source files, evidence files and every generated quick-validation array;
- NPY is the recommended backend; HDF5 remains optional.

## Release status

This package is the **definitive v8 release**. Both quick-validation scenarios pass, all regression tests pass, the Búzios full-resolution scenario passes all 32 gates, and the real-log comparison is included as release evidence. The SEAL full-resolution run and its validation report are also included in the release evidence.
