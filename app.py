import streamlit as st

from llm import LLMUnavailableError, stream_llm
from rag import (NO_CITATION_NOTE, SYSTEM_PROMPT, build_user_message, check_output,
                 is_refusal, known_courses, page_label, retrieve)

st.set_page_config(page_title="BITS Goa Course Q&A", page_icon="📚")

EXAMPLE_QUESTIONS = [
    "What is the mid-sem weightage in CS F213?",
    "When is the OS comprehensive exam?",
    "Explain method overriding and inheritance in Java",
    "What happens if a student is caught cheating in OOP?",
]
BUSY_MESSAGE = "The AI service is busy right now. Please try again in a minute."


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
        st.error(BUSY_MESSAGE)
    else:
        st.markdown(content)


# ---------- Sidebar ----------
with st.sidebar:
    st.header("About")
    st.write("Ask questions about BITS Pilani Goa course handouts and slides. "
             "Answers come **only** from these documents, with page citations.")
    st.subheader("Courses covered")
    for course in known_courses():
        st.markdown(f"- {course}")
    st.caption("Tip: mention the course code (CS F213) or name (OOP). "
               "Follow-ups like 'and the compre?' work too.")

    st.subheader("Try an example")
    for example in EXAMPLE_QUESTIONS:
        if st.button(example):
            st.session_state.pending_question = example    # handled below, in this same run

    if st.button("🗑️ Clear chat"):
        st.session_state.messages = []
        st.session_state.last_question = None
        st.rerun()

# ---------- Main page ----------
st.title("📚 BITS Goa Course Q&A")

if "messages" not in st.session_state:
    st.session_state.messages = []      # the chat history for this browser tab
    st.session_state.last_question = None

# Streamlit re-runs this whole file on every interaction, so redraw the history first
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            if message.get("understood_as"):
                st.caption(f"🔗 Understood as: {message['understood_as']}")
            show_reply(message["content"])
            show_sources(message["sources"])
        else:
            st.markdown(message["content"])

typed = st.chat_input("e.g. What is the mid-sem weightage in CS F213?")
question = typed or st.session_state.pop("pending_question", None)

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the handouts..."):
            early_reply, chunks, used_question = retrieve(question, st.session_state.last_question)
        understood_as = used_question if used_question != question.strip() else None
        if understood_as:
            st.caption(f"🔗 Understood as: {understood_as}")

        if early_reply:
            reply = early_reply                    # guardrail message, no AI call
            st.markdown(reply)
        else:
            try:
                # Show the answer word by word while the AI writes it
                reply = st.write_stream(stream_llm(SYSTEM_PROMPT, build_user_message(used_question, chunks)))
                checked = check_output(reply)      # guardrail 4 runs after the full answer arrived
                if checked != reply:
                    st.caption(NO_CITATION_NOTE)
                reply = checked
            except LLMUnavailableError:
                reply = "[LLM error: all models busy]"
                show_reply(reply)

        used_sources = not early_reply and not is_refusal(reply) and not reply.startswith("[LLM error")
        sources = [to_source(c) for c in chunks] if used_sources else []
        show_sources(sources)

    st.session_state.last_question = used_question
    st.session_state.messages.append({"role": "assistant", "content": reply,
                                      "sources": sources, "understood_as": understood_as})