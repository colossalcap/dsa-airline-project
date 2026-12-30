"""
Multi-City Route Planning service.
Allows sequential calculation of optimal routes through an itinerary of multiple cities
by chaining Dijkstra's algorithm.
"""
import logging
import time

from app.services.dijkstra import find_optimal_route

logger = logging.getLogger(__name__)


def plan_multi_city_route(itinerary, criteria='price'):
    """Chains Dijkstra's algorithm to calculate a continuous path through multiple cities."""
    t_start = time.perf_counter()

    full_path = []
    total_time = 0
    total_distance = 0.0
    total_price = 0.0

    for start, end in zip(itinerary, itinerary[1:]):
        # Find the shortest path between the current stop and the next stop
        path, t_time, t_dist, t_price = find_optimal_route(start, end, criteria)

        if not path:
            logger.info("Multi-city: no route %s -> %s", start, end)
            return None, 0, 0, 0

        # Append the calculated segment to the full route.
        # If full_path already has nodes, we skip the first node of the new path
        # to prevent duplicating the intermediate airport.
        if full_path:
            full_path.extend(path[1:])
        else:
            full_path.extend(path)

        total_time += t_time
        total_distance += t_dist
        total_price += t_price

    logger.info("Multi-city: %s in %.2f ms", " -> ".join(itinerary), (time.perf_counter() - t_start) * 1000)

    return full_path, total_time, round(total_distance, 2), round(total_price, 2)
