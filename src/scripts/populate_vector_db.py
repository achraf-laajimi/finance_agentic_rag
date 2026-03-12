"""
Script to populate Vector DB with initial financial data
Uses Alpha Vantage for historical data and FMP for company info/news
Run this once to seed your database
"""

from datetime import datetime, timedelta
from src.services.vector_db_service import VectorDBService
from src.services.alpha_vantage_service import AlphaVantageService
from src.services.fmp_service import FMPService
from src.utils.logger import setup_logger
import time
import sys

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

logger = setup_logger(__name__)

def populate_db():
    """Populate vector DB with sample financial data using Alpha Vantage and FMP"""
    
    vector_db = VectorDBService()
    alpha_vantage = AlphaVantageService()
    fmp = FMPService()
    
    # List of popular stocks
    tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'AMD']
    
    logger.info(f"Starting to populate Vector DB with {len(tickers)} stocks...")
    logger.info("Using Alpha Vantage (historical) + FMP (company/news) APIs")
    logger.info("="*60)
    
    successful = 0
    failed = 0
    
    for idx, ticker in enumerate(tickers, 1):
        logger.info(f"\n[{idx}/{len(tickers)}] Processing {ticker}...")
        
        try:
            # 1. Get historical data from Alpha Vantage
            logger.info(f"  Fetching historical data from Alpha Vantage...")
            hist_data = alpha_vantage.get_historical_data(ticker, days=90)
            
            if hist_data:
                count = 0
                for day in hist_data:
                    try:
                        vector_db.add_stock_data(
                            ticker=ticker,
                            date=day['date'],
                            data={
                                'open': day['open'],
                                'close': day['close'],
                                'high': day['high'],
                                'low': day['low'],
                                'volume': day['volume']
                            }
                        )
                        count += 1
                    except Exception as e:
                        logger.warning(f"    Error adding data point: {str(e)[:30]}")
                        continue
                
                logger.info(f"  [OK] Added {count} days of historical data")
                
                # Get latest price info
                latest_price = hist_data[0]['close']
                logger.info(f"  Latest price: ${latest_price:.2f}")
            else:
                logger.warning(f"  [SKIP] No historical data for {ticker}")
                latest_price = 100.0  # Fallback
            
            # 2. Get company profile from FMP
            logger.info(f"  Fetching company profile from FMP...")
            profile = fmp.get_company_profile(ticker)
            
            if profile:
                vector_db.add_company_profile(ticker, profile)
                logger.info(f"  [OK] Added company profile")
            else:
                logger.warning(f"  [SKIP] Could not get company profile")
            
            # 3. Get news from FMP
            logger.info(f"  Fetching news from FMP...")
            news_list = fmp.get_news(ticker, limit=10)
            
            if news_list:
                for article in news_list:
                    try:
                        vector_db.add_news(
                            ticker=ticker,
                            date=article.get('published_date', datetime.now().strftime('%Y-%m-%d')),
                            title=article['title'],
                            content=article['content'],
                            source=article['source']
                        )
                    except Exception as e:
                        logger.warning(f"    Error adding news: {str(e)[:30]}")
                        continue
                logger.info(f"  [OK] Added {len(news_list)} news articles")
            else:
                logger.warning(f"  [SKIP] Could not fetch news")
            
            # 4. Generate synthetic analysis using LLM (no API needed)
            try:
                vector_db.add_analysis(ticker, {
                    'date': datetime.now().strftime('%Y-%m-%d'),
                    'recommendation': 'HOLD',
                    'target_price': round(latest_price * 1.15, 2) if 'latest_price' in locals() else 'N/A',
                    'rationale': f'Based on recent performance and market conditions for {ticker}',
                    'analyst': 'AI Agent Generated'
                })
                logger.info(f"  [OK] Added synthetic analysis")
            except Exception as e:
                logger.warning(f"  [SKIP] Could not add analysis: {str(e)[:50]}")
            
            logger.info(f"  [SUCCESS] Completed {ticker}")
            successful += 1
            
        except KeyboardInterrupt:
            logger.info("\n\nInterrupted by user. Stopping...")
            break
            
        except Exception as e:
            logger.error(f"  [ERROR] Fatal error processing {ticker}: {str(e)[:100]}")
            failed += 1
            continue
    
    # Print stats
    try:
        stats = vector_db.get_stats()
        logger.info("\n" + "="*60)
        logger.info("Vector DB Population Complete!")
        logger.info(f"  Successful: {successful}/{len(tickers)}")
        logger.info(f"  Failed: {failed}/{len(tickers)}")
        logger.info(f"  Stock Data Points: {stats['stock_data_count']}")
        logger.info(f"  Company Profiles: {stats['company_profiles_count']}")
        logger.info(f"  News Items: {stats['news_count']}")
        logger.info(f"  Analysis Reports: {stats['analysis_count']}")
        logger.info("="*60)
    except Exception as e:
        logger.error(f"Could not get stats: {e}")

if __name__ == "__main__":
    try:
        populate_db()
    except KeyboardInterrupt:
        print("\n\nStopped by user.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)