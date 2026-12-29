from delivery_app.api_integration.route_comparison import (
    rank_routes,
    get_recommended_route
)

routes = [
    {
        "route_id": 1,
        "distance_km": 5.2,
        "travel_time_minutes": 15,
        "traffic_delay_minutes": 4
    },
    {
        "route_id": 2,
        "distance_km": 6.1,
        "travel_time_minutes": 12,
        "traffic_delay_minutes": 1
    },
    {
        "route_id": 3,
        "distance_km": 4.8,
        "travel_time_minutes": 18,
        "traffic_delay_minutes": 6
    }
]

print("Route Ranking:")

ranked_routes = rank_routes(routes)

for route in ranked_routes:
    print(route)

print("\nRecommended Route:")
print(get_recommended_route(routes))