"""Checks each algorithm against a simple, slower way of getting the same answer."""
import random
from itertools import pairwise

import pytest

from app.services.bfs import BlockQueue, find_reachable_airports_bfs
from app.services.data_store import flight_graph
from app.services.dijkstra import MinHeap, find_optimal_route
from app.services.multi_city import plan_multi_city_route
from app.services.sorting import quick_sort
from app.services.yen import find_alternative_routes_yens


@pytest.fixture
def use_graph(monkeypatch):
    """Returns a function that replaces the flight graph for the duration of one test."""
    def _use(graph):
        for iata in list(flight_graph):
            monkeypatch.delitem(flight_graph, iata)
        for iata, edges in graph.items():
            monkeypatch.setitem(flight_graph, iata, edges)
    return _use


def random_graph(seed, airports=8, flights=4):
    rng = random.Random(seed)
    codes = [chr(ord('A') + i) for i in range(airports)]
    return {
        code: [(other, rng.randint(30, 600), rng.randint(100, 9000), rng.randint(50, 900))
               for other in rng.sample([c for c in codes if c != code], flights)]
        for code in codes
    }


def all_routes(graph, start, end, max_flights):
    """Every route without repeated airports, as (time, distance, price, path)."""
    found = []

    def extend(path, time, distance, price):
        if path[-1] == end:
            found.append((time, distance, price, path))
        elif len(path) <= max_flights:
            for neighbor, t, d, p in graph.get(path[-1], ()):
                if neighbor not in path:
                    extend(path + [neighbor], time + t, distance + d, price + p)

    extend([start], 0, 0, 0)
    return found


@pytest.mark.parametrize("size", [0, 1, 2, 500])
def test_quick_sort_matches_sorted(size):
    rng = random.Random(size)
    items = [{"text": rng.randint(0, 100)} for _ in range(size)]
    expected = sorted(item["text"] for item in items)
    assert [item["text"] for item in quick_sort(items, key_func=lambda x: x["text"])] == expected


def test_quick_sort_handles_many_equal_items():
    # Equal items give the most uneven partitions, which used to need a deep recursion
    assert quick_sort([7] * 2000, key_func=lambda x: x) == [7] * 2000


def test_min_heap_pops_in_order():
    values = random.Random(1).choices(range(50), k=200)
    heap = MinHeap()
    for value in values:
        heap.push(value)
    assert [heap.pop() for _ in values] == sorted(values)
    with pytest.raises(IndexError):
        heap.pop()


def test_block_queue_is_first_in_first_out():
    queue = BlockQueue(block_size=4)
    received = []
    for i in range(50):
        queue.enqueue(i)
        if i % 3 == 0:
            received.append(queue.dequeue())
    while queue:
        received.append(queue.dequeue())
    assert received == list(range(50))
    with pytest.raises(IndexError):
        queue.dequeue()


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("criteria, column", [("time", 0), ("distance", 1), ("price", 2)])
def test_dijkstra_finds_the_best_route(use_graph, seed, criteria, column):
    graph = random_graph(seed)
    use_graph(graph)
    routes = all_routes(graph, "A", "H", max_flights=7)
    path, *totals = find_optimal_route("A", "H", criteria)
    if not routes:
        assert path is None
    else:
        assert totals[column] == min(route[column] for route in routes)
        assert (*totals, path) in routes


@pytest.mark.parametrize("seed", range(10))
def test_dijkstra_finds_the_fewest_flights(use_graph, seed):
    graph = random_graph(seed)
    use_graph(graph)
    routes = all_routes(graph, "A", "H", max_flights=7)
    path, *_ = find_optimal_route("A", "H", "connections")
    assert (len(path) if path else None) == min((len(route[3]) for route in routes), default=None)


@pytest.mark.parametrize("seed", range(15))
@pytest.mark.parametrize("max_connections", [0, 1, 2, 4])
def test_yen_finds_the_cheapest_routes(use_graph, seed, max_connections):
    graph = random_graph(seed)
    use_graph(graph)
    expected = sorted(route[2] for route in all_routes(graph, "A", "H", max_connections + 1))[:10]
    routes = find_alternative_routes_yens("A", "H", max_connections)

    assert [route["total_price"] for route in routes] == expected
    assert len({tuple(route["path"]) for route in routes}) == len(routes)
    for route in routes:
        edges = [next(e for e in graph[a] if e[0] == b) for a, b in pairwise(route["path"])]
        assert route["total_time"] == sum(e[1] for e in edges)
        assert route["total_distance"] == sum(e[2] for e in edges)


def test_yen_finds_a_direct_flight_when_connecting_is_cheaper(use_graph):
    use_graph({"A": [("B", 60, 100, 10), ("D", 60, 100, 500)],
               "B": [("C", 60, 100, 10)],
               "C": [("D", 60, 100, 10)]})
    assert [route["path"] for route in find_alternative_routes_yens("A", "D", 0)] == [["A", "D"]]


@pytest.mark.parametrize("seed", range(5))
def test_bfs_groups_airports_by_number_of_flights(use_graph, seed):
    graph = random_graph(seed, airports=12, flights=2)
    use_graph(graph)
    seen, level, expected = {"A"}, {"A"}, {}
    for depth in range(1, 4):
        level = {edge[0] for code in level for edge in graph[code]} - seen
        seen |= level
        if level:
            expected[depth] = level
    reachable = find_reachable_airports_bfs("A", 3)
    assert {depth: {ap["iata"] for ap in airports} for depth, airports in reachable.items()} == expected


def test_multi_city_joins_the_legs(use_graph):
    use_graph({"A": [("B", 10, 100, 50)], "B": [("C", 20, 200, 60)], "C": [("A", 30, 300, 70)]})
    assert plan_multi_city_route(["A", "C", "B"]) == (["A", "B", "C", "A", "B"], 70, 700, 230)
    assert plan_multi_city_route(["A", "Z"]) == (None, 0, 0, 0)
