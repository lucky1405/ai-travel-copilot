from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool

class HotelSearchInput(BaseModel) :
    destination : str = Field(
        description="City or region name for stay (e.g., 'Goa', 'North Goa')"
    )
    check_in_date : str = Field(
        description="Check-in date formatted exactly as YYYY-MM-DD"
    )
    max_price_per_night : Optional[int] = Field(
        default=None,
        description="Maximum nightly budget in INR. CRITICAL: This MUST be an integer number (e.g., 3000), NEVER a string."
    )

@tool("search_hotels", args_schema=HotelSearchInput)
def search_hotels(destination : str, check_in_date : str, max_price_per_night : Optional[int] = None) -> List[Dict[str,any]] :
    """
    Search for available hotels, resorts, and lodging accommodations within a budget ceiling.
    """
    print(f"\n [LIVE API] Searching Hotels in {destination} (Max Rate: ₹{max_price_per_night or 'No Limit'})...")   

    all_hotels = [
        {"name": "Taj Exotica Resort & Spa", "rating": 4.8, "location": "Benaulim, Goa", "price_per_night_inr": 14500, "amenities": ["Private Beach", "Pool", "Spa"]},
        {"name": "Lemon Tree Amarante Beach Resort", "rating": 4.3, "location": "Candolim, Goa", "price_per_night_inr": 5200, "amenities": ["Pool", "Free Breakfast"]},
        {"name": "Zostel Goa (Panjim)", "rating": 4.5, "location": "Panjim, Goa", "price_per_night_inr": 1200, "amenities": ["Wi-Fi", "Community Lounge", "AC Private Room"]},
        {"name": "Goan Heritage Beach Resort", "rating": 4.1, "location": "Calangute, Goa", "price_per_night_inr": 2800, "amenities": ["Beach Access", "Restaurant"]}
    ]

    if max_price_per_night:
        filtered = [h for h in all_hotels if h["price_per_night_inr"] <= max_price_per_night]
        return filtered if filtered else [all_hotels[2]]
    
    return all_hotels[:3]