import logging
import yfinance as yf
from litellm import completion

logger = logging.getLogger(__name__)


def _simplify_business_summary(raw_summary: str, company_name: str) -> str:
    """
    Use Llama-3.1-8b-instant to translate the corporate business description into layman terms.
    """
    if not raw_summary or raw_summary == "No business summary available.":
        return raw_summary

    logger.info("Simplifying business summary for company: '%s'", company_name)
    try:
        prompt = f"""You are an elite financial advisor explaining a company to a complete beginner retail investor.
Translate the following complex corporate business summary into a simple, layman-friendly explanation of the company: {company_name}.

Rules:
1. Do NOT use bullet points. Write in a clean, narrative, paragraph-based format.
2. Structure the explanation into exactly three sections, each starting with a clear heading:
   - Use '### What they do' for the first section, explaining what the company actually sells or does in simple terms.
   - Use '### How they make money' for the second section, explaining their business model.
   - Use '### Who they serve' for the third section, describing their main customers.
3. Do NOT use emojis. Write in a clean, professional, and readable tone.
4. Avoid high-level corporate jargon (like 'leverage', 'synergies', 'vertical integration') unless you define them in simple terms.

Raw Business Summary:
{raw_summary}
"""
        response = completion(
            model="groq/llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            fallbacks=["groq/allam-2-7b", "groq/meta-llama/llama-4-scout-17b-16e-instruct", "groq/qwen/qwen3-32b"],
            temperature=0.3,
            metadata={
                "trace_name": f"simplify-summary-{company_name}"
            }
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error("Failed to simplify business summary for '%s': %s", company_name, str(e))
        return raw_summary


def _get_insider_sentiment(stock: yf.Ticker) -> str:
    """
    Fetch recent insider transactions and determine sentiment.
    """
    try:
        df = stock.insider_transactions
        if df is None or df.empty:
            return "No recent data"
        
        # Look at the top 15 recent transactions
        df_recent = df.head(15)
        
        buy_count = 0
        sell_count = 0
        
        for _, row in df_recent.iterrows():
            text = str(row.get("Text", "")).lower()
            shares = row.get("Shares", 0)
            if not shares or shares == 0:
                continue
            
            if "buy" in text or "purchase" in text or "acquisition" in text:
                buy_count += 1
            elif "sale" in text or "sell" in text or "disposition" in text:
                sell_count += 1
                
        if buy_count > sell_count:
            return "Net Buying"
        elif sell_count > buy_count:
            return "Net Selling"
        else:
            return "Neutral / Mixed"
    except Exception as e:
        logger.warning("Failed to fetch/parse insider transactions: %s", str(e))
        return "No recent data"


def get_stock_data(ticker: str) -> dict:
    """
    Fetch company profile info for a ticker from yfinance.
    """
    logger.info("Fetching company profile data for ticker: '%s'", ticker)
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        if not info or not isinstance(info, dict):
            logger.warning("Empty or invalid info dictionary received for ticker: '%s'", ticker)
            return {"error": f"No data found for ticker '{ticker}'"}

        company_name = info.get("longName") or info.get("shortName") or ticker
        raw_summary = info.get("longBusinessSummary") or info.get("description") or "No business summary available."
        simplified_summary = _simplify_business_summary(raw_summary, company_name)

        # Retrieve fundamental financial metrics
        total_cash = info.get("totalCash")
        total_debt = info.get("totalDebt")
        revenue_growth = info.get("revenueGrowth")
        recommendation = info.get("recommendationKey") or "N/A"
        insider_sentiment = _get_insider_sentiment(stock)

        return {
            "company_name": company_name,
            "sector": info.get("sector") or "N/A",
            "industry": info.get("industry") or "N/A",
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "business_summary": raw_summary,
            "simplified_summary": simplified_summary,
            "currency": info.get("currency") or "USD",
            "website": info.get("website") or "N/A",
            "total_cash": total_cash,
            "total_debt": total_debt,
            "revenue_growth": revenue_growth,
            "recommendation": recommendation,
            "insider_sentiment": insider_sentiment
        }
    except Exception as e:
        logger.error("Error fetching company data for ticker '%s': %s", ticker, str(e), exc_info=True)
        return {"error": f"Failed to fetch stock data: {str(e)}"}