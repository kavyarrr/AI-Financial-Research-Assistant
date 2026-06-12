import sqlite3
import json
import os
import time
import logging

logger = logging.getLogger(__name__)

# Determine database path: write to /tmp directory on Vercel serverless environment
if os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
    DB_PATH = "/tmp/cache.db"
else:
    DB_PATH = "cache.db"

def init_db():
    """Ensure the SQLite cache table is initialized."""
    logger.info("Initializing SQLite cache database at: %s", DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stock_cache (
                ticker TEXT PRIMARY KEY,
                data TEXT,
                cached_at INTEGER
            )
        """)
        conn.commit()
    except Exception as e:
        logger.error("Failed to initialize SQLite cache table: %s", str(e))
    finally:
        conn.close()

def get_cached_stock(ticker: str, max_age_seconds: int = 86400) -> dict | None:
    """
    Retrieve cached stock data if it is present and younger than max_age_seconds.
    Defaults to 86400 seconds (24 hours).
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT data, cached_at FROM stock_cache WHERE ticker = ?", (ticker.upper(),))
        row = cursor.fetchone()
        if not row:
            return None
            
        data_str, cached_at = row
        now = int(time.time())
        age = now - cached_at
        
        if age > max_age_seconds:
            logger.info("Cache expired for ticker: %s (Age: %ds)", ticker, age)
            return None
            
        logger.info("Cache hit for ticker: %s (Age: %ds)", ticker, age)
        return json.loads(data_str)
    except Exception as e:
        logger.error("Failed to retrieve from SQLite cache for %s: %s", ticker, str(e))
        return None
    finally:
        conn.close()

def set_cached_stock(ticker: str, data: dict):
    """Save/update stock data in the SQLite cache."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        data_str = json.dumps(data)
        now = int(time.time())
        cursor.execute("""
            INSERT OR REPLACE INTO stock_cache (ticker, data, cached_at)
            VALUES (?, ?, ?)
        """, (ticker.upper(), data_str, now))
        conn.commit()
        logger.info("Cache updated for ticker: %s", ticker)
    except Exception as e:
        logger.error("Failed to write to SQLite cache for %s: %s", ticker, str(e))
    finally:
        conn.close()
