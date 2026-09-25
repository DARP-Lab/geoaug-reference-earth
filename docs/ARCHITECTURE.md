# architecture

## Regional benchmark scope

The benchmark covers 3 × 3 km for Búzios and 5 × 5 km for SEAL. Geological dimensions are expressed in physical units, and the same causal state supports petrophysical, rock-physics and seismic products throughout the regional domains.

## Source-of-truth hierarchy

The native truth is the **depth-domain geological/petrophysical state on the 0.30 m grid**. Seismic is a forward-modelled observation of that state.

### Búzios causal state

- regional structural surfaces;
- BVE100 / BVE200 / BVE300 stratigraphic zones;
- six carbonate lithofacies;
- calcite, dolomite and clay fractions;
- porosity and brine/oil saturation;
- three pore families and their DEM-ready aspect ratios;
- diagenesis and critical-porosity state;
- effective matrix and fluid properties.

### SEAL causal state

- regional structural surfaces;
- four stratigraphic zones;
- channel / lobe / background depositional elements;
- five siliciclastic lithofacies;
- quartz, clay and calcite-cement fractions;
- porosity and brine/oil/gas saturations;
- three pore families and DEM-ready aspect ratios;
- compaction, cement and contact-stress state;
- effective matrix and fluid properties.

## Geological scale is expressed in metres

Correlation ranges, channel widths, lobe dimensions and structural wavelengths are expressed in physical distance. Increasing the number of grid cells no longer stretches the geological objects.

## Truth physics vs candidate physics

GeoAug Reference Earth separates **inputs** from **truth outputs**. This is critical for rock-physics modelling workflows.

A candidate DEM model should use the `/rpm_inputs`, `/pore_system`, `/mineralogy`, `/fluids`, `/geology`, and `/diagenesis` groups. It should predict quantities such as `Kdry`, `Gdry`, `Vp` or `Vs`, which can then be compared with `/truth`.

The candidate must not read `/truth` during prediction.

## Native domains

- Geological/petrophysical truth: regular TVDSS depth grid (`dz=0.30 m`).
- Seismic: regular absolute TWT (`dt=2 ms`).
- `mapping/twt_s(x,y,z)` connects both domains trace by trace.
- Depth-aligned seismic is a convenience product derived from the native TWT seismic, not a separate forward simulation.
