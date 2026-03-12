import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
from src.utils.logger import setup_logger
from config.settings import DATA_DIR

logger = setup_logger(__name__)

class VectorDBService:
    """Service for storing and retrieving financial data from vector DB"""
    
    def __init__(self):
        # Initialize ChromaDB
        self.db_path = DATA_DIR / "vector_db"
        self.db_path.mkdir(exist_ok=True)
        
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Create collections
        self.stock_data_collection = self._get_or_create_collection("stock_data")
        self.company_profiles_collection = self._get_or_create_collection("company_profiles")
        self.news_collection = self._get_or_create_collection("news")
        self.analysis_collection = self._get_or_create_collection("analysis")
        
        logger.info("Vector DB Service initialized")
    
    def _get_or_create_collection(self, name: str):
        """Get or create a collection"""
        try:
            collection = self.client.get_collection(name)
            logger.info(f"Loaded existing collection: {name}")
        except:
            collection = self.client.create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Created new collection: {name}")
        return collection
    
    def add_stock_data(self, ticker: str, date: str, data: Dict):
        """Add historical stock data"""
        doc_id = f"{ticker}_{date}"
        
        # Create text representation
        text = f"""
        Stock: {ticker}
        Date: {date}
        Open: ${data.get('open', 'N/A')}
        Close: ${data.get('close', 'N/A')}
        High: ${data.get('high', 'N/A')}
        Low: ${data.get('low', 'N/A')}
        Volume: {data.get('volume', 'N/A')}
        """
        
        self.stock_data_collection.add(
            documents=[text],
            metadatas=[{
                "ticker": ticker,
                "date": date,
                "type": "historical_data",
                **data
            }],
            ids=[doc_id]
        )
        logger.debug(f"Added stock data: {doc_id}")
    
    def add_company_profile(self, ticker: str, profile: Dict):
        """Add company profile"""
        doc_id = f"profile_{ticker}"
        
        text = f"""
        Company: {profile.get('company_name', ticker)}
        Ticker: {ticker}
        Sector: {profile.get('sector', 'N/A')}
        Industry: {profile.get('industry', 'N/A')}
        Description: {profile.get('description', 'N/A')}
        Market Cap: {profile.get('market_cap', 'N/A')}
        P/E Ratio: {profile.get('pe_ratio', 'N/A')}
        """
        
        self.company_profiles_collection.upsert(
            documents=[text],
            metadatas=[{
                "ticker": ticker,
                "type": "company_profile",
                **profile
            }],
            ids=[doc_id]
        )
        logger.info(f"Added company profile: {ticker}")
    
    def add_news(self, ticker: str, date: str, title: str, content: str, source: str = "Unknown"):
        """Add news article"""
        doc_id = f"news_{ticker}_{date}_{hash(title)}"
        
        text = f"""
        Stock: {ticker}
        Date: {date}
        Title: {title}
        Content: {content}
        Source: {source}
        """
        
        self.news_collection.add(
            documents=[text],
            metadatas=[{
                "ticker": ticker,
                "date": date,
                "title": title,
                "source": source,
                "type": "news"
            }],
            ids=[doc_id]
        )
        logger.debug(f"Added news: {title[:50]}...")
    
    def add_analysis(self, ticker: str, analysis: Dict):
        """Add financial analysis"""
        doc_id = f"analysis_{ticker}_{datetime.now().strftime('%Y%m%d')}"
        
        text = f"""
        Stock Analysis: {ticker}
        Date: {analysis.get('date', 'N/A')}
        Recommendation: {analysis.get('recommendation', 'N/A')}
        Target Price: ${analysis.get('target_price', 'N/A')}
        Rationale: {analysis.get('rationale', 'N/A')}
        Analyst: {analysis.get('analyst', 'N/A')}
        """
        
        self.analysis_collection.add(
            documents=[text],
            metadatas=[{
                "ticker": ticker,
                "type": "analysis",
                **analysis
            }],
            ids=[doc_id]
        )
        logger.info(f"Added analysis: {ticker}")
    
    def search_stock_data(self, query: str, ticker: Optional[str] = None, n_results: int = 5) -> List[Dict]:
        """Search historical stock data"""
        where_filter = {"ticker": ticker} if ticker else None
        
        results = self.stock_data_collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where_filter
        )
        
        return self._format_results(results)
    
    def search_company_profiles(self, query: str, n_results: int = 3) -> List[Dict]:
        """Search company profiles"""
        results = self.company_profiles_collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        return self._format_results(results)
    
    def search_news(self, query: str, ticker: Optional[str] = None, n_results: int = 5) -> List[Dict]:
        """Search news articles"""
        where_filter = {"ticker": ticker} if ticker else None
        
        results = self.news_collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where_filter
        )
        
        return self._format_results(results)
    
    def search_analysis(self, query: str, ticker: Optional[str] = None, n_results: int = 3) -> List[Dict]:
        """Search financial analysis"""
        where_filter = {"ticker": ticker} if ticker else None
        
        results = self.analysis_collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where_filter
        )
        
        return self._format_results(results)
    
    def _format_results(self, results: Dict) -> List[Dict]:
        """Format ChromaDB results"""
        if not results or not results['documents']:
            return []
        
        formatted = []
        for i, doc in enumerate(results['documents'][0]):
            formatted.append({
                'content': doc,
                'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                'distance': results['distances'][0][i] if results['distances'] else None
            })
        
        return formatted
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        return {
            'stock_data_count': self.stock_data_collection.count(),
            'company_profiles_count': self.company_profiles_collection.count(),
            'news_count': self.news_collection.count(),
            'analysis_count': self.analysis_collection.count(),
        }