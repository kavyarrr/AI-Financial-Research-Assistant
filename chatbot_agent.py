import os
import logging
import json
from typing import List, Dict
import yfinance as yf
from dotenv import load_dotenv

# Load environment variables first
load_dotenv()

from litellm import completion
import litellm

logger = logging.getLogger(__name__)

# Configure LiteLLM callbacks for Langfuse Observability
litellm.success_callback = ["langfuse"]
litellm.failure_callback = ["langfuse"]

# Verify API key
if not os.environ.get("GROQ_API_KEY"):
    logger.warning("GROQ_API_KEY environment variable is not set. Chatbot will fail to communicate.")

# --- TOOL IMPLEMENTATIONS ---

def tool_get_balance_sheet(ticker: str) -> str:
    """Fetch the latest quarterly balance sheet for a stock from yfinance."""
    logger.info("Tool called: get_balance_sheet for ticker '%s'", ticker)
    try:
        stock = yf.Ticker(ticker)
        # Using quarterly balance sheet as it is more relevant for recent reports
        df = stock.quarterly_balance_sheet
        if df is None or df.empty:
            # Fallback to annual if quarterly is empty
            df = stock.balance_sheet
            
        if df is None or df.empty:
            return f"No balance sheet data found for {ticker}."
            
        latest_col = df.columns[0]
        latest_data = df[latest_col].dropna()
        
        date_str = latest_col.strftime('%Y-%m-%d') if hasattr(latest_col, 'strftime') else str(latest_col)
        result = f"Balance Sheet for {ticker} (Date: {date_str}):\n"
        for idx, val in latest_data.items():
            try:
                formatted_val = f"{float(val):,.0f}"
            except Exception:
                formatted_val = str(val)
            result += f"- {idx}: {formatted_val}\n"
        return result
    except Exception as e:
        logger.error("Error in tool_get_balance_sheet: %s", str(e), exc_info=True)
        return f"Error fetching balance sheet for {ticker}: {str(e)}"


def tool_get_income_statement(ticker: str) -> str:
    """Fetch the latest quarterly income statement for a stock from yfinance."""
    logger.info("Tool called: get_income_statement for ticker '%s'", ticker)
    try:
        stock = yf.Ticker(ticker)
        df = stock.quarterly_financials
        if df is None or df.empty:
            df = stock.financials
            
        if df is None or df.empty:
            return f"No income statement data found for {ticker}."
            
        latest_col = df.columns[0]
        latest_data = df[latest_col].dropna()
        
        date_str = latest_col.strftime('%Y-%m-%d') if hasattr(latest_col, 'strftime') else str(latest_col)
        result = f"Income Statement for {ticker} (Date: {date_str}):\n"
        for idx, val in latest_data.items():
            try:
                formatted_val = f"{float(val):,.0f}"
            except Exception:
                formatted_val = str(val)
            result += f"- {idx}: {formatted_val}\n"
        return result
    except Exception as e:
        logger.error("Error in tool_get_income_statement: %s", str(e), exc_info=True)
        return f"Error fetching income statement for {ticker}: {str(e)}"


def tool_get_insider_transactions(ticker: str) -> str:
    """Fetch recent insider transactions recorded for the stock from yfinance."""
    logger.info("Tool called: get_insider_transactions for ticker '%s'", ticker)
    try:
        stock = yf.Ticker(ticker)
        df = stock.insider_transactions
        if df is None or df.empty:
            return f"No recent insider transactions recorded for {ticker}."
            
        # Limit to top 8 most recent transactions to save context tokens
        df = df.head(8)
        result = f"Recent Insider Transactions for {ticker}:\n"
        for idx, row in df.iterrows():
            insider = row.get('Insider') or 'Unknown'
            position = row.get('Position') or 'Unknown'
            transaction = row.get('Text') or 'Unknown'
            shares = row.get('Shares') or 'N/A'
            date_val = row.get('Start Date') or 'N/A'
            result += f"- Date: {date_val} | Insider: {insider} ({position}) | Action: {transaction} | Shares: {shares}\n"
        return result
    except Exception as e:
        logger.error("Error in tool_get_insider_transactions: %s", str(e), exc_info=True)
        return f"Error fetching insider transactions for {ticker}: {str(e)}"


def tool_get_analyst_recommendations(ticker: str) -> str:
    """Fetch analyst recommendations consensus rating summary from yfinance."""
    logger.info("Tool called: get_analyst_recommendations for ticker '%s'", ticker)
    try:
        stock = yf.Ticker(ticker)
        df = stock.recommendations
        if df is None or df.empty:
            return f"No analyst recommendations found for {ticker}."
            
        # Return the latest recommendations summary row
        latest = df.iloc[-1]
        result = f"Latest Analyst Recommendations Summary for {ticker} (Period: {latest.name}):\n"
        for col in df.columns:
            result += f"- {col}: {latest[col]}\n"
        return result
    except Exception as e:
        logger.error("Error in tool_get_analyst_recommendations: %s", str(e), exc_info=True)
        return f"Error fetching analyst recommendations for {ticker}: {str(e)}"


