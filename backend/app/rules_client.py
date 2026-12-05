"""Calls the rules module.

Order of preference:
1. rules/engine.py (Fathiya, Prolog through PySwip) when RULES_ENGINE=prolog
2. rules/engine_fallback.py (the same rules in Python) when RULES_ENGINE=python or Prolog cannot run
3. backend/app/interim_rules.py, the backend's own temporary rules (RULES_ENGINE=interim)

The rules modules expose evaluate(candidates, search_time, passenger_type, filter_name)
as described in rules/README.md: the rules compute bus times from first/last departure and
headway (R4, R5, R12), fares, status and filters. style tells search.py which input to build.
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
             "python": ["rules.engine_fallback"], "interim": []}.get(settings.rules_engine,
                                                                     ["rules.engine", "rules.engine_fallback"])
    for name in order:
        try:
            mod = importlib.import_module(name)
            if hasattr(mod, "evaluate"):
                return mod.evaluate, name, "candidates"
        except Exception:  # PySwip or SWI-Prolog missing
            continue
    return interim_rules.evaluate, "interim", "timetable"


evaluate, engine_name, style = _load()
