from .tomtom_api import get_routes


def calculate_distance(origin_lat, origin_lon, destination_lat, destination_lon):
    routes = get_routes(
        origin_lat,
        origin_lon,
        destination_lat,
        destination_lon
    )

    if not routes:
        return None

    return routes[0]["distance_km"]


if __name__ == "__main__":
    distance = calculate_distance(
        17.3850, 78.4867,
        17.4065, 78.4772
    )

    print("Delivery Distance:", distance, "km")