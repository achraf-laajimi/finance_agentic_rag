from langchain.tools import Tool
from typing import List
import json
from src.services.vector_db_service import VectorDBService
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class RAGTools:
    """Collection of RAG-based tools"""
    
    def __init__(self):
        try:
            self.vector_db = VectorDBService()
            logger.info("RAG tools initialized")
        except Exception as e:
            logger.error(f"Failed to initialize RAG tools: {e}")
            self.vector_db = None
    
    def search_knowledge_base(self, query: str) -> str:
        """Search the knowledge base for relevant information"""
        if not self.vector_db:
            return "Knowledge base not available"
        
        try:
            # Search across all collections
            profiles = self.vector_db.search_company_profiles(query, n_results=2)
            news = self.vector_db.search_news(query, n_results=3)
            analysis = self.vector_db.search_analysis(query, n_results=2)
            
            results = {
                'profiles': [r['metadata'] for r in profiles],
                'news': [r['metadata'] for r in news],
                'analysis': [r['metadata'] for r in analysis]
            }
            
            logger.info(f"Knowledge base search: {len(profiles)} profiles, {len(news)} news, {len(analysis)} analysis")
            return json.dumps(results)
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return f"Error: {str(e)}"
    
    def get_tools(self) -> List[Tool]:
        """Return list of LangChain tools"""
        return [
            Tool(
                name="KnowledgeBaseSearch",
                func=self.search_knowledge_base,
                description="Search the financial knowledge base for historical data, company profiles, news, and analysis. Use when live API fails. Input: search query"
            )
        ]