# GeoAug publication record

## Published software

**GeoAug Reference Earth 1.1.0**, containing **GeoAug Benchmark v8**, was published on **19 December 2026**.

- Version DOI: [10.5281/zenodo.25427730](https://doi.org/10.5281/zenodo.25427730).
- Archived record: https://zenodo.org/records/25427730.
- Public repository: https://github.com/DARP-Lab/geoaug-reference-earth.
- Source package: [GeoAug_Reference_Earth_v1.1.0_source.zip](https://zenodo.org/records/25427730/files/GeoAug_Reference_Earth_v1.1.0_source.zip?download=1).

The Zenodo record is published and its files are openly accessible. The record was deposited directly; automatic GitHub–Zenodo archiving was not enabled for this repository.

## Authors and citation

Authors, in order: **Emilson Pereira Leite; José Paulo Marchezi; Maike Antonio Faustino dos Santos**. ORCIDs are recorded in [AUTHORS.md](../AUTHORS.md).

Leite, E. P.; Marchezi, J. P.; dos Santos, M. A. F. (2026). *GeoAug Reference Earth*, version 1.1.0 (GeoAug Benchmark v8). Research software. Zenodo. https://doi.org/10.5281/zenodo.25427730

Use the version DOI for work relying on this release. Structured formats are provided in [CITATION.cff](../CITATION.cff) and [CITATION.bib](../CITATION.bib).

## Archive scope and licenses

The archive contains the self-contained v8 source code, configurations, documentation, virtual-well extraction tools, regression tests and compact validation evidence. The approximately 22 GB of full regional arrays are generated locally and are not included in this source archive. Only aggregate calibration statistics are distributed; raw field logs are excluded.

Original software, scripts, tests and configuration files use **BSD-3-Clause**. Original documentation, figures and distributed synthetic data use **CC BY 4.0**. Third-party materials and institutional trademarks retain their own rights. Full texts and scope are in [LICENSE](../LICENSE) and [LICENSES/](../LICENSES/).

## Verification

The source package contains 68 files. Its ZIP CRCs and all 67 entries in the internal checksum manifest were verified, as were the citation schema, author order and ORCIDs. The uploaded file's checksum matches the prepared archive.

- Archive size: 118,304 bytes.
- SHA-256: `c94883047103db083b4f5e7a9e0f6897447ec3cd7ee2e314422a38639d89d3be`.
- MD5 shown by Zenodo: `3bdb04c4df5aba6da0a7d1a07a6e94ce`.

A static review covered all 43 commits reachable from the two pre-publication branches through baseline commit `4172f3299aba12eb94b58a1ed4fe8e5c490856cb`, including 150 text versions and 26 binaries. No raw field logs, real well identifiers, geographic coordinates or credentials were identified in those versioned materials. This was a static review, not a forensic certification. An old environment-specific path remains in Git history; the current guide generator uses package-relative paths.

Existing full-resolution scientific validation evidence is preserved: Búzios 32/32 checks and SEAL 27/27 checks. The publication preparation did not rerun the full regional models. The repository regression checks passed.

## Acknowledgment

Supported by Petrobras under Cooperation Agreement No. 0050.0126254.24.9, within the project Data Augmentation Vinculado a Modelos de Física de Rochas, at DeepLab, Institute of Geosciences, UNICAMP.
