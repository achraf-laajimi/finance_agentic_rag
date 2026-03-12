# 📈 Agentic RAG Finance Assistant

> An AI-powered financial analysis assistant built on **Agentic RAG** architecture — combining a **ReAct reasoning agent** with a **hybrid 3-tier memory retrieval system** to deliver real-time stock analysis, news aggregation, and investment recommendations.

---

## 🧠 What Makes This "Agentic RAG"?

This project goes beyond a simple chatbot or API wrapper. It implements two key patterns:

**1. Agentic Reasoning (ReAct Loop)**
The LLM does not answer directly. Instead, a LangChain **ReAct agent** dynamically decides *which tools to call*, *in what order*, and *when it has enough information* to answer. Each query triggers a reasoning loop:
```
Thought → Action (select tool) → Observation (tool result) → Thought → ... → Final Answer
```

**2. Hybrid Memory Retrieval (RAG)**
Data is never fetched from a single source. A **3-tier fallback chain** ensures the agent always has context:
```
1. File Cache (< 1s)  →  2. Live APIs (real-time)  →  3. ChromaDB Vector DB (semantic fallback)
```
The vector DB stores previously fetched financial data as **semantic embeddings** (ChromaDB + cosine similarity via HNSW). When live APIs fail or are rate-limited, the agent seamlessly retrieves semantically relevant historical data from the vector store.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│              Streamlit UI  (app.py)              │
└─────────────────────┬───────────────────────────┘
                      │ user query
┌─────────────────────▼───────────────────────────┐
│          FinanceAgent  (ReAct / LangChain)       │
│   Ollama LLM  ·  Tool selection  ·  Reasoning   │
└──────┬─────────────┬──────────────┬─────────────┘
       │             │              │
  StockTools    NewsTools     KnowledgeBase
  (price,        (FMP          (RAG / ChromaDB
  perf,          news API)      semantic search)
  metrics)
       │             │              │
┌──────▼─────────────▼──────────────▼─────────────┐
│              DataService  (3-tier facade)        │
│  [1] File Cache → [2] Alpha Vantage / FMP API    │
│               → [3] ChromaDB Vector DB           │
└─────────────────────────────────────────────────┘
```

**Data Sources:**
| Source | Role | Limit (free tier) |
|--------|------|-------------------|
| Alpha Vantage | Historical OHLCV data | 25 req/day |
| FMP | Company profiles, quotes, news | 250 req/day |
| ChromaDB | Semantic fallback vector store | Unlimited (local) |
| Ollama | Local LLM inference | Unlimited (local) |

📖 **Detailed docs:** [`ARCHITECTURE.md`](ARCHITECTURE.md) | [`ARCHITECTURE_SUMMARY.md`](ARCHITECTURE_SUMMARY.md)

## 📁 Project Structure

```
agentic_RAG/
├── app.py                           # Streamlit chat UI (entry point)
├── config/
│   └── settings.py                  # Central configuration & env vars
├── src/
│   ├── agents/
│   │   ├── finance_agent.py         # ReAct agent orchestrator (LangChain)
│   │   └── prompts.py               # ReAct prompt template
│   ├── services/                    # ── DATA LAYER ──
│   │   ├── data_service.py          # 3-tier facade (cache → API → vector DB)
│   │   ├── alpha_vantage_service.py # Historical OHLCV data (Alpha Vantage)
│   │   ├── fmp_service.py           # Company profile, quote, news (FMP)
│   │   ├── vector_db_service.py     # ChromaDB semantic store (4 collections)
│   │   └── llm_service.py           # Ollama LLM wrapper
│   ├── tools/                       # ── TOOLS LAYER (agent-callable) ──
│   │   ├── stock_tools.py           # StockPrice · StockPerformance · FinancialMetrics
│   │   ├── news_tools.py            # StockNews
│   │   └── rag_tools.py             # KnowledgeBaseSearch (vector semantic search)
│   ├── ui/
│   │   ├── components.py            # Streamlit sidebar & footer components
│   │   └── styles.py                # Custom CSS
│   ├── utils/
│   │   ├── logger.py
│   │   ├── validators.py
│   │   └── helpers.py
│   └── scripts/
│       └── populate_vector_db.py    # One-time DB seeding script (8 major stocks)
└── data/                            # Runtime storage (gitignored)
    ├── cache/                       # JSON file cache (1h TTL)
    ├── logs/
    └── vector_db/                   # ChromaDB persistent storage
        ├── stock_data               # OHLCV records (1 doc/day/ticker)
        ├── company_profiles         # Company profiles (1 doc/ticker)
        ├── news                     # News articles (1 doc/article)
        └── analysis                 # Analysis entries (1 doc/ticker/day)
```

## 🚀 Setup & Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Setup Ollama (local LLM — free, unlimited)

```bash
# Install Ollama from https://ollama.ai
ollama pull llama3.1
ollama serve
```

### 3. Configure API Keys

```bash
cp .env.example .env
# Add your free keys:
# ALPHA_VANTAGE_API_KEY=  → https://www.alphavantage.co/support/#api-key
# FMP_API_KEY=            → https://site.financialmodelingprep.com/developer/docs
```

### 4. (Optional) Pre-seed the Vector DB

```bash
# Populates ChromaDB with historical data for AAPL, MSFT, GOOGL, AMZN, TSLA, META, NVDA, AMD
python -m src.scripts.populate_vector_db
```

### 5. Run the Application

```bash
streamlit run app.py
```

## 💡 Features

- ✅ **ReAct Agent** — LLM reasons step-by-step and selects tools dynamically (LangChain)
- ✅ **Semantic Fallback** — ChromaDB stores financial data as cosine-similarity searchable embeddings
- ✅ **3-Tier Hybrid Memory** — Cache → Live APIs → Vector DB, fully transparent to the agent
- ✅ Real-time stock price and quote tracking (FMP)
- ✅ Historical performance analysis up to 90 days (Alpha Vantage)
- ✅ Latest news aggregation per ticker (FMP)
- ✅ Financial metrics: P/E ratio, market cap, beta, ROE, EPS
- ✅ AI-generated investment recommendations via local Ollama LLM
- ✅ Offline-resilient: app remains functional when APIs are rate-limited

---

## 🔑 Key Technical Concepts

| Concept | Implementation |
|---|---|
| **ReAct agent loop** | `create_react_agent` + `AgentExecutor` from LangChain |
| **Vector embeddings** | ChromaDB default embedding (all-MiniLM-L6-v2) on insert and query |
| **Semantic search** | HNSW cosine similarity across 4 Chroma collections |
| **3-tier fallback** | `DataService` facade with ordered: file cache → API → vector search |
| **API rate limiting** | Per-service rate limiters (12s Alpha Vantage, 0.5s FMP) |
| **Data persistence** | All API responses written to vector DB for future semantic fallback |

---

## 📝 Example Queries

```
"Analyze AAPL stock performance this month and suggest a strategy"
"What's the current price of TSLA with recent news?"
"Compare MSFT and GOOGL financial metrics"
"Is NVDA a buy right now based on fundamentals?"
```

## ⚠️ Disclaimer

This tool is for educational purposes only. Not financial advice.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| LLM | Ollama (llama3.1, local) |
| Agent framework | LangChain (ReAct) |
| Vector database | ChromaDB (persistent, HNSW cosine) |
| Embeddings | sentence-transformers all-MiniLM-L6-v2 (via ChromaDB) |
| Historical data API | Alpha Vantage |
| Company/news API | Financial Modeling Prep (FMP) |
| UI | Streamlit |
| Language | Python 3.10+ |