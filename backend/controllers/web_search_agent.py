from langchain_community.tools import DuckDuckGoSearchRun
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from typing import Optional
import os


class GovCoSearchAgent:
    def __init__(self, openai_api_key: str):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.1,
            api_key=openai_api_key
        )
        self.search_tool = DuckDuckGoSearchRun()

    def search_gov_co_info(self, query: str) -> Optional[str]:
        """Busca información en sitios .gov.co relacionada con la consulta usando DuckDuckGo"""
        try:
            # Crear consulta específica para dominios .gov.co
            gov_query = f"{query} site:.gov.co"

            # Ejecutar búsqueda
            search_results = self.search_tool.invoke(gov_query)

            if not search_results or search_results.strip() == "":
                return "No se encontró información oficial relevante en sitios .gov.co para esta consulta."

            # Usar LLM para resumir y limpiar los resultados
            prompt = ChatPromptTemplate.from_template("""
            Basándote en los siguientes resultados de búsqueda en sitios gubernamentales colombianos (.gov.co),
            extrae y resume la información más relevante relacionada con la consulta: "{query}"

            Resultados de búsqueda:
            {search_results}

            Proporciona un resumen conciso y útil de la información encontrada.
            Si no hay información relevante, indica que no se encontró información específica.
            Incluye las fuentes cuando sea posible.
            """)

            chain = prompt | self.llm
            response = chain.invoke({
                "query": query,
                "search_results": search_results[:8000]  # Limitar contenido
            })

            return response.content

        except Exception as e:
            return f"Error al buscar información: {str(e)}"


# Instancia global del agente (se inicializa cuando se importa)
_search_agent = None

def get_gov_co_search_agent() -> GovCoSearchAgent:
    """Obtiene la instancia del agente de búsqueda (singleton)"""
    global _search_agent
    if _search_agent is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY no configurada")
        _search_agent = GovCoSearchAgent(api_key)
    return _search_agent


def search_gov_co_info(query: str) -> str:
    """
    Función de conveniencia para buscar información en .gov.co

    Args:
        query: Consulta de búsqueda

    Returns:
        Información encontrada
    """
    agent = get_gov_co_search_agent()
    return agent.search_gov_co_info(query)
