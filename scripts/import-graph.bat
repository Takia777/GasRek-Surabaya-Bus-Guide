@echo off
REM Double-click to (re)load the network into Neo4j. Neo4j Desktop must be running, password in .env
cd /d "%~dp0.."
python -m pip install -q -r backend\requirements.txt
python graph\import\import_graph.py --reset
pause
