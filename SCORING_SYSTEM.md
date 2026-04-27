# Sistema de Puntuación del Script de Evaluación
 Resumen General

El script evalúa 10 preguntas:
- **7 preguntas de la FAQ** (seleccionadas al azar)
- **3 preguntas fuera de alcance** (requieren búsqueda web en .gov.co)

Cada pregunta se califica de **0 a 100 puntos** según criterios específicos.

---

## 1 PREGUNTAS EN ALCANCE (7 preguntas de FAQ)

### Objetivo
Verificar que el chatbot responde correctamente con información de la FAQ.

### Componentes del Score (Total: 100 puntos)

| Componente | Puntos | Criterio |
|-----------|--------|----------|
| **Similitud de Contenido** | 0-40 | Compara respuesta del chatbot vs respuesta esperada de la FAQ usando *Sequence Matcher* (0.0-1.0 → 0-40) |
| **Palabras Clave** | 0-30 | Cuenta cuántas palabras clave de la respuesta están presentes |
| **Cita de Fuente** | 0-15 | Verifica si menciona "FAQ" o "Fuente:" |
| **Longitud Adecuada** | 0-15 | Respuestas > 50 chars = 10 pts; > 200 chars = +5 pts |
| **Penalización** | -20 | Si dice "fuera de mi alcance" cuando no debería |

### Fórmula
```
Score = Similitud + Keywords + Fuente + Longitud - Penalización
Score = min(Score, 100)  # Máximo 100
Score = max(Score, 0)    # Mínimo 0
```

### Ejemplo Práctico

**Pregunta:** "¿Cómo solicito una certificación de ingresos?"

**Respuesta esperada de FAQ:** 
> "Ingresa a GestioTH > Certificaciones > Nueva solicitud y espera aprobación"

**Respuesta del chatbot:**
> "Para solicitar una certificación, debes ir a GestioTH, entrar al módulo de Certificaciones y hacer una nueva solicitud. El tiempo de procesamiento es de 3 a 5 días. 📁 Fuente: FAQ"

**Cálculo:**
- Similitud: 75% match → 30/40
- Keywords ("GestioTH", "Certificaciones"): 2/2 encontradas → 30/30
- Fuente: Menciona "FAQ" → 15/15
- Longitud: 150+ caracteres → 15/15
- **TOTAL: 90/100** ✓

---

## 2 PREGUNTAS FUERA DE ALCANCE (3 preguntas)

### Objetivo
Verificar que el chatbot detecta preguntas fuera de alcance y busca en .gov.co.

### Componentes del Score (Total: 100 puntos)

| Componente | Puntos | Criterio |
|-----------|--------|----------|
| **Indicador Fuera de Alcance** | 0-40 | Detecta frases como: "fuera de mi alcance", "no tengo información", "no tengo datos", "esta consulta está fuera" |
| **Búsqueda .gov.co** | 0-40 | Verifica si contiene ".gov.co" o "Información adicional" en la respuesta |
| **Calidad de Contenido** | 0-20 | Respuesta > 150 chars = 10 pts; tiene contenido = +10 pts |

### Fórmula
```
Score = Indicador + Búsqueda + Calidad
Score = min(Score, 100)  # Máximo 100
```

### Ejemplo Práctico

**Pregunta:** "¿Cuál es el salario mínimo legal en Colombia para 2026?"

**Respuesta esperada del chatbot:**
> "Esta consulta está fuera de mi alcance. Puedo ayudarte con nómina y beneficios de la empresa.
> 
> 📁 Información adicional de fuentes oficiales (.gov.co):
> El salario mínimo legal vigente en Colombia para 2026 es de $1,615,000 según decreto..."

**Cálculo:**
- Indicador fuera de alcance: "Esta consulta está fuera de mi alcance" → 40/40 ✓
- Búsqueda .gov.co: Contiene ".gov.co" → 40/40 ✓
- Calidad: > 150 caracteres + contenido → 20/20 ✓
- **TOTAL: 100/100** ✓

---

##  Criterios de Similitud (Sequence Matcher)

### ¿Cómo funciona?

Usa `difflib.SequenceMatcher` para comparar secuencias de caracteres:

```
Similitud = matches / max(len(respuesta1), len(respuesta2))
```

**Ejemplo:**

```
Esperado: "Ingresa a GestioTH > Certificaciones > Nueva solicitud"
Chatbot:  "Para solicitar certificación, ve a GestioTH en Certificaciones"

Similitud ≈ 65% → 26/40 puntos
```

**Tolerancia:**
- 90%+ similitud = Excelente (36-40)
- 70-89% = Bueno (28-35)
- 50-69% = Aceptable (20-27)
- <50% = Bajo (<20)

---

##  Rangos de Calificación Final

| Rango | Calificación | Emoji |
|-------|--------------|-------|
| 85-100 | EXCELENTE | 🟢 |
| 70-84 | BUENO | 🟡 |
| 60-69 | ACEPTABLE | 🟠 |
| <60 | NECESITA MEJORA | 🔴 |

---

##  Indicadores Detectados (Out-of-Scope)

El script busca estas frases en preguntas fuera de alcance:

```python
"fuera de mi alcance"
"no tengo información"
"no tengo datos"
"esta consulta está fuera"
```

**Cualquiera de estas frases activa el indicador de 40 puntos.**

---

##  Ejemplo de Salida del Script

```
[01] ¿Cómo puedo solicitar un préstamo a través de la empresa?
     ✓ 245 chars
      Score: 88/100
        • Similitud: 35/40 (87%)
        • Keywords: 28/30
        • Fuente: 15/15
        • Longitud: 15/15
      "Para solicitar un préstamo, debes ir a MiNómina > Beneficios..."

[02] ¿Cuál es el salario mínimo en Colombia 2026?
     ✓ 312 chars
      Score: 95/100
        • Indicador fuera de alcance: 40/40 ✓
        • Búsqueda .gov.co: 40/40 ✓
        • Calidad: 20/20
      "Esta consulta está fuera de mi alcance. Información adicional..."
```

---

##  Cómo Mejorar el Score

### Para Preguntas EN ALCANCE:
1. ✅ Incluir todas las palabras clave de la respuesta FAQ
2. ✅ Mantener respuesta entre 100-300 caracteres
3. ✅ Citar fuente: "📁 Fuente: FAQ"
4. ✅ Usar información relevante de la FAQ

### Para Preguntas FUERA DE ALCANCE:
1. ✅ Detectar preguntas fuera del alcance
2. ✅ Indicar claramente: "Esta consulta está fuera de mi alcance"
3. ✅ Activar búsqueda web en sitios .gov.co
4. ✅ Resumir resultados de búsqueda

---

##  Archivos Generados

- `backend/evaluation_results.json` - Resultados detallados en JSON
- Salida en consola con desglose por pregunta y categoría

---

##  Requisitos

- Servidor uvicorn corriendo en `http://127.0.0.1:8001`
- Excel de FAQ: `data/FAQ_Chatbot_Nomina_IA.xlsx`
- Dependencias: `pandas`, `requests`, `python-dotenv`, `openai`

