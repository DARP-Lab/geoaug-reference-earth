# GeoAug Reference Earth

Synthetic geological and geophysical benchmarks for the Petrobras Data Augmentation project, developed at DeepLab, Institute of Geosciences, Unicamp, under Cooperation Agreement No. 0050.0126254.24.9.

**Authors:** Emilson Pereira Leite, José Paulo Marchezi, and Maike Antonio Faustino dos Santos. See [authors and ORCIDs](AUTHORS.md).

## How to cite

Leite, E. P.; Marchezi, J. P.; dos Santos, M. A. F. *GeoAug Reference Earth*, version 1.1.0 (GeoAug Benchmark v8). 2026. Research software. https://doi.org/10.5281/zenodo.25427730

Structured metadata are provided in [CITATION.cff](CITATION.cff), with a [BibTeX entry](CITATION.bib). Version **1.1.0** identifies the software package; **v8** identifies the benchmark implementation under `v8/`.

## Current benchmark: v8

The [v8 code and reproduction guide](v8/README.md) cover the Búzios carbonate (3 × 3 km) and Sergipe–Alagoas/SEAL siliciclastic (5 × 5 km) synthetic reference Earths. Version 8 uses continuous facies membership, multivariate petrophysical checks, independently calculated elastic reference properties and exact-Zoeppritz seismic products.

The definitive v8 evidence reports Búzios **32/32** and SEAL **27/27** full-resolution validation gates passing. Three quick regression tests also pass. Búzios calibration uses 16,585 simultaneous DT–DTS–RHOB samples from 11 real wells; only aggregate calibration statistics, not the raw logs, are committed here.

From the repository root:

```bash
pip install -r v8/requirements.txt
cd v8
python -m unittest discover -s tests -v
python scripts/run_v8_npy.py --scenario all --profile quick --stage all --output outputs/quick_validation_npy
```

For full-resolution NPY generation and validation, run `bash run_v8_full_models.sh` from `v8/` on Linux/macOS, or `run_v8_full_models.bat` on Windows. This generates multi-gigabyte outputs locally.

The definitive package shared with the project team contains the PDF guides, source/evidence archive, compact validation data and reconstruction instructions. The approximately 22 GB of full regional arrays are generated from the code and are not committed to this repository.

## Earlier implementation

The v1.0.0 code, examples and commands remain at their original root paths. Its [original README](docs/README_v1.0.0.md) documents those interfaces, including `run_full_models.sh`, `run_full_models.bat` and `scripts/generate_models.py`. The v8 implementation lives under `v8/`, so existing v1.0.0 commands continue to work.

## License and archival publication

Original software, scripts, tests and configuration files are licensed under [BSD-3-Clause](LICENSE). Original documentation, figures and distributed compact synthetic example/validation data are licensed under [CC BY 4.0](LICENSES/CC-BY-4.0.txt); see the [scope of the licenses](LICENSES/README.md).

The initial archival package contains the v8 source, configurations, documentation and compact validation evidence. The full regional arrays are reproducible outputs rather than files included in that source archive. Version DOI: [10.5281/zenodo.25427730](https://doi.org/10.5281/zenodo.25427730). Publication date: 2026-12-19. See the [publication package](docs/PUBLIC_RELEASE_DRAFT.md).

