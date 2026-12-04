# StudyMate — Assignment 2: Multi-Agent Systems with RAG

**Selected problem statement:** Problem 2 — Study Material and Quiz Generator.

StudyMate accepts course material (PDF, DOCX, TXT or Markdown), retrieves relevant passages, generates study notes and quiz questions, attaches source/page-or-section citations, consults a specialist service, and requires teacher approval before the approved result is emailed through n8n.

## Assignment requirement coverage

| Requirement | Implementation |
|---|---|
| At least 3 agents | CrewAI: Content Analyst, Quiz Creator, Accuracy Reviewer |
| CrewAI collaboration | Sequential CrewAI tasks with shared task context; Ollama local LLM |
| LangGraph routing/shared state | `backend/workflow.py` routes retrieval → CrewAI → A2A → review → final |
| A2A specialist in a separate process | `a2a_specialist` FastAPI service on port 8100; JSON-RPC `message/send` endpoint and Agent Card |
| RAG over supplied documents | `backend/rag.py` extracts and retrieves relevant document passages |
| Grounded responses/citations | Each note and quiz question carries source and page/section location |
| Unsupported content/conflicts | Accuracy review flags invalid citations, missing evidence, unavailable specialist and fallback mode for teacher review |
| n8n trigger and record | Importable workflow has a generation webhook, API call and result-recording node |
| Human-in-the-loop | Streamlit teacher approval/rejection; decisions stored in SQLite |
| Email after approval | Approval triggers the n8n approval webhook; n8n sends approved output using configured SMTP credentials |
| Submission materials | Sample document, `.env.example`, README and workflow diagram included |

**Important:** A real email receipt can only be demonstrated after you configure SMTP credentials in your own n8n instance, activate the workflow, supply a real test inbox, and verify the received message. A successful HTTP response is not proof of receipt.

## Architecture

```mermaid
flowchart TD
    U[Student uploads course material] --> API[FastAPI backend]
    API --> DB[(SQLite documents and runs)]
    API --> LG[LangGraph shared workflow state]
    LG --> RAG[RAG retrieval and citations]
    RAG --> CA[ CrewAI: Content Analyst ]
    CA --> QC[ CrewAI: Quiz Creator ]
    QC --> AR[ CrewAI: Accuracy Reviewer ]
    AR --> A2A[A2A specialist process :8100]
    A2A --> REV[Evidence and citation review]
    REV --> UI[Streamlit teacher approval]
    UI -->|Approve| DB
    UI -->|Reject| DB
    UI -->|Approved output| N8N[n8n approval webhook]
    N8N --> EMAIL[SMTP email to test inbox]
```

## Project structure

```text
StudyMate_MultiAgent_RAG/
├── a2a_specialist/
│   └── main.py
├── backend/
│   ├── agents.py
│   ├── crewai_pipeline.py
│   ├── main.py
│   ├── models.py
│   ├── rag.py
│   └── workflow.py
├── frontend/
│   └── app.py
├── n8n/
│   └── studymate_n8n_workflow.json
├── sample_docs/
│   └── computer_networks_notes.md
├── tests/
├── docs/
│   └── PANEL_PRESENTATION.md
├── .env.example
├── .gitignore
└── requirements.txt
```

## Prerequisites

- Windows 10/11, PowerShell
- Python 3.12 (recommended)
- Ollama installed locally and a model downloaded (default: `llama3.2`)
- Node.js and n8n installed (only needed for the n8n workflow/email demonstration)
- Internet access for installing Python dependencies

## 1. Install and configure

Open PowerShell in the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks environment activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Prepare the local LLM

Start Ollama and download the configured model:

```powershell
ollama pull llama3.2
ollama list
```

Keep Ollama running. The default model and URL are in `.env`. You can change `OLLAMA_MODEL` and `OLLAMA_URL` there.

If CrewAI/Ollama cannot run, the application uses a clearly labelled evidence-based fallback so the demo remains usable. The result will contain a warning and must be reviewed by the teacher. For assignment evidence of actual CrewAI execution, show a run where `agent_engine` is `crewai`.

