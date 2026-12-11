# Failures found and fixes

| # | Found | Cause | Fix |
|---|-------|-------|-----|
| 1 | Wikipedia page returned 403 | Generic User-Agent is blocked | Descriptive User-Agent with repo link for wikipedia.org |
| 2 | Agent tried to fetch `/go/v1/...` links | DuckDuckGo sponsored redirects have no https:// | Search drops any URL not starting with http |
| 3 | Scribd page about "Infosys" rejected | Page text did not contain the company name (correct behaviour) | None needed |
| 4 | Infosys annual-report PDF rejected as "too little text" | The page reader handles HTML only | Known limitation |
| 5 | Claims held details their quote did not contain | The quote check proves the quote exists, not that it supports the claim | Separate verifier pass + year guard |
| 6 | Run crashed on Gemini 503 | No retry for temporary errors | `ask_llm` retries 429/500/503/504 with waits |
| 7 | A whole section "unverified: no usable answer" although Gemini replied | Code required exact ids and verdict words | Normalise ids and verdicts, match by position, re-ask |
| 8 | Auto-picked model name rejected (404) | Google retires model names | `GEMINI_MODEL` setting |
| 9 | "Business model" got 0 pages in first full run | Search returned nothing and the loop gave up | Retry once with broader queries |
| 10 | "Competitors" dropped all claims | Exact quote matching failed on punctuation and table pipes | Punctuation-tolerant quote check; dropped quotes shown in trace |
| 11 | Official founders page rejected as "maybe a different company" | Page text did not repeat the company name | Pages on the company's own domain skip the name check |
| 12 | 403 from G2, MarketBeat, CorpDigest, TheCompanyCheck | Sites block automated readers | Not worked around; listed as a limitation |
| 13 | Full run stopped as PARTIAL at 300 s after 6 of 8 sections | Search and page fetching took 25 to 58 s per section | Budget feature working; full runs use `--max-seconds 900`; resume finished the rest |
| 14 | Could not resume with a bigger budget from the command line | `--resume` reused the old limits | `--resume` accepts new limits |
| 15 | Evaluation lost all results if interrupted | Results written only at the end | Saved after every company, merged across runs, `--skip-done` |
| 16 | Full evaluation: Freshworks and Phoenix returned `not_found` with cost $0.0000 (no model call) | DuckDuckGo failed or rate-limited after many runs; code treated a FAILED search as "no results = company does not exist" | `web_search` can raise `SearchUnavailable`; identification waits and retries (10 s, 30 s); if search stays down the run ends as FAILED (resumable) and says this does not mean the company does not exist. Blorptek also cost $0.0000, so its correct `not_found` may have been luck and is re-run |
| 17 | Full evaluation: Mercury produced a brief about one company instead of asking which | The model merged unrelated companies that share the name into one candidate | Prompt now says unrelated same-name companies are different and must each be listed (up to 6). Re-evaluated after the change (see EVALUATION.md); the fix was made after seeing this failure, so the first-run numbers are kept next to the re-run numbers |
| 18 | Open question: 0 of about 170 claims were removed by the verifier | Either extraction is already conservative (claims are close to their quotes) or the verifier is lenient on subtle changes | The self-test shows it rejects a wrong number and an invented fact; subtle errors are only covered by manual review |
