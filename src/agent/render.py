"""Turn a ResearchBrief into readable Markdown. Every claim carries a source link."""
from src.agent.schemas import ClaimStatus, ResearchBrief, RunStatus


def _title(name: str) -> str:
    return name.replace("_", " ").title()


def brief_to_markdown(b: ResearchBrief) -> str:
    chosen = b.identity.chosen if b.identity else None
    name = chosen.name if chosen else b.request.company_name
    lines = [f"# Research brief: {name}", ""]

    if b.status == RunStatus.NOT_FOUND:
        lines += ["**No report was generated.** The company could not be found.", "",
                  f"Reason: {b.status_message or 'no credible results'}", ""]
        return "\n".join(lines + _footer(b, []))
    if b.status == RunStatus.NEEDS_CLARIFICATION:
        lines += ["**Several companies match this name. Please choose one:**", ""]
        for c in (b.identity.alternatives if b.identity else []):
            lines.append(f"- **{c.name}** ({c.country or 'country unknown'}): {c.description} {c.website or ''}")
        return "\n".join(lines + [""] + _footer(b, []))
    if b.status == RunStatus.PARTIAL:
        lines += [f"> **PARTIAL BRIEF.** {b.status_message}", ""]
    if b.status == RunStatus.FAILED:
        lines += [f"> **RUN FAILED.** {b.status_message} Completed sections are shown below; resume the run to continue.", ""]

    if chosen:
        lines += [f"*Identified as {chosen.name}"
                  + (f" ({chosen.website})" if chosen.website else "")
                  + f". {b.identity.reason}*", ""]

    urls: list[str] = []

    def ref(url: str) -> str:
        if url not in urls:
            urls.append(url)
        return f"[{urls.index(url) + 1}]({url})"

    for s in b.sections:
        lines += [f"## {_title(s.name.value)}", ""]
        if not s.claims and not s.conflicts:
            lines += [f"_No information found. {s.note or ''}_", ""]
            continue
        for c in s.claims:
            warn = " ⚠️ *unverified*" if c.status == ClaimStatus.UNVERIFIED else ""
            lines.append(f"- {c.text} {ref(c.source_urls[0])}{warn}")
        for conflict in s.conflicts:
            lines += ["", f"**Sources disagree: {conflict.topic}**"]
            for v in conflict.values:
                lines.append(f"- {v.value} {ref(v.source_url)} ({v.source_date or 'date unknown'})")
        lines.append("")
    return "\n".join(lines + _footer(b, urls))


def _footer(b: ResearchBrief, urls: list[str]) -> list[str]:
    out = ["---", ""]
    if urls:
        out += ["### Sources", ""] + [f"{i}. {u}" for i, u in enumerate(urls, 1)] + [""]
    u = b.usage
    out.append(f"*Run {b.run_id} · status: {b.status.value} · tokens: {u.input_tokens + u.output_tokens} "
               f"(in {u.input_tokens} / out {u.output_tokens}) · est. cost: ${u.estimated_cost_usd:.4f} "
               f"· time: {u.seconds_taken:.0f}s*")
    return out
