from tools.flight_tool import search_flights
from tools.train_tool import search_trains
from tools.weather_tool import get_weather_forecast
from tools.hotel_tool import search_hotels

# Export master tool array for LangGraph ToolNode binding
travel_tools = [
    search_flights,
    search_trains,
    get_weather_forecast,
    search_hotels
]