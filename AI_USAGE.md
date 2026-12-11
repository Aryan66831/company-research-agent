# AI usage

> **Edit this file so every sentence is true for you.** It is read together with the live review,
> where you must explain and change your own code without AI tools.

## Tools used and for what

- **Claude (chat assistant):** step-by-step guidance for the whole project; first versions of most modules
  (`schemas`, `search`, `fetch`, `llm`, `identify`, `planner`, `research`, `extract`, `verify`, `pipeline`, API, UI, evaluation script, tests)
  and the first drafts of these documents. I ran every step on my own machine and pasted back the real output and errors.
- **Gemini (the model inside the agent):** identification, query writing, page selection, claim extraction, verification.
- TODO: list any other tool you used (Copilot, Cursor, ChatGPT...).

## Places where the AI produced wrong or poor code, and how I found and fixed them

1. **Verification trusted the quote check.** The first design only checked that a quote existed on the page. Running it on Infosys
   showed claims like "founded July 2, 1981 in Pune" attached to a quote that said only "1981". Fix: separate verifier pass,
   year guard in code, and unit tests for partial/unsupported/unverified cases.
2. **Verifier answers were matched too strictly.** A whole section came back "unverified: no usable answer" although Gemini had replied,
   because the code required exact ids and the exact word "supported". Fix: clean ids, normalise verdict wording, match by position,
   re-ask in small batches; tests added.
3. **Search and fetch assumed a clean web.** DuckDuckGo sponsored links without `https://` were fetched, Wikipedia returned 403 to a generic
   User-Agent, and a 503 from Gemini crashed a run. Fixes: filter non-http results, descriptive User-Agent, retry with waits.
4. **Model name picked automatically was retired** (404 "no longer available to new users"). Fix: `GEMINI_MODEL` in `.env`.
5. TODO: add any problem you found yourself.

## What I wrote or redesigned myself

TODO: be specific and honest, for example: "I chose the 8-section structure and the rule that unfound sections say so; I changed the
budget so it is checked between sections; I wrote the evaluation list of companies; I read every file and can explain the verifier."
Do not list anything you did not do.
