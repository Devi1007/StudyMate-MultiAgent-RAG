import os
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="StudyMate", page_icon="📚", layout="wide")
API = st.sidebar.text_input("Backend URL", os.getenv("BACKEND_URL", "http://127.0.0.1:8000")).rstrip("/")
st.title("📚 StudyMate")
st.caption("Multi-Agent RAG Study Material & Quiz Generator")
st.write("Upload course material, retrieve evidence, generate study notes and quizzes, then submit the result for teacher approval.")

with st.sidebar:
    st.subheader("Service status")
    if st.button("Check backend"):
        try:
            r = requests.get(f"{API}/health", timeout=5)
            st.success("Backend is online" if r.ok else "Backend unavailable")
        except requests.RequestException:
            st.error("Cannot connect to backend. Start the FastAPI server.")

up = st.file_uploader("Upload course material", type=["pdf", "docx", "txt", "md"])
if up and st.button("Upload Document"):
    try:
        r = requests.post(f"{API}/api/documents/upload", files={"file": (up.name, up.getvalue())}, timeout=60)
        r.raise_for_status()
        st.session_state.doc = r.json()
        st.success(f"Uploaded: {up.name}")
    except requests.RequestException as exc:
        st.error(f"Upload failed: {exc}")

if "doc" in st.session_state:
    st.info(f"Document ID: {st.session_state.doc['document_id']} · {st.session_state.doc['filename']}")

topic = st.text_input("Topic", "OSI Model")
n = st.slider("Number of quiz questions", 1, 10, 5)
if st.button("🚀 Generate with Multi-Agent RAG", type="primary"):
    if "doc" not in st.session_state:
        st.error("Upload a document first.")
    else:
        try:
            with st.spinner("Retrieving evidence and running the multi-agent workflow..."):
                r = requests.post(
                    f"{API}/api/generate",
                    json={"topic": topic, "question_count": n, "document_id": st.session_state.doc["document_id"]},
                    timeout=240
                )
                r.raise_for_status()
                st.session_state.run = r.json()
        except requests.RequestException as exc:
            st.error(f"Generation failed: {exc}")

if "run" in st.session_state:
    x = st.session_state.run
    res = x["result"]
    st.success(f"Run {x['run_id']} · Status: {x['status']}")
    st.caption(f"Agent execution: {res.get('agent_engine', 'unknown')} · Retrieved passages: {res.get('evidence_count', 0)}")
    for flag in res.get("flags", []):
        st.warning(flag)

    st.header("Study Notes")
    for item in res.get("notes", []):
        st.markdown(f"- {item.get('point', '')}")
        citation = item.get("citation", {})
        st.caption(f"Source: {citation.get('source', 'Unknown')} — {citation.get('location', 'Unknown')}")

    st.header("Quiz")
    for i, q in enumerate(res.get("quiz", []), 1):
        st.subheader(f"Q{i}. {q.get('question', '')}")
        for option in q.get("options", []):
            st.write(f"• {option}")
        st.write(f"**Answer:** {q.get('answer', '')}")
        st.caption(f"{q.get('explanation', '')} | {q.get('citation', {}).get('source', '')} — {q.get('citation', {}).get('location', '')}")

    st.header("A2A Specialist Exchange")
    st.json(res.get("a2a", {}))

    st.divider()
    st.header("Teacher approval")
    teacher_email = st.text_input("Teacher/test inbox email (for n8n email)", os.getenv("TEACHER_EMAIL", ""))
    teacher_note = st.text_input("Teacher note (optional)")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Approve output"):
            try:
                response = requests.post(
                    f"{API}/api/runs/{x['run_id']}/approval",
                    json={"approved": True, "note": teacher_note, "teacher_email": teacher_email},
                    timeout=30
                )
                response.raise_for_status()
                st.session_state.approval = response.json()
                st.success(f"Approved. Notification: {st.session_state.approval.get('notification', {}).get('status')}")
                if st.session_state.approval.get("notification", {}).get("status") != "triggered":
                    st.info("The approval is saved. Configure and activate the n8n approval email workflow to send the email.")
            except requests.RequestException as exc:
                st.error(f"Approval request failed: {exc}")
    with col2:
        if st.button("❌ Reject output"):
            try:
                response = requests.post(
                    f"{API}/api/runs/{x['run_id']}/approval",
                    json={"approved": False, "note": teacher_note},
                    timeout=30
                )
                response.raise_for_status()
                st.warning("Output rejected. It will not trigger the approval email.")
            except requests.RequestException as exc:
                st.error(f"Rejection request failed: {exc}")
