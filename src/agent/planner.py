"""Step 4: turn a confirmed company into a research plan."""
from datetime import date

from pydantic import BaseModel, Field

from src.agent.llm import ask_llm, parse_json
from src.agent.schemas import CompanyCandidate, SectionName

SYSTEM = "You plan web research about companies. Reply with JSON only."

# The question each section must answer. Kept in code so no section can be forgotten.
SECTION_QUESTIONS = {
    SectionName.OVERVIEW: "What does the company do, when was it founded, where is it based, and how big is it?",
    SectionName.PRODUCTS: "What products and services does the company offer?",
    SectionName.BUSINESS_MODEL: "How does the company make money, and who are its customers?",
    SectionName.LEADERSHIP: "Who founded the company and who are its current leaders?",
    SectionName.FUNDING: "How is the company funded, and what are its public financials (funding rounds, revenue, valuation)?",
    SectionName.NEWS: "What notable news has there been about the company in the last 12 months?",
    SectionName.COMPETITORS: "Who are the company's main competitors?",
    SectionName.RISKS: "What risks, controversies, lawsuits or red flags are reported about the company?",
}


class PlanItem(BaseModel):
    section: SectionName
    question: str
    queries: list[str] = Field(min_length=1)


class ResearchPlan(BaseModel):
    company_name: str
    items: list[PlanItem]


def fallback_queries(name: str) -> dict[SectionName, list[str]]:
    """Plain template queries. Used when the AI plan is missing or broken."""
    year = date.today().year
    return {
        SectionName.OVERVIEW: [f"{name} company overview", f"{name} founded headquarters employees"],
        SectionName.PRODUCTS: [f"{name} products and services"],
        SectionName.BUSINESS_MODEL: [f"{name} business model revenue customers"],
        SectionName.LEADERSHIP: [f"{name} founders CEO leadership team"],
        SectionName.FUNDING: [f"{name} funding rounds investors", f"{name} revenue annual results"],
        SectionName.NEWS: [f"{name} news {year}", f"{name} latest announcements"],
        SectionName.COMPETITORS: [f"{name} competitors alternatives"],
        SectionName.RISKS: [f"{name} controversy lawsuit risks", f"{name} layoffs regulatory issues"],
    }


def _prompt(company: CompanyCandidate) -> str:
    keys = ", ".join(f'"{s.value}"' for s in SectionName)
    return f"""Today is {date.today().isoformat()}.
Plan web searches for a research brief on this company:
Name: {company.name}
Website: {company.website}
Country: {company.country}
About: {company.description}

For each of these sections write 1 to 3 short, specific web search queries: {keys}.
Rules:
- Every query must include the company name so results are about the right company.
- For "recent_news" focus on the last 12 months.
- Do not invent facts. Queries are only questions to search for.

Reply with JSON only: an object whose keys are the section names above and whose values are lists of query strings."""


def make_plan(company: CompanyCandidate):
    """Return (ResearchPlan, usage). Never fails: falls back to template queries."""
    usage = {"input_tokens": 0, "output_tokens": 0}
    ai_queries = {}
    try:
        out = ask_llm(_prompt(company), system=SYSTEM, json_mode=True)
        usage["input_tokens"], usage["output_tokens"] = out["input_tokens"], out["output_tokens"]
        data = parse_json(out["text"])
        if isinstance(data, dict):
            ai_queries = data
    except Exception:
        pass  # use fallback queries for everything

    defaults = fallback_queries(company.name)
    items = []
    for section in SectionName:
        raw = ai_queries.get(section.value, [])
        queries = []
        if isinstance(raw, list):
            for q in raw:
                if isinstance(q, str) and q.strip():
                    q = q.strip()
                    if company.name.lower() not in q.lower():
                        q = f"{company.name} {q}"
                    queries.append(q)
        items.append(PlanItem(
            section=section,
            question=SECTION_QUESTIONS[section],
            queries=queries[:3] or defaults[section],
        ))
    return ResearchPlan(company_name=company.name, items=items), usage
