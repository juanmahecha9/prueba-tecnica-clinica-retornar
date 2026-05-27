# 🏥 Chatbot Clínica Retornar - Prueba Técnica

Este proyecto simula un chatbot de WhatsApp (vía web) para la Clínica Retornar, utilizando un sistema híbrido que clasifica intenciones con la API de Groq y genera respuestas expertas usando una base de conocimiento (RAG) mediante AnythingLLM.

A continuación, se detalla el paso a paso para desplegar y ejecutar el sistema de manera local.

---

## 🔑 Paso 0: Configurar las variables de entorno

El proyecto **no incluye API keys** en el código. Debes crearlas manualmente antes de ejecutar cualquier servicio.

### Backend Python

1. Copia el archivo de ejemplo en la raíz del proyecto:

   ```bash
   cp .env.example .env        # Linux / Mac / Git Bash
   copy .env.example .env      # Windows CMD
   ```

2. Abre `.env` y rellena tus valores reales:

   ```env
   GROQ_API_KEY=gsk_TU_CLAVE_AQUI
   ANYTHINGLLM_KEY=TU_API_KEY_DE_ANYTHINGLLM
   ANYTHINGLLM_URL=http://localhost:3001/api/v1/workspace/my-workspace/chat
   ```

   - **`GROQ_API_KEY`** → Obtenla en [console.groq.com](https://console.groq.com).
   - **`ANYTHINGLLM_KEY`** → Se genera dentro de AnythingLLM tras el onboarding: `Settings → API Keys → Generate new key`.
   - **`ANYTHINGLLM_URL`** → Déjala tal cual si usas el puerto 3001 local.

### AnythingLLM (Docker)

El contenedor lee su propia configuración desde `.container/anythingllm/storage/.env`.

1. Copia el archivo de ejemplo:

   ```bash
   cd .container/anythingllm/storage
   cp .env.example .env        # Linux / Mac / Git Bash
   copy .env.example .env      # Windows CMD
   ```

2. Abre el `.env` y reemplaza los placeholders:

   ```env
   GROQ_API_KEY='gsk_TU_CLAVE_AQUI'
   SIG_KEY='cadena_hexadecimal_aleatoria_de_64_chars'
   SIG_SALT='cadena_hexadecimal_aleatoria_de_64_chars'
   ```

> **Importante:** Los archivos `.env` están en `.gitignore`. Nunca los subas al repositorio.

---

## 🚀 Paso 1: Configurar el Agente RAG Local (AnythingLLM)

> [!IMPORTANT]
> Es **estrictamente necesario** configurar primero AnythingLLM y cargar los documentos de conocimiento antes de ejecutar el backend.

1. **Navega al directorio del contenedor:**

   ```bash
   cd .container/anythingllm
   ```

2. **Levanta el servicio con Docker:**

   ```bash
   docker-compose up -d
   ```

3. **Configura el conocimiento en AnythingLLM:**
   Sigue **al pie de la letra** las instrucciones en [`.container/anythingllm/readme.md`](.container/anythingllm/readme.md). Allí se explica cómo completar el Onboarding inicial, subir la base de conocimiento (archivos `.md`) y vectorizar los datos en tu Workspace. _Sin este paso, el bot no podrá contestar consultas médicas ni administrativas._

4. **Obtén tu API Key de AnythingLLM:**
   Ve a `http://localhost:3001` → `Settings → API Keys → Generate new key` y cópiala en el `.env` raíz como `ANYTHINGLLM_KEY`.

---

## 🛠️ Paso 2: Ejecutar el Sistema Backend (Python)

Una vez que AnythingLLM esté corriendo en el puerto 3001 y configurado con tus documentos, vuelve a la raíz del proyecto:

1. **Activa el entorno virtual:**

   - _En Windows PowerShell:_
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - _En Windows CMD:_
     ```cmd
     .\venv\Scripts\activate.bat
     ```
   - _En Linux / Mac / Git Bash:_
     ```bash
     source venv/bin/activate
     ```

2. **Instala las dependencias:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Ejecuta la aplicación:**

   ```bash
   python run.py
   ```

   _(En Windows, si hay problemas con variables de entorno: `.\venv\Scripts\python.exe run.py`)_

---

**¡Listo!** Accede a `http://localhost:8000/agent/html` para probar el chatbot.
