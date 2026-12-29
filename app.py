"""Streamlit user interface. Run with:  streamlit run app.py"""

import hashlib
import os
import queue
import re
import threading
import time

import streamlit as st

from agent import DEPTHS, MODELS, AllModelsBusy, NoSearchResults, research
from styles import CSS, HERO

st.set_page_config(page_title="AI Research Agent", page_icon="🔬", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(HERO, unsafe_allow_html=True)

CACHE_SECONDS = 3600
EXAMPLES = [
    "How AI is changing farming in Pakistan",
    "Solar energy for homes in 2026",
    "Career paths for computer science graduates",
]


@st.cache_resource
def shared_memory():
    """Shared by all visitors: saved reports, model pauses and a queue limit."""
    return {"reports": {}, "cooldowns": {}, "slots": threading.BoundedSemaphore(3)}


def server_key() -> str:
    try:
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return os.getenv("GEMINI_API_KEY", "")


def run_research(topic, depth, language, api_key):
    """Run the agent in a background thread and show live progress."""
    memory = shared_memory()
    cache_key = (topic.lower(), depth, language)
    saved = memory["reports"].get(cache_key)
    if saved and time.time() - saved["time"] < CACHE_SECONDS:
        return saved

    if not memory["slots"].acquire(blocking=False):
        st.warning("Many people are researching right now. Please try again in a minute.")
        return None

    events: queue.Queue = queue.Queue()
    outcome: dict = {}
    # Model limits belong to an API key, so keep a separate list for each key
    key_id = hashlib.sha256(api_key.encode()).hexdigest()
    cooldowns = memory["cooldowns"].setdefault(key_id, {})

    def worker():
        try:
            outcome["result"] = research(topic, depth, language, api_key, cooldowns, events.put)
        except Exception as error:
            outcome["error"] = error
        finally:
            memory["slots"].release()

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    with st.status("Your agent is researching...", expanded=True) as status:
        while thread.is_alive() or not events.empty():
            try:
                st.write(events.get(timeout=0.3))
            except queue.Empty:
                pass
        failed = "error" in outcome
        status.update(
            label="Research stopped" if failed else "Report ready!",
            state="error" if failed else "complete",
            expanded=False,
        )

    error = outcome.get("error")
    if isinstance(error, AllModelsBusy):
        st.error("No Gemini model could answer right now. Open the details below to see why.")
        with st.expander("Technical details", expanded=True):
            st.code("\n\n".join(error.details), language=None, wrap_lines=True)
    elif isinstance(error, NoSearchResults):
        st.error("Web search returned nothing. Wait a minute and try again, or use a simpler topic.")
    elif error:
        if any(word in str(error).lower() for word in ("api key", "api_key", "permission_denied", "401", "403")):
            st.error("Your Gemini API key was rejected. Please check it.")
        else:
            st.error("Something went wrong. Please try again.")
            print(f"Research error: {error!r}")  # visible in the Streamlit Cloud logs
    if error:
        return None

    result = {**outcome["result"], "topic": topic, "time": time.time()}
    memory["reports"][cache_key] = result
    while len(memory["reports"]) > 100:  # keep memory use small
        memory["reports"].pop(next(iter(memory["reports"])))
    return result


def use_example(text):
    st.session_state.topic = text


# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    own_key = st.text_input(
        "Your Gemini API key (optional)", type="password",
        help="Use your own free key if the shared limit is used up. It is not saved.",
    )
    st.markdown("[Get a free key](https://aistudio.google.com/apikey)")
    st.divider()
    st.caption("Model order: " + " → ".join(MODELS))
    st.caption("Free-tier requests may be used by Google to improve its products. Do not enter private information.")

# ---------- Main form ----------
st.caption("Try an example:")
for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES):
    column.button(example, on_click=use_example, args=(example,), use_container_width=True)

with st.form("research_form"):
    topic = st.text_input(
        "Research topic", key="topic", max_chars=200,
        placeholder="e.g. The impact of AI on education",
    )
    left, right = st.columns(2)
    depth = left.selectbox("Report length", list(DEPTHS), index=1)
    language = right.selectbox("Language", ["English", "Urdu"])
    submitted = st.form_submit_button("🚀 Start research", type="primary", use_container_width=True)

if submitted:
    api_key = own_key.strip() or server_key()
    if len(topic.strip()) < 3:
        st.warning("Please type a topic first.")
    elif not api_key:
        st.error("No API key found. Add one in the sidebar, or in your app's Secrets.")
    else:
        result = run_research(" ".join(topic.split()), depth, language, api_key)
        if result:
            st.session_state.result = result

# ---------- Report (kept on screen after downloads and reruns) ----------
result = st.session_state.get("result")
if result:
    st.divider()
    words = len(result["report"].split())
    a, b, c = st.columns(3)
    a.metric("Words", words)
    b.metric("Sources", len(result["sources"]))
    c.metric("Reading time", f"{max(1, round(words / 200))} min")
    st.caption(f"Topic: {result['topic']}  •  Written by {result['model']}  •  AI can be wrong, so check important facts.")

    def clean(title):
        return re.sub(r"[\[\]<>\n]", " ", title).strip()

    source_list = "\n".join(
        f"{number}. [{clean(title)}](<{url}>)"
        for number, (url, title) in enumerate(result["sources"].items(), 1)
    )

    report_tab, source_tab = st.tabs(["📄 Report", "🔗 Sources"])
    with report_tab:
        with st.container(border=True):
            st.markdown(result["report"])
    with source_tab:
        st.markdown(source_list)

    file_name = re.sub(r"[^a-z0-9]+", "-", result["topic"].lower()).strip("-") or "report"
    st.download_button(
        "⬇️ Download report",
        data=f"{result['report']}\n\n## Sources\n\n{source_list}\n",
        file_name=f"{file_name}.md",
        mime="text/markdown",
        use_container_width=True,
    )
