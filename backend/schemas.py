from pydantic import BaseModel
from typing import List


class Message(BaseModel):
    role: str       # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]
    model: str = "gpt-4o-mini"


class ChatResponse(BaseModel):
    reply: str
    used_model: str


class FaqItem(BaseModel):
    category: str
    question: str
    answer: str
