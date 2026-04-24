from fastapi import HTTPException
from typing import List
from ..schemas import ChatRequest
from openai import OpenAI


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
        return response.choices[0].message.content

    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error al llamar a OpenAI: {str(e)}")
