"""Runs the API on the real dataset."""
import pytest

from app import create_app


@pytest.fixture(scope="module")
def client():
    return create_app().test_client()


def test_home_page_loads(client):
    assert client.get("/").status_code == 200


def test_airports_are_sorted_and_searchable_by_city(client):
    data = client.get("/api/airport_options").get_json()
    names = [option["text"] for option in data["options"]]
    assert data["code"] == 1 and names == sorted(names)

    by_code = {option["value"]: option["text"] for option in data["options"]}
    assert by_code["LED"] == "Saint Petersburg (LED) - Pulkovo Airport, Russia"
    assert by_code["LHR"].startswith("London (LHR)")
    assert "KUB" not in by_code  # Has no coordinates in the dataset


def test_shortest_route_covers_every_criterion(client):
    data = client.post("/api/get_shortest_route", json={"start": "sin", "end": "JFK"}).get_json()
    assert data["code"] == 1
    assert set(data["routes"]) == {"time", "distance", "price", "connections"}
    for route in data["routes"].values():
        assert route["path"][0] == "SIN" and route["path"][-1] == "JFK"
        assert set(route["coords"]) == set(route["path"])


# These routes exist, but the cheapest one between the same airports makes more stops
@pytest.mark.parametrize("start, end, stops", [("BNE", "CIT", 1), ("LHE", "POG", 2)])
def test_alternative_routes_respect_the_limit(client, start, end, stops):
    body = {"start": start, "end": end, "max_connections": stops}
    data = client.post("/api/alternative_routes", json=body).get_json()
    assert data["code"] == 1 and data["count"] == len(data["routes"]) > 0
    assert all(len(route["path"]) - 2 <= stops for route in data["routes"])
    prices = [route["total_price"] for route in data["routes"]]
    assert prices == sorted(prices)


def test_reachability(client):
    data = client.post("/api/reachability", json={"start": "SIN", "max_stops": 2}).get_json()
    assert data["code"] == 1 and set(data["reachable"]) == {"1", "2"}


def test_multi_city(client):
    data = client.post("/api/multi_city", json={"itinerary": ["sin", "NRT", "LAX"]}).get_json()
    assert data["code"] == 1
    assert data["route"]["requested_stops"] == ["SIN", "NRT", "LAX"]


@pytest.mark.parametrize("url, body", [
    ("/api/get_shortest_route", {"start": "SIN", "end": "XXX"}),
    ("/api/get_shortest_route", {"start": "SIN", "end": "SIN"}),
    ("/api/get_shortest_route", {"start": None, "end": 5}),
    ("/api/get_shortest_route", []),
    ("/api/alternative_routes", {"start": "SIN"}),
    ("/api/reachability", {"start": ""}),
    ("/api/multi_city", {"itinerary": "SIN"}),
    ("/api/multi_city", {"itinerary": ["SIN"]}),
    ("/api/multi_city", {"itinerary": ["SIN", None]}),
    ("/api/multi_city", {"itinerary": ["SIN", "SIN"]}),
])
def test_bad_input_gets_an_error_message(client, url, body):
    response = client.post(url, json=body)
    assert response.status_code == 200
    data = response.get_json()
    assert data["code"] == 0 and data["msg"]
