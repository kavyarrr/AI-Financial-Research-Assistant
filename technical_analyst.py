import logging
import yfinance as yf
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD, SMAIndicator

logger = logging.getLogger(__name__)

def calculate_technical_indicators(ticker: str) -> dict:
    """
    Fetch 1-year historical daily price data and calculate:
    - RSI (14)
    - MACD (12, 26, 9)
    - SMA 50
    - SMA 200
    
    Returns a dictionary with the latest calculated values and simple indicators signals.
    """
    logger.info("Fetching historical price data for '%s' to calculate technicals...", ticker)
    try:
        stock = yf.Ticker(ticker)
        # Fetch 1 year of daily history to ensure we have enough data for SMA 200
        df = stock.history(period="1y")
        
        if df.empty or len(df) < 15:
            logger.warning("Not enough historical price data fetched for ticker '%s'", ticker)
            return {"error": "Insufficient historical price data."}
            
        # Ensure data is sorted by date ascending
        df = df.sort_index()
        
        close_series = df["Close"]
        
        # 1. Calculate RSI
        rsi_ind = RSIIndicator(close=close_series, window=14)
        df["rsi"] = rsi_ind.rsi()
        
        # 2. Calculate MACD
        macd_ind = MACD(close=close_series, window_fast=12, window_slow=26, window_sign=9)
        df["macd"] = macd_ind.macd()
        df["macd_signal"] = macd_ind.macd_signal()
        df["macd_diff"] = macd_ind.macd_diff()
        
        # 3. Calculate SMA 50
        sma50_ind = SMAIndicator(close=close_series, window=50)
        df["sma50"] = sma50_ind.sma_indicator()
        
        # 4. Calculate SMA 200
        sma200_ind = SMAIndicator(close=close_series, window=200)
        df["sma200"] = sma200_ind.sma_indicator()
        
        # Drop rows with NaN to verify if we have any valid calculations
        # SMA 200 will be NaN for the first 199 rows. We look at the very latest row.
        latest_idx = df.index[-1]
        latest_row = df.loc[latest_idx]
        
        current_price = float(latest_row["Close"])
        rsi_val = latest_row["rsi"]
        macd_val = latest_row["macd"]
        macd_sig_val = latest_row["macd_signal"]
        macd_diff_val = latest_row["macd_diff"]
        sma50_val = latest_row["sma50"]
        sma200_val = latest_row["sma200"]
        
        # Format signals
        # RSI Signal
        if pd.isna(rsi_val):
            rsi_sig = "N/A"
        elif rsi_val >= 70:
            rsi_sig = "Overbought (RSI above 70, suggesting price might fall soon)"
        elif rsi_val <= 30:
            rsi_sig = "Oversold (RSI below 30, suggesting price might rise soon)"
        else:
            rsi_sig = "Neutral (RSI in healthy middle range between 30 and 70)"
            
        # Price vs SMA 50
        if pd.isna(sma50_val):
            p_vs_sma50 = "N/A"
        elif current_price > sma50_val:
            p_vs_sma50 = "Above (suggesting positive short-term momentum)"
        else:
            p_vs_sma50 = "Below (suggesting cautious short-term momentum)"
            
        # Price vs SMA 200
        if pd.isna(sma200_val):
            p_vs_sma200 = "N/A"
        elif current_price > sma200_val:
            p_vs_sma200 = "Above (suggesting positive long-term momentum)"
        else:
            p_vs_sma200 = "Below (suggesting cautious long-term momentum)"
            
        # MACD Signal
        if pd.isna(macd_val) or pd.isna(macd_sig_val):
            macd_sig_desc = "N/A"
        elif macd_val > macd_sig_val:
            macd_sig_desc = "Bullish Crossover (MACD line is above signal line, showing upward momentum)"
        else:
            macd_sig_desc = "Bearish Crossover (MACD line is below signal line, showing downward momentum)"
            
        # Overall Trend
        if pd.isna(sma50_val) or pd.isna(sma200_val):
            overall_trend = "Undetermined (insufficient price history for long-term average)"
        elif current_price > sma50_val and current_price > sma200_val:
            overall_trend = "Strongly Bullish (Price is above both short-term and long-term averages)"
        elif current_price < sma50_val and current_price < sma200_val:
            overall_trend = "Strongly Bearish (Price is below both short-term and long-term averages)"
        elif current_price > sma200_val and current_price < sma50_val:
            overall_trend = "Mixed/Weakening (Price is above long-term average but dropping below short-term average)"
        else:
            overall_trend = "Mixed/Recovering (Price is below long-term average but rising above short-term average)"
            
        result = {
            "current_price": round(current_price, 2),
            "rsi": round(rsi_val, 2) if not pd.isna(rsi_val) else "N/A",
            "rsi_signal": rsi_sig,
            "macd": round(macd_val, 4) if not pd.isna(macd_val) else "N/A",
            "macd_signal": round(macd_sig_val, 4) if not pd.isna(macd_sig_val) else "N/A",
            "macd_diff": round(macd_diff_val, 4) if not pd.isna(macd_diff_val) else "N/A",
            "macd_signal_desc": macd_sig_desc,
            "sma50": round(sma50_val, 2) if not pd.isna(sma50_val) else "N/A",
            "price_vs_sma50": p_vs_sma50,
            "sma200": round(sma200_val, 2) if not pd.isna(sma200_val) else "N/A",
            "price_vs_sma200": p_vs_sma200,
            "overall_trend": overall_trend
        }
        
        logger.info("Successfully calculated technicals for '%s'. Result: %s", ticker, str(result))
        return result
        
    except Exception as e:
        logger.error("Error calculating technical indicators for '%s': %s", ticker, str(e), exc_info=True)
        return {"error": f"Failed to calculate technical indicators: {str(e)}"}
