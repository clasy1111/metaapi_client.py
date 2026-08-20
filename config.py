"""
Configuration for the SMC + APA Telegram signal bot.
All secrets are read from environment variables — never hardcode keys here.
"""
import os

# --- API keys (set these as environment variables on your host) ---
TWELVEDATA_API_KEY = os.environ["TWELVEDATA_API_KEY"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]  # your personal chat or channel ID

# --- MetaApi (cloud MT5 bridge) — used to execute trades on confirm ---
METAAPI_TOKEN = os.environ["METAAPI_TOKEN"]
METAAPI_ACCOUNT_ID = os.environ["METAAPI_ACCOUNT_ID"]
TRADE_VOLUME = float(os.environ.get("TRADE_VOLUME", "0.01"))  # lot size per trade

# Maps this bot's symbols to your MT5 broker's exact symbol names.
# Check your MT5 "Market Watch" for the exact spelling/suffix your broker uses
# (e.g. some brokers use "XAUUSD.m" or "GBPUSDpro") and adjust these if needed.
MT5_SYMBOL_MAP = {
    "XAU/USD": "XAUUSD",
    "BTC/USD": "BTCUSD",
    "GBP/USD": "GBPUSD",
}

# --- Markets to watch (TwelveData symbol format) ---
SYMBOLS = {
    "XAU/USD": "Gold",
    "BTC/USD": "Bitcoin",
    "GBP/USD": "Cable",
}

# --- Timeframes used for the top-down structure check ---
HTF_INTERVAL = "4h"     # higher timeframe bias / MSB context
LTF_INTERVAL = "15min"  # entry timeframe for order block / trigger detection

# --- How often the bot scans for signals (seconds) ---
SCAN_INTERVAL_SECONDS = 15 * 60  # every 15 minutes

# --- Minimum confidence (0-100) required to send a signal to Telegram ---
# Raise this to reduce signal frequency / filter out weaker setups.
# Lower it if you feel like you're missing valid opportunities.
MIN_CONFIDENCE = 65

# --- APA session windows, in UTC hours (adjust to taste) ---
# Asia, Pre-London (London open ramp-up), America (NY session)
APA_SESSIONS_UTC = {
    "Asia": (0, 7),
    "Pre-London": (7, 9),
    "London": (9, 13),
    "America": (13, 20),
}

# --- Swing detection sensitivity for MSB / order block logic ---
SWING_LOOKBACK = 5   # candles on each side to confirm a swing high/low
MIN_CANDLES = 100     # how many candles to pull per request
