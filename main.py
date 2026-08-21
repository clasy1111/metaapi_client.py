"""
Entry point. Runs two things at once:
1. The scan loop — checks XAU/USD, BTC/USD, GBP/USD every SCAN_INTERVAL_SECONDS
   and sends any qualifying signal to Telegram with Confirm/Reject buttons.
2. The Telegram listener — watches for button taps and executes the trade via
   MetaApi when you tap Confirm.

Run with:  python main.py
Stop with: Ctrl+C (or your host's process manager)
"""
import time
import threading
import traceback
import uuid

import config
from data_feed import fetch_candles
from smc_engine import analyze
from apa_session import current_session, session_note
from ai_analyst import get_signal
from telegram_bot import (
    send_signal_with_buttons, edit_message, answer_callback_query, get_updates,
)
from metaapi_client import execute_signal

# In-memory store of signals awaiting a Confirm/Reject tap.
# trade_id -> {"symbol": str, "signal": dict, "message_id": int, "label": str}
PENDING_TRADES = {}


def scan_symbol(symbol: str, label: str):
    htf_candles = fetch_candles(symbol, config.HTF_INTERVAL)
    ltf_candles = fetch_candles(symbol, config.LTF_INTERVAL)

    htf_snapshot = analyze(htf_candles)
    ltf_snapshot = analyze(ltf_candles)

    session = current_session()
    note = session_note(session)

    signal = get_signal(symbol, htf_snapshot, ltf_snapshot, session, note)

    if signal.get("direction") not in ("long", "short"):
        print(f"[SKIP] {label}: no qualifying signal this scan")
        return

    if signal.get("confidence", 0) < config.MIN_CONFIDENCE:
        print(f"[SKIP] {label}: confidence {signal.get('confidence', 0)}% below threshold ({config.MIN_CONFIDENCE}%)")
        return

    from telegram_bot import format_signal
    text = format_signal(label, session, signal)
    if not text:
        return

    trade_id = uuid.uuid4().hex[:8]
    text_with_prompt = text + "\n\nConfirm to execute on your MT5 account, or Reject to skip."
    message_id = send_signal_with_buttons(text_with_prompt, trade_id)

    PENDING_TRADES[trade_id] = {
        "symbol": symbol,
        "signal": signal,
        "message_id": message_id,
        "label": label,
    }
    print(f"[SENT] {label}: {signal['direction']} ({signal['confidence']}%) — awaiting confirmation ({trade_id})")


def run_once():
    for symbol, label in config.SYMBOLS.items():
        try:
            scan_symbol(symbol, label)
        except Exception as e:
            print(f"[ERROR] {label}: {e}")
            traceback.print_exc()


def scan_loop():
    print("Signal bot started. Watching:", list(config.SYMBOLS.keys()))
    while True:
        run_once()
        time.sleep(config.SCAN_INTERVAL_SECONDS)


def handle_callback(callback_query):
    data = callback_query.get("data", "")
    callback_id = callback_query["id"]

    if ":" not in data:
        answer_callback_query(callback_id, "Unrecognized action.")
        return

    action, trade_id = data.split(":", 1)
    trade = PENDING_TRADES.pop(trade_id, None)

    if not trade:
        answer_callback_query(callback_id, "This signal has expired or was already handled.")
        return

    if action == "reject":
        answer_callback_query(callback_id, "Rejected.")
        edit_message(trade["message_id"], f"❌ *{trade['label']} — Rejected*\n(no trade placed)")
        print(f"[REJECTED] {trade['label']} ({trade_id})")
        return

    if action == "confirm":
        answer_callback_query(callback_id, "Placing trade...")
        success, message = execute_signal(trade["symbol"], trade["signal"])
        status_emoji = "✅" if success else "⚠️"
        edit_message(trade["message_id"], f"{status_emoji} *{trade['label']} — {'Executed' if success else 'Failed'}*\n{message}")
        print(f"[{'EXECUTED' if success else 'EXEC FAILED'}] {trade['label']} ({trade_id}): {message}")


def telegram_listener_loop():
    offset = None
    while True:
        try:
            updates = get_updates(offset=offset)
            for update in updates:
                offset = update["update_id"] + 1
                if "callback_query" in update:
                    handle_callback(update["callback_query"])
        except Exception as e:
            print(f"[LISTENER ERROR] {e}")
            traceback.print_exc()
            time.sleep(5)


def main():
    listener_thread = threading.Thread(target=telegram_listener_loop, daemon=True)
    listener_thread.start()
    scan_loop()


if __name__ == "__main__":
    main()
