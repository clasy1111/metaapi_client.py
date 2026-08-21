"""
Executes trades on your MT5 account via MetaApi's cloud bridge — no local
terminal or VPS required. Runs the async SDK synchronously so it can be
called from the rest of this bot's plain-function code.
"""
import asyncio
from metaapi_cloud_sdk import MetaApi
import config


def _parse_price(value):
    """Signals may give a range like '4478.48-4499.17' for entry_zone; SL/TP
    are usually single numbers. This pulls the first number out either way."""
    if value is None:
        return None
    text = str(value).replace(",", "")
    first = text.split("-")[0].strip()
    try:
        return float(first)
    except ValueError:
        return None


async def _place_order_async(mt5_symbol, direction, volume, stop_loss, take_profit):
    api = MetaApi(config.METAAPI_TOKEN)
    account = await api.metatrader_account_api.get_account(config.METAAPI_ACCOUNT_ID)

    await account.wait_connected()
    connection = account.get_rpc_connection()
    await connection.connect()
    await connection.wait_synchronized()

    if direction == "long":
        result = await connection.create_market_buy_order(
            mt5_symbol, volume, stop_loss, take_profit
        )
    else:
        result = await connection.create_market_sell_order(
            mt5_symbol, volume, stop_loss, take_profit
        )
    return result


def execute_signal(symbol: str, signal: dict):
    """
    Takes a bot symbol (e.g. 'XAU/USD') and a signal dict (direction,
    entry_zone, stop_loss, take_profit) and places the trade on MT5.
    Returns (success: bool, message: str).
    """
    mt5_symbol = config.MT5_SYMBOL_MAP.get(symbol)
    if not mt5_symbol:
        return False, f"No MT5 symbol mapping for {symbol} — check config.MT5_SYMBOL_MAP"

    direction = signal.get("direction")
    if direction not in ("long", "short"):
        return False, f"Invalid direction: {direction}"

    stop_loss = _parse_price(signal.get("stop_loss"))
    take_profit = _parse_price(signal.get("take_profit"))

    try:
        result = asyncio.run(_place_order_async(
            mt5_symbol, direction, config.TRADE_VOLUME, stop_loss, take_profit
        ))
        order_id = result.get("orderId") or result.get("order") or "unknown"
        return True, f"Order placed on {mt5_symbol} ({direction}), order id: {order_id}"
    except Exception as e:
        return False, f"Trade execution failed: {e}"
