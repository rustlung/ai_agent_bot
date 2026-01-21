import requests
from langchain.tools import tool

from logger import setup_logging

logger = setup_logging()


@tool("crypto_price")
def crypto_price(query: str) -> str:
    """Get crypto price. Input: 'coin_ids,vs_currency' (e.g. 'bitcoin,usd')."""
    logger.info("Tool selected: crypto_price | query=%s", query)
    parts = [p.strip() for p in query.split(",") if p.strip()]
    if len(parts) == 1:
        coin_ids = parts[0]
        vs_currency = "usd"
    else:
        coin_ids = ",".join(parts[:-1])
        vs_currency = parts[-1]

    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": coin_ids, "vs_currencies": vs_currency}
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        logger.exception("Crypto API error")
        return f"Crypto API error: {exc}"

    if not data:
        return "No crypto data found."

    lines = []
    for coin, prices in data.items():
        value = prices.get(vs_currency)
        lines.append(f"{coin}: {value} {vs_currency.upper()}")
    return "\n".join(lines)
