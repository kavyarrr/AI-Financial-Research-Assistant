import logging
from typing import List, Dict, Any
from yahooquery import search

# Configure module-level logging
logger = logging.getLogger(__name__)

# Map of exchange abbreviations to friendly display names
EXCHANGE_MAP = {
    "NSI": "NSE (India)",
    "BSE": "BSE (India)",
    "NYQ": "NYSE (USA)",
    "NAS": "NASDAQ (USA)",
    "NCM": "NASDAQ (USA)",
    "NGS": "NASDAQ (USA)",
    "NMS": "NASDAQ (USA)",
}


def search_company(query: str) -> List[Dict[str, str]]:
    """
    Search for companies by name using the yahooquery search API.

    Args:
        query (str): The search query (e.g. company name).

    Returns:
        List[Dict[str, str]]: A list of dictionaries representing matching quotes.
            Each dictionary has the following keys:
            - 'symbol': The stock ticker symbol.
            - 'name': The name of the company/quote (preferring longname, then shortname).
            - 'exchange': A human-friendly exchange name or raw exchange code.
    """
    if not query or not query.strip():
        logger.warning("Search query is empty or whitespace-only.")
        return []

    stripped_query = query.strip()
    results = _run_search(stripped_query)

    return results


def _run_search(query: str) -> List[Dict[str, str]]:
    """
    Helper function to run search, deduplicate results, sort by priority, and format exchanges.
    """
    try:
        results = search(query)

        if not results or not isinstance(results, dict):
            logger.warning(
                "Unexpected results format received from yahooquery.search: %s",
                type(results),
            )
            return []

        quotes = results.get("quotes", [])
        if not quotes:
            return []

        # 1. Deduplicate quotes by symbol
        seen_symbols = set()
        unique_quotes: List[Dict[str, Any]] = []
        for quote in quotes:
            symbol = quote.get("symbol")
            if symbol and symbol not in seen_symbols:
                seen_symbols.add(symbol)
                unique_quotes.append(quote)

        # 2. Sort/Prioritize exchanges
        # Priority: Indian markets (NSE/BSE) -> US markets -> Others
        def sort_key(q: Dict[str, Any]) -> int:
            sym = q.get("symbol", "").upper()
            exc = q.get("exchange", "").upper()
            if exc in ("NSI", "BSE") or sym.endswith(".NS") or sym.endswith(".BO"):
                return 0
            if exc in ("NYQ", "NAS", "NCM", "NGS", "NMS") or "." not in sym:
                return 1
            return 2

        unique_quotes.sort(key=sort_key)

        # 3. Format into output representation
        parsed_results: List[Dict[str, str]] = []
        for quote in unique_quotes:
            symbol = quote.get("symbol")
            if not symbol:
                continue

            name = quote.get("longname") or quote.get("shortname") or symbol
            raw_exchange = quote.get("exchange", "Unknown")
            # Map raw exchange to friendly display string
            friendly_exchange = EXCHANGE_MAP.get(raw_exchange, raw_exchange)

            parsed_results.append(
                {"symbol": symbol, "name": name, "exchange": friendly_exchange}
            )

        logger.info(
            "Found %d candidate(s) for query: '%s'", len(parsed_results), query
        )
        return parsed_results

    except Exception as e:
        logger.error(
            "Error occurred during Yahoo search for query '%s': %s",
            query,
            str(e),
            exc_info=True,
        )
        return []
