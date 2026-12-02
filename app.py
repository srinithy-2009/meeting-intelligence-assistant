import json
import os

import anthropic
import streamlit as st

MODEL = "claude-sonnet-5-5"

SYSTEM_PROMPT = """You are a meeting intelligence assistant. Read the meeting transcript and
return ONLY valid JSON (no markdown fences, no extra text) with this schema:
{
  "title": "short meeting title",
  "summary": "3-5 sentence summary",
  "decisions": ["decision 1", "..."],
  "action_items": [{"task": "...", "owner": "name or Unassigned", "deadline": "date or Not specified"}],
  "open_questions": ["unresolved question 1", "..."],
  "key_topics": ["topic 1", "..."]
}
Only include information actually present in the transcript. Do not invent owners or deadlines."""


def analyze(transcript, api_key):
    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Transcript:\n\n{transcript}"}],
    )
    text = response.content[0].text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    return json.loads(text)


def to_markdown(r):
    lines = [f"# {r.get('title', 'Meeting Notes')}", "", "## Summary", r.get("summary", ""), "", "## Decisions"]
    lines += [f"- {d}" for d in r.get("decisions", [])]
    lines += ["", "## Action Items"]
    lines += [
        f"- [ ] {a['task']} (Owner: {a['owner']}, Deadline: {a['deadline']})"
        for a in r.get("action_items", [])
    ]
    lines += ["", "## Open Questions"]
    lines += [f"- {q}" for q in r.get("open_questions", [])]
    return "\n".join(lines)


st.set_page_config(page_title="AI Meeting Intelligence Assistant", page_icon="📝", layout="wide")
st.title("📝 AI Meeting Intelligence Assistant")
st.caption("Upload a meeting transcript and let AI extract decisions, tasks and key points.")

with st.sidebar:
    api_key = st.text_input("Anthropic API key", type="password", value=os.getenv("ANTHROPIC_API_KEY", ""))

uploaded = st.file_uploader("Upload transcript (.txt, .md, .vtt)", type=["txt", "md", "vtt"])
pasted = st.text_area("...or paste transcript here", height=200)

transcript = uploaded.read().decode("utf-8", errors="ignore") if uploaded else pasted

if st.button("Analyze meeting", type="primary"):
    if not api_key:
        st.error("Please enter your API key in the sidebar.")
    elif not transcript.strip():
        st.error("Please upload or paste a transcript.")
    else:
        with st.spinner("Analyzing..."):
            try:
                st.session_state["result"] = analyze(transcript, api_key)
            except json.JSONDecodeError:
                st.error("The AI returned an unexpected format. Please try again.")
            except Exception as e:
                st.error(f"Error: {e}")

result = st.session_state.get("result")
if result:
    st.header(result.get("title", "Meeting Notes"))
    st.subheader("Summary")
    st.write(result.get("summary", ""))

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("✅ Decisions")
        for d in result.get("decisions", []):
            st.markdown(f"- {d}")
        st.subheader("❓ Open Questions")
        for q in result.get("open_questions", []):
            st.markdown(f"- {q}")
    with col2:
        st.subheader("📌 Action Items")
        if result.get("action_items"):
            st.table(result["action_items"])
        st.subheader("🏷️ Key Topics")
        st.write(", ".join(result.get("key_topics", [])))

    st.download_button("Download notes (.md)", to_markdown(result), file_name="meeting_notes.md")
