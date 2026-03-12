from langchain_community.llms import Ollama
from config.settings import OLLAMA_MODEL, LLM_TEMPERATURE, OLLAMA_BASE_URL
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class LLMService:
    """Service for LLM interactions"""
    
    def __init__(self):
        logger.info(f"Initializing Ollama with model: {OLLAMA_MODEL}")
        self.llm = Ollama(
            model=OLLAMA_MODEL,
            temperature=LLM_TEMPERATURE,
            base_url=OLLAMA_BASE_URL
        )
    
    def get_llm(self):
        """Get LLM instance"""
        return self.llm