# Arquitectura del Sistema — Clínica Retornar Chatbot

## Diagrama General

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USUARIO / PACIENTE                           │
│                   Navegador Web (Chrome, Edge…)                     │
└───────────────────────────┬─────────────────────────────────────────┘
                            │  HTTP GET /agent/html
                            │  WebSocket ws://localhost:8000/ws
                            ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     FRONTEND  (Estático)                            │
│              app/static/index.html  · Tailwind CSS CDN              │
│                                                                     │
│  ┌──────────────┐  ┌─────────────────────┐  ┌──────────────────┐   │
│  │ Burbuja USER │  │  Badge INTENCIÓN     │  │  Burbuja BOT     │   │
│  │  (verde)     │  │  (rojo · Groq result)│  │  (blanco/gris)   │   │
│  └──────────────┘  └─────────────────────┘  └──────────────────┘   │
└───────────────────────────┬─────────────────────────────────────────┘
                            │  JSON por WebSocket
                            ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  BACKEND  Python · FastAPI + Uvicorn                │
│                       app/main.py  (puerto 8000)                    │
│                                                                     │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                  WebSocket Handler  /ws                     │   │
│   │                                                             │   │
│   │   1. Recibe mensaje del usuario                             │   │
│   │   2. ¿Hay flujo activo en sesión?                           │   │
│   │       SÍ ──► continúa flujo  (sin reclasificar)            │   │
│   │       NO ──► clasifica con Groq                            │   │
│   │   3. Envía badge de intención al frontend (rojo)           │   │
│   │   4. Enruta según intención                                │   │
│   └──────────────────────┬──────────────────────────────────────┘   │
│                          │                                          │
│          ┌───────────────┼────────────────────┐                     │
│          │               │                    │                     │
│          ▼               ▼                    ▼                     │
│  ┌──────────────┐ ┌─────────────┐  ┌──────────────────────────┐    │
│  │ flows/       │ │ flows/      │  │ flows/rag.py             │    │
│  │ citas.py     │ │ pqrs.py     │  │                          │    │
│  │              │ │             │  │  consulta_clinica        │    │
│  │ Máquina de   │ │ Conversac.  │  │  info_administrativa     │    │
│  │ estados      │ │ + UUID      │  │                          │    │
│  │              │ │ radicado    │  │  ⚠ Riesgo emocional →   │    │
│  └──────┬───────┘ └─────────────┘  │    Protocolo urgente     │    │
│         │                          └────────────┬─────────────┘    │
│         │                                       │                  │
└─────────┼───────────────────────────────────────┼──────────────────┘
          │                                       │
          ▼                                       ▼
┌─────────────────────┐               ┌─────────────────────────────┐
│   SQLite            │               │  LLM 2 — Conocimiento        │
│   clinica.db        │               │  AnythingLLM · localhost:3001│
│                     │               │                             │
│  ┌───────────────┐  │               │  POST /api/v1/workspace/    │
│  │  patients     │  │               │       my-workspace/chat     │
│  │  50 registros │  │               │                             │
│  └───────────────┘  │               │  Base de conocimiento RAG   │
│  ┌───────────────┐  │               │  (pag. web + docs clinica)  │
│  │  appointments │  │               └──────────────�┬──────────────┘
│  │  slots 30 min │  │                              │
│  └───────────────┘  │                              ▼
└─────────────────────┘               ┌─────────────────────────────┐
                                      │   Modelo embebido en        │
                                      │   AnythingLLM               │
                                      └─────────────────────────────┘
          │
          │  (clasificación)
          ▼
┌─────────────────────────────────────────────────────────────────────┐
│           LLM 1 — CLASIFICACIÓN DE INTENCIONES                      │
│                     GROQ API  (nube)                                │
│              api.groq.com  · llama-3.3-70b-versatile                │
│                                                                     │
│  Input:  mensaje del usuario                                        │
│  Output: { intention, confidence, reasoning,                        │
│            suggested_action, emotional_risk }                       │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Flujos por Intención

```
Mensaje usuario
      │
      ▼
┌─────────────────────────────────┐
│  Groq Classifier                │
│  llama-3.3-70b-versatile        │
└────────────┬────────────────────┘
             │
    ┌────────┴──────────────────────────────────┐
    │                                           │
    ▼                                           ▼
solicitud_cita                        consulta_clinica / info_administrativa
    │                                           │
    ▼                                           ├── emotional_risk=true
┌─────────────────────────┐          │          │    └─► Protocolo urgente
│ Flujo Citas (SQLite)    │          │          │        + Línea 106
│                         │          │          │        + Escalada humana
│ 1. Pide documento       │          │          │
│ 2. Busca en BD          │          │          └── emotional_risk=false
│    ├─ Existe → confirma │          │               └─► RAG AnythingLLM
│    └─ No existe → alta  │          │
│ 3. Elige especialista   │          ▼
│    · Dr. A. Ramírez     │     pqrs
│    · Dra. S. López      │          │
│    · Dr. P. Herrera     │          ▼
│ 4. Elige fecha          │  ┌─────────────────────┐
│    (Lun-Vie)            │  │ Flujo PQRS          │
│ 5. Elige slot 30min     │  │ 1. Tipo (P/Q/R)     │
│    7AM – 5PM            │  │ 2. Descripción      │
│ 6. Confirma → INSERT BD │  │ 3. Adicional        │
└─────────────────────────┘  │ 4. UUID radicado    │
                             └─────────────────────┘
```

