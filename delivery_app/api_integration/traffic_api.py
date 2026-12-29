import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TOMTOM_API_KEY")


def get_traffic_flow(latitude, longitude):

    url = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"

    params = {
        "key": API_KEY,
        "point": f"{latitude},{longitude}"
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()

        data = response.json()
        flow = data["flowSegmentData"]

        return {
            "current_speed": flow["currentSpeed"],
            "free_flow_speed": flow["freeFlowSpeed"],
            "current_travel_time": flow["currentTravelTime"],
            "free_flow_travel_time": flow["freeFlowTravelTime"]
        }

    except requests.RequestException as error:
        print("Traffic API Error:", error)
        return None


if __name__ == "__main__":
    print(get_traffic_flow(17.3850, 78.4867))