"""Web interface. Start the API first, then:  streamlit run src/ui/app.py"""
import os
import time

import httpx
import pandas as pd
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Company Research Agent", layout="wide")
st.title("Company Research Agent")
st.caption("Every claim in the brief links to a source and is checked against that source's text.")


def start(name, website, country, max_seconds, max_tokens, max_cost):
    body = {"company_name": name, "website": website or None, "country": country or None,
            "max_seconds": int(max_seconds), "max_tokens": int(max_tokens), "max_cost_usd": float(max_cost)}
    r = httpx.post(f"{API}/research", json=body, timeout=15)
    r.raise_for_status()
    st.session_state["run_id"] = r.json()["run_id"]


with st.form("start"):
    name = st.text_input("Company name")
    c1, c2 = st.columns(2)
    website = c1.text_input("Website (optional)")
    country = c2.text_input("Country (optional)")
    b1, b2, b3 = st.columns(3)
    max_seconds = b1.number_input("Max seconds", 30, 3600, 300)
    max_tokens = b2.number_input("Max tokens", 5_000, 2_000_000, 200_000, step=10_000)
    max_cost = b3.number_input("Max cost (USD)", 0.01, 10.0, 0.50)
    go = st.form_submit_button("Research")

if go and name.strip():
    try:
        start(name.strip(), website, country, max_seconds, max_tokens, max_cost)
    except Exception as e:
        st.error(f"Could not reach the API at {API}. Is it running? ({e})")

run_id = st.session_state.get("run_id")
if run_id:
    st.write(f"Run: `{run_id}`")
    box = st.empty()
    data = {}
    while True:
        try:
            data = httpx.get(f"{API}/runs/{run_id}", timeout=15).json()
        except Exception as e:
            box.error(f"API not reachable: {e}")
            break
        if data["status"] == "running":
            last = data["progress"][-1] if data["progress"] else "starting"
            box.info(f"Working: {last}  |  sections done: {data['sections_done']}  |  tokens: {data['tokens']}")
            time.sleep(1.5)
            continue
        box.empty()
        break

    brief = data.get("brief")
    if brief:
        status = brief["status"]
        if status == "needs_clarification":
            st.warning("Several companies match this name. Pick one:")
            for alt in brief["identity"]["alternatives"]:
                cols = st.columns([4, 1])
                cols[0].markdown(f"**{alt['name']}** ({alt.get('country') or '?'}): {alt['description']}")
                if cols[1].button("Use this", key=alt["name"]):
                    start(alt["name"], alt.get("website"), alt.get("country"), max_seconds, max_tokens, max_cost)
                    st.rerun()
        else:
            if status == "partial":
                st.warning(brief["status_message"])
                if st.button("Resume run"):
                    httpx.post(f"{API}/runs/{run_id}/resume", json={}, timeout=15)
                    st.rerun()
            if status == "failed":
                st.error(brief["status_message"])
                if st.button("Resume run"):
                    httpx.post(f"{API}/runs/{run_id}/resume", json={}, timeout=15)
                    st.rerun()
            md = httpx.get(f"{API}/runs/{run_id}/markdown", timeout=15)
            tab1, tab2, tab3 = st.tabs(["Brief", "JSON", "Trace"])
            tab1.markdown(md.text if md.status_code == 200 else "_no brief yet_")
            tab2.json(brief)
            trace = httpx.get(f"{API}/runs/{run_id}/trace", timeout=15).json()
            if trace:
                tab3.dataframe(pd.DataFrame(trace)[["step_no", "name", "tool", "input_summary", "output_summary",
                                                    "input_tokens", "output_tokens", "duration_seconds", "error"]])
    elif data.get("error"):
        st.error(data["error"])
