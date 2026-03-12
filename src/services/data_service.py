"""
Data Service - High-level service for fetching financial data
Architecture: API Layer → Cache Layer → Vector DB Fallback
Uses FinancialAPIService (Alpha Vantage + FMP) with intelligent caching
"""

from datetime import datetime, timedelta
import pandas as pd
from typing import Optional, Dict, List
import time
import hashlib
import json
from pathlib import Path
from src.utils.logger import setup_logger
from config.settings import CACHE_DIR, CACHE_TTL, CACHE_ENABLED

logger = setup_logger(__name__)

# Import API Services and Vector DB
try:
    from src.services.alpha_vantage_service import AlphaVantageService
    ALPHA_VANTAGE_AVAILABLE = True
except ImportError:
    ALPHA_VANTAGE_AVAILABLE = False
    logger.warning("Alpha Vantage Service not available")

try:
    from src.services.fmp_service import FMPService
    FMP_SERVICE_AVAILABLE = True
except ImportError:
    FMP_SERVICE_AVAILABLE = False
    logger.warning("FMP Service not available")

try:
    from src.services.vector_db_service import VectorDBService
    VECTOR_DB_AVAILABLE = True
except ImportError:
    VECTOR_DB_AVAILABLE = False
    logger.warning("Vector DB not available")

