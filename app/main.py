import json
import re
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

# Palabras clave críticas evaluadas ANTES de Groq (riesgo #3 del doc de diseño)
_CRISIS_PATTERN = re.compile(
    r"suicid|me mato|quiero morir|me quiero matar|quitarme la vida|"
    r"hacerme da[ñn]o|no quiero vivir|desaparecer para siempre|matarme",
    re.IGNORECASE,
)

from app.database import init_db
from app.classifier import classify_message
from app.flows.citas import CitasFlow
from app.flows.pqrs import PqrsFlow
from app.flows.rag import query_rag

app = FastAPI(title="Clínica Retornar – Chatbot")

# {session_id: {"flow": None | CitasFlow | PqrsFlow}}
_sessions: dict[int, dict] = {}

_EMOTIONAL_RISK_MSG = (
    "Gracias por contarme cómo te sientes. Lo que describes es muy importante "
    "y quiero asegurarme de que recibas el apoyo adecuado de inmediato.\n\n"
    "🚨 *Estás siendo conectado/a con un profesional de nuestra clínica ahora mismo.*\n\n"
    "No estás solo/a. Si en este momento sientes que puedes hacerte daño, "
    "por favor llama también a la *Línea 106* (atención en crisis, gratuita, 24h).\n\n"
    "Un especialista de Clínica Retornar te contactará en los próximos minutos."
)

_GREETING_MSG = (
    "¡Hola! Soy el asistente virtual de la *Clínica Retornar*. "
    "Puedo ayudarte con:\n"
    "• Agendar, modificar o cancelar una cita\n"
    "• Consultas clínicas o de tratamiento\n"
    "• Información sobre horarios, costos y sedes\n"
    "• Radicar una petición, queja o reclamo (PQRS)\n\n"
    "¿En qué te puedo ayudar hoy?"
)


@app.on_event("startup")
async def on_startup():
    await init_db()


@app.get("/agent/html", response_class=HTMLResponse)
async def chat_ui():
    html = (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(content=html)


@app.websocket("/ws")
async def websocket_chat(ws: WebSocket):
    await ws.accept()
    sid = id(ws)
    _sessions[sid] = {"flow": None}

    try:
        while True:
            raw = await ws.receive_text()
            payload = json.loads(raw)
            user_text = payload.get("text", "").strip()
            if not user_text:
                continue

            session = _sessions[sid]

            # ── Flujo activo: continuar sin reclasificar ──────────────────
            if session["flow"] is not None:
                reply, done = await session["flow"].next(user_text)
                await ws.send_json({"type": "bot_message", "text": reply})
                if done:
                    session["flow"] = None
                continue

            # ── Clasificar intención ──────────────────────────────────────
            classification = await classify_message(user_text)
            await ws.send_json({"type": "intention", **classification})

            intention = classification.get("intention", "saludo")

            # ── Enrutar según intención ───────────────────────────────────
            if intention == "solicitud_cita":
                flow = CitasFlow()
                session["flow"] = flow
                reply, done = await flow.start()
                await ws.send_json({"type": "bot_message", "text": reply})
                if done:
                    session["flow"] = None

            elif intention in ("consulta_clinica", "info_administrativa"):
                if classification.get("emotional_risk"):
                    await ws.send_json({
                        "type": "bot_message",
                        "text": _EMOTIONAL_RISK_MSG,
                        "urgent": True,
                    })
                else:
                    rag_reply = await query_rag(user_text)
                    await ws.send_json({"type": "bot_message", "text": rag_reply})

            elif intention == "pqrs":
                flow = PqrsFlow()
                session["flow"] = flow
                reply, done = await flow.start()
                await ws.send_json({"type": "bot_message", "text": reply})
                if done:
                    session["flow"] = None

            else:
                # saludo u otro
                await ws.send_json({"type": "bot_message", "text": _GREETING_MSG})

    except WebSocketDisconnect:
        _sessions.pop(sid, None)
