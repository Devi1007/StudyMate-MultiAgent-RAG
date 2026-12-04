import os
import json
import requests
from typing import TypedDict
from langgraph.graph import StateGraph, END
from .rag import retrieve
from .agents import run_agents

class S(TypedDict, total=False):
    topic: str
    content: str
    filename: str
    n: int
    passages: list
    draft: dict
    engine: str
    a2a: dict
    flags: list
    final: dict

def ret(s):
    return {"passages": retrieve(s["content"], s["filename"], s["topic"], 8)}

def crew(s):
    draft, engine = run_agents(s["topic"], s["passages"], s["n"])
    return {"draft": draft, "engine": engine}

def a2a(s):
    url = os.getenv("A2A_URL", "http://127.0.0.1:8100").rstrip("/")
    try:
        message_data = {"topic": s["topic"], "evidence": s["passages"]}
        payload = {
            "jsonrpc": "2.0", "id": "studymate-1", "method": "message/send",
            "params": {"message": {
                "messageId": "studymate-message-1", "role": "user",
                "parts": [{"kind": "text", "text": json.dumps(message_data)}]
            }}
        }
        response = requests.post(url + "/", json=payload, timeout=15)
        response.raise_for_status()
        body = response.json()
        result = body.get("result", {})
        artifacts = result.get("artifacts", [])
        if artifacts and artifacts[0].get("parts"):
            try:
                detail = json.loads(artifacts[0]["parts"][0].get("text", "{}"))
                return {"a2a": detail}
            except Exception:
                pass
        return {"a2a": result}
    except Exception as exc:
        return {"a2a": {"status": "unavailable", "error": str(exc)}}

def review(s):
    evidence_keys = {(p["source"], p["location"]) for p in s["passages"]}
    flags = []
    draft = dict(s["draft"])
    original_notes = draft.get("notes", [])
    original_quiz = draft.get("quiz", [])

    def supported(item):
        citation = item.get("citation") or {}
        return (citation.get("source"), citation.get("location")) in evidence_keys

    # Revise the draft by removing items that do not cite a retrieved passage.
    draft["notes"] = [item for item in original_notes if supported(item)]
    draft["quiz"] = [item for item in original_quiz if supported(item)]
    removed = (len(original_notes) - len(draft["notes"])) + (len(original_quiz) - len(draft["quiz"]))
    if removed:
        flags.append(f"Accuracy Reviewer removed {removed} item(s) with unsupported or invalid citations.")
    if not s["passages"]:
        flags.append("No relevant source evidence was retrieved. Teacher review is required.")

    # Escalate obvious opposite/negated statements about substantially overlapping terms.
    import re
    negation = {"not", "never", "no", "cannot", "doesn't", "isn't", "without"}
    for i, left in enumerate(s["passages"]):
        for right in s["passages"][i + 1:]:
            lw = set(re.findall(r"\w+", left["text"].lower()))
            rw = set(re.findall(r"\w+", right["text"].lower()))
            overlap = {w for w in lw & rw if len(w) > 3}
            left_neg = bool(lw & negation)
            right_neg = bool(rw & negation)
            if len(overlap) >= 5 and left_neg != right_neg:
                flags.append("Potentially conflicting source passages detected; teacher review is required.")
                break
        if any("conflicting source passages" in f for f in flags):
            break

    if s.get("a2a", {}).get("status") != "ok":
        flags.append("A2A specialist did not confirm the evidence. Teacher review is required.")
    if s.get("engine") != "crewai":
        flags.append("CrewAI could not complete with the configured LLM; a grounded fallback was used.")
    if draft.get("review"):
        flags.append(draft["review"])
    return {"flags": flags, "draft": draft}

def final(s):
    return {"final": {
        "topic": s["topic"],
        "notes": s["draft"].get("notes", []),
        "quiz": s["draft"].get("quiz", []),
        "agents": ["Content Analyst", "Quiz Creator", "Accuracy Reviewer"],
        "agent_engine": s.get("engine", "unknown"),
        "a2a": s.get("a2a", {}),
        "flags": s.get("flags", []),
        "evidence_count": len(s.get("passages", []))
    }}

def run_workflow(topic, content, filename, n):
    graph = StateGraph(S)
    for name, fn in [("retrieve", ret), ("crewai", crew), ("a2a", a2a),
                     ("review", review), ("final", final)]:
        graph.add_node(name, fn)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "crewai")
    graph.add_edge("crewai", "a2a")
    graph.add_edge("a2a", "review")
    graph.add_edge("review", "final")
    graph.add_edge("final", END)
    return graph.compile().invoke({
        "topic": topic, "content": content, "filename": filename, "n": n
    })["final"]
