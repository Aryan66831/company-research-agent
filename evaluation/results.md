# Evaluation results

## Metrics

- **companies**: 17
- **identification_accuracy (all)**: 1.0
- **not_found_accuracy**: 1.0
- **ambiguity_detection**: 1.0
- **known_company_success**: 1.0
- **citation_validity_rate**: 1.0
- **claim_support_rate (kept claims marked supported)**: 1.0
- **claims_removed_by_verifier_share**: 0.0
- **avg_cost_usd**: 0.00243
- **avg_seconds**: 152.3

## Per company

| Company | Kind | Expected | Got | OK | Claims | Valid cites | Supported | Removed | Cost $ | Sec |
|---|---|---|---|---|---|---|---|---|---|---|
| Infosys | large listed company | found | completed | yes | 16 | 16 | 16 | 0 | 0.0034 | 142 |
| Tata Consultancy Services | large listed company | found | completed | yes | 14 | 14 | 14 | 0 | 0.0035 | 168 |
| Reliance Industries | large listed company | found | completed | yes | 18 | 18 | 18 | 0 | 0.0048 | 292 |
| Tesla | large listed company | found | completed | yes | 17 | 17 | 17 | 0 | 0.0043 | 213 |
| Zerodha | Indian startup | found | completed | yes | 17 | 17 | 17 | 0 | 0.0036 | 336 |
| Razorpay | Indian startup | found | completed | yes | 17 | 17 | 17 | 0 | 0.0042 | 265 |
| Freshworks | Indian-origin listed company | found | completed | yes | 15 | 15 | 15 | 0 | 0.0037 | 113 |
| Nykaa | Indian listed startup | found | completed | yes | 11 | 11 | 11 | 0 | 0.0032 | 305 |
| Jaipur Rugs | small or little-known company | obscure | completed | yes | 16 | 16 | 16 | 0 | 0.0043 | 248 |
| Kerala Ayurveda Limited | small or little-known company | obscure | completed | yes | 5 | 5 | 5 | 0 | 0.0018 | 206 |
| Apollo | shared name | ambiguous | needs_clarification | yes | 0 | 0 | 0 | 0 | 0.0002 | 30 |
| Mercury | shared name | ambiguous | needs_clarification | yes | 0 | 0 | 0 | 0 | 0.0002 | 23 |
| Delta | shared name | ambiguous | needs_clarification | yes | 0 | 0 | 0 | 0 | 0.0002 | 33 |
| Phoenix | shared name | ambiguous | needs_clarification | yes | 0 | 0 | 0 | 0 | 0.0002 | 16 |
| Zorblax Quantum Frogs Pvt Ltd | company that does not exist | not_found | not_found | yes | 0 | 0 | 0 | 0 | 0.0001 | 31 |
| Blorptek Nanosystems Limited | company that does not exist | not_found | not_found | yes | 0 | 0 | 0 | 0 | 0.0001 | 12 |
| Sunrise Tooling Private Limited | company with very little public information | obscure | completed | yes | 14 | 14 | 14 | 0 | 0.0034 | 157 |