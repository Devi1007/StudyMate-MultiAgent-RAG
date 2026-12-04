from pathlib import Path
import json

ROOT = Path(__file__).parents[1]

def test_sample_document_exists():
    sample = ROOT / "sample_docs" / "computer_networks_notes.md"
    assert sample.exists()
    assert "OSI" in sample.read_text(encoding="utf-8")

def test_required_project_files_exist():
    for relative in [
        "backend/workflow.py",
        "backend/crewai_pipeline.py",
        "a2a_specialist/main.py",
        "frontend/app.py",
        "n8n/studymate_n8n_workflow.json",
        ".env.example",
        "README.md",
    ]:
        assert (ROOT / relative).is_file(), relative

def test_n8n_workflow_is_valid_json_and_has_approval_email():
    data = json.loads((ROOT / "n8n/studymate_n8n_workflow.json").read_text(encoding="utf-8"))
    names = {node["name"] for node in data["nodes"]}
    assert "Teacher Approval Webhook" in names
    assert "Send Approved Output Email" in names
    assert "Record Generation Result" in names
