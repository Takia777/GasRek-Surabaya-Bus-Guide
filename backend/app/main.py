"""GasRek! backend API. Run from the repo root:  uvicorn backend.app.main:app --reload"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import ROOT, settings
from .data import Network
from .graph_client import make_graph
from .search import SearchError, run_search
from . import rules_client

import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from chatbot.service import ChatService  # noqa: E402

net = Network.load(ROOT)
graph = make_graph(settings, net)
chat_service = ChatService(net, graph, timezone=settings.timezone)

app = FastAPI(title="GasRek! API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ChatRequest(BaseModel):
    session_id: str
    message: str


class SearchRequest(BaseModel):
    origin_stop_id: str
    destination_stop_id: str
    departure_time: str
    passenger_type: str = "general"
    filter: str = "all"


@app.get("/health")
def health():
    return {
        "status": "ok",
        "neo4j": graph.name == "neo4j" and graph.ping(),
        "rules": True,
        "llm": chat_service.llm_ok(),
        "chatbot_mode": chat_service.mode,
        "graph_backend": graph.name,
        "rules_engine": rules_client.engine_name,
        "transfer_source": net.transfer_source,
    }


@app.get("/stops")
def stops(q: str = Query("", description="Nama halte, boleh sebagian"), limit: int = Query(10, ge=1, le=50)):
    return [net.stop_public(sid, with_details=True) for sid in graph.search_stops(q, limit)]


@app.post("/routes/search")
def routes_search(req: SearchRequest):
    try:
        return run_search(net, graph, req.model_dump())
    except SearchError as e:
        return {"status": "error", "message": str(e), "routes": [], "alternative_stop": None}
    except Exception as e:  # never send a stack trace to the UI
        raise HTTPException(status_code=500, detail=f"Galat di server: {e}") from e


@app.post("/chat")
def chat(req: ChatRequest):
    if not req.message.strip():
        return chat_service._reply("Pesannya masih kosong. Tulis asal, tujuan, dan jam berangkat ya.")
    return chat_service.handle(req.session_id, req.message)
