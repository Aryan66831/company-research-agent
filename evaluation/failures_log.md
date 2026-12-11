# Failures found and fixes

| # | Found | Cause | Fix |
|---|-------|-------|-----|
| 1 | Wikipedia page returned 403 | Generic User-Agent is blocked by Wikipedia | Descriptive User-Agent with repo link for wikipedia.org |
| 2 | Agent tried to fetch `/go/v1/...` links | DuckDuckGo sponsored redirect links have no https:// | Search drops any result whose URL does not start with http |
| 3 | Scribd page about "Infosys" rejected | Page text did not contain the company name (correct behaviour) | None needed: the same-name check works |
| 4 | Infosys annual report PDF rejected as "too little text" | trafilatura extracts HTML only, not PDFs | Known limitation, listed in README |
| 5 | Claims contained details not in their quote (e.g. "July 2, Pune", "cloud-based testing") | The quote check only proves the quote exists on the page, not that it supports the whole claim | Separate verifier pass judges each claim against the passage around its quote; partial claims are corrected, unsupported ones removed |
| 6 | Run crashed with 503 "high demand" from Gemini | Temporary overload on the provider side; no retry for server errors | ask_llm retries 429/500/503/504 with growing waits (3, 8, 20, 40 s) and still fails fast on bad keys or unknown models |
| 7 | Verifier marked a whole section "unverified: no usable answer" although Gemini replied | My code expected exact ids and exact verdict words ("supported"); Gemini returned other formats | Ids are cleaned ("[c1]" -> "c1"), verdict words are normalised, answers are matched by position if ids are unusable, unanswered claims are re-asked in batches of 2 |
| 8 | Model name auto-picked by the code was rejected (404, "no longer available to new users") | Google retires model names | Model name is set with GEMINI_MODEL in .env |
| 9 | First real Infosys run: "business model" section got 0 pages | Search returned nothing for that section and the loop gave up immediately | When a round finds nothing, retry once with broader queries (company + section name, company + question) |
| 10 | "Competitors" section dropped all claims (quote not on page) | Exact quote matching failed on punctuation and table pipes ("\| Headquarters \| Bengaluru, ... \|") | Quote check and passage lookup now ignore punctuation; dropped quotes are shown in the trace |
| 11 | Official page infosys.com/about/management-profiles/founders.html rejected as "maybe a different company" | The page text did not contain the company name | Pages on the company's own domain skip the name check |
| 12 | 403 from G2, MarketBeat, CorpDigest, TheCompanyCheck | Sites block automated readers | Not worked around (no disguise); other sources are used; listed as a limitation |
