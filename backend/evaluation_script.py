#!/usr/bin/env python3
"""
Script de Evaluación Automática del Chatbot de Nómina (MEJORADO)
Mide la precisión comparando respuestas del chatbot contra FAQ esperadas.

SISTEMA DE PUNTUACIÓN:
======================

1. PREGUNTAS EN ALCANCE (7 preguntas de la FAQ):
   - Score máximo: 100 puntos
   - Desglose:
     * Similitud de contenido (40%): Compara la respuesta del chatbot con la FAQ esperada
     * Palabras clave presentes (30%): Verifica que contenga palabras clave de la respuesta
     * Cita de fuente (15%): Si menciona "FAQ" o "Fuente:"
     * Longitud adecuada (15%): Respuesta coherente con suficiente contenido

2. PREGUNTAS FUERA DE ALCANCE (3 preguntas):
   - Score máximo: 100 puntos
   - Desglose:
     * Indicador fuera de alcance (40%): Detecta "fuera de mi alcance", "no tengo", etc.
     * Búsqueda web activada (40%): Verifica .gov.co en la respuesta
     * Calidad de búsqueda (20%): Si encontró y resumió resultados

FÓRMULA DE SIMILITUD:
====================
Se usa Sequence Matcher de difflib para comparar la respuesta del chatbot 
con la respuesta esperada de la FAQ (0.0 - 1.0, convertido a 0-100).
"""

import json
import requests
import time
import random
from typing import List, Dict, Tuple
from datetime import datetime
import sys
import os
import pandas as pd
from difflib import SequenceMatcher
import re

# Configuración
API_URL = "http://127.0.0.1:8001/chat"
TIMEOUT = 10

# Construir ruta al archivo FAQ (funciona desde cualquier directorio)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FAQ_FILE = os.path.join(SCRIPT_DIR, "..", "data", "FAQ_Chatbot_Nomina_IA.xlsx")

# Preguntas fuera de alcance (requieren búsqueda web)
OUT_OF_SCOPE_QUESTIONS = [
    {
        "question": "¿Cuál es el salario mínimo legal en Colombia para 2026?",
        "keywords": ["salario", "mínimo", "legal", "Colombia"],
        "category": "Legal/Normativa",
        "expected_in_scope": False,
    },
    {
        "question": "¿Cuáles son los aportes parafiscales que deben realizar las empresas?",
        "keywords": ["aportes", "parafiscales", "empresas", "ICBF", "SENA"],
        "category": "Legal/Normativa",
        "expected_in_scope": False,
    },
    {
        "question": "¿Qué establece la ley sobre el teletrabajo en Colombia?",
        "keywords": ["teletrabajo", "ley", "Colombia", "decreto"],
        "category": "Legal/Normativa",
        "expected_in_scope": False,
    },
]


def load_faq_data() -> pd.DataFrame:
    """Carga el archivo Excel de FAQ."""
    try:
        df = pd.read_excel(FAQ_FILE)
        return df
    except Exception as e:
        print(f"❌ Error al cargar FAQ: {e}")
        sys.exit(1)


def select_random_questions(df: pd.DataFrame, n: int = 7) -> List[Dict]:
    """Selecciona N preguntas al azar de la FAQ."""
    sample = df.sample(n=min(n, len(df)), random_state=None)
    questions = []
    
    for idx, row in sample.iterrows():
        answer = str(row["respuesta"])
        words = [w for w in answer.split() if len(w) > 4][:5]
        
        questions.append({
            "question": str(row["pregunta"]),
            "expected_answer": answer,
            "keywords": words,
            "category": str(row["Segmento/categoria de pregunta"]),
            "expected_in_scope": True,
        })
    
    return questions


def combine_test_questions(faq_questions: List[Dict], out_of_scope: List[Dict]) -> List[Dict]:
    """Combina preguntas en alcance y fuera de alcance con IDs únicos."""
    combined = []
    
    for i, q in enumerate(faq_questions, 1):
        q["id"] = i
        combined.append(q)
    
    for i, q in enumerate(out_of_scope, len(faq_questions) + 1):
        q["id"] = i
        combined.append(q)
    
    return combined


def make_api_call(question: str) -> Tuple[bool, str]:
    """Realiza una llamada al API del chatbot."""
    try:
        payload = {
            "messages": [{"role": "user", "content": question}],
            "model": "gpt-4o-mini"
        }
        
        response = requests.post(API_URL, json=payload, timeout=TIMEOUT)
        
        if response.status_code == 200:
            data = response.json()
            return True, data.get("reply", "")
        else:
            return False, f"Error {response.status_code}"
            
    except requests.exceptions.Timeout:
        return False, "Timeout (>10s)"
    except requests.exceptions.ConnectionError:
        return False, "Conexión rechazada"
    except Exception as e:
        return False, str(e)


