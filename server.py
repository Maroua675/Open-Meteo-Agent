import httpx
from fastmcp import FastMCP

import unicodedata
import urllib.parse


# Initialize the FastMCP server with a recognizable name
mcp = FastMCP("OpenMeteoWeather")



def normalize_city_name(city: str) -> str:
    """
    Makes city names easier for the geocoding API.

    Examples:
        Ain-Oulmene -> Ain Oulmene
        Béjaïa -> Bejaia
    """

    city = city.strip()

    city = city.replace("-", " ")

    city = unicodedata.normalize("NFKD", city)
    city = "".join(c for c in city if not unicodedata.combining(c))

    return city


async def get_city_coordinates(city_name: str) -> dict:
    """
    Fetch coordinates from Open-Meteo Geocoding API.
    """

    city_name = normalize_city_name(city_name)

    encoded_city = urllib.parse.quote(city_name)

    url = (
        "https://geocoding-api.open-meteo.com/v1/search"
        f"?name={encoded_city}"
        "&count=5"
        "&language=en"
        "&format=json"
    )

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(url)
        response.raise_for_status()

        data = response.json()

        if not data.get("results"):
            raise ValueError(
                f"City '{city_name}' could not be found."
            )

        result = data["results"][0]

        return {
            "latitude": result["latitude"],
            "longitude": result["longitude"],
            "timezone": result.get("timezone", "UTC"),
            "name": result["name"],
            "country": result.get("country", "Unknown"),
        }
    


@mcp.tool()
async def search_city(city_name: str) -> str:
    """
    Search for a city and return its geographical coordinates and timezone.
    """
    try:
        coords = await get_city_coordinates(city_name)
        return (f"Found {coords['name']}, {coords['country']}: "
                f"Latitude {coords['latitude']}, Longitude {coords['longitude']}, "
                f"Timezone {coords['timezone']}")
    except Exception as e:
        return (f"Unable to retrieve the weather.\n"
                f"Reason: {e}\n"
                f"Ask the user to verify the spelling of the city "
                f"or try another nearby city."
    )

@mcp.tool()
async def get_current_weather(city: str) -> str:
    """
    Get the current weather conditions (temp, humidity, wind) for a specified city.
    """
    try:
        coords = await get_city_coordinates(city)
        url = (f"https://api.open-meteo.com/v1/forecast?"
               f"latitude={coords['latitude']}&longitude={coords['longitude']}&"
               f"current=temperature_2m,relative_humidity_2m,wind_speed_10m&"
               f"timezone={coords['timezone']}")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            current = data["current"]
            units = data["current_units"]
            
            return (f"Current weather in {coords['name']}:\n"
                    f"- Temperature: {current['temperature_2m']}{units['temperature_2m']}\n"
                    f"- Humidity: {current['relative_humidity_2m']}{units['relative_humidity_2m']}\n"
                    f"- Wind Speed: {current['wind_speed_10m']}{units['wind_speed_10m']}")
    except Exception as e:
        return (
        f"Unable to retrieve the weather.\n"
        f"Reason: {e}\n"
        f"Ask the user to verify the spelling of the city "
        f"or try another nearby city."
    )

@mcp.tool()
async def get_forecast(city: str, days: int) -> str:
    """
    Get the daily weather forecast for a specified city and number of days (1-16).
    """
    try:
        # Open-Meteo restricts the forecast to a maximum of 16 days
        days = max(1, min(16, days)) 
        coords = await get_city_coordinates(city)
        
        url = (f"https://api.open-meteo.com/v1/forecast?"
               f"latitude={coords['latitude']}&longitude={coords['longitude']}&"
               f"daily=temperature_2m_max,temperature_2m_min,precipitation_sum&"
               f"timezone={coords['timezone']}&forecast_days={days}")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            daily = data["daily"]
            units = data["daily_units"]
            
            forecast_lines = [f"Forecast for {coords['name']} ({days} days):"]
            for i in range(len(daily["time"])):
                date = daily["time"][i]
                max_temp = daily["temperature_2m_max"][i]
                min_temp = daily["temperature_2m_min"][i]
                precip = daily["precipitation_sum"][i]
                
                forecast_lines.append(
                    f"- {date}: Min {min_temp}{units['temperature_2m_min']}, "
                    f"Max {max_temp}{units['temperature_2m_max']}, "
                    f"Precipitation {precip}{units['precipitation_sum']}"
                )
            
            return "\n".join(forecast_lines)
    except Exception as e:
        return (
            f"Unable to retrieve the weather.\n"
            f"Reason: {e}\n"
            f"Ask the user to verify the spelling of the city "
            f"or try another nearby city."
        )

@mcp.tool()
async def get_temperature(city: str) -> str:
    """
Returns the current air temperature for a city.

Arguments:
    city: Name of a city such as "Paris", "London", or "Bejaia".

Use this tool whenever the user asks:
- temperature
- how hot
- degrees
- current weather
"""
    try:
        coords = await get_city_coordinates(city)
        url = (f"https://api.open-meteo.com/v1/forecast?"
               f"latitude={coords['latitude']}&longitude={coords['longitude']}&"
               f"current=temperature_2m&timezone={coords['timezone']}")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            temp = data["current"]["temperature_2m"]
            unit = data["current_units"]["temperature_2m"]
            
            return f"The current temperature in {coords['name']} is {temp}{unit}."
    except Exception as e:
        return (
        f"Unable to retrieve the weather.\n"
        f"Reason: {e}\n"
        f"Ask the user to verify the spelling of the city "
        f"or try another nearby city."
    )

@mcp.tool()
async def get_weather_summary(city: str) -> str:
    """
    Get a high-level summary of the current weather and today's forecast for a city.
    """
    try:
        coords = await get_city_coordinates(city)
        url = (f"https://api.open-meteo.com/v1/forecast?"
               f"latitude={coords['latitude']}&longitude={coords['longitude']}&"
               f"current=temperature_2m&daily=temperature_2m_max,temperature_2m_min&"
               f"timezone={coords['timezone']}&forecast_days=1")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            current_temp = data["current"]["temperature_2m"]
            temp_unit = data["current_units"]["temperature_2m"]
            max_temp = data["daily"]["temperature_2m_max"][0]
            min_temp = data["daily"]["temperature_2m_min"][0]
            
            return (f"Weather Summary for {coords['name']}:\n"
                    f"Right now it is {current_temp}{temp_unit}. "
                    f"Today's high will be {max_temp}{temp_unit} and the low will be {min_temp}{temp_unit}.")
    except Exception as e:
        return (
        f"Unable to retrieve the weather.\n"
        f"Reason: {e}\n"
        f"Ask the user to verify the spelling of the city "
        f"or try another nearby city."
    )

if __name__ == "__main__":
    # Start the FastMCP server listening on standard I/O
    mcp.run()