@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run setup_windows.bat first.
  pause
  exit /b 1
)
start "StudyMate A2A Specialist - port 8100" cmd /k "cd /d ""%~dp0"" && call .venv\Scripts\activate.bat && uvicorn a2a_specialist.main:app --host 127.0.0.1 --port 8100"
timeout /t 2 >nul
start "StudyMate Backend - port 8000" cmd /k "cd /d ""%~dp0"" && call .venv\Scripts\activate.bat && uvicorn backend.main:app --host 127.0.0.1 --port 8000"
timeout /t 3 >nul
start "StudyMate Frontend - port 8501" cmd /k "cd /d ""%~dp0"" && call .venv\Scripts\activate.bat && streamlit run frontend/app.py"
echo Started A2A, backend and Streamlit in separate windows.
echo Keep Ollama running separately. n8n is optional unless demonstrating email.
