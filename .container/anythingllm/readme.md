# Ejecución del contenedor

```bash
docker-compose up -d
```

# Configuración Inicial y Conexión de IA

- Abre tu navegador e ingresa a `http://localhost:3001`.

Allí verás el asistente de configuración inicial (Onboarding). Sigue estos pasos:

- **Selección de LLM:** Te pedirá elegir qué motor de inteligencia artificial quieres usar. Puedes conectar fácilmente tus credenciales de Groq, OpenAI o Gemini si ya tienes las APIs, o usar el modelo por defecto que te ofrezca.
- **Base de Datos Vectorial:** Selecciona **LanceDB**. Es la base de datos que AnythingLLM trae integrada por defecto; no requiere configuración adicional y funciona perfectamente para una prueba de concepto (PoC).
- **Embedding Model:** Selecciona el modelo interno (**Built-in**) para que el sistema transforme el texto en vectores de manera local y totalmente gratuita.

# Instrucciones para Vectorizar tus Archivos `.md`

Una vez que termines el Onboarding, sigue estos pasos para inyectarle conocimiento a tu agente:

1. **Crear un Workspace:** En el panel izquierdo, crea un nuevo espacio de trabajo (por ejemplo, "PoC Documentación"). Un Workspace funciona como un cerebro aislado; el bot solo usará la información que esté dentro de él.
2. **Subir el Documento:** Haz clic en el ícono del portapapeles o en la sección "Data Document" (o "Workspace Documents") justo al lado de tu nuevo espacio. Luego, arrastra y suelta tus archivos `.md` en la zona de carga.
3. **Vectorizar (El paso clave):** Subir el archivo no es suficiente. Debes seleccionarlo (marcando el checkbox al lado del archivo) en la columna de "Mis Documentos". 
4. **Guardar e incrustar:** Haz clic en el botón "Save and Embed" o "Move to Workspace" (la interfaz puede variar un poco según la versión, pero la idea es pasar el documento a tu espacio activo).
   
   *Verás una barra de progreso. En este momento, el sistema está leyendo tus `.md`, dividiéndolos en fragmentos y convirtiendo el texto a vectores dentro de LanceDB.*

5. **Probar el Agente:** Regresa a la pantalla de chat de tu Workspace. Escribe una pregunta relacionada con la información que pusiste en tus archivos `.md`. Verás que el agente te responde y además cita el documento exacto de donde sacó la información.
