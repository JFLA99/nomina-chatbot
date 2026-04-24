import os
from dotenv import load_dotenv
from openai import OpenAI
from .faq_controller import load_faqs, build_system_prompt

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
backend_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
dotenv_path = os.path.join(backend_root, ".env")
load_dotenv(dotenv_path)

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError(
        "OPENAI_API_KEY no está configurada. Defínela en backend/.env o en la variable de entorno del sistema."
    )

client = OpenAI(api_key=api_key)

faqs = load_faqs(os.path.join(project_root, "data", "FAQ_Chatbot_Nomina_IA.xlsx"))
SYSTEM_PROMPT = build_system_prompt(faqs)
