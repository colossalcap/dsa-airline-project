"""
Data store service.
Loads the airport dataset from JSON and keeps the flight graph, the airport display
names and the coordinates in memory for the search algorithms.
"""
import json
import logging
import math
from pathlib import Path

logger = logging.getLogger(__name__)

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "airline_routes.json"

# Global structures to hold network data in-memory
flight_graph = {}   # Adjacency list: {iata: [(neighbor_iata, duration, distance, price), ...]}
airport_names = {}  # Display names: {iata: "City (IATA) - Airport Name, Country"}
coords_dict = {}    # Coordinates: {iata: (lat, lon)}

# The dataset has no fares, so prices are estimated from distance and flight time
BASE_FARE = 50
PRICE_PER_KM = 0.12
PRICE_PER_MINUTE = 0.05

# What can be left of an airport's name once its city is removed, and is not worth showing alone
GENERIC_NAMES = {"airport", "intl", "international", "international airport", "regional"}


def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculates the great-circle distance in kilometers between two points on the
    Earth's surface, given in decimal degrees, using the Haversine formula.
    """
    R = 6371.0  # Earth's radius in kilometers
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    a = max(0.0, min(1.0, a))
    c = 2 * math.asin(math.sqrt(a))
    return round(R * c, 2)


def estimate_price(distance, duration):
    """Estimates a fare from the distance (km) and the flight time (minutes)."""
    return round(BASE_FARE + distance * PRICE_PER_KM + duration * PRICE_PER_MINUTE, 2)


def format_airport_name(iata, airport):
    """Builds the display name, e.g. 'Oaxaca (OAX) - Xoxocotlan International, Mexico'."""
    name = airport["name"].strip()
    city = airport["city_name"].strip()
    country = airport["country"].strip()

    # "Singapore Changi" in Singapore becomes "Changi", but "Anaa Airport" in Anaa is kept
    if name.lower().startswith(city.lower()):
        shortened = name[len(city):].strip(" -,")
        if shortened and shortened.lower() not in GENERIC_NAMES:
            name = shortened

    suffix = f", {country}" if country.lower() != city.lower() else ""
    return f"{city} ({iata}) - {name}{suffix}"


def load_flight_data(path=DATA_PATH):
    """
    Reads the dataset and fills the global dictionaries. Raises an error if the file is
    missing or invalid, because the app cannot answer any search without it.
    """
    with open(path, encoding="utf-8") as f:
        airports = json.load(f)

    # An airport without coordinates cannot be placed on the map or given a distance
    airports = {
        iata: airport for iata, airport in airports.items()
        if airport["latitude"] and airport["longitude"]
    }

    for table in (flight_graph, airport_names, coords_dict):
        table.clear()

    for iata, airport in airports.items():
        airport_names[iata] = format_airport_name(iata, airport)
        coords_dict[iata] = (float(airport["latitude"]), float(airport["longitude"]))

    for iata, airport in airports.items():
        edges = []
        for route in airport["routes"]:
            neighbor, duration = route["iata"], route["min"]
            if neighbor in coords_dict:
                distance = haversine_distance(*coords_dict[iata], *coords_dict[neighbor])
                edges.append((neighbor, duration, distance, estimate_price(distance, duration)))
        if edges:
            flight_graph[iata] = edges

    logger.info("Loaded %d airports, %d with departing flights", len(airport_names), len(flight_graph))
