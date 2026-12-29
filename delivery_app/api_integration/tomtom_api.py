import requests
import os
from dotenv import load_dotenv

load_dotenv()

TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY")


def get_routes(origin_lat, origin_lon, destination_lat, destination_lon):

    if not TOMTOM_API_KEY:
        raise ValueError("TomTom API key not found in .env file")

    url = (
        f"https://api.tomtom.com/routing/1/calculateRoute/"
        f"{origin_lat},{origin_lon}:"
        f"{destination_lat},{destination_lon}/json"
    )

    params = {
        "key": TOMTOM_API_KEY,
        "traffic": "true",
        "routeType": "fastest",
        "computeTravelTimeFor": "all"
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()

        data = response.json()
        routes = []

        for index, route in enumerate(data.get("routes", []), start=1):
            summary = route["summary"]

            routes.append({
                "route_id": index,
                "distance_km": round(
                    summary["lengthInMeters"] / 1000, 2
                ),
                "travel_time_minutes": round(
                    summary["travelTimeInSeconds"] / 60, 2
                ),
                "traffic_delay_minutes": round(
                    summary["trafficDelayInSeconds"] / 60, 2
                )
            })

        return routes

    except requests.RequestException as error:
        print("TomTom API Error:", error)
        return []


if __name__ == "__main__":
    print("TomTom API module ready.")