---

## Stack Tecnológico

| Capa          | Tecnología                                   | Motivo                                  |
| ------------- | -------------------------------------------- | --------------------------------------- |
| Frontend      | HTML + Tailwind CSS CDN                      | Sin build step, cero dependencias front |
| Transporte    | WebSocket (`/ws`)                            | Bidireccional, tiempo real              |
| Backend       | FastAPI + Uvicorn                            | ASGI async, mínimo overhead             |
| Hot-reload    | watchfiles (incluido en `uvicorn[standard]`) | Auto-reinicio al guardar                |
| Clasificador  | Groq API · llama-3.3-70b                     | Rápido, JSON mode nativo                |
| RAG           | AnythingLLM local (puerto 3001)              | Base de conocimiento clínica            |
| Base de datos | SQLite (built-in Python)                     | Sin servidor, portátil                  |
| UUID          | `uuid` (built-in Python)                     | Radicados únicos PQRS                   |

**Dependencias pip (solo 3 directas):**

```
fastapi
uvicorn[standard]
groq
```

---

## Protocolo Riesgo Emocional Grave

```
Mensaje con indicadores de crisis
(ideación suicida, autolesión, desesperanza extrema)
              │
              ▼
   Groq devuelve emotional_risk: true
              │
              ▼
   Backend envía respuesta urgente:
   · Mensaje empático y contenedor
   · Referencia Línea 106 (crisis, gratuita 24h)
   · Notificación de escalada a agente humano
              │
              ▼
   Flujo se cierra (no continúa en bot)
   → Agente humano toma el caso
```

---

## Indicadores de Medición

| #   | Indicador                         | Cómo medirlo                                                  |
| --- | --------------------------------- | ------------------------------------------------------------- |
| 1   | **Precisión del clasificador**    | % de intenciones correctas vs. muestra etiquetada manualmente |
| 2   | **Tiempo de respuesta promedio**  | ms entre receive_text() y send_json() en main.py              |
| 3   | **Tasa de completitud de flujos** | Citas/PQRS iniciadas vs. finalizadas con éxito                |

---

## Riesgos y Mitigaciones

| Riesgo                             | Impacto                          | Mitigación                                                                                 |
| ---------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------ |
| Groq API caída                     | Sin clasificación → sistema mudo | Fallback a intención `saludo` + mensaje genérico de ayuda                                  |
| AnythingLLM no disponible          | RAG sin respuesta                | `httpx.ConnectError` capturado → mensaje de fallback con datos de contacto directo         |
| Falso negativo en riesgo emocional | No detecta crisis real           | Prompt con ejemplos explícitos + umbral bajo de confianza; cualquier duda activa protocolo |

---

---

# 4.1 Documento de Diseño — Agente Conversacional Clínica Retornar

## 1. Arquitectura General del Agente

El sistema integra **dos inteligencias artificiales** con roles diferenciados dentro de un backend Python/FastAPI:

- **IA de Clasificación (Groq · llama-3.3-70b-versatile):** recibe cada mensaje del usuario y devuelve un JSON estructurado con la intención detectada (`solicitud_cita`, `consulta_clinica`, `info_administrativa`, `pqrs`, `saludo`, `despedida`) y una bandera `emotional_risk`. Opera únicamente cuando no hay un flujo de sesión activo.

- **IA de Conocimiento (AnythingLLM local · RAG):** alimentada con los documentos y la página web de Clínica Retornar, responde preguntas sobre servicios, tratamientos, horarios e información institucional. Se invoca exclusivamente cuando la intención es `consulta_clinica` o `info_administrativa` y no hay riesgo emocional activo.

El diagrama general del sistema se describe en la sección **Diagrama General** de este documento. Los flujos de decisión se detallan en **Flujos por Intención**.

## 2. Herramientas Seleccionadas y Justificación