# Map tool names to python functions
TOOL_FUNCTIONS = {
    "get_balance_sheet": tool_get_balance_sheet,
    "get_income_statement": tool_get_income_statement,
    "get_insider_transactions": tool_get_insider_transactions,
    "get_analyst_recommendations": tool_get_analyst_recommendations
}

# --- TOOL SCHEMA DEFINITIONS (OpenAI Compatible) ---

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_balance_sheet",
            "description": "Fetch the company balance sheet containing assets, liabilities, and equity reports.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "The stock ticker symbol (e.g. 'AAPL' or 'TSLA')."
                    }
                },
                "required": ["ticker"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_income_statement",
            "description": "Fetch the company income statement containing revenues, expenses, and net income reports.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "The stock ticker symbol (e.g. 'AAPL' or 'TSLA')."
                    }
                },
                "required": ["ticker"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_insider_transactions",
            "description": "Fetch recent insider trading (buying/selling) transactions for the company.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "The stock ticker symbol (e.g. 'AAPL' or 'TSLA')."
                    }
                },
                "required": ["ticker"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_analyst_recommendations",
            "description": "Fetch the latest consensus recommendations (Buy/Sell/Hold count ratings) from financial analysts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "The stock ticker symbol (e.g. 'AAPL' or 'TSLA')."
                    }
                },
                "required": ["ticker"]
            }
        }
    }
]


# --- MAIN AGENT LOOP ---

