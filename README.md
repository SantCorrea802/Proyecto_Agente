# Asistente IA — Proyecto 3: Agentes de IA

Aplicación web de un agente inteligente de propósito general y análisis de datos mediante lenguaje natural. Desarrollada para la asignatura de Procesamiento del Lenguaje Natural.

El agente utiliza **smolagents** y Gemini para seleccionar y ejecutar herramientas de consulta SQL, análisis estadístico y generación de gráficos.

## Funcionalidades

- Chat de propósito general con historial persistente.
- Consultas en lenguaje natural sobre bases de datos SQLite.
- Importación y análisis de archivos CSV y XLSX.
- Generación de gráficos de barras, líneas, circulares, dispersión, histogramas y matrices de confusión.
- Visualización de tablas, herramientas ejecutadas, Markdown, código y ecuaciones matemáticas.
- Interfaz con modo claro y oscuro.

## Tecnologías

Python, FastAPI, smolagents, Gemini, SQLite, Pandas, React, TypeScript, Vite, Tailwind CSS y Recharts.

## Requisitos

- Python (entorno probado con 3.14.6).
- Node.js y npm (entorno probado con Node.js 24.18.0 y npm 11.16.0).
- Conexión a Internet y una clave API de Gemini con acceso al modelo configurado.
- Git, si se desea clonar el repositorio.

No se requiere GPU. La aplicación se ejecuta localmente, pero utiliza un modelo de lenguaje mediante una API externa.

## Instalación y ejecución

Clonar o descargar el repositorio desde GitHub y abrir una terminal en su carpeta raíz. Los siguientes comandos están escritos para Windows PowerShell.

### 1. Configurar el backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

Crear un archivo `.env` en la raíz del proyecto con las siguientes variables:

```dotenv
LLM_API_KEY=TU_CLAVE_API
LLM_MODEL=gemini-3.5-flash-lite
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

La clave puede obtenerse en [Google AI Studio](https://aistudio.google.com/apikey). El modelo debe estar habilitado para la cuenta utilizada. No publicar ni compartir el archivo `.env`.

Iniciar el backend desde la raíz del proyecto:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Documentación de la API: http://127.0.0.1:8000/docs

### 2. Configurar el frontend

Abrir una segunda terminal en la raíz del proyecto, sin detener el backend:

```powershell
cd frontend
npm ci
npm run dev -- --port 5173 --strictPort
```

Abrir la aplicación en **http://localhost:5173/**.

Mantener ambas terminales en ejecución mientras se utiliza la aplicación.

## Ejemplos de uso

- Sin fuente de datos: «Explica el teorema de Bayes con un ejemplo».
- Con Chinook: «Genera un gráfico de barras de los cinco países con mayores ingresos».
- Adjuntando un CSV o XLSX: «Resume los datos y calcula sus principales estadísticas».

Las bases predeterminadas se encuentran en `data/`. Los archivos CSV y XLSX adicionales deben importarse desde la interfaz. Las conversaciones y fuentes importadas se almacenan localmente en `data/app.sqlite3` y `data/importados/`.

## Pruebas

Desde la raíz del proyecto, con el entorno virtual activado:

```powershell
python -m pytest tests/ -v
```

Desde `frontend/`:

```powershell
npm run lint
npm run build
npm audit
```

Durante el desarrollo se superaron 105 pruebas automatizadas del backend y se verificó el funcionamiento de la interfaz web.

## Estructura del proyecto

```text
backend/    # Agente, herramientas, API y persistencia
frontend/   # Aplicación web
data/      # Bases de datos y archivos de ejemplo
tests/     # Pruebas automatizadas
```

## Limitaciones

La aplicación está diseñada para una demostración académica local, sin autenticación ni despliegue público. Las respuestas del agente pueden contener errores y dependen de la disponibilidad y cuota de la API del modelo. No se deben importar datos sensibles o confidenciales sin autorización, ya que las preguntas y resultados de herramientas pueden enviarse al proveedor del LLM.
