@echo off
cd /d %~dp0
if not exist .venv (
  py -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo RuleForge is starting at http://127.0.0.1:8000
python -m uvicorn run:app --host 127.0.0.1 --port 8000
pause
