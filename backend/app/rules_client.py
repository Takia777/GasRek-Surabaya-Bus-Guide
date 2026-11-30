"""Calls the rules module.

Order of preference:
1. rules/engine.py (Fathiya, Prolog through PySwip) when RULES_ENGINE=prolog
2. rules/engine_fallback.py (Fathiya, Python) when RULES_ENGINE=python or Prolog fails
3. backend/app/interim_rules.py, a temporary copy kept so the backend works before 27 Nov

Every module exposes evaluate(payload) -> {"status", "message", "routes"};
the payload is described in docs/api-contract.md ("Rules module").
"""
from __future__ import annotations

import importlib
import sys

from .config import ROOT, settings
from . import interim_rules

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load():
    order = {"prolog": ["rules.engine", "rules.engine_fallback"],
             "python": ["rules.engine_fallback"], "interim": []}.get(settings.rules_engine, [])
    for name in order:
        try:
            mod = importlib.import_module(name)
            if hasattr(mod, "evaluate"):
                return mod.evaluate, name
        except Exception:
            continue
    return interim_rules.evaluate, "interim"


evaluate, engine_name = _load()
