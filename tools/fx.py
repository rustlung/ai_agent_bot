import requests
from langchain.tools import tool

from logger import setup_logging

logger = setup_logging()


@tool("fx_rate")
def fx_rate(query: str) -> str:
    """Get FX rate. Input: 'base,symbols' (e.g. 'USD,EUR,GBP')."""
    logger.info("Tool selected: fx_rate | query=%s", query)
    parts = [p.strip().upper() for p in query.split(",") if p.strip()]
    if len(parts) < 2:
        return "Provide 'base,symbols' (e.g. 'USD,EUR,GBP')."
    base = parts[0]
    symbols = ",".join(parts[1:])

    url = f"https://open.er-api.com/v6/latest/{base}"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        logger.exception("FX API error")
        return f"FX API error: {exc}"

    if data.get("result") != "success":
        return "FX API error: service returned an error."

    rates = data.get("rates") or {}
    if not rates:
        return "No FX rates found."
    symbols_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    filtered = {s: rates.get(s) for s in symbols_list}
    filtered = {s: r for s, r in filtered.items() if r is not None}
    if not filtered:
        return "No FX rates found."
    lines = [f"{base} -> {symbol}: {rate}" for symbol, rate in filtered.items()]
    return "\n".join(lines)
