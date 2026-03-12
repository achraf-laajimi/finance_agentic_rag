from langchain.tools import Tool
from typing import List
import json
from src.services.data_service import DataService
from src.utils.validators import validate_ticker
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class NewsTools:
    """Collection of news-related tools"""
    
    def __init__(self):
        self.data_service = DataService()
    
    def get_stock_news(self, ticker: str) -> str:
        """Get recent news for a stock"""
        ticker = ticker.upper()
        if not validate_ticker(ticker):
            return f"Invalid ticker: {ticker}"
        
        try:
            news = self.data_service.get_news(ticker)
            
            if not news:
                return f"No recent news available for {ticker}"
            
            news_summary = []
            for item in news:
                news_summary.append({
                    'title': item.get('title', 'N/A'),
                    'publisher': item.get('publisher', 'N/A'),
                    'link': item.get('link', 'N/A')
                })
            
            logger.info(f"Fetched {len(news_summary)} news items for {ticker}")
            return json.dumps(news_summary)
        except Exception as e:
            logger.error(f"Error in get_stock_news: {e}")
            return f"Error: {str(e)}"
    
    def get_tools(self) -> List[Tool]:
        """Return list of LangChain tools"""
        return [
            Tool(
                name="StockNews",
                func=self.get_stock_news,
                description="Get recent news for a stock. Input: stock ticker (e.g., 'AAPL')"
            )
        ]