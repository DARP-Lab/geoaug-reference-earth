# Validation rules

The v8 validator is intentionally stricter than checking marginal histograms.

## Hard closure gates

- mineral fractions close to 1;
- fluid saturations close to 1;
- pore-family fractions close to 1;
- compliant < reference < stiff aspect ratios;
- positive and geophysically plausible velocities and densities.

## Physical reconstruction gates

- density must close against porosity, matrix density and fluid density;
- Vp and Vs must reconstruct from Ksat, Gdry and density;
- global porosity-Vp, porosity-Vs and porosity-density trends must be negative;
- global Vp-Vs, Vp-density and Vs-density coherence must be positive;
- porosity-Vp and porosity-density trends must remain negative in every sufficiently represented facies;
- for porosity-Vs, the median trend across facies must be negative and no facies may show a clearly positive reversal. This avoids forcing carbonate facies with different pore shapes onto one line.

## Crossplot continuity and facies gates

- the populated region (sometimes called the statistical *support*) is the portion of a crossplot where samples actually occur. The central 98% of each porosity-Vp, porosity-Vs and porosity-density crossplot must form one predominantly connected populated region rather than isolated islands;
- a held-out nearest-centroid classifier using only porosity, Vp, Vs and density must have balanced facies accuracy below 0.92;
- at least 10% of samples must lie in gradual facies-transition regions (`facies_confidence < 0.75`);
- median facies entropy (in nats) must exceed 0.15.

These gates detect the failure mode in which correlations are negative inside each facies but the full population consists of artificial, nearly deterministic clusters.

## Scenario-specific gates

### Búzios

Increasing dolomite fraction should, in aggregate, increase effective matrix density because dolomite is the denser carbonate end member in the benchmark.

The Búzios realization is also compared with 11 real wells (16,585 simultaneous QC-valid DT-DTS-RHOB samples). Correlations rho-Vp, rho-Vs and Vp-Vs must remain inside empirical acceptance intervals, and median density, Vp and Vs must remain close to the observed values while allowing controlled OOD tails.

### SEAL

Increasing cement should stiffen the dry frame in aggregate. Increasing gas saturation should reduce effective fluid bulk modulus.

## Spatial anti-tiling diagnostic

The top surface is compared after a 1 km lateral shift. v8 must not exhibit exact repeated 1 km blocks. This is a diagnostic for the direct-regional design.

## Seismic gates

When seismic is present, all six outputs must exist:

- PS01
- PS02
- PS03
- PS04
- PS05
- FULL

FULL is generated directly over 0-40 degrees and is not the arithmetic mean of the overlapping partial stacks.

## Terminology: quick validation

The reduced 31 x 31 profile is called **quick validation** in the scientific/user documentation. In software engineering this type of fast end-to-end check is often called a *smoke test*. The CLI still accepts `--profile smoke` only as a backward-compatible alias, but `--profile quick` is the preferred user-facing command. It verifies that the complete generation/validation chain runs and that key physical constraints are satisfied; it is **not** a substitute for validation of the full-resolution realization.

## Release criterion

The release is accepted only when both scenarios pass the quick-validation gates, the unit tests pass, the full-resolution reports pass, and `scripts/build_v8_manifest.py` creates a verifiable inventory of the exact source, figures, reports and arrays from the same run.
