"""
Yen's Algorithm service (K-Shortest Paths).
Finds the K cheapest routes between two airports. Each new route branches off an earlier
one at a "spur" airport and avoids the flights that the earlier routes took from there.
"""
import logging
import time

from app.services.data_store import flight_graph
from app.services.dijkstra import MinHeap, cheapest_prices_to, dijkstra_for_yens

logger = logging.getLogger(__name__)


def find_alternative_routes_yens(start, end, max_connections=3, K=10):
    """
    Returns up to K routes with at most `max_connections` stops, cheapest first.
    The list is empty if there is no such route.
    """
    t_start = time.perf_counter()
    max_flights = max_connections + 1
    price_left = cheapest_prices_to(end)

    path, tot_time, tot_dist, tot_price = dijkstra_for_yens(
        start, end, set(), set(), max_flights, price_left
    )
    if not path:
        return []

    accepted = [_route(path, tot_time, tot_dist, tot_price)]
    candidates = MinHeap()
    candidate_paths = set()  # Paths in the heap, so the same one is not added twice
    push_count = 0           # Tie-breaker, so that equal prices never compare the routes

    while len(accepted) < K:
        previous = accepted[-1]["path"]
        root_time, root_dist, root_price = 0, 0.0, 0.0  # Totals from the start to the spur

        for i in range(len(previous) - 1):
            spur_node = previous[i]
            root_path = previous[:i + 1]

            # Avoid the flights that earlier routes took after the same beginning,
            # and the airports already visited on the way to the spur
            ignored_edges = {
                (spur_node, route["path"][i + 1])
                for route in accepted if route["path"][:i + 1] == root_path
            }
            ignored_nodes = set(root_path[:-1])

            spur_path, s_time, s_dist, s_price = dijkstra_for_yens(
                spur_node, end, ignored_nodes, ignored_edges, max_flights - i, price_left
            )

            if spur_path:
                total_path = root_path[:-1] + spur_path
                if tuple(total_path) not in candidate_paths:
                    route = _route(total_path, root_time + s_time, root_dist + s_dist, root_price + s_price)
                    push_count += 1
                    candidates.push((route["total_price"], push_count, route))
                    candidate_paths.add(tuple(total_path))

            # Move the spur one flight along the previous route
            _, dur, dist, price = next(edge for edge in flight_graph[spur_node] if edge[0] == previous[i + 1])
            root_time += dur
            root_dist += dist
            root_price += price

        if not candidates:
            break

        _, _, cheapest = candidates.pop()
        candidate_paths.remove(tuple(cheapest["path"]))
        accepted.append(cheapest)

    logger.info("Yen: %d routes %s -> %s with at most %d stops in %.2f ms", len(accepted), start, end,
                max_connections, (time.perf_counter() - t_start) * 1000)
    return accepted


def _route(path, total_time, total_distance, total_price):
    """Packs a route in the format the API returns."""
    return {
        "path": path,
        "total_time": total_time,
        "total_distance": round(total_distance, 2),
        "total_price": round(total_price, 2)
    }
