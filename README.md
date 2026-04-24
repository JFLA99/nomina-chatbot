# NóminaBot 🤖

Chatbot informativo de FAQs para el área de **Nómina y Contratación**, construido con FastAPI + OpenAI (gpt-4o-mini). Incluye búsqueda automática de información oficial en sitios gubernamentales colombianos (.gov.co).

---

## Arquitectura

```
frontend/index.html
       │  HTTP POST /chat
       ▼
backend/main.py  (FastAPI)
       │  Python SDK
       ▼
  OpenAI API  (gpt-4o-mini)
       │
  data/FAQ_Chatbot_Nomina_IA.xlsx  ← base de conocimiento
       │
       └─ Búsqueda web automática en .gov.co cuando no hay info en FAQs
```

---

## Estructura del proyecto

```
nomina-chatbot/
├── backend/
│   ├── main.py                 # API FastAPI (entrypoint)
│   ├── routers/
│   │   └── chat_router.py      # Definición de rutas y endpoints
│   ├── controllers/
│   │   ├── chat_controller.py  # Lógica de chat y llamadas a OpenAI
│   │   ├── faq_controller.py   # Carga y normalización del banco de FAQs
│   │   └── web_search_agent.py # Búsqueda automática en sitios .gov.co
│   ├── schemas.py             # Modelos Pydantic para request/response
│   ├── requirements.txt       # Dependencias Python
│   ├── .env                   # Variables de entorno locales (no versionar)
│   └── __init__.py
├── data/
│   └── FAQ_Chatbot_Nomina_IA.xlsx   # Banco de FAQs
├── frontend/
│   └── index.html             # UI de chat (HTML/JS, sin framework)
├── .gitignore
└── README.md
```

---

## Configuración y ejecución local

### 1. Clonar el repositorio

```bash
git clone https://github.com/JFLA99/nomina-chatbot.git
cd nomina-chatbot
```

### 2. Configurar variables de entorno

```bash
cd backend
cp .env.example .env
```

Edita `.env` y agrega tu API key de OpenAI:

```env
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

**Dependencias principales:**
- `fastapi` + `uvicorn`: Framework web y servidor ASGI
- `openai`: SDK para llamadas a la API de OpenAI
- `pandas` + `openpyxl`: Procesamiento del Excel con FAQs
- `langchain` + `langchain-openai` + `langchain-community`: Búsqueda web automática en .gov.co
- `pydantic`: Validación de datos y modelos
- `python-dotenv`: Gestión de variables de entorno

> Recomendado: usar un entorno virtual
> ```bash
> python -m venv venv
> source venv/bin/activate   # Linux/Mac
> venv\Scripts\activate      # Windows
> pip install -r requirements.txt
> ```

### 4. Iniciar el backend

```bash
cd backend
uvicorn main:app --reload --port 8001
```

> Alternativa desde la raíz del proyecto:
> ```bash
> uvicorn backend.main:app --reload --port 8001
> ```

El servidor quedará disponible en: `http://localhost:8001`
Documentación automática (Swagger): `http://localhost:8001/docs`

### 5. Abrir el frontend

Abre directamente en el navegador:

```
frontend/index.html
```

O sírvelo con cualquier servidor estático:

```bash
cd frontend
python -m http.server 3000
# → http://localhost:3000
```

---

## Endpoints de la API

| Método | Ruta           | Descripción                              |
|--------|----------------|------------------------------------------|
| GET    | `/`            | Health check                             |
| GET    | `/faqs`        | Lista completa de FAQs cargadas          |
| GET    | `/categories`  | Categorías únicas del banco de FAQs      |
| POST   | `/chat`        | Endpoint principal del chatbot           |

### Ejemplo de request a `/chat`

```json
POST /chat
{
  "messages": [
    { "role": "user", "content": "¿Cómo descargo mis colillas de pago?" }
  ],
  "model": "gpt-4o-mini"
}
```

### Ejemplo de response

```json
{
  "reply": "Puedes consultar tus colillas en MiNómina > Mis Comprobantes > Descarga...\n📁 Fuente: FAQ 'Nómina y Pagos'",
  "model_used": "gpt-4o-mini"
}
```

---

## 🚀 Características principales

### Búsqueda automática en fuentes oficiales
Cuando el chatbot no encuentra información suficiente en su base de FAQs, automáticamente busca información relevante en sitios web gubernamentales colombianos (.gov.co):

- **Dominios soportados**: minsalud.gov.co, mintrabajo.gov.co, dian.gov.co, supersalud.gov.co, icbf.gov.co, prosperidadsocial.gov.co, entre otros
- **Activación automática**: Se activa cuando la respuesta del modelo indica falta de información
- **Resumen inteligente**: Usa GPT-4o-mini para extraer y resumir la información más relevante
- **Transparencia**: Las respuestas incluyen mención clara cuando provienen de fuentes web oficiales

### Ejemplo con búsqueda web

```json
POST /chat
{
  "messages": [
    { "role": "user", "content": "¿Cuáles son los requisitos para acceder a la pensión de vejez?" }
  ],
  "model": "gpt-4o-mini"
}
```

```json
{
  "reply": "No tengo información específica sobre este tema en mi base de conocimientos.\n\nInformación adicional de fuentes oficiales (.gov.co):\nSegún el Ministerio de Trabajo, los requisitos para acceder a la pensión de vejez incluyen tener 57 años (mujeres) o 62 años (hombres), haber cotizado al menos 1.300 semanas, y cumplir con los demás requisitos establecidos en la ley...",
  "model_used": "gpt-4o-mini"
}
```

---

## Decisiones de diseño

### Gestión de memoria (historial)
El historial de la conversación se mantiene en el **cliente** (array en JavaScript) y se envía completo en cada request al backend. El backend es **stateless**: no almacena sesiones. Esto simplifica el escalado horizontal y cumple el requisito de memoria de corto plazo por sesión.

### Prompting y guardrails
- El **system prompt** se construye dinámicamente desde el Excel en el arranque del servidor (`faq_loader.py`).
- `temperature=0.3` para respuestas conservadoras y consistentes.
- Reglas explícitas en el prompt: dominio restringido, cita de fuente obligatoria, manejo de preguntas fuera de alcance.

### Estructura de datos
Las FAQs se cargan con `pandas`, se normalizan (columnas, strings vacíos) y se almacenan **en memoria** como lista de dicts. No se usa vector store dado el tamaño manejable del banco de FAQs.

### Modelo
`gpt-4o-mini` — buena relación costo/calidad para Q&A sobre documentos estructurados.

---


