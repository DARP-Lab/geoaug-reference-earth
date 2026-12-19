# GeoAug publication package

## Identity and authors

- Software: **GeoAug Reference Earth 1.1.0**.
- Benchmark: **GeoAug Benchmark v8**.
- Authors, in order: **Emilson Pereira Leite; José Paulo Marchezi; Maike Antonio Faustino dos Santos**.
- ORCIDs and citation formats: [AUTHORS.md](../AUTHORS.md), [CITATION.cff](../CITATION.cff), and [CITATION.bib](../CITATION.bib).
- Baseline repository commit inspected: `4172f3299aba12eb94b58a1ed4fe8e5c490856cb`.

## Reserved archival record

The GitHub repository is public. Zenodo draft [25427730](https://zenodo.org/uploads/25427730) has explicitly reserved version DOI **10.5281/zenodo.25427730** for GeoAug Reference Earth **1.1.0**, containing GeoAug Benchmark **v8**. The publication date prepared for this record is **2026-12-19**. The DOI remains reserved until publication is confirmed; reservation does not establish that the DOI already resolves.

## Initial public deposit

The proposed first deposit is a source-code package, with configuration files, documentation, compact validation evidence and tools to extract virtual wells. It includes the self-contained `v8/` implementation, citation and authorship files, acknowledgments, release notes and the adopted license texts.

The Búzios and SEAL full-resolution arrays total approximately 22 GB and are generated locally from the included code. They are not part of this initial package. They can be deposited later as a linked dataset record if a separate distribution is desired.

## Adopted licenses

| Material | License |
|---|---|
| Original software, scripts and configuration files | [BSD-3-Clause](https://opensource.org/license/bsd-3-clause) |
| Original documentation and distributed compact synthetic data | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

These licenses were selected by the project coordinator on 19 December 2026. They permit reuse and adaptation, including commercial reuse, subject to their respective attribution/notice conditions. The full texts and scope are included in LICENSE and LICENSES/.

## Prepared record description

GeoAug Reference Earth v1.1.0 provides the GeoAug Benchmark v8 generators, configurations, validation evidence, and virtual-well extraction tools for two synthetic reservoir scenarios: a Búzios carbonate analogue and a deep-water siliciclastic analogue of the Sergipe–Alagoas Basin. Regional geology and stratigraphy control facies membership, mineralogy, porosity, fluids, and diagenetic properties. Constitutive operators distinct from differential effective medium models generate the elastic reference volumes. Exact Zoeppritz forward modelling produces five angle stacks and a full stack. Virtual wells combine geological, petrophysical, elastic, and seismic information with sampling and unit metadata. The software supports controlled evaluation of data augmentation and inversion and reproducible generation of regional arrays. It includes aggregate calibration statistics and excludes raw field logs.

Acknowledgment: supported by Petrobras under Cooperation Agreement No. 0050.0126254.24.9, within the project Data Augmentation Vinculado a Modelos de Física de Rochas, at DeepLab, Institute of Geosciences, Unicamp.

The [Zenodo metadata draft](publication/zenodo-metadata.json) records the reserved DOI 10.5281/zenodo.25427730 and the publication date 2026-12-19. It is a preparation file and is not evidence that the Zenodo record has been published.

## Verification completed for this preparation

- All 55 files in the v8 baseline were retrieved and checked against their Git blob identifiers.
- The v8 source tree contains no LAS/DLIS field logs or regional binary volumes. The real-log calibration summary contains aggregate counts and correlations rather than individual well logs or field coordinates.
- Source text and relevant metadata/documentation were screened for common credentials and identifiers. This source-package review is not a claim about every object in the entire historical repository.
- Three environment-specific logo paths in `v8/scripts/make_virtual_well_guide.py` were replaced by optional paths relative to the package. This change affects document generation only.
- Existing scientific validation evidence is included unchanged. The publication preparation does not constitute a new execution of the full-resolution benchmark.

## Final publication sequence

1. License terms and notices are complete: BSD-3-Clause for original code and CC BY 4.0 for original documentation and distributed compact data.
2. Build and verify the source archive and its checksums from the reviewed commit.
3. Publish the intended source package through an approved public repository or a Zenodo software record, preserving the exact version identifier.
4. For GitHub–Zenodo integration, enable the repository in Zenodo before creating the intended tagged release. A repository visibility change exposes repository history as well as the current tree, so the public source package and the scope of a public repository are separate choices.
5. After publishing Zenodo record 25427730, verify the version DOI 10.5281/zenodo.25427730 and its landing page, update this preparation status, and use that DOI in Maike's paper.

## Version citation

Leite, E. P.; Marchezi, J. P.; dos Santos, M. A. F. *GeoAug Reference Earth*, version 1.1.0 (GeoAug Benchmark v8). 2026. Research software. https://doi.org/10.5281/zenodo.25427730

The citation metadata and source archive include this explicitly reserved version DOI. Publication of the Zenodo record is still to be confirmed.

