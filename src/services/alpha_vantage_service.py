"""
Alpha Vantage API Service
Handles historical stock data fetching
"""

import requests
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import time
from src.utils.logger import setup_logger
from config.settings import ALPHA_VANTAGE_API_KEY

logger = setup_logger(__name__)

class AlphaVantageService:
    """Service for fetching data from Alpha Vantage API"""
    
    def __init__(self):
        self.api_key = ALPHA_VANTAGE_API_KEY
        self.base_url = "https://www.alphavantage.co/query"
        self.last_request_time = 0
        self.min_request_interval = 12  # 5 calls/min = 12s between calls
        
        if not self.api_key or self.api_key == "your_alpha_vantage_key_here":
            logger.warning("Alpha Vantage API key not set. Get free key: https://www.alphavantage.co/support/#api-key")
    
    def _rate_limit(self):
        """Implement rate limiting (5 calls/minute)"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            logger.info(f"  Rate limiting: waiting {sleep_time:.1f}s...")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def get_historical_data(self, ticker: str, days: int = 90) -> Optional[List[Dict]]:
        """
        Get historical stock data from Alpha Vantage
        
        Args:
            ticker: Stock symbol (e.g., 'AAPL')
            days: Number of days of historical data (default: 90)
            
        Returns:
            List of dicts with {date, open, high, low, close, volume}
        """
        try:
            self._rate_limit()
            
            # Use TIME_SERIES_DAILY for historical data
            params = {
                'function': 'TIME_SERIES_DAILY',
                'symbol': ticker,
                'outputsize': 'compact',  # Last 100 days
                'apikey': self.api_key
            }
            
            response = requests.get(self.base_url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # Check for errors
            if 'Error Message' in data:
                logger.error(f"  Alpha Vantage error: {data['Error Message']}")
                return None
            
            if 'Note' in data:  # Rate limit message
                logger.warning(f"  Alpha Vantage rate limit: {data['Note']}")
                return None
            
            time_series = data.get('Time Series (Daily)', {})
            
            if not time_series:
                logger.warning(f"  No data returned for {ticker}")
                return None
            
            # Convert to list of dicts
            result = []
            cutoff_date = datetime.now() - timedelta(days=days)
            
            for date_str, values in sorted(time_series.items(), reverse=True):
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                if date_obj < cutoff_date:
                    break
                
                result.append({
                    'date': date_str,
                    'open': float(values['1. open']),
                    'high': float(values['2. high']),
                    'low': float(values['3. low']),
                    'close': float(values['4. close']),
                    'volume': int(values['5. volume'])
                })
            
            logger.info(f"  Alpha Vantage: Got {len(result)} days for {ticker}")
            return result
            
        except Exception as e:
            logger.error(f"  Alpha Vantage error: {e}")
            return None
    
    def get_intraday_data(self, ticker: str, interval: str = '5min') -> Optional[List[Dict]]:
        """
        Get intraday stock data
        
        Args:
            ticker: Stock symbol
            interval: Time interval (1min, 5min, 15min, 30min, 60min)
            
        Returns:
            List of intraday price data
        """
        try:
            self._rate_limit()
            
            params = {
                'function': 'TIME_SERIES_INTRADAY',
                'symbol': ticker,
                'interval': interval,
                'apikey': self.api_key
            }
            
            response = requests.get(self.base_url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if 'Error Message' in data or 'Note' in data:
                logger.error(f"  Alpha Vantage error: {data}")
                return None
            
            time_series = data.get(f'Time Series ({interval})', {})
            
            if not time_series:
                return None
            
            result = []
            for timestamp, values in sorted(time_series.items(), reverse=True)[:100]:
                result.append({
                    'timestamp': timestamp,
                    'open': float(values['1. open']),
                    'high': float(values['2. high']),
                    'low': float(values['3. low']),
                    'close': float(values['4. close']),
                    'volume': int(values['5. volume'])
                })
            
            logger.info(f"  Alpha Vantage: Got {len(result)} intraday points for {ticker}")
            return result
            
        except Exception as e:
            logger.error(f"  Alpha Vantage intraday error: {e}")
            return None
