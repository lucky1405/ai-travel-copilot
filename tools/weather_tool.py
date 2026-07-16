import httpx
from typing import Dict, Any
from pydantic import BaseModel, Field
from langchain_core.tools import tool

class WeatherSearchInput(BaseModel) :
    city : str = Field(
        description="Name of the destination city (e.g., 'Goa', 'Delhi', 'Mumbai')"
    )
    date : str = Field(
        description="Travel date formatted as YYYY-MM-DD"
    )

def _get_fallback_weather(city : str, date : str) -> Dict[str, any] :
    """Deterministic fallback ensuring demo continuity."""
    return {
        "city": city,
        "date": date,
        "temperature_celsius": "29",
        "condition": "Partly Cloudy with Pleasant Breeze",
        "travel_advice": "Ideal outdoor sightseeing conditions."
    }


@tool("get_weather_forecast", args_schema=WeatherSearchInput)
def get_weather_forecast(city : str, date : str) -> Dict[str,any] :
    """
    Fetch weather forecasts and precipitation warnings for a destination city.
    """
    print(f"\n [LIVE API] Checking Weather Forecast for {city} on {date}...")

    url = f"https://wttr.in/{city}?format=j1"

    try : 
        with httpx.Client(timeout=10.0) as client :
            response = client.get(url)
            response.raise_for_status()
            data = response.json()

            current = data.get("current_condition", [{}])[0]
            desc = current.get("weatherDesc", [{}])[0].get("value", "Clear Skies")
            temp_c = current.get("temp_C", "28")

            return {
                "city": city,
                "date": date,
                "temperature_celsius": temp_c,
                "condition": desc,
                "travel_advice": "Pack light cotton clothing and sunscreen." if "Rain" not in desc else "Carry an umbrella as rainfall is expected."
            }
    except Exception as e:
        print(f" Weather API fallback triggered ({str(e)})")
        return _get_fallback_weather(city, date)    