# Evaluation

> **Fill this in after you run the evaluation yourself.** Nothing below is a result until you paste real numbers.

## Evaluation set (17 companies, chosen to be difficult)

Defined in `evaluation/companies.json`.

| Kind | Companies |
|---|---|
| Large listed companies | Infosys, Tata Consultancy Services, Reliance Industries, Tesla |
| Indian startups / listed startups | Zerodha, Razorpay, Freshworks, Nykaa |
| Small or little-known | Jaipur Rugs, Kerala Ayurveda Limited, Sunrise Tooling Private Limited |
| Shared or ambiguous names | Apollo, Mercury, Delta, Phoenix |
| Companies that do not exist | Zorblax Quantum Frogs Pvt Ltd, Blorptek Nanosystems Limited |

## How to run

```
python -m evaluation.evaluate                       # all 17 (long; may need several sittings on the free tier)
python -m evaluation.evaluate --only Infosys,Apollo,Zorblax Quantum Frogs Pvt Ltd --max-sections 3
```

This writes `evaluation/results.json` and `evaluation/results.md`. Paste the metrics here:

## Metrics (from the evaluation script)

| Metric | Definition | Result |
|---|---|---|
| Identification accuracy | run ended in the status expected for that company kind | TODO |
| Not-found accuracy | non-existent companies returned `not_found` with no report | TODO |
| Ambiguity detection | shared names returned `needs_clarification` | TODO |
| Citation validity rate | claims whose URL was fetched and whose quote is on that page | TODO |
| Claim support rate | kept claims marked `supported` by the verifier | TODO |
| Share removed by verifier | claims removed / claims checked | TODO |
| Average cost / time | from the run usage report | TODO |

## Manual review notes

Open 3 to 4 `runs/<id>/brief.md` files, click 5 or more cited links per brief and check the claim against the page.

| Company | Claims checked by hand | Wrong or unsupported | Notes |
|---|---|---|---|
| TODO | | | |

## Failures found and what I changed

See `evaluation/failures_log.md`; copy the final list here. Examples already found while building:

1. Wikipedia returned 403 -> descriptive User-Agent.
2. DuckDuckGo ad links with no `https://` were fetched -> dropped at search.
3. Claims carried details their quote did not contain ("July 2, Pune") -> separate verifier, year guard.
4. Verifier answers could not be matched to claims (different id/verdict formats) -> normalisation, positional match, re-ask.
5. Gemini 503 "high demand" crashed a run -> retry with waits.
6. Gemini retired the auto-picked model name (404) -> `GEMINI_MODEL` setting.

## What I would change with more time

TODO (suggestions: PDF reading, a paid search API, section-level parallelism, a second verifier model, a recent-news date filter).
