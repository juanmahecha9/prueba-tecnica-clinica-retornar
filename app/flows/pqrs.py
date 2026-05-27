import uuid


class PqrsFlow:
    """Flujo conversacional de PQRS con radicado UUID al cierre."""

    def __init__(self):
        self.step = "ask_tipo"
        self.tipo: str = ""
        self.descripcion: str = ""

    async def start(self) -> tuple[str, bool]:
        return (
            "Entendido, voy a ayudarte a radicar tu solicitud.\n"
            "¿Tu solicitud es una *petición*, una *queja* o un *reclamo*?",
            False,
        )

    async def next(self, text: str) -> tuple[str, bool]:
        handler = getattr(self, f"_step_{self.step}", None)
        if handler:
            return await handler(text)
        return ("Error en el flujo. Escribe 'hola' para reiniciar.", True)

    async def _step_ask_tipo(self, text: str) -> tuple[str, bool]:
        t = text.lower()
        if "petici" in t:
            self.tipo = "Petición"
        elif "queja" in t:
            self.tipo = "Queja"
        elif "reclamo" in t:
            self.tipo = "Reclamo"
        else:
            self.tipo = "PQRS"
        self.step = "ask_descripcion"
        return (
            f"Registraré tu *{self.tipo}*. "
            "Por favor cuéntame con detalle qué sucedió.",
            False,
        )

    async def _step_ask_descripcion(self, text: str) -> tuple[str, bool]:
        if len(text.strip()) < 10:
            return ("Por favor sé más específico para poder ayudarte mejor.", False)
        self.descripcion = text.strip()
        self.step = "ask_adicional"
        return (
            "Gracias por contarme. ¿Hay algún detalle adicional que quieras agregar? "
            "(Escribe *no* si ya está completo)",
            False,
        )

    async def _step_ask_adicional(self, text: str) -> tuple[str, bool]:
        if text.strip().lower() not in {"no", "nada", "no gracias", "listo", "eso es todo"}:
            self.descripcion += f"\n{text.strip()}"
        radicado = str(uuid.uuid4()).upper()
        return (
            f"✅ Tu {self.tipo} ha sido radicada exitosamente.\n\n"
            f"📋 *Número de radicado:* `{radicado}`\n\n"
            "Guarda este número. Nuestro equipo revisará tu caso y te contactará "
            "en un plazo máximo de *15 días hábiles*.\n\n"
            "¿Hay algo más en lo que pueda ayudarte?",
            True,
        )
