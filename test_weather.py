from delivery_app.api_integration.weather_api import get_weather

weather = get_weather(17.3850, 78.4867)

print("Weather Information:")

if weather:
    for key, value in weather.items():
        print(key, ":", value)
else:
    print("Weather data unavailable")