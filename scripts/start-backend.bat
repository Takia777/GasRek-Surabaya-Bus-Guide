@echo off
REM Double-click to start the GasRek! backend at http://127.0.0.1:8000/docs
cd /d "%~dp0.."
python -m pip install -q -r backend\requirements.txt
python -m uvicorn backend.app.main:app --reload
pause
