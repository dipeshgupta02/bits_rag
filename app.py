import base64
import html
import time
from pathlib import Path

import streamlit as st

from llm import LLMUnavailableError, stream_llm
from rag import (NO_CITATION_NOTE, SYSTEM_PROMPT, build_user_message, check_output,
                 is_refusal, known_courses, page_label, retrieve)

# ---------- Settings ----------
LOGO_PATH = Path(__file__).parent / "assets" / "bits-logo.png"
HAS_LOGO = LOGO_PATH.exists()
APP_TITLE = "BITS Goa Course Q&A"
APP_SUBTITLE = "Instant, cited answers from BITS Goa course handouts and lecture slides."
DISCLAIMER = "Unofficial student project · not affiliated with or endorsed by BITS Pilani."
BUSY_MESSAGE = "The AI service is busy right now. Please try again in a minute."

# (icon, question) for the starter cards
EXAMPLE_QUESTIONS = [
    ("📊", "What is the mid-sem weightage in CS F213?"),
    ("🗓️", "When is the OS comprehensive exam?"),
    ("🧩", "What is an unbounded wildcard in Java generics?"),
    ("⚖️", "What happens if a student is caught cheating in OOP?"),
]
PILL_COLORS = ["sky", "amber", "crimson"]

st.set_page_config(page_title=APP_TITLE, page_icon=str(LOGO_PATH) if HAS_LOGO else "🎓",
                   layout="centered")

