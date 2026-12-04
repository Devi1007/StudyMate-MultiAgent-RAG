import json
import uuid
from typing import Any
from fastapi import FastAPI

app = FastAPI(title="StudyMate A2A Course Material Specialist")

@app.get("/health")
def health():
    return {"status": "ok", "service": "a2a-specialist"}

@app.get("/.well-known/agent-card.json")
def agent_card():
    return {
        "protocolVersion": "0.3.0",
        "name": "StudyMate Course Material Specialist",
        "description": "Checks retrieved study evidence and returns source citations.",
        "url": "http://127.0.0.1:8100/",
        "version": "1.0.0",
        "capabilities": {"streaming": False},
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        "skills": [{
            "id": "course-evidence-check",
            "name": "Course evidence check",
            "description": "Validates that evidence is present and returns its citations.",
            "tags": ["education", "RAG", "citations"],
            "examples": ["Check the citations for the retrieved course evidence."]
        }]
    }

@app.post("/")
def jsonrpc(payload: dict[str, Any]):
    request_id = payload.get("id")
    if payload.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32600, "message": "Invalid JSON-RPC request"}}
    if payload.get("method") != "message/send":
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}
    params = payload.get("params") or {}
    message = params.get("message") or {}
    text_parts = [part.get("text", "") for part in message.get("parts", []) if part.get("kind") == "text"]
    try:
        request_data = json.loads("\n".join(text_parts))
    except Exception:
        request_data = {}
    topic = request_data.get("topic", "")
    evidence = request_data.get("evidence", [])
    if not evidence:
        detail = {"status": "needs_human", "protocol": "A2A", "message": "No supporting evidence supplied."}
    else:
        detail = {
            "status": "ok", "protocol": "A2A",
            "agent": "Course Material Specialist",
            "topic": topic,
            "evidence_count": len(evidence),
            "citations": [
                {"source": e.get("source"), "location": e.get("location")}
                for e in evidence
            ]
        }
    task = {
        "id": str(uuid.uuid4()),
        "contextId": message.get("contextId", "studymate-context"),
        "status": {"state": "completed"},
        "artifacts": [{
            "artifactId": "evidence-check",
            "name": "Course evidence specialist result",
            "parts": [{"kind": "text", "text": json.dumps(detail)}]
        }]
    }
    return {"jsonrpc": "2.0", "id": request_id, "result": task}
