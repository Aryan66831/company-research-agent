# Evaluation results

## Metrics

- **companies**: 3
- **identification_accuracy (all)**: 1.0
- **not_found_accuracy**: 1.0
- **ambiguity_detection**: 1.0
- **known_company_success**: 1.0
- **citation_validity_rate**: 1.0
- **claim_support_rate (kept claims marked supported)**: 1.0
- **claims_removed_by_verifier_share**: 0.0
- **avg_cost_usd**: 0.00125
- **avg_seconds**: 67.6

## Per company

| Company | Kind | Expected | Got | OK | Claims | Valid cites | Supported | Removed | Cost $ | Sec |
|---|---|---|---|---|---|---|---|---|---|---|
| Infosys | large listed company | found | completed | yes | 16 | 16 | 16 | 0 | 0.0034 | 142 |
| Apollo | shared name | ambiguous | needs_clarification | yes | 0 | 0 | 0 | 0 | 0.0002 | 30 |
| Zorblax Quantum Frogs Pvt Ltd | company that does not exist | not_found | not_found | yes | 0 | 0 | 0 | 0 | 0.0001 | 31 |