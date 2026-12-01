# Target discovery — Phase 4

The existing seven-entry target catalog and ChEMBL human protein verification remain the pathway for target-specific molecular evaluation. Phase 4 separately queries the Open Targets Platform GraphQL API for disease IDs and up to five ranked associated targets, caches the response with a 30-day freshness limit, and makes offline/unavailable status explicit. An association score is a source-specific evidence aggregation, not a therapeutic efficacy or causal score. Newly found targets do not inherit the AChE model.

| Disease ID | Five returned gene symbols | Catalog targets in workflow |
| --- | --- | ---: |
| Alzheimer’s `MONDO_0004975` | APP, PSEN1, PSEN2, APOE, ABCA7 | 3 |
| Parkinson’s `MONDO_0005180` | LRRK2, ATP13A2, SNCA, PRKN, PINK1 | 4 |
| Type 2 diabetes `MONDO_0005148` | KCNJ11, ABCC8, GCK, PPARG, HNF1A | 2 |

These are actual cached API responses used by the three Phase 4 runs, stored in `data/cache/` and summarized in `outputs/phase4/scenario_summary.json`. Every discovered entry has an Ensembl ID, symbol, name, score, source, and `computational_model: unavailable`. See the [official API documentation](https://platform-docs.opentargets.org/data-access/graphql-api) and [association documentation](https://platform-docs.opentargets.org/associations). The reported five are a bounded top slice, not comprehensive target discovery or expert validation.
