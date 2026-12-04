import json
import os
import re
import requests
from .crewai_pipeline import run_crewai_team

def _parse_json(raw):
    raw = str(raw)
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise ValueError("CrewAI response did not contain JSON")
    return json.loads(match.group(0))

def _deterministic_result(passages, n):
    notes = [
        {"point": p["text"][:500],
         "citation": {"source": p["source"], "location": p["location"]}}
        for p in passages[:4]
    ]
    quiz = []
    for p in passages[:max(1, min(n, len(passages)))]:
        quiz.append({
            "question": f"According to {p['location']}, what is the key idea?",
            "options": [
                p["text"][:180],
                "The passage provides no information about this topic.",
                "The passage states the opposite.",
                "The passage discusses an unrelated topic."
            ],
            "answer": p["text"][:180],
            "explanation": "The correct option is taken directly from the retrieved passage.",
            "citation": {"source": p["source"], "location": p["location"]}
        })
    return {"notes": notes, "quiz": quiz}

def run_agents(topic, passages, n):
    if not passages:
        return {"notes": [], "quiz": [], "review": "No supporting passages found."}, "no_evidence"
    context = "\n\n".join(
        f"[SOURCE: {p['source']} | LOCATION: {p['location']}]\n{p['text']}"
        for p in passages
    )
    try:
        result = run_crewai_team(topic, context, n)
        data = _parse_json(result)
        if not isinstance(data.get("notes"), list) or not isinstance(data.get("quiz"), list):
            raise ValueError("Missing notes or quiz arrays")
        return data, "crewai"
    except Exception as exc:
        # Keep the app usable if Ollama is unavailable; clearly expose the fallback.
        fallback = _deterministic_result(passages, n)
        fallback["review"] = f"CrewAI/LLM unavailable; grounded fallback used. Details: {exc}"
        return fallback, "grounded_fallback"
