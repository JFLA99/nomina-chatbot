from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers.chat_router import router as chat_router

app = FastAPI(title="NóminaBot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
