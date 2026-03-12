from langchain.tools import Tool
from typing import List
import json
from src.services.data_service import DataService
from src.utils.validators import parse_tool_input, validate_ticker
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class StockTools:
    """Collection of stock-related tools"""
    
    def __init__(self):
        self.data_service = DataService()
    
    def get_stock_price(self, ticker: str) -> str:
        """Get current stock price and basic info"""
        ticker = ticker.upper()
        if not validate_ticker(ticker):
            return f"Invalid ticker: {ticker}"
        
        try:
            info = self.data_service.get_stock_info(ticker)
            current_price = info.get('currentPrice', info.get('regularMarketPrice', 'N/A'))
            prev_close = info.get('previousClose', 'N/A')
            
            result = {
                'ticker': ticker,
                'current_price': current_price,
                'previous_close': prev_close,
                'company_name': info.get('longName', ticker)
            }
            logger.info(f"Fetched price for {ticker}: {current_price}")
            return json.dumps(result)
        except Exception as e:
            logger.error(f"Error in get_stock_price: {e}")
            return f"Error fetching price for {ticker}: {str(e)}"
    
    def get_stock_performance(self, input_str: str) -> str:
        """Get stock performance over specified days"""
        try:
            ticker, days = parse_tool_input(input_str)
            
            if not validate_ticker(ticker):
                return f"Invalid ticker: {ticker}"
            
            hist = self.data_service.get_historical_data(ticker, days)
            
            if hist.empty:
                return f"No data available for {ticker}"
            
            start_price = hist['Close'].iloc[0]
            end_price = hist['Close'].iloc[-1]
            change_pct = ((end_price - start_price) / start_price) * 100
            
            result = {
                'ticker': ticker,
                'period_days': days,
                'start_price': round(start_price, 2),
                'end_price': round(end_price, 2),
                'change_percent': round(change_pct, 2),
                'high': round(hist['High'].max(), 2),
                'low': round(hist['Low'].min(), 2),
                'avg_volume': int(hist['Volume'].mean())
            }
            logger.info(f"Performance for {ticker}: {change_pct:.2f}%")
            return json.dumps(result)
        except Exception as e:
            logger.error(f"Error in get_stock_performance: {e}")
            return f"Error: {str(e)}"
    
    def get_financial_metrics(self, ticker: str) -> str:
        """Get key financial metrics"""
        ticker = ticker.upper()
        if not validate_ticker(ticker):
            return f"Invalid ticker: {ticker}"
        
        try:
            info = self.data_service.get_stock_info(ticker)
            
            metrics = {
                'ticker': ticker,
                'market_cap': info.get('marketCap', 'N/A'),
                'pe_ratio': info.get('trailingPE', 'N/A'),
                'forward_pe': info.get('forwardPE', 'N/A'),
                'dividend_yield': info.get('dividendYield', 'N/A'),
                '52_week_high': info.get('fiftyTwoWeekHigh', 'N/A'),
                '52_week_low': info.get('fiftyTwoWeekLow', 'N/A'),
                'beta': info.get('beta', 'N/A')
            }
            return json.dumps(metrics)
        except Exception as e:
            logger.error(f"Error in get_financial_metrics: {e}")
            return f"Error: {str(e)}"
    
    def get_tools(self) -> List[Tool]:
        """Return list of LangChain tools"""
        return [
            Tool(
                name="StockPrice",
                func=self.get_stock_price,
                description="Get current stock price and basic information. Input: stock ticker (e.g., 'AAPL')"
            ),
            Tool(
                name="StockPerformance",
                func=self.get_stock_performance,
                description="Get stock performance over time. Input: 'TICKER,DAYS' (e.g., 'AAPL,30')"
            ),
            Tool(
                name="FinancialMetrics",
                func=self.get_financial_metrics,
                description="Get key financial metrics. Input: stock ticker (e.g., 'AAPL')"
            )
        ]