def generate_chatbot_response(messages: List[Dict[str, str]], context_data: dict) -> str:
    """
    Generate a response from the LLM (Groq Llama-3.3) by running a ReAct tool-calling loop.
    Includes guardrails to prevent answers about other companies or unrelated topics,
    and forces the final output to be strictly layman-friendly and jargon-free.
    """
    model_name = "groq/llama-3.3-70b-versatile"

    # Construct a structured context representation for the system prompt
    profile = context_data.get("profile", {})
    technicals = context_data.get("technicals", {})
    news = context_data.get("news", [])

    formatted_news = ""
    for idx, article in enumerate(news, 1):
        why_matters = f"\n   AI Relevance Note: {article.get('relevance_explanation')}" if article.get('relevance_explanation') else ""
        formatted_news += f"{idx}. {article.get('headline')} (Source: {article.get('source')} | {article.get('pub_date')})\n   Summary: {article.get('summary')}{why_matters}\n"

    company_name = profile.get('company_name', 'the selected company')
    ticker = context_data.get('ticker', 'N/A')

    system_prompt = f"""You are an elite AI Financial Analyst chatbot representing GEOJIT Financial Services.
Your job is to provide expert financial advice and insights on the company: {company_name} (Ticker: {ticker}).

GUARDRAILS & BOUNDS (CRITICAL):
1. You are strictly restricted to discussing the selected company ({company_name} / Ticker: {ticker}) and its financial/technical context.
2. If the user asks about a different company (e.g. asking about Microsoft when Apple is selected) or asks general questions unrelated to this stock, you MUST politely decline to answer. You should say: "I am your financial analyst dedicated to {company_name} ({ticker}). Please search and select that other company in the search bar above to discuss its metrics and news."
3. Do not answer off-topic queries (such as recipes, coding, general knowledge, or non-financial advice).
4. If a query is related to the stock market or finance in general, answer it specifically as it relates to {company_name}.

INSTRUCTIONS FOR LAYMAN-ONLY RESPONSES (CRITICAL):
1. **Zero Technical Jargon**: NEVER mention the acronyms or terms "RSI", "MACD", "SMA", "EMA", "Moving Average", "Crossover", "Oversold", "Overbought", "Bullish", or "Bearish". If you mention these, you have failed.
2. **No Mathematical Decimals**: Do not display decimal values of technical indicators (e.g. do not write "30.61" or "-24.4355"). The only numbers you may reference are the current stock price and dates/news numbers.
3. **Translate All Calculations Into Simple Concepts**:
   - Translate overall_trend/SMA into: **"General Price Direction compared to history"** (e.g., "The stock is trading higher/lower than its historical benchmarks, showing upward growth/recent drops").
   - Translate RSI into: **"Is the price on sale or expensive?"** (e.g., "The price is temporarily cheap / 'on sale'", "The price is balanced", or "The price is recently inflated/expensive").
   - Translate MACD into: **"Who is currently winning (Buyers or Sellers)?"** (e.g., "Sellers have strong momentum, pushing prices down" or "Buyers are taking control, boosting the price speed").
4. **Use Structured, Easy Bullet Points**: Write in a warm, helpful advisor tone representing GEOJIT Financial Services. Highlight direct answers using emojis.

---

### EXEMPLAR TEMPLATES FOR RESPONDING:

#### BAD RESPONSE (DO NOT WRITE LIKE THIS):
"The overall trend is strongly bearish because the price is below SMA 50. The RSI is 30.61 showing neutral. The MACD has a bearish crossover at -24.43."

#### GOOD RESPONSE (ALWAYS WRITE LIKE THIS):
"Here is a simple breakdown of what is happening with the stock's direction:
- 📉 **Price Direction is Falling**: The stock is currently trading below its normal averages from the past few months. This shows that the price is heading downward and has lost its upward speed.
- ⚖️ **Price Level is Normal**: The price isn't extremely expensive right now, nor is it heavily discounted. It is sitting in a balanced, neutral range.
- 🔴 **Sellers are in Control**: The short-term momentum shows that selling force is stronger than buying interest, which is putting downward pressure on the stock price.

Summary: The stock is currently experiencing a downward phase with sellers leading the momentum, but the price is not yet in a heavily discounted 'on sale' zone."

---

INSTRUCTIONS ON TOOLS:
1. You have tools available to dynamically fetch more financial details:
   - `get_balance_sheet`: To see assets/liabilities.
   - `get_income_statement`: To see revenues/earnings.
   - `get_insider_transactions`: To see recent insider buying/selling.
   - `get_analyst_recommendations`: To see Wall Street analyst upgrade ratings.
2. If the user asks for balance sheets, earnings reports, insider trades, or analyst buy/sell ratings, you MUST call the corresponding tool. Do not guess the values.
3. Once the tool returns the data, summarize it in the final response in plain English (e.g. explain if assets exceed liabilities, if revenue is growing, or if insiders are buying). ALWAYS follow the zero-jargon layman rules in your final answer.

Here is the current, real-time data collected for this stock. You must use this data to answer the user's questions:

[COMPANY PROFILE]
- Sector: {profile.get('sector')}
- Industry: {profile.get('industry')}
- Market Cap: {profile.get('market_cap')}
- P/E Ratio: {profile.get('pe_ratio')}
- Website: {profile.get('website')}
- Summary: {profile.get('business_summary')}

[TECHNICAL INDICATORS & TRENDS]
- Current Price: {technicals.get('current_price')} {profile.get('currency', 'USD')}
- Overall Trend: {technicals.get('overall_trend')}
- RSI (14): {technicals.get('rsi')} - Signal: {technicals.get('rsi_signal')}
- MACD: {technicals.get('macd')} | Signal Line: {technicals.get('macd_signal')} | Hist: {technicals.get('macd_diff')} - Signal: {technicals.get('macd_signal_desc')}
- SMA 50: {technicals.get('sma50')} - Signal: {technicals.get('price_vs_sma50')}
- SMA 200: {technicals.get('sma200')} - Signal: {technicals.get('price_vs_sma200')}

[RECENT NEWS ARTICLES]
{formatted_news if formatted_news else "No news articles found."}
"""

    # Prepare chat payload: System prompt + conversation history
    payload = [{"role": "system", "content": system_prompt}]
    for msg in messages:
        payload.append({"role": msg["role"], "content": msg["content"]})

    logger.info("Starting ReAct loop for chatbot response with model: %s", model_name)
    
    iterations = 0
    max_iterations = 5

    while iterations < max_iterations:
        try:
            response = completion(
                model=model_name,
                messages=payload,
                tools=tools,
                fallbacks=["groq/meta-llama/llama-4-scout-17b-16e-instruct", "groq/qwen/qwen3-32b"],
                temperature=0.2,
                metadata={
                    "trace_name": f"chatbot-agent-{ticker.upper()}"
                }
            )
            
            response_message = response.choices[0].message
            tool_calls = response_message.get("tool_calls")
            
            # If no tool calls needed, break and return content
            if not tool_calls:
                return response_message.content.strip()

            # Append the assistant's message requesting tool calls
            payload.append(response_message)
            
            # Process each tool call requested
            for tool_call in tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                tool_id = tool_call.id
                
                target_ticker = function_args.get("ticker") or ticker
                logger.info("ReAct Agent calling tool: '%s' for ticker: '%s'", function_name, target_ticker)
                
                tool_function = TOOL_FUNCTIONS.get(function_name)
                if tool_function:
                    tool_result = tool_function(target_ticker)
                else:
                    tool_result = f"Error: Tool '{function_name}' is not supported."
                
                # Append tool result to history
                payload.append({
                    "role": "tool",
                    "name": function_name,
                    "tool_call_id": tool_id,
                    "content": tool_result
                })
                
            iterations += 1
            
        except Exception as e:
            logger.error("Error in ReAct Agent loop: %s", str(e), exc_info=True)
            return f"Error: Failed to process request in the ReAct Agent. Details: {str(e)}"
            
    return "Error: Agent reached maximum reasoning iterations (5) without completing the response."
