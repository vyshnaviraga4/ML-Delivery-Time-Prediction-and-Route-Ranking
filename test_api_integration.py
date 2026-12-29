from delivery_app.api_integration.tomtom_api import get_routes
from delivery_app.api_integration.route_comparison import rank_routes

routes = get_routes(
    17.3850, 78.4867,
    17.4065, 78.4772
)

print("Actual TomTom Routes:")

if routes:
    ranked_routes = rank_routes(routes)

    for route in ranked_routes:
        print(route)

    print("\nRecommended Route:")
    print(ranked_routes[0])
else:
    print("No routes available")