import os

import httpx


async def run(city: str) -> str:
    key = os.getenv("WEATHER_API_KEY")
    async with httpx.AsyncClient() as client:
        r = await client.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": key, "units": "metric"},
        )
    data = r.json()
    return f"{city}: {data['weather'][0]['description']}, {data['main']['temp']}°C"
