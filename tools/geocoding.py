import requests
from langchain.tools import tool

from logger import setup_logging

logger = setup_logging()


@tool("geocode_city")
def geocode_city(city: str) -> str:
    """Resolve city name to coordinates using Open-Meteo Geocoding API."""
    logger.info("Tool selected: geocode_city | city=%s", city)
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city, "count": 1, "language": "en", "format": "json"}
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        logger.exception("Geocoding API error")
        return f"Geocoding API error: {exc}"

    results = data.get("results") or []
    if not results:
        return "No coordinates found for the provided city."

    item = results[0]
    name = item.get("name")
    country = item.get("country")
    latitude = item.get("latitude")
    longitude = item.get("longitude")
    return (
        f"City: {name}, {country}\n"
        f"coordinates: {latitude},{longitude}"
    )
