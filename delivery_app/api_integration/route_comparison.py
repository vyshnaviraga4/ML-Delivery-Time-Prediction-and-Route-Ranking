def rank_routes(routes):
    if not routes:
        return []

    ranked_routes = sorted(
        routes,
        key=lambda route: (
            route["travel_time_minutes"],
            route["traffic_delay_minutes"],
            route["distance_km"]
        )
    )

    for rank, route in enumerate(ranked_routes, start=1):
        route["rank"] = rank

    return ranked_routes


def get_recommended_route(routes):
    ranked_routes = rank_routes(routes)

    if not ranked_routes:
        return None

    return ranked_routes[0]


if __name__ == "__main__":
    sample_routes = [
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

    ranked = rank_routes(sample_routes)

    print("Route Ranking:")
    for route in ranked:
        print(route)

    print("\nRecommended Route:")
    print(get_recommended_route(sample_routes))