"""
Dijkstra's Algorithm service.
Provides optimal route finding functionality using a custom MinHeap implementation.
Supports finding paths based on different criteria (time, distance, price, connections).
"""
import logging
import time

from app.services.data_store import flight_graph

logger = logging.getLogger(__name__)

# Position of each criterion in a flight_graph edge: (neighbor, duration, distance, price).
# None means that every flight costs 1, which minimizes the number of flights.
WEIGHT_INDEX = {'time': 1, 'distance': 2, 'price': 3, 'connections': None}


class MinHeap:
    """A minimal binary heap implementation for priority queue operations."""

    def __init__(self):
        self.heap = []

    def push(self, element):
        """Add an element to the heap while maintaining the heap property."""
        self.heap.append(element)
        self._bubble_up(len(self.heap) - 1)

    def pop(self):
        """Remove and return the smallest element from the heap."""
        if not self.heap:
            raise IndexError("pop from an empty heap")
        if len(self.heap) == 1:
            return self.heap.pop()

        root = self.heap[0]
        self.heap[0] = self.heap.pop()
        self._bubble_down(0)
        return root

    def _bubble_up(self, index):
        """Move the element at 'index' up to its correct position."""
        while index > 0:
            parent = (index - 1) // 2
            if self.heap[index] < self.heap[parent]:
                self.heap[index], self.heap[parent] = self.heap[parent], self.heap[index]
                index = parent
            else:
                break

    def _bubble_down(self, index):
        """Move the element at 'index' down to its correct position."""
        while True:
            left = 2 * index + 1
            right = 2 * index + 2
            smallest = index

            if left < len(self.heap) and self.heap[left] < self.heap[smallest]:
                smallest = left
            if right < len(self.heap) and self.heap[right] < self.heap[smallest]:
                smallest = right

            if smallest != index:
                self.heap[index], self.heap[smallest] = self.heap[smallest], self.heap[index]
                index = smallest
            else:
                break

    def __len__(self):
        return len(self.heap)

    def __bool__(self):
        return len(self.heap) > 0


def _reconstruct_path(predecessors, end):
    """Backtracks from end node to start node using the predecessors dictionary."""
    path = []
    curr = end
    while curr is not None:
        path.append(curr)
        curr = predecessors.get(curr)
    return path[::-1]


def find_optimal_route(start_iata, end_iata, criteria='time'):
    """
    Dijkstra's algorithm to find the optimal route between two airports.

    Returns (path, total_time, total_distance, total_price), where path is None if the
    destination cannot be reached.
    """
    t_start = time.perf_counter()
    weight_idx = WEIGHT_INDEX[criteria]

    heap = MinHeap()
    push_count = 0  # Tie-breaker, so that equal costs never compare the fields after it

    # Tuple format: (cost, push_count, current, tot_time, tot_dist, tot_price)
    heap.push((0, push_count, start_iata, 0, 0, 0))

    best_costs = {start_iata: 0}
    predecessors = {start_iata: None}

    while heap:
        cost, _, current, tot_time, tot_dist, tot_price = heap.pop()

        # A cheaper way to this airport was found after this entry was pushed
        if cost > best_costs[current]:
            continue

        if current == end_iata:
            path = _reconstruct_path(predecessors, end_iata)
            logger.info("Dijkstra: %s -> %s by %s in %.2f ms", start_iata, end_iata, criteria,
                        (time.perf_counter() - t_start) * 1000)
            # Totals are rounded once, at the end, so rounding errors do not add up
            return path, tot_time, round(tot_dist, 2), round(tot_price, 2)

        for edge in flight_graph.get(current, ()):
            neighbor, dur, dist, price = edge
            new_cost = cost + (1 if weight_idx is None else edge[weight_idx])

            if new_cost < best_costs.get(neighbor, float('inf')):
                best_costs[neighbor] = new_cost
                predecessors[neighbor] = current
                push_count += 1
                heap.push((new_cost, push_count, neighbor,
                           tot_time + dur, tot_dist + dist, tot_price + price))

    logger.info("Dijkstra: no route %s -> %s", start_iata, end_iata)
    return None, 0, 0, 0


def cheapest_prices_to(end_iata):
    """
    Runs Dijkstra's algorithm backwards from the destination. Returns the cheapest price from
    each airport to it, leaving out airports that cannot reach it.
    """
    arrivals = {}  # Reversed graph: {iata: [(airport with a flight to it, price), ...]}
    for iata, edges in flight_graph.items():
        for neighbor, _, _, price in edges:
            arrivals.setdefault(neighbor, []).append((iata, price))

    prices = {end_iata: 0}
    heap = MinHeap()
    heap.push((0, end_iata))
    while heap:
        cost, current = heap.pop()
        if cost > prices[current]:
            continue
        for previous, price in arrivals.get(current, ()):
            new_cost = cost + price
            if new_cost < prices.get(previous, float('inf')):
                prices[previous] = new_cost
                heap.push((new_cost, previous))
    return prices


def dijkstra_for_yens(start_iata, end_iata, ignored_nodes, ignored_edges, max_flights, price_left):
    """
    Dijkstra's algorithm for the spur searches in Yen's algorithm. Finds the cheapest route
    of at most `max_flights` flights that avoids the given airports and (from, to) edges.

    `price_left` is the result of cheapest_prices_to(end_iata). Adding it to the price so far
    makes the search head for the destination (as in A*) and expand far fewer airports. The
    result is still the cheapest, because the rest of a trip never costs less than that.

    With a limit on flights, the cheapest way to reach an airport may use too many of them
    to finish the trip. So an airport can be expanded again, as long as the new way there
    uses fewer flights than every cheaper way already expanded.
    """
    heap = MinHeap()
    push_count = 0  # Tie-breaker, as in find_optimal_route

    # The path is a chain of (airport, previous link), because an airport can be reached in
    # several ways and one predecessor per airport is not enough.
    # Tuple format: (estimated full price, push_count, cost, flights, link, tot_time, tot_dist)
    heap.push((0, push_count, 0, 0, (start_iata, None), 0, 0))

    fewest_flights = {}  # Fewest flights among the ways each airport was expanded
    cheapest = {}        # Cheapest cost pushed for each (airport, flights)

    while heap:
        _, _, cost, flights, link, tot_time, tot_dist = heap.pop()
        current = link[0]

        if flights >= fewest_flights.get(current, float('inf')):
            continue
        fewest_flights[current] = flights

        if current == end_iata:
            path = []
            while link is not None:
                path.append(link[0])
                link = link[1]
            return path[::-1], tot_time, round(tot_dist, 2), round(cost, 2)

        if flights == max_flights:
            continue

        next_flights = flights + 1
        for neighbor, dur, dist, price in flight_graph.get(current, ()):
            if neighbor in ignored_nodes or (current, neighbor) in ignored_edges:
                continue
            if neighbor not in price_left:
                continue
            # The last flight allowed has to arrive at the destination
            if next_flights == max_flights and neighbor != end_iata:
                continue
            if next_flights >= fewest_flights.get(neighbor, float('inf')):
                continue

            new_cost = cost + price
            if new_cost < cheapest.get((neighbor, next_flights), float('inf')):
                cheapest[(neighbor, next_flights)] = new_cost
                push_count += 1
                heap.push((new_cost + price_left[neighbor], push_count, new_cost, next_flights,
                           (neighbor, link), tot_time + dur, tot_dist + dist))

    return None, 0, 0, 0
