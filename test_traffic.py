from delivery_app.api_integration.traffic_api import get_traffic_flow

traffic = get_traffic_flow(17.3850, 78.4867)

print("Traffic Information:")

if traffic:
    for key, value in traffic.items():
        print(key, ":", value)
else:
    print("Traffic data unavailable")