# ---------- Styling (BITS colours: amber = innovate, sky = achieve, crimson = lead) ----------
CSS = """
<style>
:root {
  --amber:#F2A900; --amber-2:#E59800; --sky:#6CB4EE; --crimson:#E31C25;
  --bg:#0B0E14; --bg-2:#111622; --card:#161C2A; --border:#26304A;
  --text:#E8ECF4; --muted:#8C97AD;
}
.stApp {
  background:
    radial-gradient(900px 420px at 50% -8%, rgba(242,169,0,0.13), transparent 65%),
    radial-gradient(700px 380px at 100% 100%, rgba(108,180,238,0.07), transparent 60%),
    var(--bg);
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: var(--bg-2); border-right: 1px solid var(--border); }

/* ----- hero (empty state) ----- */
.hero { text-align: center; padding: 1.5rem 0 1.2rem; }
.hero img { width: 104px; height: 104px; border-radius: 50%;
  box-shadow: 0 0 0 6px rgba(242,169,0,0.10), 0 0 48px rgba(242,169,0,0.35); }
.hero .emoji { font-size: 4rem; }
.hero h1 { font-size: 2.5rem; font-weight: 800; margin: 1rem 0 0.3rem; line-height: 1.15;
  background: linear-gradient(90deg, #FFE08A 0%, var(--amber) 55%, var(--amber-2) 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent; }
.hero p { color: var(--muted); font-size: 1.05rem; margin: 0; }
.brand-bar { display: flex; width: 132px; height: 4px; margin: 1rem auto 0; border-radius: 4px; overflow: hidden; }
.brand-bar span { flex: 1; }
.section-label { color: var(--muted); font-size: 0.78rem; font-weight: 700; letter-spacing: 0.08em;
  text-transform: uppercase; margin: 1.4rem 0 0.5rem; }

/* ----- starter cards = buttons in the main area ----- */
[data-testid="stColumn"] [data-testid="stButton"] button {
  width: 100%; min-height: 78px; padding: 0.9rem 1rem; text-align: left; justify-content: flex-start;
  background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 14px;
  transition: border-color .15s, box-shadow .15s, transform .15s; }
[data-testid="stColumn"] [data-testid="stButton"] button:hover {
  border-color: var(--amber); color: #fff; transform: translateY(-1px);
  box-shadow: 0 0 0 1px rgba(242,169,0,0.6) inset, 0 10px 28px rgba(242,169,0,0.14); }
[data-testid="stColumn"] [data-testid="stButton"] button p { white-space: normal; text-align: center; line-height: 1.35; }

/* ----- pills / badges ----- */
.pill { display: inline-block; padding: 2px 10px; margin: 2px 4px 2px 0; border-radius: 999px;
  font-size: 0.76rem; font-weight: 600; border: 1px solid; white-space: nowrap; }
.pill-amber   { color: var(--amber);   border-color: rgba(242,169,0,0.45);  background: rgba(242,169,0,0.10); }
.pill-sky     { color: var(--sky);     border-color: rgba(108,180,238,0.45); background: rgba(108,180,238,0.10); }
.pill-crimson { color: #FF6B72;        border-color: rgba(227,28,37,0.50);  background: rgba(227,28,37,0.12); }
.pill-muted   { color: var(--muted);   border-color: var(--border);         background: transparent; }

/* ----- query rewriting badge ----- */
.rewrite { display: inline-block; max-width: 100%; margin: 0 0 0.6rem; padding: 6px 12px; border-radius: 10px;
  background: rgba(242,169,0,0.08); border: 1px solid rgba(242,169,0,0.35); border-left: 3px solid var(--amber);
  color: var(--text); font-size: 0.85rem; }
.rewrite b { color: var(--amber); }

/* ----- callouts (guardrails, refusals, warnings, errors) ----- */
.callout { padding: 0.8rem 1rem; border-radius: 12px; border: 1px solid; margin: 0.2rem 0 0.4rem; }
.callout .label { font-size: 0.72rem; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 0.25rem; }
.callout-guard { background: rgba(108,180,238,0.08); border-color: rgba(108,180,238,0.40); }
.callout-guard .label { color: var(--sky); }
.callout-warn  { background: rgba(242,169,0,0.08); border-color: rgba(242,169,0,0.40); }
.callout-warn .label { color: var(--amber); }
.callout-error { background: rgba(227,28,37,0.10); border-color: rgba(227,28,37,0.45); }
.callout-error .label { color: #FF6B72; }
.callout .hint { color: var(--muted); font-size: 0.82rem; margin-top: 0.3rem; }

/* ----- source cards ----- */
.src-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px;
  padding: 0.75rem 0.9rem; margin-bottom: 0.6rem; }
.src-head { display: flex; justify-content: space-between; gap: 0.5rem; font-weight: 600; margin-bottom: 0.35rem; }
.src-head .num { color: var(--amber); margin-right: 0.35rem; }
.simbar { height: 4px; border-radius: 4px; background: var(--border); margin: 0.45rem 0 0.5rem; overflow: hidden; }
.simbar div { height: 100%; background: linear-gradient(90deg, var(--sky), var(--amber)); }
.src-preview { color: var(--muted); font-size: 0.84rem; line-height: 1.45; }

.meta { color: var(--muted); font-size: 0.76rem; margin-top: 0.2rem; }

/* ----- sidebar ----- */
.side-title { font-weight: 800; font-size: 1.05rem; margin-bottom: 0.1rem; }
.side-sub { color: var(--muted); font-size: 0.82rem; margin-bottom: 0.9rem; }
.side-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px;
  padding: 0.75rem 0.85rem; margin-bottom: 0.9rem; font-size: 0.86rem; color: var(--text); }
.side-head { color: var(--muted); font-size: 0.72rem; font-weight: 800; letter-spacing: 0.08em;
  text-transform: uppercase; margin: 0.2rem 0 0.45rem; }
.disclaimer { color: var(--muted); font-size: 0.72rem; margin-top: 1rem; }

/* ----- chat input ----- */
[data-testid="stChatInput"] { border-radius: 16px; }
[data-testid="stChatInput"]:focus-within { box-shadow: 0 0 0 1px var(--amber); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------- Small HTML helpers (always escape text we did not write ourselves) ----------
def esc(text):
    return html.escape(str(text))


def pill(text, color):
    return f'<span class="pill pill-{color}">{esc(text)}</span>'


def callout(kind, label, body, hint=""):
    hint_html = f'<div class="hint">{esc(hint)}</div>' if hint else ""
    st.markdown(f'<div class="callout callout-{kind}"><div class="label">{label}</div>'
                f'<div>{esc(body)}</div>{hint_html}</div>', unsafe_allow_html=True)


@st.cache_data
def logo_data_uri():
    """The logo as text that can go straight into an <img> tag."""
    return "data:image/png;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode()


def logo_html():
    if HAS_LOGO:
        return f'<img src="{logo_data_uri()}" alt="logo">'
    return '<div class="emoji">🎓</div>'


# ---------- Data shown for each retrieved chunk ----------
def to_source(chunk):
    return {
        "file": chunk["file"],
        "pages": page_label(chunk),
        "course": chunk["course"],
        "doc_type": chunk["doc_type"],
        "semester": chunk["semester"],
        "similarity": float(chunk["similarity"]),
        "preview": chunk["text"][:280] + "...",
    }


def render_sources(sources):
    if not sources:
        return
    with st.expander(f"📄 Sources ({len(sources)}) — what the answer is based on"):
        cards = []
        for number, s in enumerate(sources, start=1):
            percent = max(0, min(100, round(s["similarity"] * 100)))
            cards.append(
                '<div class="src-card">'
                f'<div class="src-head"><span><span class="num">[{number}]</span>{esc(s["file"])} · {esc(s["pages"])}</span>'
                f'<span class="meta">similarity {s["similarity"]:.2f}</span></div>'
                f'{pill(s["course"], "sky")}{pill(s["doc_type"], "amber")}{pill("sem " + str(s["semester"]), "crimson")}'
                f'<div class="simbar"><div style="width:{percent}%"></div></div>'
                f'<div class="src-preview">{esc(s["preview"])}</div>'
                '</div>'
            )
        st.markdown("".join(cards), unsafe_allow_html=True)


def render_assistant(message):
    """Draw one finished assistant message (used for the whole chat history)."""
    if message.get("understood_as"):
        st.markdown(f'<div class="rewrite">🔗 <b>Understood as</b> · {esc(message["understood_as"])}</div>',
                    unsafe_allow_html=True)

    kind = message["kind"]
    if kind == "answer":
        st.markdown(message["content"])
        if message.get("no_citation"):
            callout("warn", "⚠️ Unverified", NO_CITATION_NOTE)
    elif kind == "refusal":
        callout("guard", "🛡️ Grounded refusal", message["content"],
                "The answer is not in the course documents, so the assistant does not guess.")
    elif kind == "guardrail":
        callout("guard", "🛡️ Guardrail", message["content"])
    elif kind == "stopped":
        callout("warn", "⏹ Not answered",
                "A new question was asked before this one finished, so it was skipped. Ask it again.")
    else:
        callout("error", "⚠️ Service busy", BUSY_MESSAGE)

    render_sources(message.get("sources", []))
    if message.get("timing"):
        st.markdown(f'<div class="meta">⏱ {esc(message["timing"])}</div>', unsafe_allow_html=True)


# ---------- Button callbacks (they run BEFORE the script re-runs) ----------
def ask_example(question):
    st.session_state.pending_question = question


def clear_chat():
    st.session_state.messages = []
    st.session_state.last_question = None


# ---------- Session state ----------
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.last_question = None

# ---------- Sidebar ----------
if HAS_LOGO:
    st.logo(str(LOGO_PATH), size="large")

with st.sidebar:
    st.markdown(f'<div class="side-title">{APP_TITLE}</div>'
                '<div class="side-sub">RAG assistant · cited answers</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="side-card">Answers come <b>only</b> from official course handouts and slides, '
        'with a page citation for every fact. If the documents don\'t say it, the assistant says so.</div>',
        unsafe_allow_html=True)

    courses = known_courses()
    pills = "".join(pill(c, PILL_COLORS[i % len(PILL_COLORS)]) for i, c in enumerate(courses))
    st.markdown(f'<div class="side-head">Courses covered</div><div>{pills}</div>', unsafe_allow_html=True)

    st.markdown('<div class="side-head" style="margin-top:1rem">Tips</div>'
                '<div class="side-card">Use a course code (<b>CS F213</b>) or name (<b>OOP</b>, <b>OS</b>). '
                'Follow-ups like <i>"and the compre?"</i> work too.</div>', unsafe_allow_html=True)

    st.button("🗑️  Clear chat", on_click=clear_chat, width="stretch")
    st.markdown(f'<div class="disclaimer">{DISCLAIMER}</div>', unsafe_allow_html=True)

# ---------- Main area ----------
typed = st.chat_input("Ask about a course, e.g. What is the mid-sem weightage in CS F213?")
question = typed or st.session_state.pop("pending_question", None)

if not st.session_state.messages and not question:
    # Empty state: hero + starter cards
    st.markdown(
        f'<div class="hero">{logo_html()}<h1>{APP_TITLE}</h1><p>{APP_SUBTITLE}</p>'
        '<div class="brand-bar"><span style="background:#F2A900"></span>'
        '<span style="background:#6CB4EE"></span><span style="background:#E31C25"></span></div></div>',
        unsafe_allow_html=True)
    st.markdown('<div class="section-label">Try asking</div>', unsafe_allow_html=True)
    columns = st.columns(2)
    for i, (icon, example) in enumerate(EXAMPLE_QUESTIONS):
        with columns[i % 2]:
            st.button(f"{icon}  {example}", key=f"example_{i}", on_click=ask_example, args=(example,),
                      width="stretch")
    st.markdown(f'<div class="meta" style="text-align:center;margin-top:1.2rem">{DISCLAIMER}</div>',
                unsafe_allow_html=True)

USER_AVATAR = "🧑‍🎓"
BOT_AVATAR = str(LOGO_PATH) if HAS_LOGO else "🎓"

# Streamlit re-runs this whole file on every interaction, so redraw the history first
for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar=BOT_AVATAR if message["role"] == "assistant" else USER_AVATAR):
        if message["role"] == "assistant":
            render_assistant(message)
        else:
            st.markdown(message["content"])

if question:
    # If the last question never got an answer (a new one was asked while it was running), say so
    if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
        st.session_state.messages.append({"role": "assistant", "kind": "stopped", "content": ""})
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(question)

    with st.chat_message("assistant", avatar=BOT_AVATAR):
        start = time.perf_counter()
        with st.spinner("Searching the handouts..."):
            early_reply, chunks, used_question = retrieve(question, st.session_state.last_question)
        search_seconds = time.perf_counter() - start

        understood_as = used_question if used_question != question.strip() else None
        if understood_as:
            st.markdown(f'<div class="rewrite">🔗 <b>Understood as</b> · {esc(understood_as)}</div>',
                        unsafe_allow_html=True)

        message = {"role": "assistant", "understood_as": understood_as, "sources": [], "timing": ""}
        if early_reply:
            message.update(kind="guardrail", content=early_reply)       # guardrail: no AI call
        else:
            try:
                start = time.perf_counter()
                # Show the answer word by word while the AI writes it
                reply = st.write_stream(stream_llm(SYSTEM_PROMPT, build_user_message(used_question, chunks)))
                answer_seconds = time.perf_counter() - start
                if is_refusal(reply):
                    message.update(kind="refusal", content=reply)
                else:
                    message.update(kind="answer", content=reply,
                                   no_citation=check_output(reply) != reply,      # guardrail 4
                                   sources=[to_source(c) for c in chunks])
                message["timing"] = f"search {search_seconds:.1f}s · answer {answer_seconds:.1f}s"
            except LLMUnavailableError as error:
                print(f"LLM unavailable: {error}", flush=True)   # shows the real reason in the server logs
                message.update(kind="error", content="")

    st.session_state.last_question = used_question
    st.session_state.messages.append(message)
    st.rerun()      # redraw everything from history, with the final styling