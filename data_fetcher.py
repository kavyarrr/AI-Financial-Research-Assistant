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
1. Write 2-3 short, engaging paragraphs.
2. Use clear bullet points with emojis.
3. Clearly explain in simple words:
   - What the company actually sells or does.
   - How they make their money.
   - Who their main customers are.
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

        return {
            "company_name": company_name,
            "sector": info.get("sector") or "N/A",
            "industry": info.get("industry") or "N/A",
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "business_summary": raw_summary,
            "simplified_summary": simplified_summary,
            "currency": info.get("currency") or "USD",
            "website": info.get("website") or "N/A"
        }
    except Exception as e:
        logger.error("Error fetching company data for ticker '%s': %s", ticker, str(e), exc_info=True)
        return {"error": f"Failed to fetch stock data: {str(e)}"}