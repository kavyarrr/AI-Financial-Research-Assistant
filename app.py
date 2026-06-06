import logging
import streamlit as st
import pandas as pd
import yfinance as yf

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import existing modules
import company_search
import data_fetcher
import technical_analyst
import news_fetcher

# Setup Page Configuration
st.set_page_config(
    page_title="AI Financial Research Assistant",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject Custom CSS for premium design aesthetics
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');
    
    /* Font styles */
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    h1, h2, h3, .main-title {
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
    }
    
    /* Main title layout */
    .title-container {
        padding: 1.5rem 0;
        margin-bottom: 2rem;
        border-bottom: 1px solid rgba(128, 128, 128, 0.2);
    }
    
    .gradient-text {
        background: linear-gradient(90deg, #2563EB 0%, #10B981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.8rem;
        font-weight: 800;
        letter-spacing: -0.05em;
    }
    
    .subtitle-text {
        font-size: 1.1rem;
        color: #6B7280;
        margin-top: 0.25rem;
    }
    
    /* Premium Metric Card */
    .metric-card {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.8) 0%, rgba(243, 244, 246, 0.8) 100%);
        border: 1px solid #E5E7EB;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.03);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        margin-bottom: 1rem;
    }
    
    .metric-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 20px rgba(0, 0, 0, 0.08);
        border-color: #3B82F6;
    }
    
    .metric-label {
        font-size: 0.875rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #6B7280;
        font-weight: 600;
        margin-bottom: 0.25rem;
    }
    
    .metric-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #111827;
        margin-bottom: 0.5rem;
    }
    
    .metric-desc {
        font-size: 0.85rem;
        color: #4B5563;
        line-height: 1.4;
    }
    
    /* Trend badges */
    .trend-badge {
        display: inline-block;
        padding: 0.35rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.875rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.025em;
    }
    
    .badge-bullish {
        background-color: #D1FAE5;
        color: #065F46;
        border: 1px solid #A7F3D0;
    }
    
    .badge-bearish {
        background-color: #FEE2E2;
        color: #991B1B;
        border: 1px solid #FCA5A5;
    }
    
    .badge-neutral {
        background-color: #FEF3C7;
        color: #92400E;
        border: 1px solid #FDE68A;
    }
    
    /* Sidebar styling info box */
    .sidebar-info {
        background-color: rgba(59, 130, 246, 0.05);
        border-left: 4px solid #3B82F6;
        padding: 1rem;
        border-radius: 0 8px 8px 0;
        margin-bottom: 1.5rem;
    }
    
    /* News article timeline item */
    .news-item {
        background: #FFFFFF;
        border-radius: 12px;
        padding: 1.25rem;
        margin-bottom: 1.25rem;
        border: 1px solid #E5E7EB;
        transition: border-color 0.2s;
    }
    .news-item:hover {
        border-color: #3B82F6;
    }
    
    .news-meta {
        font-size: 0.775rem;
        color: #9CA3AF;
        margin-bottom: 0.5rem;
        display: flex;
        gap: 0.75rem;
    }
    
    .news-headline {
        font-size: 1.1rem;
        font-weight: 600;
        color: #1F2937;
        text-decoration: none;
        margin-bottom: 0.5rem;
        display: inline-block;
    }
    .news-headline:hover {
        color: #2563EB;
        text-decoration: underline;
    }
    
    .news-summary {
        font-size: 0.9rem;
        color: #4B5563;
        line-height: 1.5;
    }

    /* Dark theme overrides */
    @media (prefers-color-scheme: dark) {
        .metric-card {
            background: linear-gradient(135deg, rgba(31, 41, 55, 0.8) 0%, rgba(17, 24, 39, 0.8) 100%);
            border-color: #374151;
        }
        .metric-value {
            color: #F9FAFB;
        }
        .metric-desc {
            color: #D1D5DB;
        }
        .news-item {
            background: #1F2937;
            border-color: #374151;
        }
        .news-headline {
            color: #F3F4F6;
        }
        .news-headline:hover {
            color: #60A5FA;
        }
        .news-summary {
            color: #9CA3AF;
        }
        .badge-bullish {
            background-color: rgba(6, 95, 70, 0.2);
            color: #34D399;
            border-color: #059669;
        }
        .badge-bearish {
            background-color: rgba(153, 27, 27, 0.2);
            color: #F87171;
            border-color: #DC2626;
        }
        .badge-neutral {
            background-color: rgba(146, 64, 14, 0.2);
            color: #FBBF24;
            border-color: #D97706;
        }
    }
