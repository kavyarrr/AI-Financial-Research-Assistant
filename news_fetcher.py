import logging
import json
import re
from typing import List, Dict, Any
import yfinance as yf
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from litellm import completion
import litellm

# Configure LiteLLM callbacks for Langfuse Observability
litellm.success_callback = ["langfuse"]
litellm.failure_callback = ["langfuse"]

# Configure logging
logger = logging.getLogger(__name__)


def get_company_news(ticker: str, limit: int = 5, company_name: str = None) -> List[Dict[str, str]]:
    """
    Fetch the latest news articles for a stock ticker and filter them for relevance
    using an AI News Agent (Llama-3.1-8b-instant). Falls back to programmatic keyword
    matching if LLM fails.

    Args:
        ticker (str): The stock ticker symbol.
        limit (int): The maximum number of news articles to return.
        company_name (str): The name of the company for context and keyword filtering.

    Returns:
        List[Dict[str, str]]: A list of relevant news articles containing:
            - 'headline'
            - 'source'
            - 'pub_date'
            - 'summary'
            - 'url'
            - 'relevance_score' (int)
            - 'relevance_explanation' (str)
    """
    if not ticker or not ticker.strip():
        logger.warning("No ticker symbol provided for news retrieval.")
        return []

    stripped_ticker = ticker.strip()
    logger.info("Fetching all raw news articles for ticker: '%s'", stripped_ticker)

    try:
        stock = yf.Ticker(stripped_ticker)
        raw_news = stock.news

        if not raw_news:
            logger.info("No raw news articles found for ticker: '%s'", stripped_ticker)
            return []

        # Parse all raw news articles (we fetch all to filter the best ones)
        all_parsed_articles: List[Dict[str, Any]] = []
        for item in raw_news:
            content = item.get("content")
            if not content or not isinstance(content, dict):
                content = item

            headline = content.get("title", "")
            if not headline:
                continue

            provider = content.get("provider")
            source = "Unknown Source"
            if isinstance(provider, dict):
                source = provider.get("displayName") or provider.get("sourceId") or "Unknown Source"
            elif isinstance(provider, str):
                source = provider

            pub_date = content.get("pubDate") or content.get("displayTime") or "Unknown Date"
            summary = content.get("summary") or content.get("description") or ""

            url = ""
            canonical_url = content.get("canonicalUrl")
            if isinstance(canonical_url, dict):
                url = canonical_url.get("url") or ""
            if not url:
                click_through = content.get("clickThroughUrl")
                if isinstance(click_through, dict):
                    url = click_through.get("url") or ""

            all_parsed_articles.append({
                "headline": headline,
                "source": source,
                "pub_date": pub_date,
                "summary": summary,
                "url": url,
                "relevance_score": 0,
                "relevance_explanation": ""
            })

        if not all_parsed_articles:
            return []

        # Try running the LLM-based AI News Agent
        try:
            return _run_llm_news_agent(all_parsed_articles, stripped_ticker, company_name, limit)
        except Exception as e:
            logger.error("AI News Agent failed. Running programmatic keyword fallback filter. Error: %s", str(e))
            return _run_fallback_keyword_filter(all_parsed_articles, stripped_ticker, company_name, limit)

    except Exception as e:
        logger.error("Failed to fetch or parse news for ticker '%s': %s", stripped_ticker, str(e), exc_info=True)
        return []


