# Panel Presentation — StudyMate

## Problem statement
Problem 2: Study Material and Quiz Generator. The application creates study notes and quizzes from uploaded course material and grounds generated content in retrieved source passages.

## Agent roles
1. **Content Analyst:** extracts the key ideas from retrieved passages.
2. **Quiz Creator:** creates questions, options, answers and citations from the evidence.
3. **Accuracy Reviewer:** checks whether generated content and citations are supported and flags issues.
4. **Course Material Specialist (A2A):** a specialist service running in a separate process; it receives the topic and evidence and returns its evidence/citation check.

## Technology stack
- CrewAI: agent roles, tasks and sequential collaboration.
- LangGraph: workflow routing and shared state.
- RAG: document extraction, passage retrieval and source citations.
- A2A: JSON-RPC request to the separate specialist service.
- FastAPI: backend API.
- Streamlit: user interface and teacher approval/rejection.
- SQLite: document, run and approval persistence.
- n8n: generation trigger, result record and post-approval email automation.
- Ollama: local LLM provider for CrewAI.

## Workflow
Upload → extract text → retrieve relevant passages → Content Analyst → Quiz Creator → Accuracy Reviewer → A2A specialist → citation/evidence review → teacher approval/rejection → save decision → n8n email after approval.

## Human-in-the-loop and conflict handling
Generated results remain `pending_approval` until a teacher approves or rejects them. Missing evidence, invalid citations, an unavailable A2A specialist, or use of the grounded fallback are surfaced as warnings for teacher review. The reviewer is instructed to remove unsupported output; any remaining issue is flagged rather than silently treated as verified.

## Demo talking points
- Each generated note and question includes a source and page/section citation.
- A2A is a separate FastAPI process on port 8100; the backend calls its JSON-RPC endpoint.
- LangGraph maintains the workflow state and orders the stages.
- The teacher controls final approval.
- n8n sends the approved output to a configured test inbox; actual receipt must be shown as evidence.
