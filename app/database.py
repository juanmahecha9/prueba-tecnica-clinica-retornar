import sqlite3
import asyncio
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "clinica.db"

PATIENTS_SEED = [
    ("1010234567", "Juan David", "Gómez Pérez", "3101234567"),
    ("1020345678", "María Camila", "Rodríguez López", "3202345678"),
    ("1030456789", "Carlos Alberto", "Martínez García", "3003456789"),
    ("1040567890", "Ana María", "González Sánchez", "3154567890"),
    ("1050678901", "Luis Fernando", "Ramírez Torres", "3185678901"),
    ("1060789012", "Laura Daniela", "Pérez Gómez", "3116789012"),
    ("1070890123", "Pedro Pablo", "Sánchez Díaz", "3127890123"),
    ("1080901234", "Carmen Rosa", "Díaz Ramírez", "3168901234"),
    ("1090012345", "Jorge Eliécer", "Torres Ruiz", "3179012345"),
    ("1100123456", "Marta Lucía", "Ruiz Castro", "3190123456"),
    ("1110234567", "Andrés Felipe", "Castro Ortiz", "3011234567"),
    ("1120345678", "Diana Carolina", "Ortiz Vargas", "3052345678"),
    ("1130456789", "Diego Alejandro", "Vargas Rojas", "3143456789"),
    ("1140567890", "Paula Andrea", "Rojas Silva", "3104567890"),
    ("1150678901", "Óscar Eduardo", "Silva Morales", "3205678901"),
    ("1160789012", "Sandra Milena", "Morales Herrera", "3006789012"),
    ("1170890123", "Héctor Fabio", "Herrera Guzmán", "3157890123"),
    ("1180901234", "Ángela Patricia", "Guzmán Muñoz", "3188901234"),
    ("1190012345", "Javier Enrique", "Muñoz Ríos", "3119012345"),
    ("1200123456", "Gloria Inés", "Ríos Navarro", "3120123456"),
    ("1210234567", "Camilo Ernesto", "Navarro Quintero", "3161234567"),
    ("1220345678", "Luz Marina", "Quintero Cárdenas", "3172345678"),
    ("1230456789", "Ricardo Antonio", "Cárdenas Salazar", "3193456789"),
    ("1240567890", "Blanca Nieves", "Salazar Mendoza", "3014567890"),
    ("1250678901", "Mario Alfonso", "Mendoza Castillo", "3055678901"),
    ("1260789012", "Yolanda del Carmen", "Castillo Ospina", "3146789012"),
    ("1270890123", "Víctor Manuel", "Ospina Rincón", "3107890123"),
    ("1280901234", "Claudia Marcela", "Rincón Montoya", "3208901234"),
    ("1290012345", "Edgar Mauricio", "Montoya Jaramillo", "3009012345"),
    ("1300123456", "Olga Lucía", "Jaramillo Franco", "3150123456"),
    ("1310234567", "Gustavo Adolfo", "Franco Parra", "3181234567"),
    ("1320345678", "Patricia Helena", "Parra Mejía", "3112345678"),
    ("1330456789", "Hernán Darío", "Mejía Arias", "3123456789"),
    ("1340567890", "Mónica Julieth", "Arias Buitrago", "3164567890"),
    ("1350678901", "Fabián Leonardo", "Buitrago Peña", "3175678901"),
    ("1360789012", "Carolina Isabel", "Peña Suárez", "3196789012"),
    ("1370890123", "Alonso de Jesús", "Suárez Marín", "3017890123"),
    ("1380901234", "Elizabeth", "Marín Castaño", "3058901234"),
    ("1390012345", "Nelson Javier", "Castaño Valencia", "3149012345"),
    ("1400123456", "Nidia Esperanza", "Valencia Londoño", "3100123456"),
    ("1410234567", "William Alexander", "Londoño Giraldo", "3201234567"),
    ("1420345678", "Johana Catalina", "Giraldo Orozco", "3002345678"),
    ("1430456789", "Rubén Darío", "Orozco Agudelo", "3153456789"),
    ("1440567890", "Margarita Rosa", "Agudelo Osorio", "3184567890"),
    ("1450678901", "Jhon Jairo", "Osorio Bustamante", "3115678901"),
    ("1460789012", "Yenny Paola", "Bustamante Correa", "3126789012"),
    ("1470890123", "Iván René", "Correa Varela", "3167890123"),
    ("1480901234", "Viviana Andrea", "Varela Flórez", "3178901234"),
    ("1490012345", "Mauricio Andrés", "Flórez Bernal", "3199012345"),
    ("1500123456", "Ángela María", "Bernal Escobar", "3010123456"),
]

SPECIALISTS = [
    {"id": 1, "nombre": "Dr. Andrés Ramírez", "especialidad": "Psiquiatra"},
    {"id": 2, "nombre": "Dra. Sandra López", "especialidad": "Neuropsicóloga"},
    {"id": 3, "nombre": "Dr. Pablo Herrera", "especialidad": "Psiquiatra"},
]

# Turnos Lun-Vie 07:00–16:30, cada 30 min
ALL_SLOTS = [
    f"{h:02d}:{m:02d}"
    for h in range(7, 17)
    for m in (0, 30)
    if not (h == 16 and m == 30)
]


def _init_sync():
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            documento TEXT PRIMARY KEY,
            nombres   TEXT NOT NULL,
            apellidos TEXT NOT NULL,
            telefonos TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_doc   TEXT NOT NULL,
            specialist_id INTEGER NOT NULL,
            date          TEXT NOT NULL,
            time          TEXT NOT NULL,
            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(specialist_id, date, time)
        )
    """)
    c.execute("SELECT COUNT(*) FROM patients")
    if c.fetchone()[0] == 0:
        c.executemany(
            "INSERT INTO patients VALUES (?,?,?,?)",
            PATIENTS_SEED,
        )
    conn.commit()
    conn.close()


async def init_db():
    await asyncio.to_thread(_init_sync)


def get_patient(documento: str) -> dict | None:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM patients WHERE documento = ?", (documento,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def save_patient(documento: str, nombres: str, apellidos: str, telefonos: str):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT OR REPLACE INTO patients VALUES (?,?,?,?)",
        (documento, nombres, apellidos, telefonos),
    )
    conn.commit()
    conn.close()


def get_available_slots(specialist_id: int, date: str) -> list[str]:
    conn = sqlite3.connect(str(DB_PATH))
    booked = {
        row[0]
        for row in conn.execute(
            "SELECT time FROM appointments WHERE specialist_id=? AND date=?",
            (specialist_id, date),
        )
    }
    conn.close()
    return [s for s in ALL_SLOTS if s not in booked]


def book_appointment(patient_doc: str, specialist_id: int, date: str, time: str) -> bool:
    try:
        conn = sqlite3.connect(str(DB_PATH))
        conn.execute(
            "INSERT INTO appointments (patient_doc, specialist_id, date, time) VALUES (?,?,?,?)",
            (patient_doc, specialist_id, date, time),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False
