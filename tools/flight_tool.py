import os
import httpx
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from langchain_core.tools import tool

# First create a Pydantic Class
class FlightSearchInput(BaseModel):
    origin: str = Field(
        description="The 3-letter uppercase IATA airport code for departure (e.g., 'DEL')"
    )
    destination: str = Field(
        description="The 3-letter uppercase IATA airport code for arrival (e.g., 'GOI')"
    )
    date: str = Field(
        description="The travel date formatted exactly as YYYY-MM-DD"
    )


def _get_fallback_flights(origin: str, destination: str) -> List[Dict[str, Any]]:
    return [
        {"airline": "IndiGo (Live Fallback)", "flight_number": "6E-2022", "departure": "08:30 AM", "arrival": "11:15 AM", "duration": "2h 45m", "price_inr": 5400},
        {"airline": "Air India (Live Fallback)", "flight_number": "AI-883", "departure": "02:15 PM", "arrival": "05:10 PM", "duration": "2h 55m", "price_inr": 6200}
    ]

@tool("search_flights", args_schema=FlightSearchInput)
def search_flights(origin : str, destination : str, date : str) -> List[Dict[str, Any]] :
    """
    Search for live flight schedules and fares between an origin and destination airport.
    """
    print(f"\n  [LIVE API] Searching Flights: {origin} -> {destination} on {date}")

    api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        print("SERPAPI_KEY not found in .env! Returning fallback mock schedule.")
        return _get_fallback_flights(origin, destination)
    
    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google_flights",
        "departure_id": origin.upper(),
        "arrival_id": destination.upper(),
        "outbound_date": date,
        "type" : "2",
        "currency": "INR",
        "hl": "en",
        "api_key": api_key
    }

    try :
        with httpx.Client(timeout=10.0) as client :
            response = client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            best_flights = data.get("best_flights", [])[:3]
            results = []

            for item in best_flights :
                flight_info = item.get("flights", [{}])[0]
                results.append({
                    "airline": flight_info.get("airline", "Unknown Airline"),
                    "flight_number": flight_info.get("flight_number", "N/A"),
                    "departure": flight_info.get("departure_airport", {}).get("time", "N/A"),
                    "arrival": flight_info.get("arrival_airport", {}).get("time", "N/A"),
                    "duration": f"{item.get('total_duration', 0) // 60}h {item.get('total_duration', 0) % 60}m",
                    "price_inr": item.get("price", "Check live pricing")
                })
            return results if results else _get_fallback_flights(origin, destination)
        

    except Exception as e:
        print(f"Flight API Request Failed ({str(e)}). Using graceful fallback.")
        return _get_fallback_flights(origin, destination)        

    mock_flights = [
        {
            "airline": "IndiGo",
            "flight_number": "6E-2022",
            "departure": "08:30 AM",
            "arrival": "11:15 AM",
            "duration": "2h 45m",
            "price_inr": 5400,
            "stops": "Non-stop"
        },
        {
            "airline": "Air India",
            "flight_number": "AI-883",
            "departure": "02:15 PM",
            "arrival": "05:10 PM",
            "duration": "2h 55m",
            "price_inr": 6200,
            "stops": "Non-stop"
        }
    ]

    return mock_flights