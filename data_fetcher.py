import logging
import yfinance as yf

logger = logging.getLogger(__name__)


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

        return {
            "company_name": info.get("longName") or info.get("shortName") or ticker,
            "sector": info.get("sector") or "N/A",
            "industry": info.get("industry") or "N/A",
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "business_summary": info.get("longBusinessSummary") or info.get("description") or "No business summary available.",
            "currency": info.get("currency") or "USD",
            "website": info.get("website") or "N/A"
        }
    except Exception as e:
        logger.error("Error fetching company data for ticker '%s': %s", ticker, str(e), exc_info=True)
        return {"error": f"Failed to fetch stock data: {str(e)}"}