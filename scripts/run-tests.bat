@echo off
REM Double-click to run all tests (no Neo4j or Gemini key needed)
cd /d "%~dp0.."
python -m pip install -q -r backend\requirements.txt
python -m pytest tests -q
pause
