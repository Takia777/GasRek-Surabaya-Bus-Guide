import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("GRAPH_BACKEND", "memory")   # tests run without Neo4j
os.environ.setdefault("RULES_ENGINE", "python")    # rules/engine_fallback.py, same rules as gasrek.pl

# tests/rules/ call SWI-Prolog through PySwip; skip them on machines without it
collect_ignore_glob = [] if importlib.util.find_spec("pyswip") else ["rules/*"]
