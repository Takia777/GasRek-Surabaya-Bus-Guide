import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("GRAPH_BACKEND", "memory")   # tests run without Neo4j
os.environ.setdefault("RULES_ENGINE", "interim")
