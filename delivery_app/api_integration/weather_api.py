import requests


def get_weather(latitude, longitude):

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m"
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()

        data = response.json()
        weather = data["current"]

        return {
            "temperature": weather["temperature_2m"],
            "humidity": weather["relative_humidity_2m"],
            "precipitation": weather["precipitation"],
            "weather_code": weather["weather_code"],
            "wind_speed": weather["wind_speed_10m"]
        }

    except requests.RequestException as error:
        print("Weather API Error:", error)
        return None


if __name__ == "__main__":
    print(get_weather(17.3850, 78.4867))