import streamlit as st

from db import get_connection
from rag import answer, is_refusal, page_label
from search import get_known_courses

st.set_page_config(page_title="BITS Goa Course Q&A", page_icon="📚")


@st.cache_data(ttl=600)   # ask the database at most once every 10 minutes
def load_courses():
    with get_connection() as conn:
        return sorted(get_known_courses(conn))


def to_source(chunk):
    """Keep only what the page needs to show for one retrieved chunk."""
    return {
        "label": f"{chunk['file']}, {page_label(chunk)}",
        "details": f"{chunk['course']} {chunk['doc_type']} · semester {chunk['semester']} "
                   f"· similarity {chunk['similarity']:.2f}",
        "preview": chunk["text"][:300] + "...",
    }


def show_sources(sources):
    if sources:
        with st.expander(f"📄 Sources ({len(sources)})"):
            for number, source in enumerate(sources, start=1):
                st.markdown(f"**[{number}] {source['label']}**  \n{source['details']}")
                st.caption(source["preview"])


def show_reply(content):
    if content.startswith("[LLM error"):
        st.error("The AI service is busy right now. Please try again in a minute.")
    else:
        st.markdown(content)


# ---------- Sidebar ----------
with st.sidebar:
    st.header("About")
    st.write("Ask questions about BITS Pilani Goa course handouts and slides. "
             "Answers come **only** from these documents, with page citations.")
    st.subheader("Courses covered")
    for course in load_courses():
        st.markdown(f"- {course}")
    st.caption("Tip: mention the course code (CS F213) or name (OOP).")
    if st.button("🗑️ Clear chat"):
        st.session_state.messages = []
        st.rerun()

# ---------- Main page ----------
st.title("📚 BITS Goa Course Q&A")

if "messages" not in st.session_state:
    st.session_state.messages = []      # the chat history for this browser tab

# Streamlit re-runs this whole file on every interaction, so redraw the history first
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            show_reply(message["content"])
            show_sources(message["sources"])
        else:
            st.markdown(message["content"])

question = st.chat_input("e.g. What is the mid-sem weightage in CS F213?")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the handouts..."):
            reply, chunks = answer(question)
        # Sources only for real answers: a refusal or an error didn't use them
        used_sources = not is_refusal(reply) and not reply.startswith("[LLM error")
        sources = [to_source(c) for c in chunks] if used_sources else []
        show_reply(reply)
        show_sources(sources)

    st.session_state.messages.append({"role": "assistant", "content": reply, "sources": sources})