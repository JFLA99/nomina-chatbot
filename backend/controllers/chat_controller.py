from fastapi import HTTPException
from typing import List
from ..schemas import ChatRequest
from openai import OpenAI
from .web_search_agent import search_gov_co_info


def build_openai_messages(request: ChatRequest, system_prompt: str) -> List[dict]:
    if not request.messages:
        raise HTTPException(status_code=400, detail="El historial de mensajes está vacío.")

    openai_messages = [{"role": "system", "content": system_prompt}]
    for msg in request.messages:
        if msg.role not in ("user", "assistant"):
            raise HTTPException(status_code=400, detail=f"Rol inválido: {msg.role}")
        openai_messages.append({"role": msg.role, "content": msg.content})

    return openai_messages


def create_chat_response(client: OpenAI, request: ChatRequest, system_prompt: str) -> str:
    openai_messages = build_openai_messages(request, system_prompt)

    try:
        response = client.chat.completions.create(
            model=request.model,
            messages=openai_messages,
            temperature=0.3,
            max_tokens=600,
        )
        content = response.choices[0].message.content

        # Verificar si la respuesta indica falta de información
        if _needs_web_search(content):
            try:
                # Ejecutar búsqueda web en dominios .gov.co
                search_query = _extract_search_query(request.messages[-1].content)
                search_results = search_gov_co_info(search_query)

                if search_results:
                    content += "\n\nInformación adicional de fuentes oficiales (.gov.co):\n" + search_results
            except Exception as e:
                content += f"\n\nNota: Error en búsqueda web: {str(e)}"

        return content

    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error al llamar a OpenAI: {str(e)}")


def _needs_web_search(response_content: str) -> bool:
    """Determina si la respuesta indica necesidad de búsqueda web."""
    indicators = [
        "no tengo información",
        "no puedo encontrar",
        "no está en mi base de conocimientos",
        "no tengo datos",
        "no encuentro información",
        "fuentes oficiales",
        "sitio web oficial",
        "fuera de mi alcance",
        "fuera de alcance",
        "esta consulta está fuera",
        "no puedo ayudarte con",
        "no está relacionado con",
        "no manejo ese tema"
    ]
    return any(indicator.lower() in response_content.lower() for indicator in indicators)


def _extract_search_query(last_user_message: str) -> str:
    """Extrae una consulta de búsqueda del último mensaje del usuario."""
    # Para consultas complejas, usar el mensaje completo
    # Para consultas simples, podría resumir, pero por ahora usamos el mensaje completo
    return last_user_message
