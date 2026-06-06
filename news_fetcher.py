import logging
from typing import List, Dict, Any
import yfinance as yf

# Configure logging
logger = logging.getLogger(__name__)


def get_company_news(ticker: str, limit: int = 5) -> List[Dict[str, str]]:
    """
    Fetch the latest news articles for a given stock ticker using yfinance.

    Args:
        ticker (str): The stock ticker symbol (e.g., 'INFY.NS').
        limit (int): The maximum number of news articles to retrieve. Default is 5.

    Returns:
        List[Dict[str, str]]: A list of news articles where each article contains:
            - 'headline': Title of the article.
            - 'source': Publisher/source name.
            - 'pub_date': Publication date/time.
            - 'summary': Short summary or description (if available).
            - 'url': Link to the full article.
    """
    if not ticker or not ticker.strip():
        logger.warning("No ticker symbol provided for news retrieval.")
        return []

    stripped_ticker = ticker.strip()
    logger.info("Fetching news articles for ticker: '%s'", stripped_ticker)

    try:
        stock = yf.Ticker(stripped_ticker)
        raw_news = stock.news

        if not raw_news:
            logger.info("No news articles found for ticker: '%s'", stripped_ticker)
            return []

        parsed_news: List[Dict[str, str]] = []
        for item in raw_news[:limit]:
            # Modern yfinance wraps most fields inside the 'content' key
            content = item.get("content")
            if not content or not isinstance(content, dict):
                # Fallback to check flat keys in case structure changes
                content = item

            headline = content.get("title", "")
            if not headline:
                continue

            # Extract source / publisher name safely
            provider = content.get("provider")
            source = "Unknown Source"
            if isinstance(provider, dict):
                source = provider.get("displayName") or provider.get("sourceId") or "Unknown Source"
            elif isinstance(provider, str):
                source = provider

            # Extract publication date
            pub_date = content.get("pubDate") or content.get("displayTime") or "Unknown Date"

            # Extract summary or description
            summary = content.get("summary") or content.get("description") or ""

            # Extract URL (preferring canonicalUrl, then clickThroughUrl)
            url = ""
            canonical_url = content.get("canonicalUrl")
            if isinstance(canonical_url, dict):
                url = canonical_url.get("url") or ""
            
            if not url:
                click_through = content.get("clickThroughUrl")
                if isinstance(click_through, dict):
                    url = click_through.get("url") or ""

            parsed_news.append(
                {
                    "headline": headline,
                    "source": source,
                    "pub_date": pub_date,
                    "summary": summary,
                    "url": url,
                }
            )

        logger.info(
            "Successfully fetched and parsed %d news article(s) for '%s'",
            len(parsed_news),
            stripped_ticker,
        )
        return parsed_news

    except Exception as e:
        logger.error(
            "Failed to fetch or parse news for ticker '%s': %s",
            stripped_ticker,
            str(e),
            exc_info=True,
        )
        return []
