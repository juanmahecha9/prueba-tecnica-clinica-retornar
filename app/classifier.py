import json
import asyncio
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """Eres el clasificador de intenciones del chatbot de la Clínica Retornar, especializada en salud mental (psiquiatría y neuropsicología en Colombia).

CATEGORÍAS — usa exactamente estos valores en el campo "intention":
• "solicitud_cita"      — Agendar, controlar, reprogramar o cancelar una cita médica.
• "consulta_clinica"    — Preguntas sobre síntomas, medicamentos, tratamiento o expresiones de malestar emocional/psicológico.
• "pqrs"               — Petición, queja o reclamo formal sobre el servicio.
• "info_administrativa" — Preguntas sobre horarios, sedes, costos, convenios, autorizaciones o trámites.
• "saludo"             — Saludo, despedida, agradecimiento o interacción simple sin acción requerida.

RIESGO EMOCIONAL GRAVE (solo aplica dentro de "consulta_clinica"):
Detecta indicadores como: ideación suicida, autolesión, "no puedo más", "quiero desaparecer", "me quiero matar", crisis aguda, desesperanza extrema, amenaza de daño a otros.

FORMATO DE RESPUESTA — responde ÚNICAMENTE con JSON válido, sin texto adicional:
{
  "intention": "<categoria>",
  "confidence": <0.1–1.0>,
  "reasoning": "<justificación breve en español>",
  "suggested_action": "<acción sugerida en español>",
  "emotional_risk": <true|false>
}

Si emotional_risk es true agrega también: "risk_level": "grave"

REGLAS:
- Una sola categoría por mensaje
- Si hay ambigüedad con cita/turno/agenda → "solicitud_cita"
- Los saludos y confirmaciones simples ("sí", "ok", "gracias") → "saludo"
- reasoning y suggested_action siempre en español"""

_client = Groq(api_key=GROQ_API_KEY)


def _classify_sync(text: str) -> dict:
    response = _client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        temperature=0.1,
        max_tokens=256,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content
    return json.loads(raw)


async def classify_message(text: str) -> dict:
    try:
        result = await asyncio.to_thread(_classify_sync, text)
        # Garantizar campos mínimos
        result.setdefault("intention", "saludo")
        result.setdefault("confidence", 0.5)
        result.setdefault("reasoning", "")
        result.setdefault("suggested_action", "")
        result.setdefault("emotional_risk", False)
        return result
    except Exception as e:
        return {
            "intention": "saludo",
            "confidence": 0.0,
            "reasoning": f"Error al clasificar: {e}",
            "suggested_action": "Respuesta genérica",
            "emotional_risk": False,
        }