def _run_llm_news_agent(articles: List[Dict[str, Any]], ticker: str, company_name: str, limit: int) -> List[Dict[str, Any]]:
    """
    Call Groq Llama-3.1-8b-instant to filter and rate news articles.
    """
    model_name = "groq/llama-3.1-8b-instant"
    target_company = company_name if company_name else ticker

    # Formulate a minimal payload to send to the LLM to save tokens
    minimal_articles = []
    for idx, art in enumerate(articles):
        minimal_articles.append({
            "id": idx,
            "headline": art["headline"],
            "summary": art["summary"][:150] + "..." if len(art["summary"]) > 150 else art["summary"]
        })

    prompt = f"""You are a Financial News Agent for the company: {target_company} (Ticker: {ticker}).
Analyze the relevance of the following candidate articles:

{json.dumps(minimal_articles, indent=2)}

Your instructions:
1. Rate the relevance of each article to {target_company}:
   - 2 (Direct): The article focuses directly on {target_company}'s stock, business, products, or earnings.
   - 1 (Indirect): The article mentions {target_company} as a key competitor, or covers its executives/industry (like Elon Musk for Tesla) in detail, but is not exclusively about the company.
   - 0 (Irrelevant): The article only mentions {target_company} tangentially in a list, or is completely unrelated.
2. For articles rated 1 or 2, write a 1-sentence explanation of why it is relevant to a shareholder of {target_company}.
3. Return the results in order of relevance (highest first).
4. Output EXACTLY a JSON object matching this schema:
{{
  "filtered_articles": [
    {{
      "id": 0,
      "relevance_score": 2,
      "relevance_explanation": "1-sentence explanation of relevance"
    }}
  ]
}}
Do NOT write any preamble, explanation, or markdown code blocks (e.g. no ```json). Only output the valid JSON.
"""

    logger.info("Calling News Agent LLM: %s", model_name)
    response = completion(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        fallbacks=["groq/allam-2-7b", "groq/meta-llama/llama-4-scout-17b-16e-instruct", "groq/qwen/qwen3-32b"],
        temperature=0.0,
        response_format={"type": "json_object"},
        metadata={
            "trace_name": f"news-analyst-{ticker.upper()}"
        }
    )
    
    response_text = response.choices[0].message.content.strip()
    logger.info("News Agent LLM responded successfully.")
    
    data = json.loads(response_text)
    filter_map = {item["id"]: item for item in data.get("filtered_articles", [])}

    # Reassemble complete article dicts with scores and explanations
    scored_articles = []
    fallback_articles = []

    for idx, art in enumerate(articles):
        llm_rating = filter_map.get(idx)
        if llm_rating:
            art["relevance_score"] = int(llm_rating.get("relevance_score", 0))
            art["relevance_explanation"] = llm_rating.get("relevance_explanation", "")
        else:
            art["relevance_score"] = 0
            art["relevance_explanation"] = ""

        if art["relevance_score"] > 0:
            scored_articles.append(art)
        else:
            fallback_articles.append(art)

    # Sort scored articles: Direct (2) first, then Indirect (1)
    scored_articles.sort(key=lambda x: x["relevance_score"], reverse=True)

    # Combine scored with fallbacks to avoid returning empty results
    final_list = scored_articles + fallback_articles
    return final_list[:limit]


def _run_fallback_keyword_filter(articles: List[Dict[str, Any]], ticker: str, company_name: str, limit: int) -> List[Dict[str, Any]]:
    """
    Deterministic fallback keyword check when LLM is unavailable.
    """
    keywords = [ticker.split('.')[0].lower()]
    if company_name:
        words = re.findall(r'\b\w+\b', company_name.lower())
        stop_words = {'inc', 'ltd', 'corp', 'co', 'corporation', 'limited', 'incorporated', 'the', 'and', 'company', 'group', 'plc'}
        for word in words:
            if len(word) > 2 and word not in stop_words:
                keywords.append(word)

    # Add general executive names
    if "tesla" in keywords:
        keywords.append("musk")

    relevant = []
    fallback = []

    for art in articles:
        text = (art["headline"] + " " + art["summary"]).lower()
        
        # Check if clean ticker or company name matches
        matches = [kw for kw in keywords if kw in text]
        
        if matches:
            # Check if it matches headline (Direct)
            headline_lower = art["headline"].lower()
            if any(kw in headline_lower for kw in keywords):
                art["relevance_score"] = 2
                art["relevance_explanation"] = f"Directly mentions target company keywords: {', '.join(matches[:2])}."
            else:
                art["relevance_score"] = 1
                art["relevance_explanation"] = f"Indirectly mentions keywords in summary: {', '.join(matches[:2])}."
            relevant.append(art)
        else:
            art["relevance_score"] = 0
            art["relevance_explanation"] = ""
            fallback.append(art)

    relevant.sort(key=lambda x: x["relevance_score"], reverse=True)
    return (relevant + fallback)[:limit]
