import logging
from dotenv import load_dotenv

# Load environment variables at the very beginning to ensure they are available
# for LiteLLM callbacks and all module imports.
load_dotenv()

import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import existing modules
import company_search
import data_fetcher
import technical_analyst
import news_fetcher
import chatbot_agent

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
    
    /* AI Relevance explanation box */
    .relevance-box {
        background-color: rgba(59, 130, 246, 0.05);
        border-left: 3px solid #3B82F6;
        padding: 0.6rem 1rem;
        border-radius: 4px;
        margin-top: 0.75rem;
        font-size: 0.85rem;
        color: #1E40AF;
        line-height: 1.4;
    }

    /* Q&A health card styling */
    .qa-card {
        background-color: #F9FAFB;
        border: 1px solid #E5E7EB;
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1.25rem;
    }
    .qa-question {
        margin-top: 0; 
        color: #2563EB;
        font-size: 1.15rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    .qa-answer {
        font-size: 1rem;
        margin-bottom: 0;
        color: #374151;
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
        .relevance-box {
            background-color: rgba(96, 165, 250, 0.1);
            color: #93C5FD;
            border-color: #60A5FA;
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
        .qa-card {
            background-color: #1F2937;
            border-color: #374151;
        }
        .qa-question {
            color: #60A5FA;
        }
        .qa-answer {
            color: #E5E7EB;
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
    <div class="subtitle-text">A robust, AI-powered financial data pipeline & dashboard</div>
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
        
        # 3. News Collection (Using AI News Agent with company_name context)
        news_data = news_fetcher.get_company_news(ticker, limit=5, company_name=profile_data.get('company_name'))
        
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
        tab_overview, tab_report_card, tab_news, tab_chat = st.tabs([
            "📁 Company Profile", 
            "📋 Stock Health Report Card", 
            "📰 Recent News",
            "💬 AI Chat Assistant"
        ])
        
        # Tab 1: Company Profile and Layman Area Price Chart
        with tab_overview:
            st.markdown("### Company Overview")
            st.markdown(profile_data.get("simplified_summary"))
            
            st.markdown("---")
            with st.expander("📖 View Raw Corporate Description (Reference)"):
                st.write(profile_data.get("business_summary"))
            
            st.markdown("### Simple Price Trend (1-Year)")
            if not hist_df.empty:
                hist_df = hist_df.sort_index()
                
                fig = go.Figure()
                
                # Area Chart (Clean Line with Gradient Fill)
                fig.add_trace(go.Scatter(
                    x=hist_df.index,
                    y=hist_df['Close'],
                    mode='lines',
                    line=dict(color='#2563EB', width=2.5),
                    fill='tozeroy',
                    fillcolor='rgba(37, 99, 235, 0.1)',
                    name='Closing Price'
                ))
                
                # Customize layout
                fig.update_layout(
                    xaxis_title="Date",
                    yaxis_title=f"Price ({profile_data.get('currency', 'USD')})",
                    height=450,
                    margin=dict(t=20, b=20, l=20, r=20),
                    hovermode='x unified',
                    showlegend=False
                )
                
                st.plotly_chart(fig, width="stretch")
            else:
                st.warning("Historical price chart unavailable for this ticker.")
                
        # Tab 2: Stock Health Report Card (Beginner Q&A)
        with tab_report_card:
            if "error" in technical_data:
                st.error(technical_data["error"])
            else:
                st.markdown("### 📋 Stock Health Report Card")
                st.markdown("We translate complex financial and technical measurements into simple questions and answers.")

                # --- TECHNICAL MOMENTUM CHECKS ---
                # Question 1: Is the price rising or falling?
                trend_val = technical_data.get("overall_trend", "")
                if "Strongly Bullish" in trend_val or "Positive" in trend_val or "Recovering" in trend_val:
                    q1_answer = "📈 **Rising.** The stock price has been trending upward over the past several months, showing strong market confidence and positive momentum."
                elif "Strongly Bearish" in trend_val or "Cautious" in trend_val or "Weakening" in trend_val:
                    q1_answer = "📉 **Falling.** The stock price is currently in a downward trend. Selloffs have been outpacing buys recently."
                else:
                    q1_answer = "⚖️ **Stable / Sideways.** The stock price is holding steady in a flat consolidation range without a strong upward or downward direction."

                # Question 2: Is the stock cheap ("On Sale") or expensive right now?
                rsi = technical_data.get("rsi")
                try:
                    rsi_float = float(rsi)
                except Exception:
                    rsi_float = 50.0

                if rsi_float <= 35:
                    q2_answer = "🛒 **On Sale (Cheap).** The stock has been heavily sold recently. Historically, this means the price is temporarily beaten down and could represent a good value purchase."
                elif rsi_float >= 65:
                    q2_answer = "🏷️ **Expensive / High Risk.** Investors have been buying the stock rapidly, pushing prices up fast. Buying right now carries a higher risk because it is trading at a premium."
                else:
                    q2_answer = "⚖️ **Fair Price.** The stock is trading at a normal price level. Buyer interest and selling activity are balanced."

                # Question 3: Is the company performing better than its long-term average?
                sma200_sig = technical_data.get("price_vs_sma200", "")
                if "Above" in sma200_sig:
                    q3_answer = "⭐ **Yes, Above Average.** The price is trading higher than its 200-day long-term average, showing healthy, sustained long-term growth and investor support."
                else:
                    q3_answer = "⚠️ **No, Below Average.** The stock is trading lower than its 200-day average. This is historically a sign of weakness and warns that a recovery may take time."

                # Question 4: What is the general sentiment of recent news?
                pos_words = ['buy', 'bull', 'grow', 'rise', 'soar', 'beat', 'up', 'gain', 'positive', 'rally', 'breakout', 'strong', 'upgrade']
                neg_words = ['sell', 'bear', 'drop', 'fall', 'decline', 'down', 'loss', 'negative', 'lawsuit', 'risk', 'warn', 'weak', 'downgrade']
                pos_count = 0
                neg_count = 0
                
                for article in news_data:
                    headline_lower = article.get("headline", "").lower()
                    summary_lower = article.get("summary", "").lower()
                    for pw in pos_words:
                        if pw in headline_lower or pw in summary_lower:
                            pos_count += 1
                    for nw in neg_words:
                        if nw in headline_lower or nw in summary_lower:
                            neg_count += 1

                if pos_count > neg_count + 1:
                    q4_answer = "📰 **Mostly Positive.** Recent news articles are optimistic, highlighting growth, upgrades, or strong performance, helping drive buying confidence."
                elif neg_count > pos_count + 1:
                    q4_answer = "📰 **Mostly Negative.** Recent headlines highlight worries, downgrades, or challenges, which may weigh down investor interest."
                else:
                    q4_answer = "📰 **Neutral / Mixed.** Recent news is a balanced mix of growth updates and caution, without a clear consensus."

                # --- FUNDAMENTAL BUSINESS HEALTH CHECKS ---
                # Question 5: Is the company stable and safe from debt?
                cash = profile_data.get("total_cash")
                debt = profile_data.get("total_debt")
                currency_symbol = profile_data.get("currency", "USD")
                
                if cash is None or debt is None:
                    q5_answer = "🟡 **Information Unavailable.** The company's exact cash and debt figures are not reported in standard formats on record (common for certain banks and international entities)."
                else:
                    cash_display = format_currency_number(cash, currency_symbol)
                    debt_display = format_currency_number(debt, currency_symbol)
                    if cash > debt:
                        q5_answer = f"🟢 **Financially Stable.** The company has more cash ({cash_display}) than total debt ({debt_display}). This means they have a strong safety net and are highly unlikely to face bankruptcy or cash shortages."
                    elif cash * 2 > debt:
                        q5_answer = f"🟡 **Moderate Debt.** The company's debt ({debt_display}) exceeds its immediate cash reserves ({cash_display}). However, they hold a reasonable amount of cash relative to their size. This is normal for growing companies but worth watching."
                    else:
                        q5_answer = f"🔴 **High Debt Risk.** The company's debt ({debt_display}) is more than double its current cash reserves ({cash_display}). This represents a higher risk because they are relying heavily on borrowed money to operate."

                # Question 6: Is the business growing and making more money?
                rev_growth = profile_data.get("revenue_growth")
                if rev_growth is None:
                    q6_answer = "🟡 **No Recent Growth Record.** Quarterly revenue growth stats are not currently available for this stock."
                else:
                    try:
                        growth_pct = float(rev_growth) * 100
                        if growth_pct > 15:
                            q6_answer = f"🟢 **Rapidly Growing.** The company's quarterly revenue grew by **{growth_pct:.1f}%** compared to the same period last year. This is a strong sign of product demand and business expansion."
                        elif growth_pct > 0:
                            q6_answer = f"🟢 **Steady Growth.** The company is expanding at a steady rate of **{growth_pct:.1f}%** revenue growth year-over-year. This shows positive, stable business momentum."
                        elif growth_pct > -10:
                            q6_answer = f"🟡 **Slight Decline.** Revenues shrank by **{abs(growth_pct):.1f}%** compared to last year. The company is facing minor headwind or sales slowdown."
                        else:
                            q6_answer = f"🔴 **Shrinking Revenues.** Revenues declined significantly by **{abs(growth_pct):.1f}%** compared to last year. This is a warning sign that they are losing customers or market share."
                    except Exception:
                        q6_answer = f"🟡 **Growth rate of {rev_growth} reported.** The exact trend cannot be verified."

                # Question 7: Are the company's own leaders buying the stock?
                insider_sent = profile_data.get("insider_sentiment", "No recent data")
                if insider_sent == "Net Buying":
                    q7_answer = "🟢 **High Confidence.** The company's own executives and board members have been buying more shares than they are selling recently. This shows they believe the stock is undervalued and headed up."
                elif insider_sent == "Net Selling":
                    q7_answer = "🔴 **Insiders Selling.** Company executives have been selling their shares on net. While insiders sell for many reasons (like personal taxes or buying assets), consistent selling can sometimes suggest they feel growth is slowing."
                elif insider_sent == "Neutral / Mixed":
                    q7_answer = "⚖️ **Neutral / Mixed.** Insider transactions are balanced with a mix of buying and selling, showing no strong directional consensus among corporate leaders."
                else:
                    q7_answer = "🟡 **No Recent Transactions.** No significant insider trades have been filed or recorded for this company in the last few months."

                # Question 8: What do professional stock analysts recommend?
                rec_key = str(profile_data.get("recommendation", "N/A")).lower().replace("_", " ")
                if "strong buy" in rec_key or "buy" in rec_key:
                    q8_answer = f"🟢 **Recommend Buying.** Wall Street consensus rating is **'{rec_key.upper()}'**. Most professional financial analysts covering this stock believe it has strong growth potential and is a good purchase."
                elif "hold" in rec_key:
                    q8_answer = f"⚖️ **Recommend Holding.** Analyst consensus is **'HOLD'**. Experts suggest holding onto the stock if you already own it, but waiting for a better price or more updates before buying new shares."
                elif "sell" in rec_key or "underperform" in rec_key:
                    q8_answer = f"🔴 **Recommend Caution / Sell.** Analyst consensus is **'{rec_key.upper()}'**. Experts are warning that the stock is overpriced or facing challenges, suggesting investors should sell or avoid buying."
                else:
                    q8_answer = "🟡 **No Analyst Consensus.** There are not enough professional analyst recommendations currently published for this stock to form a clear rating consensus."

                # Render Q&A cards in two distinct sections
                st.markdown("#### 📈 Part 1: Price & Technical Momentum Checks")
                st.markdown(f"""
                <div class="qa-card">
                    <div class="qa-question">1. Is the stock price rising or falling?</div>
                    <div class="qa-answer">{q1_answer}</div>
                </div>
                
                <div class="qa-card">
                    <div class="qa-question">2. Is it a good time to buy, or is the stock expensive right now?</div>
                    <div class="qa-answer">{q2_answer}</div>
                </div>
                
                <div class="qa-card">
                    <div class="qa-question">3. Is the company performing better than its long-term average?</div>
                    <div class="qa-answer">{q3_answer}</div>
                </div>
                
                <div class="qa-card">
                    <div class="qa-question">4. What is the tone of recent news about the company?</div>
                    <div class="qa-answer">{q4_answer}</div>
                </div>
                """, unsafe_allow_html=True)

                st.markdown("#### 🏢 Part 2: Fundamental Business Health Checks")
                st.markdown(f"""
                <div class="qa-card">
                    <div class="qa-question">5. Is the company stable and safe from debt?</div>
                    <div class="qa-answer">{q5_answer}</div>
                </div>
                
                <div class="qa-card">
                    <div class="qa-question">6. Is the business growing and making more money?</div>
                    <div class="qa-answer">{q6_answer}</div>
                </div>
                
                <div class="qa-card">
                    <div class="qa-question">7. Are the company's own leaders buying the stock?</div>
                    <div class="qa-answer">{q7_answer}</div>
                </div>
                
                <div class="qa-card">
                    <div class="qa-question">8. What do professional stock analysts recommend?</div>
                    <div class="qa-answer">{q8_answer}</div>
                </div>
                """, unsafe_allow_html=True)

                # Toggle / Expander for advanced users showing the mathematical values as proof
                st.markdown("---")
                with st.expander("📊 Show Technical Proof (Advanced Indicators for Verification)"):
                    st.write("Below are the exact mathematical measurements computed by our system to verify the report card above:")
                    
                    col_proof1, col_proof2 = st.columns(2)
                    with col_proof1:
                        st.metric("Relative Strength Index (RSI 14)", f"{technical_data.get('rsi')}", 
                                  help="Values below 30 are 'Oversold/Cheap', values above 70 are 'Overbought/Expensive'.")
                        st.metric("50-Day Simple Moving Average (SMA 50)", 
                                  format_currency_number(technical_data.get('sma50'), profile_data.get('currency')),
                                  help="The average price over the last 50 days (Short-term average).")
                    with col_proof2:
                        macd_val = technical_data.get('macd')
                        macd_sig = technical_data.get('macd_signal')
                        st.metric("MACD / Signal Line Crossover", f"{macd_val} / {macd_sig}", 
                                  help="Shows crossover momentum. If MACD is higher than the signal, momentum is upward.")
                        st.metric("200-Day Simple Moving Average (SMA 200)", 
                                  format_currency_number(technical_data.get('sma200'), profile_data.get('currency')),
                                  help="The average price over the last 200 days (Long-term average).")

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
                    relevance_expl = article.get("relevance_explanation")
                    
                    relevance_html = ""
                    if relevance_expl:
                        relevance_html = f"""
                        <div class="relevance-box">
                            <strong>💡 Why this matters to {company_name} shareholders:</strong> {relevance_expl}
                        </div>
                        """
                    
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
                        {relevance_html}
                    </div>
                    """, unsafe_allow_html=True)
                    
        # Tab 4: AI Chat Assistant
        with tab_chat:
            st.markdown("### Chat with AI Stock Analyst")
            st.markdown("Ask deep questions about this stock's profile, technical indicators, or recent news.")
            
            # Setup/Clear session state chat history on ticker change
            if "chat_history" not in st.session_state:
                st.session_state["chat_history"] = []
                
            if "last_ticker" not in st.session_state or st.session_state["last_ticker"] != ticker:
                st.session_state["chat_history"] = []
                st.session_state["last_ticker"] = ticker
                
            # Render message logs
            for message in st.session_state["chat_history"]:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
                    
            # User chat inputs
            user_input = st.chat_input(f"Ask about {company_name} ({ticker})...")
            
            if user_input:
                # Add user message to state & show
                st.session_state["chat_history"].append({"role": "user", "content": user_input})
                with st.chat_message("user"):
                    st.markdown(user_input)
                    
                # Setup context data payload for LLM
                context_payload = {
                    "ticker": ticker,
                    "profile": profile_data,
                    "technicals": technical_data,
                    "news": news_data # This contains only the filtered/sorted news with AI explanations!
                }
                
                with st.spinner("AI Analyst is formulating response..."):
                    # Call LLM orchestrator
                    ai_response = chatbot_agent.generate_chatbot_response(
                        messages=st.session_state["chat_history"],
                        context_data=context_payload
                    )
                    
                # Add AI message to state & show
                st.session_state["chat_history"].append({"role": "assistant", "content": ai_response})
                with st.chat_message("assistant"):
                    st.markdown(ai_response)
                    
            # Layout reset controls
            if st.session_state["chat_history"]:
                st.markdown("---")
                if st.button("🧹 Clear Chat History", key="clear_chat_button"):
                    st.session_state["chat_history"] = []
                    st.rerun()
else:
    # Default visual message when no ticker is searched
    st.info("Please enter a company name or ticker symbol above to run the pipeline.")
