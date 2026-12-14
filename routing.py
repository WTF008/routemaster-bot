import requests
from urllib.parse import quote

HEADERS = {"User-Agent": "RouteMasterBot/1.0 (delivery route planner)"}


def geocode(address):
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": address, "format": "jsonv2", "limit": 1},
        headers=HEADERS,
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    if not data:
        return None
    return float(data[0]["lon"]), float(data[0]["lat"])


def optimize_addresses(addresses):
    # The first address is fixed as the depot.
    coordinates = []
    for address in addresses:
        point = geocode(address)
        if not point:
            return None
        coordinates.append(point)

    coordinate_string = ";".join(
        f"{longitude},{latitude}" for longitude, latitude in coordinates
    )
    response = requests.get(
        f"https://router.project-osrm.org/table/v1/driving/{coordinate_string}",
        params={"annotations": "distance,duration"},
        timeout=30,
    )
    response.raise_for_status()
    table = response.json()
    if table.get("code") != "Ok":
        raise RuntimeError("OSRM table error")

    distances = table["distances"]
    remaining = set(range(1, len(addresses)))
    order = [0]

    while remaining:
        current = order[-1]
        next_stop = min(
            remaining,
            key=lambda index: (
                distances[current][index]
                if distances[current][index] is not None
                else float("inf")
            ),
        )
        if distances[current][next_stop] is None:
            raise RuntimeError("No road route")
        order.append(next_stop)
        remaining.remove(next_stop)

    route_coordinates = ";".join(
        f"{coordinates[index][0]},{coordinates[index][1]}" for index in order
    )
    route_response = requests.get(
        f"https://router.project-osrm.org/route/v1/driving/{route_coordinates}",
        params={"overview": "false", "steps": "false"},
        timeout=30,
    )
    route_response.raise_for_status()
    routes = route_response.json().get("routes", [])
    if not routes:
        raise RuntimeError("No route returned")

    route = routes[0]
    return {
        "ordered": [addresses[index] for index in order],
        "distance_km": route["distance"] / 1000,
        "map_url": "https://www.google.com/maps/dir/"
        + "/".join(quote(addresses[index], safe="") for index in order),
    }
