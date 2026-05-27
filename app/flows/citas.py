import asyncio
import re
from datetime import datetime, timedelta
from app.database import (
    SPECIALISTS,
    get_patient,
    save_patient,
    get_available_slots,
    book_appointment,
)

_POSITIVE = {"si", "sí", "yes", "ok", "okay", "claro", "correcto", "exacto", "afirmativo", "confirmo"}
_DAYS_ES = {
    "lunes": 0, "martes": 1, "miércoles": 2, "miercoles": 2,
    "jueves": 3, "viernes": 4,
}


def _next_weekday(weekday: int) -> str:
    today = datetime.now()
    days_ahead = (weekday - today.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    target = today + timedelta(days=days_ahead)
    return target.strftime("%Y-%m-%d")


def _parse_date(text: str) -> str | None:
    text = text.strip().lower()
    for name, wd in _DAYS_ES.items():
        if name in text:
            return _next_weekday(wd)
    # DD/MM/YYYY o YYYY-MM-DD
    match = re.search(r"(\d{4})-(\d{2})-(\d{2})", text)
    if match:
        return match.group(0)
    match = re.search(r"(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})", text)
    if match:
        d, m, y = match.group(1), match.group(2), match.group(3)
        return f"{y}-{m.zfill(2)}-{d.zfill(2)}"
    return None


class CitasFlow:
    """Máquina de estados para el flujo de agendamiento de citas."""

    def __init__(self):
        self.step = "ask_doc"
        self.patient: dict | None = None
        self.doc: str = ""
        self.nombres: str = ""
        self.apellidos: str = ""
        self.telefonos: str = ""
        self.specialist: dict | None = None
        self.date: str = ""
        self.collecting_new = False

    async def start(self) -> tuple[str, bool]:
        return (
            "¡Claro! Para gestionar tu cita necesito tu número de documento. ¿Cuál es?",
            False,
        )

    async def next(self, text: str) -> tuple[str, bool]:
        text = text.strip()
        handler = getattr(self, f"_step_{self.step}", None)
        if handler:
            return await handler(text)
        return ("Ocurrió un error en el flujo. Escribe 'hola' para reiniciar.", True)

    async def _step_ask_doc(self, text: str) -> tuple[str, bool]:
        doc = re.sub(r"\D", "", text)
        if len(doc) < 6:
            return ("Por favor ingresa un número de documento válido (solo números).", False)
        self.doc = doc
        patient = await asyncio.to_thread(get_patient, doc)
        if patient:
            self.patient = patient
            nombre = f"{patient['nombres']} {patient['apellidos']}"
            self.step = "confirm_patient"
            return (
                f"Encontré tu registro: *{nombre}*, tel. {patient['telefonos']}.\n"
                "¿Estos datos son correctos? (sí / no)",
                False,
            )
        else:
            self.step = "collect_nombres"
            return (
                "No encontré tu documento en el sistema. Vamos a registrarte.\n"
                "¿Cuál es tu nombre completo?",
                False,
            )

    async def _step_confirm_patient(self, text: str) -> tuple[str, bool]:
        if text.lower() in _POSITIVE:
            self.step = "select_specialist"
            return self._specialist_menu(), False
        else:
            self.step = "collect_nombres"
            return ("Entendido. ¿Cuál es tu nombre completo?", False)

    async def _step_collect_nombres(self, text: str) -> tuple[str, bool]:
        parts = text.strip().split()
        if len(parts) < 2:
            return ("Por favor escribe tu nombre y apellido.", False)
        mid = len(parts) // 2
        self.nombres = " ".join(parts[:mid])
        self.apellidos = " ".join(parts[mid:])
        self.step = "collect_telefono"
        return ("¿Y tu número de teléfono?", False)

    async def _step_collect_telefono(self, text: str) -> tuple[str, bool]:
        tel = re.sub(r"\D", "", text)
        if len(tel) < 7:
            return ("Por favor ingresa un teléfono válido.", False)
        self.telefonos = tel
        await asyncio.to_thread(save_patient, self.doc, self.nombres, self.apellidos, tel)
        self.patient = {"documento": self.doc, "nombres": self.nombres,
                        "apellidos": self.apellidos, "telefonos": tel}
        self.step = "select_specialist"
        return (
            f"¡Listo! Te registré como {self.nombres} {self.apellidos}.\n"
            + self._specialist_menu(),
            False,
        )

    async def _step_select_specialist(self, text: str) -> tuple[str, bool]:
        choice = re.sub(r"\D", "", text)
        if choice in ("1", "2", "3"):
            self.specialist = SPECIALISTS[int(choice) - 1]
            self.step = "select_date"
            return (
                f"Perfecto, agendarás con *{self.specialist['nombre']}* "
                f"({self.specialist['especialidad']}).\n"
                "Los turnos son de 30 minutos, lunes a viernes de 7 AM a 5 PM.\n"
                "¿Qué día prefieres? Puedes decir el día de la semana "
                "(ej. *lunes*, *martes*) o una fecha (DD/MM/AAAA).",
                False,
            )
        return (f"Por favor elige 1, 2 o 3.\n{self._specialist_menu()}", False)

    async def _step_select_date(self, text: str) -> tuple[str, bool]:
        date = _parse_date(text)
        if not date:
            return (
                "No entendí la fecha. Escribe el día de la semana "
                "(ej. *viernes*) o una fecha como 30/05/2026.",
                False,
            )
        # Verificar que sea día hábil
        dt = datetime.strptime(date, "%Y-%m-%d")
        if dt.weekday() >= 5:
            return ("Ese día es fin de semana. Por favor elige de lunes a viernes.", False)
        if dt.date() < datetime.now().date():
            return ("Esa fecha ya pasó. Por favor elige una fecha futura.", False)
        self.date = date
        slots = await asyncio.to_thread(get_available_slots, self.specialist["id"], date)
        if not slots:
            return (
                f"Lo siento, no hay turnos disponibles el {date} con "
                f"{self.specialist['nombre']}. ¿Quieres otro día?",
                False,
            )
        self.step = "select_time"
        slots_display = "  ".join(slots[:10])
        more = f" (+{len(slots)-10} más)" if len(slots) > 10 else ""
        return (
            f"Turnos disponibles el {date}:\n{slots_display}{more}\n"
            "¿Qué hora te queda mejor?",
            False,
        )

    async def _step_select_time(self, text: str) -> tuple[str, bool]:
        match = re.search(r"(\d{1,2})[:\s]?(\d{0,2})", text)
        if not match:
            return ("No entendí la hora. Escribe algo como *08:00* o *10:30*.", False)
        h = int(match.group(1))
        m_str = match.group(2)
        m = int(m_str) if m_str else 0
        m = 0 if m < 15 else 30
        slot = f"{h:02d}:{m:02d}"
        available = await asyncio.to_thread(
            get_available_slots, self.specialist["id"], self.date
        )
        if slot not in available:
            return (
                f"El turno {slot} no está disponible. "
                f"Disponibles: {', '.join(available[:5])}",
                False,
            )
        ok = await asyncio.to_thread(
            book_appointment, self.doc, self.specialist["id"], self.date, slot
        )
        if ok:
            return (
                f"✅ ¡Cita confirmada!\n"
                f"• Paciente: {self.patient['nombres']} {self.patient['apellidos']}\n"
                f"• Especialista: {self.specialist['nombre']} ({self.specialist['especialidad']})\n"
                f"• Fecha: {self.date} a las {slot}\n\n"
                "Recibirás recordatorio por teléfono. ¿Hay algo más en lo que pueda ayudarte?",
                True,
            )
        return (
            "Ese turno acaba de ser tomado. Por favor elige otro.\n"
            + "Disponibles: " + ", ".join(available[:5]),
            False,
        )

    def _specialist_menu(self) -> str:
        lines = ["¿Con qué especialista quieres tu cita?"]
        for s in SPECIALISTS:
            lines.append(f"  *{s['id']}.* {s['nombre']} — {s['especialidad']}")
        lines.append("Responde con el número (1, 2 o 3).")
        return "\n".join(lines)
