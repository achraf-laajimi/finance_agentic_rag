"""
FMP (Financial Modeling Prep) API Service
Handles company profiles, quotes, news, and financial metrics
"""

import requests
from typing import Optional, Dict, List
import time
from src.utils.logger import setup_logger
from config.settings import FMP_API_KEY

logger = setup_logger(__name__)

class FMPService:
    """Service for fetching data from Financial Modeling Prep API"""
    
    def __init__(self):
        self.api_key = FMP_API_KEY
        self.base_url = "https://financialmodelingprep.com/api/v3"
        self.last_request_time = 0
        self.min_request_interval = 0.5  # 250 calls/day is generous, but be respectful
        
        if not self.api_key or self.api_key == "your_fmp_key_here":
            logger.warning("FMP API key not set. Get free key: https://site.financialmodelingprep.com/developer/docs")
    
    def _rate_limit(self):
        """Implement rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def get_company_profile(self, ticker: str) -> Optional[Dict]:
        """
        Get company profile information
        
        Args:
            ticker: Stock symbol (e.g., 'AAPL')
            
        Returns:
            Dict with company information
        """
        try:
            self._rate_limit()
            
            url = f"{self.base_url}/profile/{ticker}"
            params = {'apikey': self.api_key}
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                logger.warning(f"  No profile data for {ticker}")
                return None
            
            profile = data[0]
            
            result = {
                'company_name': profile.get('companyName', ticker),
                'sector': profile.get('sector', 'N/A'),
                'industry': profile.get('industry', 'N/A'),
                'description': profile.get('description', 'N/A'),
                'market_cap': profile.get('mktCap', 'N/A'),
                'pe_ratio': profile.get('pe', 'N/A'),
                'beta': profile.get('beta', 'N/A'),
                'website': profile.get('website', 'N/A'),
                'ceo': profile.get('ceo', 'N/A'),
                'exchange': profile.get('exchangeShortName', 'N/A'),
                'current_price': profile.get('price', 'N/A'),
            }
            
            logger.info(f"  FMP: Got company profile for {ticker}")
            return result
            
        except Exception as e:
            logger.error(f"  FMP profile error: {e}")
            return None
    
    def get_current_price(self, ticker: str) -> Optional[Dict]:
        """
        Get current stock quote
        
        Args:
            ticker: Stock symbol
            
        Returns:
            Dict with current price and quote data
        """
        try:
            self._rate_limit()
            
            url = f"{self.base_url}/quote/{ticker}"
            params = {'apikey': self.api_key}
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                return None
            
            quote = data[0]
            
            result = {
                'ticker': ticker,
                'current_price': quote.get('price', 0),
                'change': quote.get('change', 0),
                'change_percent': quote.get('changesPercentage', 0),
                'day_high': quote.get('dayHigh', 0),
                'day_low': quote.get('dayLow', 0),
                'volume': quote.get('volume', 0),
                'market_cap': quote.get('marketCap', 0),
                'pe': quote.get('pe', 0),
                'timestamp': quote.get('timestamp', int(time.time()))
            }
            
            logger.info(f"  FMP: Got current price for {ticker}: ${result['current_price']}")
            return result
            
        except Exception as e:
            logger.error(f"  FMP price error: {e}")
            return None
    
    def get_news(self, ticker: str, limit: int = 10) -> Optional[List[Dict]]:
        """
        Get recent news articles
        
        Args:
            ticker: Stock symbol
            limit: Number of articles to fetch (default: 10)
            
        Returns:
            List of news article dicts
        """
        try:
            self._rate_limit()
            
            url = f"{self.base_url}/stock_news"
            params = {
                'tickers': ticker,
                'limit': limit,
                'apikey': self.api_key
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if not data:
                logger.warning(f"  No news for {ticker}")
                return None
            
            result = []
            for article in data[:limit]:
                result.append({
                    'title': article.get('title', 'No title'),
                    'content': article.get('text', ''),
                    'source': article.get('site', 'Unknown'),
                    'url': article.get('url', ''),
                    'published_date': article.get('publishedDate', ''),
                    'symbol': article.get('symbol', ticker)
                })
            
            logger.info(f"  FMP: Got {len(result)} news articles for {ticker}")
            return result
            
        except Exception as e:
            logger.error(f"  FMP news error: {e}")
            return None
    
    def get_financial_metrics(self, ticker: str) -> Optional[Dict]:
        """
        Get key financial metrics
        
        Args:
            ticker: Stock symbol
            
        Returns:
            Dict with financial metrics
        """
        try:
            self._rate_limit()
            
            url = f"{self.base_url}/key-metrics/{ticker}"
            params = {'limit': 1, 'apikey': self.api_key}
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                return None
            
            metrics = data[0]
            
            result = {
                'pe_ratio': metrics.get('peRatio', 'N/A'),
                'price_to_book': metrics.get('pbRatio', 'N/A'),
                'debt_to_equity': metrics.get('debtToEquity', 'N/A'),
                'roe': metrics.get('roe', 'N/A'),
                'roa': metrics.get('roa', 'N/A'),
                'current_ratio': metrics.get('currentRatio', 'N/A'),
                'eps': metrics.get('netIncomePerShare', 'N/A'),
            }
            
            logger.info(f"  FMP: Got financial metrics for {ticker}")
            return result
            
        except Exception as e:
            logger.error(f"  FMP metrics error: {e}")
            return None
    
    def get_income_statement(self, ticker: str, period: str = 'annual', limit: int = 1) -> Optional[List[Dict]]:
        """
        Get income statement data
        
        Args:
            ticker: Stock symbol
            period: 'annual' or 'quarter'
            limit: Number of periods to fetch
            
        Returns:
            List of income statement dicts
        """
        try:
            self._rate_limit()
            
            url = f"{self.base_url}/income-statement/{ticker}"
            params = {
                'period': period,
                'limit': limit,
                'apikey': self.api_key
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if not data:
                return None
            
            logger.info(f"  FMP: Got income statement for {ticker}")
            return data
            
        except Exception as e:
            logger.error(f"  FMP income statement error: {e}")
            return None
    
    def get_balance_sheet(self, ticker: str, period: str = 'annual', limit: int = 1) -> Optional[List[Dict]]:
        """
        Get balance sheet data
        
        Args:
            ticker: Stock symbol
            period: 'annual' or 'quarter'
            limit: Number of periods to fetch
            
        Returns:
            List of balance sheet dicts
        """
        try:
            self._rate_limit()
            
            url = f"{self.base_url}/balance-sheet-statement/{ticker}"
            params = {
                'period': period,
                'limit': limit,
                'apikey': self.api_key
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if not data:
                return None
            
            logger.info(f"  FMP: Got balance sheet for {ticker}")
            return data
            
        except Exception as e:
            logger.error(f"  FMP balance sheet error: {e}")
            return None
