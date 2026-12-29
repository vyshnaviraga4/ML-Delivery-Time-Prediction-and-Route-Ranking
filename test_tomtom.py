from delivery_app.api_integration.tomtom_api import get_routes

routes = get_routes(
    17.3850, 78.4867,
    17.4065, 78.4772
)

print("Available Routes:")

for route in routes:
    print(route)