from fastapi import APIRouter
from ..schemas import ChatRequest, ChatResponse
from ..controllers import client, faqs, SYSTEM_PROMPT
from ..controllers.chat_controller import create_chat_response

router = APIRouter()


@router.get("/")
def root():
    return {"status": "ok", "service": "NóminaBot API"}


@router.get("/faqs")
def get_faqs():
    return {"total": len(faqs), "faqs": faqs}


@router.get("/categories")
def get_categories():
    cats = list({f["category"] for f in faqs})
    return {"categories": sorted(cats)}


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    reply = create_chat_response(client, request, SYSTEM_PROMPT)
    return ChatResponse(reply=reply, used_model=request.model)