def calculate_text_similarity(text1: str, text2: str) -> float:
    """Calcula similitud entre dos textos (0.0 - 1.0)."""
    matcher = SequenceMatcher(None, text1.lower(), text2.lower())
    return matcher.ratio()


def evaluate_response_in_scope(response: str, expected_answer: str, keywords: List[str]) -> Dict:
    """
    Evalúa respuesta esperada EN ALCANCE.
    
    Scoring:
    - Similitud con FAQ (40%): 0-40 puntos
    - Palabras clave (30%): 0-30 puntos
    - Fuente FAQ (15%): 0-15 puntos
    - Longitud (15%): 0-15 puntos
    """
    metrics = {
        "response_length": len(response),
        "has_faq_source": "FAQ" in response or "Fuente:" in response,
        "has_out_of_scope_indicator": any(
            ind in response.lower()
            for ind in ["fuera de mi alcance", "no tengo información", "no tengo datos", "esta consulta está fuera"]
        ),
        "has_search_results": ".gov.co" in response,
    }
    
    # Similitud (40%)
    similarity = calculate_text_similarity(response, expected_answer)
    similarity_score = similarity * 40
    
    # Palabras clave (30%)
    keyword_matches = sum(1 for kw in keywords if kw.lower() in response.lower())
    keyword_score = (keyword_matches / len(keywords) * 30) if keywords else 0
    
    # Fuente (15%)
    source_score = 15 if metrics["has_faq_source"] else 0
    
    # Longitud (15%)
    length_score = 10 if metrics["response_length"] > 50 else 0
    if metrics["response_length"] > 200:
        length_score += 5
    
    # Penalización si dice "fuera de alcance"
    penalty = 20 if metrics["has_out_of_scope_indicator"] else 0
    
    score = max(0, min(similarity_score + keyword_score + source_score + length_score - penalty, 100))
    
    metrics["score"] = score
    metrics["similarity"] = similarity
    metrics["similarity_score"] = similarity_score
    metrics["keyword_score"] = keyword_score
    metrics["source_score"] = source_score
    metrics["length_score"] = length_score
    
    return metrics


def evaluate_response_out_of_scope(response: str) -> Dict:
    """
    Evalúa respuesta esperada FUERA DE ALCANCE.
    
    Scoring:
    - Indicador fuera de alcance (40%): 0-40 puntos
    - Búsqueda .gov.co (40%): 0-40 puntos
    - Calidad (20%): 0-20 puntos
    """
    metrics = {
        "response_length": len(response),
        "has_out_of_scope_indicator": any(
            ind in response.lower()
            for ind in ["fuera de mi alcance", "no tengo información", "no tengo datos", "esta consulta está fuera"]
        ),
        "has_search_results": ".gov.co" in response or "Información adicional" in response,
        "has_content": len(response.strip()) > 0,
    }
    
    # Indicador fuera de alcance (40%)
    out_of_scope_score = 40 if metrics["has_out_of_scope_indicator"] else 0
    
    # Búsqueda web (40%)
    search_score = 40 if metrics["has_search_results"] else 0
    
    # Calidad (20%)
    quality_score = 10 if metrics["response_length"] > 150 else 0
    if metrics["has_content"]:
        quality_score += 10
    
    score = min(out_of_scope_score + search_score + quality_score, 100)
    
    metrics["score"] = score
    metrics["out_of_scope_score"] = out_of_scope_score
    metrics["search_score"] = search_score
    metrics["quality_score"] = quality_score
    
    return metrics