| Componente          | Herramienta                          | Justificación                                                                                          |
| ------------------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| **IA Clasificador** | Groq API · llama-3.3-70b-versatile   | Latencia sub-segundo, JSON mode nativo, sin infraestructura propia; ideal para clasificación en tiempo real |
| **IA Conocimiento** | AnythingLLM (local, puerto 3001)     | RAG privado sobre documentos de la clínica; cero costos de nube para consultas frecuentes; fácil actualización de base de conocimiento |
| **Backend**         | Python · FastAPI + Uvicorn           | Framework ASGI async; WebSocket nativo; ecosistema maduro para IA                                      |
| **Base de datos**   | SQLite                               | Sin servidor; portátil; suficiente para el volumen de citas y PQRS del MVP                             |
| **Frontend**        | HTML + Tailwind CSS CDN              | Sin build step; entrega estática desde el propio backend                                               |
| **Transporte**      | WebSocket (`/ws`)                    | Canal bidireccional para mensajería en tiempo real sin polling                                         |

## 3. Puntos de Intervención Humana y Criterios

El agente humano interviene en **tres situaciones concretas**:

| Punto de intervención                | Criterio de activación                                                                                                           | Acción del sistema                                                                                         |
| ------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| **Riesgo emocional grave**           | El clasificador devuelve `emotional_risk: true` (ideación suicida, autolesión, desesperanza extrema)                            | El bot envía respuesta empática + Línea 106, cierra el flujo automático y genera alerta al equipo clínico |
| **Paciente no encontrado en BD**     | El documento ingresado no existe en `patients` y el usuario declina el alta voluntaria tras dos intentos                        | El bot informa que un asesor se comunicará; el caso queda registrado para seguimiento manual               |
| **Intención no reconocida repetida** | Confianza del clasificador < 0.5 en dos mensajes consecutivos dentro de la misma sesión                                         | El bot notifica que transferirá la conversación a un agente humano y finaliza el flujo automático          |

## 4. Tratamiento de Mensajes con Contenido de Riesgo Emocional Grave

**(Punto de obligatorio desarrollo)**

Cuando el clasificador detecta indicadores de crisis (ideación suicida, autolesión, desesperanza extrema, solicitudes de ayuda urgente de salud mental), el sistema ejecuta el siguiente protocolo en orden estricto:

1. **Detección:** el campo `emotional_risk: true` en la respuesta JSON de Groq activa el protocolo; el umbral de confianza requerido es deliberadamente bajo (cualquier señal activa el protocolo ante la duda).
2. **Respuesta inmediata empática:** el bot envía un mensaje contenedor que valida la experiencia del usuario, sin minimizar ni desviar ("Entiendo que estás pasando por un momento muy difícil…").
3. **Recursos de crisis:** se incluye de forma prominente el número **Línea 106** (atención a crisis, gratuita, disponible 24/7).
4. **Cierre del flujo automático:** el bot no continúa ningún flujo transaccional (citas, PQRS); el canal conversacional permanece abierto solo para acompañamiento básico.
5. **Escalada a agente humano:** se genera una alerta interna (log prioritario / notificación al equipo clínico) para que un profesional retome el caso de forma inmediata.
6. **No reclasificación:** los mensajes posteriores en esa sesión no se reclasifican; el modo crisis permanece hasta que un humano cierre la sesión.

## 5. Indicadores de Desempeño en Operación

| #   | Indicador                             | Definición y forma de medición                                                                   |
| --- | ------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 1   | **Precisión del clasificador**        | % de intenciones asignadas correctamente sobre una muestra etiquetada manualmente (meta ≥ 90 %) |
| 2   | **Tiempo de respuesta extremo a extremo** | Milisegundos entre la recepción del mensaje WebSocket y el envío de la primera respuesta al frontend (meta ≤ 1 500 ms) |
| 3   | **Tasa de completitud de flujos**     | Proporción de citas y PQRS iniciadas que se finalizan con éxito (meta ≥ 75 %)                   |

## 6. Riesgos Identificados y Estrategias de Mitigación

| #   | Riesgo                                                  | Impacto                                                        | Mitigación                                                                                                                  |
| --- | ------------------------------------------------------- | -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Caída de la IA de Clasificación (Groq API)**          | El sistema no puede enrutar ningún mensaje; queda mudo          | Fallback automático a intención genérica `saludo`; mensaje de ayuda con contacto directo de la clínica; log de alerta      |
| 2   | **Indisponibilidad de la IA de Conocimiento (AnythingLLM)** | Las consultas sobre servicios y la clínica no obtienen respuesta | Captura de `httpx.ConnectError`; respuesta de fallback con datos de contacto directo; reintentos con backoff exponencial    |
| 3   | **Falso negativo en detección de riesgo emocional**     | Una crisis real pasa desapercibida y el bot continúa el flujo transaccional | Prompt del clasificador con ejemplos explícitos y variantes culturales; umbral de activación conservador (ante la duda, protocolo activo); revisión periódica de transcripciones para afinar el modelo |