## 3. Run the application (three terminals)

Activate the same virtual environment in each terminal.

**Terminal 1 — A2A specialist:**

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn a2a_specialist.main:app --host 127.0.0.1 --port 8100
```

Check `http://127.0.0.1:8100/health` and `http://127.0.0.1:8100/.well-known/agent-card.json`.

**Terminal 2 — FastAPI backend:**

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/health` and API docs at `http://127.0.0.1:8000/docs`.

**Terminal 3 — Streamlit frontend:**

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

Streamlit will show the local application URL, normally `http://localhost:8501`.

## 4. Demo the RAG workflow

1. Open the Streamlit URL.
2. Upload `sample_docs/computer_networks_notes.md`.
3. Enter `OSI Model` as the topic.
4. Choose the number of quiz questions and click **Generate with Multi-Agent RAG**.
5. Review the study notes, quiz answers, citations, A2A response and any warning flags.
6. In a successful CrewAI run, confirm the displayed agent execution is `crewai`.
7. Enter a test inbox address and click **Approve output** or click **Reject output**.
8. Confirm the approval status is stored and, after n8n is configured, check the test inbox for the email.

## 5. Configure n8n and real email

1. Start n8n locally.
2. Import `n8n/studymate_n8n_workflow.json`.
3. Open **Send Approved Output Email** and configure an SMTP credential in n8n. Set the sender address to an address permitted by that SMTP account. Do not commit credentials.
4. Save and activate the workflow.
5. Copy the production webhook URL for the path `studymate-approved`. For local n8n this is commonly `http://127.0.0.1:5678/webhook/studymate-approved`.
6. Put that URL in `.env`:

```dotenv
N8N_APPROVAL_WEBHOOK_URL=http://127.0.0.1:5678/webhook/studymate-approved
```

7. Restart the FastAPI backend so it reloads `.env`.
8. Run a fresh generation, enter your test inbox email in the teacher email field, and approve the output.
9. Verify the email actually arrives in the inbox. Save a screenshot of the received message for assignment evidence.

The workflow also includes a separate generation webhook at `/webhook/studymate`. It calls the backend generation endpoint and records a summary of the result in the n8n execution.

## 6. Evidence to capture for submission

Capture your own screenshots; do not claim evidence that has not been produced.

- RAG output showing source and page/section citations.
- CrewAI run showing the three agent roles and `agent_engine: crewai`.
- A2A exchange and the specialist Agent Card/health endpoint.
- A missing-evidence or invalid-citation warning routed for teacher review.
- Teacher approval and teacher rejection examples.
- n8n successful workflow execution.
- The actual received email in the test inbox.

## 7. Run basic checks

```powershell
python -m compileall backend a2a_specialist frontend
pytest -q
```

## 8. Push to GitHub

Create an empty repository on GitHub. Then, from the project root:

```powershell
git init
git add .
git status
git commit -m "Submit StudyMate multi-agent RAG assignment"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the remote URL with your actual repository URL. If `origin` already exists, use `git remote set-url origin YOUR-REPOSITORY-URL`.

Before pushing, check that `.env`, database files, virtual environments, API keys and SMTP credentials are not staged:

```powershell
git status
```

Never upload real credentials or private email passwords to GitHub.

## Troubleshooting

- **`uvicorn` not found:** activate `.venv` and run `python -m pip install -r requirements.txt`.
- **A2A unavailable:** make sure Terminal 1 is running on port 8100.
- **Backend unavailable:** make sure Terminal 2 is running on port 8000.
- **Ollama connection/model error:** start Ollama, run `ollama pull llama3.2`, and verify the URL/model in `.env`.
- **n8n email not sent:** confirm workflow is active, webhook URL is correct, SMTP credentials are selected on the email node, and the test inbox address is valid.
- **No email received:** inspect the n8n execution and SMTP provider logs, then verify the destination inbox and spam folder. Do not treat a successful webhook call as proof of email receipt.
