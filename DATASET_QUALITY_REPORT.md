# Dataset quality report

Dataset version: `CHEMBL220-IC50-direct-1affe215032b`. ChEMBL AChE IC50 activities and binding assay metadata were retrieved from the public REST API. Raw payloads are in `data/raw/` and dated HTTP caches are in `data/cache/`.

## Counts

- raw: 10079
- invalid_smiles: 1
- excluded_endpoint_or_target: 0
- excluded_assay_or_organism: 197
- excluded_assay_confidence: 2668
- excluded_data_quality_flag: 1567
- excluded_value: 619
- accepted_measurements: 5027
- unique_molecules: 4515
- duplicate_measurements_consolidated: 469
- conflicting_replicates_over_1_log_unit: 43
- excluded_conflicting_molecules: 43
- dataset_version: CHEMBL220-IC50-direct-1affe215032b
- source_activity_retrieved_at: 2026-12-01T17:21:53.932924+00:00
- source_assay_retrieved_at: 2026-12-01T17:47:21.098395+00:00
- raw_unique_activity_ids: 10079
- unique_scaffolds: 2000
- largest_scaffold_count: 53
- assays_after_filter: 645
- baseline_unique_molecules: 648

## Activity distribution (pIC50)

- min: 4.000
- q25: 5.143
- median: 5.914
- q75: 6.924
- max: 10.961

## Filtering and interpretation

Only exact positive nM IC50 values for human ChEMBL220 binding assays with direct target assignment (confidence score 9, relationship D) were kept. Flagged potential duplicates, nonstandard rows, and records with validity comments were excluded. Structures were standardized by RDKit fragment parent and uncharging. Replicates of the same standardized structure were combined by median pIC50; compounds with replicate ranges over 1 log unit were excluded after counting. Different assays may still vary in protocol, conditions, and source. ChEMBL confidence score describes target assignment, not measurement precision.

ChEMBL documents the meaning of [assay confidence scores](https://chembl.gitbook.io/chembl-interface-documentation/frequently-asked-questions/chembl-data-questions) and the [direct target relationship filter](https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services). These are target-assignment quality filters, not independent evidence of experimental reproducibility.

The Phase 1 sample had 648 unique usable molecules from the first 1,000 API rows. Dataset sizes and model metrics are not directly comparable without an aligned evaluation split.

## Additional diagnostics

- raw_missing_smiles: 39
- raw_censored_relations: {'=': 7901, '>': 875, '<': 13, 'None': 1286, '~': 2, '>>': 2}
- raw_units: {'nM': 8723, 'None': 1265, 'ug.mL-1': 83, "10'3pM": 1, "10'6pM": 2, "10'5pM": 3, '10^-4microM': 2}
- singletons_scaffolds: 1343
- scaffolds_with_2_to_4_molecules: 468
- scaffolds_with_5_or_more_molecules: 189
- molecules_measured_in_multiple_assays: 162
- cross_assay_replicate_range_pic50_median: 0.1045588364057175
- cross_assay_replicate_range_pic50_q90: 0.5696689919001839

Assays retain protocol and source heterogeneity. The cross-assay range is a descriptive measure among retained structures, not an estimate of universal assay error.
