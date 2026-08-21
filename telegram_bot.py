"""
Telegram sender + poller — posts formatted signal messages with Confirm/Reject
buttons, and listens for button taps via long-polling (getUpdates).
"""
import requests
import config

BASE_URL = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"


def format_signal(label: str, session: str, signal: dict) -> str:
    direction = signal.get("direction", "none")
    if direction == "none":
        return None  # don't spam the channel with "no signal" messages

    emoji = "🟢" if direction == "long" else "🔴"
    trigger = signal.get("trigger_type", "")
    trigger_label = {"retest": "Break & Retest", "order_block": "Order Block"}.get(trigger, trigger)
    lines = [
        f"{emoji} *{label} — {direction.upper()}*",
        f"Trigger: {trigger_label}" if trigger_label else None,
        f"Session: {session}",
        f"Confidence: {signal.get('confidence', 0)}%",
    ]
    lines = [l for l in lines if l]
    if signal.get("entry_zone"):
        lines.append(f"Entry: {signal['entry_zone']}")
    if signal.get("stop_loss"):
        lines.append(f"SL: {signal['stop_loss']}")
    if signal.get("take_profit"):
        lines.append(f"TP: {signal['take_profit']}")
    if signal.get("reasoning"):
        lines.append(f"\n_{signal['reasoning']}_")
    return "\n".join(lines)


def send_message(text: str):
    resp = requests.post(f"{BASE_URL}/sendMessage", json={
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
    }, timeout=15)
    resp.raise_for_status()
    return resp.json()


def send_signal_with_buttons(text: str, trade_id: str):
    """Sends the signal with Confirm/Reject inline buttons. Returns the message_id."""
    keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Confirm", "callback_data": f"confirm:{trade_id}"},
            {"text": "❌ Reject", "callback_data": f"reject:{trade_id}"},
        ]]
    }
    resp = requests.post(f"{BASE_URL}/sendMessage", json={
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
        "reply_markup": keyboard,
    }, timeout=15)
    resp.raise_for_status()
    return resp.json()["result"]["message_id"]


def edit_message(message_id: int, text: str):
    """Replaces a sent message's text and removes its buttons (used after confirm/reject)."""
    resp = requests.post(f"{BASE_URL}/editMessageText", json={
        "chat_id": config.TELEGRAM_CHAT_ID,
        "message_id": message_id,
        "text": text,
        "parse_mode": "Markdown",
    }, timeout=15)
    resp.raise_for_status()
    return resp.json()


def answer_callback_query(callback_query_id: str, text: str = ""):
    """Dismisses the little loading spinner on the tapped button."""
    resp = requests.post(f"{BASE_URL}/answerCallbackQuery", json={
        "callback_query_id": callback_query_id,
        "text": text,
    }, timeout=15)
    resp.raise_for_status()
    return resp.json()


def get_updates(offset: int = None, timeout: int = 25):
    """Long-polls Telegram for new updates (button taps, messages)."""
    params = {"timeout": timeout}
    if offset is not None:
        params["offset"] = offset
    resp = requests.get(f"{BASE_URL}/getUpdates", params=params, timeout=timeout + 10)
    resp.raise_for_status()
    return resp.json().get("result", [])