</style>
""", unsafe_allow_html=True)


def format_currency_number(num, currency="USD"):
    """
    Format large numerical values into readable notation with local currencies.
    """
    if num is None:
        return "N/A"
    try:
        num = float(num)
        symbol = "$"
        if currency == "INR" or currency == "INR" or "NS" in st.session_state.get("selected_ticker", "") or "BO" in st.session_state.get("selected_ticker", ""):
            symbol = "₹"
        elif currency == "EUR":
            symbol = "€"
        elif currency == "GBP":
            symbol = "£"
            
        if num >= 1e12:
            return f"{symbol}{num / 1e12:.2f}T"
        elif num >= 1e9:
            return f"{symbol}{num / 1e9:.2f}B"
        elif num >= 1e6:
            return f"{symbol}{num / 1e6:.2f}M"
        else:
            return f"{symbol}{num:,.2f}"
    except Exception:
        return str(num)


# Application Title
st.markdown("""
<div class="title-container">
    <div class="gradient-text">Financial Research Assistant</div>
    <div class="subtitle-text">A robust, LLM-free financial data pipeline & dashboard</div>
</div>
""", unsafe_allow_html=True)

# Search & Ticker Resolution Segment
st.subheader("🔍 Company Search & Ticker Resolution")

# Input Search Bar
search_query = st.text_input(
    label="Search by Company Name (e.g., 'Apple', 'Reliance', 'Google') or Ticker Symbol (e.g., 'AAPL', 'INFY.NS')",
    placeholder="Type name or ticker and press Enter...",
    key="search_input"
)

# Resolution Logic
resolved_ticker = None
selected_company_name = None

if search_query:
    with st.spinner("Searching for matching companies..."):
        search_results = company_search.search_company(search_query)
        
    if not search_results:
        # Fallback: Treat input directly as a ticker symbol if search fails
        st.warning(f"No explicit matches found for '{search_query}'. Trying as a direct ticker symbol...")
        resolved_ticker = search_query.strip().upper()
        selected_company_name = resolved_ticker
    elif len(search_results) == 1:
        # Direct Match
        resolved_ticker = search_results[0]["symbol"]
        selected_company_name = search_results[0]["name"]
        st.success(f"Resolved Ticker: **{resolved_ticker}** ({selected_company_name})")
    else:
        # Multi Match: Present choice to user
        st.info(f"Multiple matches found for '{search_query}'. Please select the correct company:")
        options = {f"{r['name']} ({r['symbol']}) - {r['exchange']}": r for r in search_results}
        selected_option = st.selectbox("Select Company:", list(options.keys()))
        if selected_option:
            match = options[selected_option]
            resolved_ticker = match["symbol"]
            selected_company_name = match["name"]

# Set the resolved ticker into session state
if resolved_ticker:
    st.session_state["selected_ticker"] = resolved_ticker
    st.session_state["company_name"] = selected_company_name

# Data Pipeline Execution and Dashboard Display
if "selected_ticker" in st.session_state:
    ticker = st.session_state["selected_ticker"]
    company_name = st.session_state["company_name"]
    
    st.markdown("---")
    
    with st.spinner(f"Running pipeline for {ticker}..."):
        # 1. Company Profile Data
        profile_data = data_fetcher.get_stock_data(ticker)
        
        # 2. Technical Indicators
        technical_data = technical_analyst.calculate_technical_indicators(ticker)
        
        # 3. News Collection
        news_data = news_fetcher.get_company_news(ticker, limit=5)
        
        # 4. Fetch 1-year Historical Prices for visual chart
        try:
            hist_df = yf.Ticker(ticker).history(period="1y")
        except Exception as e:
            logger.error("Failed to fetch price history for %s: %s", ticker, str(e))
            hist_df = pd.DataFrame()

    # Check for pipeline profile fetch errors
    if profile_data and "error" in profile_data:
        st.error(f"Error executing pipeline for ticker '{ticker}': {profile_data['error']}")
    else:
        # Layout: Sidebar info & main container tabs
        
        # Sidebar with Core Metrics
        with st.sidebar:
            st.markdown(f"### {company_name}")
            st.markdown(f"**Ticker**: `{ticker}`")
            
            st.markdown('<div class="sidebar-info">', unsafe_allow_html=True)
            st.markdown(f"**Sector**: {profile_data.get('sector', 'N/A')}")
            st.markdown(f"**Industry**: {profile_data.get('industry', 'N/A')}")
            st.markdown(f"**Currency**: {profile_data.get('currency', 'USD')}")
            st.markdown(f"**Website**: [Link]({profile_data.get('website', '#')})")
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Key metrics summary
            st.markdown("#### Key Metrics")
            cap_val = format_currency_number(profile_data.get("market_cap"), profile_data.get("currency"))
            pe_val = profile_data.get("pe_ratio")
            pe_display = f"{pe_val:.2f}" if pe_val else "N/A"
            
            st.metric("Market Cap", cap_val)
            st.metric("P/E Ratio", pe_display)
            
            if technical_data and "current_price" in technical_data:
                price_display = format_currency_number(technical_data["current_price"], profile_data.get("currency"))
                st.metric("Current Price", price_display)

        # Main Area Tabs
        tab_overview, tab_technical, tab_news = st.tabs([
            "📁 Company Profile", 
            "📈 Technical Indicators", 
            "📰 Recent News"
        ])
        
        # Tab 1: Company Profile and Price Chart
        with tab_overview:
            st.markdown("### Business Summary")
            st.write(profile_data.get("business_summary"))
            
            st.markdown("### 1-Year Historical Price Trend")
            if not hist_df.empty:
                st.area_chart(hist_df["Close"], use_container_width=True)
            else:
                st.warning("Historical price chart unavailable for this ticker.")
                
        # Tab 2: Technical Indicators
        with tab_technical:
            if "error" in technical_data:
                st.error(technical_data["error"])
            else:
                # Headline Trend summary
                trend = technical_data.get("overall_trend", "Undetermined")
                if "Strongly Bullish" in trend or "Positive" in trend:
                    badge_class = "badge-bullish"
                elif "Strongly Bearish" in trend or "Cautious" in trend:
                    badge_class = "badge-bearish"
                else:
                    badge_class = "badge-neutral"
                    
                st.markdown(f"""
                <div style="margin-bottom: 2rem; padding: 1rem; border-radius: 12px; background-color: rgba(128,128,128,0.05); border: 1px solid rgba(128,128,128,0.2);">
                    <span style="font-size: 1.1rem; font-weight: 600; margin-right: 1rem;">Overall Market Trend:</span>
                    <span class="trend-badge {badge_class}">{trend}</span>
                </div>
                """, unsafe_allow_html=True)
                
                # Metric Cards Grid
                col1, col2 = st.columns(2)
                
                with col1:
                    # RSI Card
                    rsi_val = technical_data.get("rsi", "N/A")
                    rsi_sig = technical_data.get("rsi_signal", "N/A")
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">RSI (Relative Strength Index)</div>
                        <div class="metric-value">{rsi_val}</div>
                        <div class="metric-desc">{rsi_sig}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # SMA 50 Card
                    sma50_val = technical_data.get("sma50", "N/A")
                    sma50_sig = technical_data.get("price_vs_sma50", "N/A")
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">SMA 50 (Short-Term Average)</div>
                        <div class="metric-value">{format_currency_number(sma50_val, profile_data.get('currency'))}</div>
                        <div class="metric-desc">Price vs SMA 50: {sma50_sig}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                with col2:
                    # MACD Card
                    macd_val = technical_data.get("macd", "N/A")
                    macd_sig_desc = technical_data.get("macd_signal_desc", "N/A")
                    macd_line = f"MACD: {macd_val} | Signal: {technical_data.get('macd_signal', 'N/A')}"
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">MACD (Moving Average Convergence Divergence)</div>
                        <div class="metric-value">{macd_val}</div>
                        <div class="metric-desc"><strong>{macd_sig_desc}</strong><br><span style="color:#6B7280; font-size:0.8rem;">{macd_line}</span></div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # SMA 200 Card
                    sma200_val = technical_data.get("sma200", "N/A")
                    sma200_sig = technical_data.get("price_vs_sma200", "N/A")
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">SMA 200 (Long-Term Average)</div>
                        <div class="metric-value">{format_currency_number(sma200_val, profile_data.get('currency'))}</div>
                        <div class="metric-desc">Price vs SMA 200: {sma200_sig}</div>
                    </div>
                    """, unsafe_allow_html=True)

        # Tab 3: Recent News Feed
        with tab_news:
            st.markdown("### Latest News Articles")
            if not news_data:
                st.info("No recent news articles found for this company.")
            else:
                for article in news_data:
                    headline = article.get("headline", "No Title")
                    source = article.get("source", "Unknown Source")
                    pub_date = article.get("pub_date", "Unknown Date")
                    summary = article.get("summary", "")
                    url = article.get("url", "#")
                    
                    st.markdown(f"""
                    <div class="news-item">
                        <div class="news-meta">
                            <span>📅 {pub_date}</span>
                            <span>•</span>
                            <span>📰 {source}</span>
                        </div>
                        <div>
                            <a class="news-headline" href="{url}" target="_blank">{headline}</a>
                        </div>
                        <div class="news-summary">{summary}</div>
                    </div>
                    """, unsafe_allow_html=True)
else:
    # Default visual message when no ticker is searched
    st.info("Please enter a company name or ticker symbol above to run the pipeline.")
