GeoAug Benchmark v8 - definitive code/documentation package

Software package: GeoAug Reference Earth 1.1.0
Version DOI: 10.5281/zenodo.25427730 (https://doi.org/10.5281/zenodo.25427730)
Publication date: 2026-12-19

START HERE:
1. README.md
2. docs/GUIA_1P_EXTRACAO_POCOS_VIRTUAIS.md
3. docs/RPM_INPUTS.md
4. docs/FOLDER_STRUCTURE.md

FAST QA:
  python scripts/run_v8_npy.py --scenario all --profile quick --stage all --output outputs/quick_validation_npy

FULL-RESOLUTION MODELS:
  Linux/macOS: bash run_v8_full_models.sh
  Windows: run_v8_full_models.bat

The full-resolution regional grids cover 3 x 3 km (Buzios) and 5 x 5 km (SEAL).
Both complete scenarios and all automated tests passed on 2026-11-16. See TEST_RESULTS_v8.txt and outputs/evidence/.
The original PDF guides are in the definitive private project package. Generate the large synthetic arrays locally using the full-resolution command above.
