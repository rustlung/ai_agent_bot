import requests
from langchain.tools import tool

from logger import setup_logging

logger = setup_logging()


@tool("weather_by_coordinates")
def weather_by_coordinates(coords: str) -> str:
    """Get weather by 'latitude,longitude' using Open-Meteo Weather API."""
    logger.info("Tool selected: weather_by_coordinates | coords=%s", coords)
    try:
        latitude_str, longitude_str = [c.strip() for c in coords.split(",")]
        latitude = float(latitude_str)
        longitude = float(longitude_str)
    except ValueError:
        return "Invalid coordinates format. Use 'latitude,longitude'."

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,wind_speed_10m,relative_humidity_2m",
        "hourly": "temperature_2m,precipitation_probability",
        "forecast_days": 1,
        "timezone": "auto",
    }
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        logger.exception("Weather API error")
        return f"Weather API error: {exc}"

    current = data.get("current", {})
    current_time = current.get("time")
    temperature = current.get("temperature_2m")
    humidity = current.get("relative_humidity_2m")
    wind = current.get("wind_speed_10m")

    return (
        "Current weather:\n"
        f"- time: {current_time}\n"
        f"- temperature: {temperature} °C\n"
        f"- humidity: {humidity} %\n"
        f"- wind speed: {wind} km/h"
    )
