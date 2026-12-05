"""Gemini client: sentence -> search fields (function calling), and result -> reply text.

Uses the Gemini REST API directly (no extra SDK). Any failure raises LLMError,
and the caller then switches to the pattern-based fallback for that message.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import httpx

PROMPTS = Path(__file__).resolve().parent / "prompts"
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-2.5-flash"
TIMEOUT_S = 12

FUNCTION = {
    "name": "isi_pencarian",
    "description": "Isi kolom pencarian rute bus dari pesan pengguna.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "maksud": {"type": "STRING", "enum": ["cari_rute", "sapaan", "bantuan", "lainnya"]},
            "asal": {"type": "STRING", "nullable": True, "description": "Nama halte atau tempat asal"},
            "tujuan": {"type": "STRING", "nullable": True, "description": "Nama halte atau tempat tujuan"},
            "jam": {"type": "STRING", "nullable": True, "description": "HH:MM 24 jam, atau now"},
            "jenis_penumpang": {"type": "STRING", "nullable": True,
                                "enum": ["general", "student", "elderly", "child", "disabled", "veteran"]},
            "filter": {"type": "STRING", "nullable": True, "enum": ["all", "fastest", "cheapest"]},
        },
        "required": ["maksud"],
    },
}


class LLMError(RuntimeError):
    pass


class Gemini:
    def __init__(self, api_key: str | None = None, model: str | None = None, client: httpx.Client | None = None):
        self.api_key = api_key if api_key is not None else os.getenv("LLM_API_KEY", "")
        self.model = model or os.getenv("LLM_MODEL") or DEFAULT_MODEL
        self.client = client or httpx.Client(timeout=TIMEOUT_S)
        self.extract_prompt = (PROMPTS / "extract.md").read_text(encoding="utf-8")
        self.respond_prompt = (PROMPTS / "respond.md").read_text(encoding="utf-8")
        self.last_ok: bool | None = None

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def _call(self, body: dict) -> dict:
        if not self.enabled:
            raise LLMError("LLM_API_KEY kosong")
        try:
            r = self.client.post(API.format(model=self.model), params={"key": self.api_key}, json=body)
            r.raise_for_status()
            data = r.json()
            self.last_ok = True
            return data["candidates"][0]["content"]["parts"]
        except Exception as e:  # network, quota, bad answer
            self.last_ok = False
            raise LLMError(str(e)) from e

    def extract(self, message: str, previous: dict) -> dict:
        context = json.dumps({k: v for k, v in previous.items() if v}, ensure_ascii=False)
        body = {
            "systemInstruction": {"parts": [{"text": self.extract_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": f"Pencarian sebelumnya: {context}\nPesan baru: {message}"}]}],
            "tools": [{"functionDeclarations": [FUNCTION]}],
            "toolConfig": {"functionCallingConfig": {"mode": "ANY", "allowedFunctionNames": ["isi_pencarian"]}},
            "generationConfig": {"temperature": 0},
        }
        for part in self._call(body):
            call = part.get("functionCall")
            if call and call.get("name") == "isi_pencarian":
                args = call.get("args") or {}
                return {k: args.get(k) for k in ("asal", "tujuan", "jam", "jenis_penumpang", "filter")} | {
                    "maksud": args.get("maksud", "cari_rute")}
        raise LLMError("Gemini tidak memanggil fungsi")

    def respond(self, facts: dict) -> str:
        body = {
            "systemInstruction": {"parts": [{"text": self.respond_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": "HASIL:\n" + json.dumps(facts, ensure_ascii=False)}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1024},
        }
        text = "".join(p.get("text", "") for p in self._call(body)).strip()
        if not text:
            raise LLMError("Jawaban kosong")
        return text
