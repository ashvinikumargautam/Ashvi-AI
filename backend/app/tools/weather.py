import os

import httpx


async def run(city: str) -> str:
    city = (city or "").strip()
    if not city:
        return "Please provide a city name to check the weather."

    key = os.getenv("WEATHER_API_KEY")
    if not key:
        return "Weather tool is not configured (missing WEATHER_API_KEY)."

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": key, "units": "metric"},
            )
    except httpx.HTTPError as error:
        return f"Unable to reach weather service right now: {error}"

    if r.status_code == 404:
        return f"City not found: {city}"
    if r.status_code != 200:
        return f"Weather lookup failed for {city} (HTTP {r.status_code})."

    try:
        data = r.json()
        description = data["weather"][0]["description"]
        temp = data["main"]["temp"]
        return f"{city}: {description}, {temp}°C"
    except (ValueError, KeyError, IndexError, TypeError):
        return f"Received an unexpected weather response for {city}."
