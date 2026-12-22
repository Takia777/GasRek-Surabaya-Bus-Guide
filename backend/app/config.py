"""Settings read from the .env file in the repo root (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass


@dataclass(frozen=True)
class Settings:
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "")
    graph_backend: str = os.getenv("GRAPH_BACKEND", "neo4j")      # auto | neo4j | memory
    rules_engine: str = os.getenv("RULES_ENGINE", "prolog")       # prolog | python | interim
    timezone: str = os.getenv("TIMEZONE", "Asia/Jakarta")
    alternative_radius_m: int = int(os.getenv("ALTERNATIVE_RADIUS_M", "1000"))
    max_transfers: int = int(os.getenv("MAX_TRANSFERS", "2"))


settings = Settings()