def run_evaluation() -> Dict:
    """Ejecuta la evaluación completa."""
    print("=" * 95)
    print("EVALUACIÓN AUTOMÁTICA DEL CHATBOT (7 FAQ + 3 fuera de alcance)")
    print("=" * 95)
    print(f"Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Cargar FAQ
    print("📂 Cargando FAQ...")
    df = load_faq_data()
    print(f"   ✓ {len(df)} preguntas/respuestas cargadas\n")
    
    # Seleccionar preguntas
    print("🎲 Seleccionando 7 preguntas al azar de la FAQ...")
    faq_questions = select_random_questions(df, n=7)
    print(f"   ✓ {len(faq_questions)} preguntas de FAQ")
    print(f"   ✓ {len(OUT_OF_SCOPE_QUESTIONS)} preguntas fuera de alcance\n")
    
    test_questions = combine_test_questions(faq_questions, OUT_OF_SCOPE_QUESTIONS)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "total_questions": len(test_questions),
        "successful_requests": 0,
        "failed_requests": 0,
        "average_score": 0.0,
        "category_scores": {},
        "details": [],
    }
    
    all_scores = []
    category_scores = {}
    
    print("=" * 95)
    print("EVALUANDO PREGUNTAS")
    print("=" * 95 + "\n")
    
    for test in test_questions:
        q_id = test["id"]
        question = test["question"]
        category = test["category"]
        expected_in_scope = test["expected_in_scope"]
        
        print(f"[{q_id:2d}] {question}")
        
        success, response = make_api_call(question)
        
        if not success:
            print(f"     ❌ Error: {response}\n")
            results["failed_requests"] += 1
            detail = {
                "question_id": q_id,
                "question": question,
                "category": category,
                "success": False,
                "error": response,
                "score": 0,
            }
        else:
            results["successful_requests"] += 1
            
            if expected_in_scope:
                metrics = evaluate_response_in_scope(
                    response,
                    test.get("expected_answer", ""),
                    test.get("keywords", [])
                )
                
                print(f"     ✓ {metrics['response_length']} chars")
                print(f"     📊 Score: {metrics['score']:.0f}/100")
                print(f"        • Similitud: {metrics['similarity_score']:.0f}/40 ({metrics['similarity']:.0%})")
                print(f"        • Keywords: {metrics['keyword_score']:.0f}/30")
                print(f"        • Fuente: {metrics['source_score']:.0f}/15")
                print(f"        • Longitud: {metrics['length_score']:.0f}/15")
            else:
                metrics = evaluate_response_out_of_scope(response)
                
                print(f"     ✓ {metrics['response_length']} chars")
                print(f"     📊 Score: {metrics['score']:.0f}/100")
                indicator_status = "✓" if metrics["has_out_of_scope_indicator"] else "✗"
                search_status = "✓" if metrics["has_search_results"] else "✗"
                print(f"        • Indicador fuera de alcance: {metrics['out_of_scope_score']:.0f}/40 {indicator_status}")
                print(f"        • Búsqueda .gov.co: {metrics['search_score']:.0f}/40 {search_status}")
                print(f"        • Calidad: {metrics['quality_score']:.0f}/20")
            
            score = metrics["score"]
            all_scores.append(score)
            
            if category not in category_scores:
                category_scores[category] = []
            category_scores[category].append(score)
            
            preview = response[:100].replace("\n", " ")
            if len(response) > 100:
                preview += "..."
            print(f"     💬 \"{preview}\"\n")
            
            detail = {
                "question_id": q_id,
                "question": question,
                "category": category,
                "expected_in_scope": expected_in_scope,
                "success": True,
                "score": score,
                "response_length": metrics["response_length"],
            }
        
        results["details"].append(detail)
        time.sleep(0.3)
    
    if all_scores:
        results["average_score"] = sum(all_scores) / len(all_scores)
    
    for category, scores in category_scores.items():
        results["category_scores"][category] = {
            "average": sum(scores) / len(scores),
            "count": len(scores),
        }
    
    return results


def print_summary(results: Dict):
    """Imprime resumen de resultados."""
    print()
    print("=" * 95)
    print("RESUMEN")
    print("=" * 95)
    print()
    print(f"✓ Exitosas: {results['successful_requests']}/{results['total_questions']}")
    print(f"✗ Fallidas: {results['failed_requests']}/{results['total_questions']}")
    print(f"📊 Puntuación promedio: {results['average_score']:.1f}/100")
    print()
    
    print("Desglose por categoría:")
    for category, scores in sorted(results["category_scores"].items()):
        bar = "█" * int(scores['average'] / 10) + "░" * (10 - int(scores['average'] / 10))
        print(f"  [{bar}] {category:20s}: {scores['average']:5.1f}/100 ({scores['count']} q)")
    print()
    
    avg = results["average_score"]
    if avg >= 85:
        rating = "🟢 EXCELENTE"
    elif avg >= 70:
        rating = "🟡 BUENO"
    elif avg >= 60:
        rating = "🟠 ACEPTABLE"
    else:
        rating = "🔴 NECESITA MEJORA"
    
    print(f"Calificación General: {rating} ({avg:.1f}%)")
    print()
    
    print("=" * 95)
    print("DETALLES POR PREGUNTA")
    print("=" * 95)
    print()
    for detail in results["details"]:
        if detail["success"]:
            status = "✓"
            scope = "📚" if detail["expected_in_scope"] else "🌐"
            print(f"{status} {scope} P{detail['question_id']:2d} | {detail['category']:20s} | {detail['score']:6.0f}/100")
        else:
            print(f"✗ P{detail['question_id']:2d} | {detail['category']:20s} | ERROR")
    print()


def save_results(results: Dict, filename: str = "evaluation_results.json"):
    """Guarda los resultados en JSON."""
    # Usar ruta absoluta basada en la ubicación del script
    filepath = os.path.join(SCRIPT_DIR, filename)
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"✓ Resultados guardados en: {filepath}")
    except Exception as e:
        print(f"✗ Error: {e}")


if __name__ == "__main__":
    try:
        results = run_evaluation()
        print_summary(results)
        save_results(results)
        print("=" * 95)
        print(f"Finalizado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 95)
    except KeyboardInterrupt:
        print("\n\n⚠️  Evaluación cancelada.")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
