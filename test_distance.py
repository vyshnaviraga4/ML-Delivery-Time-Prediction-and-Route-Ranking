from delivery_app.api_integration.distance_calculator import calculate_distance

distance = calculate_distance(
    17.3850, 78.4867,
    17.4065, 78.4772
)

print("Distance Calculator Result:")

if distance is not None:
    print("Delivery Distance:", distance, "km")
else:
    print("Distance calculation failed")