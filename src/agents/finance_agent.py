from langchain.agents import AgentExecutor, create_react_agent
from src.services.llm_service import LLMService
from src.tools.stock_tools import StockTools
from src.tools.news_tools import NewsTools
from src.tools.rag_tools import RAGTools  
from src.agents.prompts import get_agent_prompt
from src.utils.logger import setup_logger
from config.settings import MAX_ITERATIONS, AGENT_VERBOSE

logger = setup_logger(__name__)

class FinanceAgent:
    """Main finance agent orchestrator"""
    
    def __init__(self):
        logger.info("Initializing Finance Agent")
        
        # Initialize services
        self.llm_service = LLMService()
        
        # Initialize tools
        stock_tools = StockTools()
        news_tools = NewsTools()
        rag_tools = RAGTools()  # NEW
        
        # Combine all tools
        self.tools = stock_tools.get_tools() + news_tools.get_tools() + rag_tools.get_tools()  # UPDATED
        
        # Create agent
        self.agent = create_react_agent(
            self.llm_service.get_llm(),
            self.tools,
            get_agent_prompt()
        )
        
        # Create executor
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            verbose=AGENT_VERBOSE,
            handle_parsing_errors=True,
            max_iterations=MAX_ITERATIONS
        )
        
        logger.info("Finance Agent initialized successfully")
    
    def query(self, question: str) -> str:
        """Execute a query through the agent"""
        try:
            logger.info(f"Processing query: {question}")
            response = self.agent_executor.invoke({"input": question})
            return response['output']
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return f"I encountered an error: {str(e)}. Please try rephrasing your question."