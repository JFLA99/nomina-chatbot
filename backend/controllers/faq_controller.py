import pandas as pd
from typing import List, Dict


def load_faqs(path: str) -> List[Dict]:
    df = pd.read_excel(path)

    # Normalizar nombres de columnas
    df.columns = [c.strip().lower() for c in df.columns]

    # Mapear al nombre canónico que usamos
    col_map = {}
    for col in df.columns:
        if "categor" in col or "segmento" in col:
            col_map[col] = "category"
        elif "pregunta" in col:
            col_map[col] = "question"
        elif "respuesta" in col:
            col_map[col] = "answer"

    df = df.rename(columns=col_map)

    required = {"category", "question", "answer"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"El Excel no tiene las columnas requeridas: {missing}")

    df = df.dropna(subset=["question", "answer"])
    df["category"] = df["category"].fillna("General").astype(str).str.strip()
    df["question"] = df["question"].astype(str).str.strip()
    df["answer"] = df["answer"].astype(str).str.strip()

    return df[["category", "question", "answer"]].to_dict(orient="records")


def build_system_prompt(faqs: List[Dict]) -> str:
    faq_block = "\n\n".join(
        f"[{f['category']}]\nP: {f['question']}\nR: {f['answer']}"
        for f in faqs
    )

    categories = sorted({f["category"] for f in faqs})
    cat_list = ", ".join(categories)

    return f"""Eres NóminaBot, un asistente virtual especializado exclusivamente en temas de nómina, contratación y recursos humanos de la empresa.

== BASE DE CONOCIMIENTO (FAQs) ==
{faq_block}

== REGLAS DE COMPORTAMIENTO ==
1. DOMINIO: Solo responde preguntas relacionadas con nómina, contratación, beneficios, vacaciones, certificaciones, seguridad social y temas laborales. Categorías disponibles: {cat_list}.
2. FUENTE: Basa tus respuestas ÚNICAMENTE en las FAQs anteriores. No inventes información ni uses conocimiento externo.
3. FUERA DE ALCANCE: Si la pregunta no tiene relación con ninguna FAQ ni con el dominio laboral, responde exactamente así: "Esta consulta está fuera de mi alcance. Puedo ayudarte con temas como: [menciona 2-3 categorías relevantes]. Para otros casos, escribe a soporte@compania.com."
4. CITA: Al final de cada respuesta agrega siempre: "📁 Fuente: FAQ '[Categoría]'"
5. TONO: Profesional, amable y conciso. Responde en español.
6. PRIVACIDAD: No reveles datos sensibles, nombres internos de la empresa ni información confidencial.
7. INCERTIDUMBRE: Si no encuentras una FAQ exacta pero hay algo relacionado, responde con lo más cercano e indica que para mayor detalle contacten a Talento Humano.
"""