class DataService:
    """
    High-level data service with 3-tier architecture:
    1. Cache (fastest, 1-hour TTL)
    2. Live APIs (Alpha Vantage + FMP)
    3. Vector DB (fallback for historical data)
    """
    
    def __init__(self):
        # Initialize Alpha Vantage Service
        if ALPHA_VANTAGE_AVAILABLE:
            self.alpha_vantage = AlphaVantageService()
            logger.info("[OK] Alpha Vantage Service initialized")
        else:
            self.alpha_vantage = None
            logger.warning("[WARNING] Alpha Vantage Service not available")
        
        # Initialize FMP Service
        if FMP_SERVICE_AVAILABLE:
            self.fmp = FMPService()
            logger.info("[OK] FMP Service initialized")
        else:
            self.fmp = None
            logger.warning("[WARNING] FMP Service not available")
        
        # Initialize Vector DB for fallback
        if VECTOR_DB_AVAILABLE:
            try:
                self.vector_db = VectorDBService()
                logger.info("[OK] Vector DB fallback enabled")
            except Exception as e:
                self.vector_db = None
                logger.warning(f"Vector DB initialization failed: {e}")
        else:
            self.vector_db = None
    
    def _get_cache_key(self, method: str, ticker: str, **kwargs) -> str:
        """Generate cache key"""
        key_data = f"{method}:{ticker}:{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[any]:
        """Get data from file cache"""
        if not CACHE_ENABLED:
            return None
        
        cache_file = CACHE_DIR / f"{cache_key}.json"
        
        if cache_file.exists():
            file_age = time.time() - cache_file.stat().st_mtime
            if file_age < CACHE_TTL:
                try:
                    with open(cache_file, 'r') as f:
                        return json.load(f)
                except Exception as e:
                    logger.error(f"Error reading cache: {e}")
        
        return None
    
    def _save_to_cache(self, cache_key: str, data: any):
        """Save data to file cache"""
        if not CACHE_ENABLED:
            return
        
        cache_file = CACHE_DIR / f"{cache_key}.json"
        
        try:
            with open(cache_file, 'w') as f:
                json.dump(data, f, default=str)  # Convert non-serializable to string
        except Exception as e:
            logger.error(f"Error saving to cache: {e}")
    
    def get_stock_info(self, ticker: str) -> Dict:
        """
        Get comprehensive stock information
        Returns: Company profile with current price and metrics
        """
        cache_key = self._get_cache_key("info", ticker)
        
        # 1. Try cache first (fastest)
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            logger.info(f"[CACHE] Cache hit for {ticker} info")
            return cached_data
        
        # 2. Try live API
        if self.fmp:
            try:
                # Get both profile and current quote
                profile = self.fmp.get_company_profile(ticker)
                quote = self.fmp.get_current_price(ticker)
                
                if profile:
                    # Merge profile and quote data
                    info = {
                        **profile,
                        'currentPrice': quote.get('current_price') if quote else profile.get('current_price'),
                        'previousClose': quote.get('current_price') if quote else 'N/A',
                        'regularMarketPrice': quote.get('current_price') if quote else profile.get('current_price'),
                        'longName': profile.get('company_name'),
                        'ticker': ticker,
                        'source': 'api'
                    }
                    
                    # Cache for future use
                    self._save_to_cache(cache_key, info)
                    
                    # Save to Vector DB for fallback
                    if self.vector_db:
                        self.vector_db.add_company_profile(ticker, profile)
                    
                    logger.info(f"[OK] API: Fetched info for {ticker}")
                    return info
                    
            except Exception as e:
                logger.warning(f"[FAIL] API failed for {ticker}: {e}")
        
        # 3. Fallback to Vector DB
        if self.vector_db:
            logger.info(f"[FALLBACK] Vector DB fallback for {ticker}")
            results = self.vector_db.search_company_profiles(f"company profile {ticker}", n_results=1)
            
            if results:
                metadata = results[0]['metadata']
                info = {
                    'ticker': ticker,
                    'longName': metadata.get('company_name', ticker),
                    'company_name': metadata.get('company_name', ticker),
                    'sector': metadata.get('sector', 'N/A'),
                    'industry': metadata.get('industry', 'N/A'),
                    'market_cap': metadata.get('market_cap', 'N/A'),
                    'marketCap': metadata.get('market_cap', 'N/A'),
                    'pe_ratio': metadata.get('pe_ratio', 'N/A'),
                    'trailingPE': metadata.get('pe_ratio', 'N/A'),
                    'currentPrice': metadata.get('current_price', 'N/A'),
                    'source': 'vector_db'
                }
                logger.info(f"[OK] Vector DB: Found {ticker}")
                return info
        
        logger.error(f"[ERROR] All sources failed for {ticker}")
        return {'ticker': ticker, 'error': 'Data not available'}
    
    def get_historical_data(self, ticker: str, days: int = 30) -> pd.DataFrame:
        """
        Get historical stock data
        Returns: DataFrame with OHLCV data
        """
        cache_key = self._get_cache_key("history", ticker, days=days)
        
        # 1. Try cache
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            logger.info(f"[CACHE] Cache hit for {ticker} history")
            return pd.DataFrame(cached_data)
        
        # 2. Try live API
        if self.alpha_vantage:
            try:
                hist_data = self.alpha_vantage.get_historical_data(ticker, days=days)
                
                if hist_data:
                    # Convert to DataFrame
                    df = pd.DataFrame(hist_data)
                    df['Date'] = pd.to_datetime(df['date'])
                    df.set_index('Date', inplace=True)
                    df = df[['open', 'high', 'low', 'close', 'volume']]
                    df.columns = ['Open', 'High', 'Low', 'Close', 'Volume']
                    df.sort_index(inplace=True)
                    
                    # Cache it
                    self._save_to_cache(cache_key, df.to_dict())
                    
                    # Save to Vector DB
                    if self.vector_db:
                        for date, row in df.iterrows():
                            self.vector_db.add_stock_data(
                                ticker=ticker,
                                date=date.strftime('%Y-%m-%d'),
                                data={
                                    'open': float(row['Open']),
                                    'close': float(row['Close']),
                                    'high': float(row['High']),
                                    'low': float(row['Low']),
                                    'volume': int(row['Volume'])
                                }
                            )
                    
                    logger.info(f"[OK] API: Fetched {len(df)} days for {ticker}")
                    return df
                    
            except Exception as e:
                logger.warning(f"[FAIL] API failed for {ticker} history: {e}")
        
        # 3. Fallback to Vector DB
        if self.vector_db:
            logger.info(f"[FALLBACK] Vector DB fallback for {ticker} history")
            results = self.vector_db.search_stock_data(
                f"{ticker} stock price historical data",
                ticker=ticker,
                n_results=days
            )
            
            if results:
                # Convert to DataFrame
                data = []
                for result in results:
                    meta = result['metadata']
                    data.append({
                        'Date': meta.get('date'),
                        'Open': meta.get('open'),
                        'Close': meta.get('close'),
                        'High': meta.get('high'),
                        'Low': meta.get('low'),
                        'Volume': meta.get('volume')
                    })
                
                df = pd.DataFrame(data)
                if not df.empty and 'Date' in df.columns:
                    df['Date'] = pd.to_datetime(df['Date'])
                    df.set_index('Date', inplace=True)
                    df.sort_index(inplace=True)
                    logger.info(f"[OK] Vector DB: Found {len(df)} days for {ticker}")
                    return df
        
        logger.error(f"[ERROR] All sources failed for {ticker} history")
        return pd.DataFrame()
    
    def get_news(self, ticker: str, limit: int = 5) -> List[Dict]:
        """
        Get recent news articles
        Returns: List of news articles with title, source, date
        """
        cache_key = self._get_cache_key("news", ticker, limit=limit)
        
        # 1. Try cache
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            logger.info(f"[CACHE] Cache hit for {ticker} news")
            return cached_data
        
        # 2. Try live API
        if self.fmp:
            try:
                news = self.fmp.get_news(ticker, limit=limit)
                
                if news:
                    # Format for consistency
                    formatted_news = [
                        {
                            'title': item['title'],
                            'publisher': item['source'],
                            'link': item.get('url', '#'),
                            'publishedDate': item.get('published_date', ''),
                            'source': 'api'
                        }
                        for item in news
                    ]
                    
                    # Cache it
                    self._save_to_cache(cache_key, formatted_news)
                    
                    # Save to Vector DB
                    if self.vector_db:
                        for item in news:
                            self.vector_db.add_news(
                                ticker=ticker,
                                date=item.get('published_date', datetime.now().strftime('%Y-%m-%d')),
                                title=item['title'],
                                content=item.get('content', ''),
                                source=item['source']
                            )
                    
                    logger.info(f"[OK] API: Fetched {len(formatted_news)} news for {ticker}")
                    return formatted_news
                    
            except Exception as e:
                logger.warning(f"[FAIL] API failed for {ticker} news: {e}")
        
        # 3. Fallback to Vector DB
        if self.vector_db:
            logger.info(f"[FALLBACK] Vector DB fallback for {ticker} news")
            results = self.vector_db.search_news(f"{ticker} news", ticker=ticker, n_results=limit)
            
            if results:
                formatted_news = [
                    {
                        'title': r['metadata'].get('title', 'No title'),
                        'publisher': r['metadata'].get('source', 'Unknown'),
                        'link': '#',
                        'publishedDate': r['metadata'].get('date', ''),
                        'source': 'vector_db'
                    }
                    for r in results
                ]
                logger.info(f"[OK] Vector DB: Found {len(formatted_news)} news for {ticker}")
                return formatted_news
        
        logger.warning(f"[WARN] No news available for {ticker}")
        return []