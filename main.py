import logging
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import yfinance as yf
import pandas as pd

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import existing pipeline modules
import company_search
import data_fetcher
import technical_analyst
import news_fetcher
import chatbot_agent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Financial Research Assistant API")

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev simplicity
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database cache on application startup
@app.on_event("startup")
def startup_event():
    import db_cache
    db_cache.init_db()

# --- REQUEST/RESPONSE SCHEMAS ---

class ChatRequest(BaseModel):
    messages: List[Dict[str, str]]
    ticker: str
    profile: Dict[str, Any]
    technicals: Dict[str, Any]
    news: List[Dict[str, Any]]

# --- API ENDPOINTS ---

@app.get("/api/search")
def search_companies(query: str = Query(..., min_length=1)):
    """Search for companies by name or ticker using yahooquery."""
    try:
        logger.info("Search query received: '%s'", query)
        results = company_search.search_company(query)
        return {"query": query, "results": results}
    except Exception as e:
        logger.error("Error searching companies: %s", str(e))
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/api/stock/{ticker}")
def get_stock_pipeline_data(ticker: str):
    """
    Orchestrate the full data pipeline for a ticker:
    1. Stock profile (data_fetcher)
    2. Technical analysis (technical_analyst)
    3. AI relevance-filtered news (news_fetcher)
    Also generates customized starter questions for the chatbot.
    """
    try:
        # Check local SQLite cache first (default: 24 hour expiry)
        import db_cache
        cached_payload = db_cache.get_cached_stock(ticker)
        if cached_payload:
            return cached_payload

        logger.info("Executing pipeline for ticker: '%s'", ticker)
        
        # 1. Fetch Company Profile
        profile_data = data_fetcher.get_stock_data(ticker)
        if "error" in profile_data:
            raise HTTPException(status_code=404, detail=profile_data["error"])
            
        # 2. Calculate Technical Indicators
        technical_data = technical_analyst.calculate_technical_indicators(ticker)
        if "error" in technical_data:
            technical_data = {"error": "Technical calculation unavailable.", "current_price": None}
            
        # 3. Retrieve and Filter News
        comp_name = profile_data.get("company_name", ticker)
        news_data = news_fetcher.get_company_news(ticker, limit=5, company_name=comp_name)
        
        # 4. Generate customized starter questions for a beginner
        starter_questions = _generate_starter_questions(ticker, comp_name, profile_data, technical_data)
        
        response_payload = {
            "ticker": ticker,
            "profile": profile_data,
            "technicals": technical_data,
            "news": news_data,
            "starter_questions": starter_questions
        }

        # Cache the successful response payload
        db_cache.set_cached_stock(ticker, response_payload)
        
        return response_payload
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error("Error executing stock pipeline for '%s': %s", ticker, str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch stock pipeline: {str(e)}")


@app.get("/api/history/{ticker}")
def get_stock_history(ticker: str):
    """Fetch 1-year historical closing prices for charting."""
    try:
        logger.info("Fetching 1-year history for ticker: '%s'", ticker)
        stock = yf.Ticker(ticker)
        df = stock.history(period="1y")
        
        if df.empty:
            return {"ticker": ticker, "history": []}
            
        df = df.sort_index()
        
        # Convert index dates and closing prices into a clean JSON array
        history_list = []
        for idx, row in df.iterrows():
            date_str = idx.strftime('%Y-%m-%d') if hasattr(idx, 'strftime') else str(idx)
            history_list.append({
                "date": date_str,
                "close": round(float(row["Close"]), 2)
            })
            
        return {
            "ticker": ticker,
            "history": history_list
        }
    except Exception as e:
        logger.error("Error fetching history for '%s': %s", ticker, str(e))
        raise HTTPException(status_code=500, detail=f"Failed to fetch stock history: {str(e)}")


@app.post("/api/chat")
def chat_assistant(req: ChatRequest):
    """Handle chat conversations by invoking the ReAct agent."""
    try:
        logger.info("Chat request received for ticker '%s'", req.ticker)
        
        context_payload = {
            "ticker": req.ticker,
            "profile": req.profile,
            "technicals": req.technicals,
            "news": req.news
        }
        
        response_text = chatbot_agent.generate_chatbot_response(
            messages=req.messages,
            context_data=context_payload
        )
        
        return {"response": response_text}
    except Exception as e:
        logger.error("Error in chat assistant API: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Chatbot failed: {str(e)}")


# --- HELPER FUNCTIONS ---

def _generate_starter_questions(ticker: str, company_name: str, profile: dict, technicals: dict) -> List[str]:
    """Compile three highly relevant questions based on stock fundamentals/technicals."""
    questions = []
    
    # Question 1: Fundamental check (Debt or Cash)
    cash = profile.get("total_cash")
    debt = profile.get("total_debt")
    if cash and debt and cash > debt:
        questions.append(f"How stable is {company_name}'s financial safety net, and why does its cash exceed its debt?")
    else:
        questions.append(f"What does {company_name}'s debt look like, and should I be worried about it as a beginner?")
        
    # Question 2: Price levels / Hype check (RSI)
    rsi_val = technicals.get("rsi")
    try:
        rsi_float = float(rsi_val) if rsi_val is not None else 50.0
    except Exception:
        rsi_float = 50.0
        
    if rsi_float <= 35:
        questions.append(f"Why is {ticker}'s price considered 'on sale' right now? Is it a good opportunity?")
    elif rsi_float >= 65:
        questions.append(f"The stock price seems recently inflated or expensive. What are the risks of buying {ticker} today?")
    else:
        questions.append(f"Is {company_name} trading at a fair price right now, or is it likely to drop soon?")
        
    # Question 3: Profitability / growth check (Revenue Growth)
    rev_growth = profile.get("revenue_growth")
    try:
        growth_val = float(rev_growth) if rev_growth is not None else 0.0
    except Exception:
        growth_val = 0.0
        
    if growth_val > 0.10:
        questions.append(f"What is driving {company_name}'s high revenue growth rate of {growth_val*100:.1f}%, and is it sustainable?")
    else:
        questions.append(f"How does {company_name} plan to grow its revenues in the future, and what are their main products?")
        
    return questions[:3]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
