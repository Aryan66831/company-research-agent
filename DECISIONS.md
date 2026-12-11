# Design decisions

## 1. Write my own loop instead of using an agent framework
**Chosen:** plain Python functions (identify, plan, research, extract, verify) called by one pipeline.
**Rejected:** LangChain / LangGraph / CrewAI.
**Why:** the assignment requires that planning, the research loop and verification are mine, and I must explain every
line in the live review. A framework hides the control flow I am asked to defend. Plain functions are also easy to test
offline by replacing the LLM and the web with fakes (see `tests/`).

## 2. Let the model propose, let code decide
**Chosen:** the LLM groups search results into candidate companies, but plain Python makes the decision (one candidate =
chosen, several = ask the user, none = not found). Section coverage, query limits and budget checks are also code.
**Rejected:** asking the LLM "which company is meant?" and trusting the answer.
**Why:** model output varies from run to run; the rules that must always hold (never invent a report for a company that
does not exist, never skip a section) cannot depend on it.

## 3. Two-stage fact checking: quote check in code, then a separate verifier
**Chosen:** every claim must carry an exact quote that exists in the page text (checked in code); a separate LLM call then
judges the whole claim against the passage around the quote and can correct or remove it; a code guard catches years the
passage does not contain.
**Rejected:** (a) trusting the extractor; (b) only checking that the quote exists.
**Why:** the real run showed claims such as "founded July 2, 1981 in Pune" attached to a quote that said only "1981".
The quote check proves the quote exists, not that it supports the claim, so a second judge is needed.

## 4. Process one section at a time and save state after each
**Chosen:** research, extract and verify one section, then write `state.json`; budgets are checked between sections.
**Rejected:** run each stage over all sections, then the next stage.
**Why:** resume ("without repeating the steps already completed") and graceful partial results both become simple:
finished sections are stored whole and are skipped on resume; a stop leaves complete sections and clearly marked missing ones.
The cost is that a limit can be exceeded by up to one section.

## 5. Free, keyless search (DuckDuckGo via ddgs) and Gemini free tier
**Chosen:** `ddgs` for search, one low-cost Gemini model for all LLM calls.
**Rejected:** Tavily / Serper (extra sign-up, quota); a local model through Ollama.
**Why:** the assignment says API spend should be small and the project must run from the README in under ten minutes.
Search is isolated in `search.py`, so a better provider can replace it by changing one function. A local model would be
slower and weaker at the exact-quote and JSON work the verifier depends on.
