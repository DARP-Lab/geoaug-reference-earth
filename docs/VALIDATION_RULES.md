# Validation rules

The validator is intentionally stricter than checking marginal histograms.

## Hard closure gates

- mineral fractions close to 1;
- fluid saturations close to 1;
- pore-family fractions close to 1;
- compliant < reference < stiff aspect ratios;
- positive and geophysically plausible velocities and densities.

## Physical reconstruction gates

- density must close against porosity, matrix density and fluid density;
- Vp and Vs must reconstruct from Ksat, Gdry and density;
- within-facies porosity-Vp and porosity-density correlations must be negative in aggregate.

## Scenario-specific gates

### Búzios

Increasing dolomite fraction should, in aggregate, increase effective matrix density because dolomite is the denser carbonate end member in the benchmark.

### SEAL

Increasing cement should stiffen the dry frame in aggregate. Increasing gas saturation should reduce effective fluid bulk modulus.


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

The reduced 31 × 31 profile is called **quick validation**. It verifies that the complete generation/validation chain runs and that key physical constraints are satisfied; it is **not** a substitute for validation of the full-resolution realization.