import os
import httpx
from dotenv import load_dotenv

load_dotenv()

ANYTHINGLLM_URL = os.getenv("ANYTHINGLLM_URL", "http://localhost:3001/api/v1/workspace/my-workspace/chat")
ANYTHINGLLM_KEY = os.getenv("ANYTHINGLLM_KEY")

_HEADERS = {
    "Authorization": f"Bearer {ANYTHINGLLM_KEY}",
    "Content-Type": "application/json",
}

_FALLBACK = (
    "En este momento no puedo acceder a nuestra base de conocimiento. "
    "Te recomiendo comunicarte directamente con la Clínica Retornar al número "
    "de atención o visitar nuestras instalaciones. ¿Puedo ayudarte con algo más?"
)


async def query_rag(message: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                ANYTHINGLLM_URL,
                headers=_HEADERS,
                json={"message": message, "mode": "chat"},
            )
            resp.raise_for_status()
            data = resp.json()
            # AnythingLLM devuelve el texto en textResponse
            return data.get("textResponse") or data.get("text") or _FALLBACK
    except httpx.ConnectError:
        return _FALLBACK
    except Exception as e:
        return f"Error al consultar la base de conocimiento: {e}\n\n{_FALLBACK}"
