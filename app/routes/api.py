from flask import Blueprint, request, jsonify
from app.services.data_store import airport_names, coords_dict
from app.services.sorting import quick_sort
from app.services.dijkstra import find_optimal_route
from app.services.yen import find_alternative_routes_yens
from app.services.bfs import find_reachable_airports_bfs
from app.services.multi_city import plan_multi_city_route

api_bp = Blueprint('api', __name__)


def _json_body():
    """Returns the request's JSON body, or an empty dict if it is not a JSON object."""
    data = request.get_json()
    return data if isinstance(data, dict) else {}


def _iata(value):
    """Returns an airport code upper-cased, or '' if it is not a string."""
    return value.strip().upper() if isinstance(value, str) else ''


def _int_field(data, key, default, low, high):
    """Returns data[key] as an int limited to low..high, or the default if it is not a number."""
    try:
        return max(low, min(int(data.get(key, default)), high))
    except (TypeError, ValueError, OverflowError):
        return default


def _error(msg):
    """Returns the response for a request that cannot be answered."""
    return jsonify({"code": 0, "msg": msg})


@api_bp.route('/api/get_shortest_route', methods=['POST'])
def get_shortest_route():
    data = _json_body()
    start = _iata(data.get('start'))
    end = _iata(data.get('end'))

    if start not in airport_names or end not in airport_names:
        return _error("Airport IATA not found!")
    if start == end:
        return _error("Departure and arrival cannot be the same!")

    routes_data = {}
    criteria_list = ['time', 'distance', 'price', 'connections']

    for crit in criteria_list:
        path, tot_time, tot_dist, tot_price = find_optimal_route(start, end, crit)
        if path:
            routes_data[crit] = {
                "path": path,
                "path_names": [airport_names[iata] for iata in path],
                "total_time": tot_time,
                "total_distance": tot_dist,
                "total_price": tot_price,
                "coords": {iata: coords_dict[iata] for iata in path}
            }

    if not routes_data:
        return _error("No route found between these airports!")

    return jsonify({"code": 1, "routes": routes_data})


@api_bp.route('/api/airport_options')
def get_airport_options():
    options = []
    for iata, name in airport_names.items():
        lat, lng = coords_dict[iata]
        options.append({"value": iata, "text": name, "lat": lat, "lng": lng})
    quick_sort(options, key_func=lambda x: x["text"])
    return jsonify({"code": 1, "options": options})


@api_bp.route('/api/alternative_routes', methods=['POST'])
def get_alternative_routes():
    data = _json_body()
    start = _iata(data.get('start'))
    end = _iata(data.get('end'))
    max_conn = _int_field(data, 'max_connections', default=3, low=0, high=5)

    if start not in airport_names or end not in airport_names:
        return _error("Airport IATA not found!")
    if start == end:
        return _error("Departure and arrival cannot be the same!")

    routes = find_alternative_routes_yens(start, end, max_connections=max_conn)

    if not routes:
        limit = f"at most {max_conn} stop{'s' if max_conn > 1 else ''}" if max_conn else "a direct flight"
        return _error(f"No routes found with {limit}.")

    for route in routes:
        route["path_names"] = [airport_names[iata] for iata in route["path"]]
        route["coords"] = {iata: coords_dict[iata] for iata in route["path"]}

    return jsonify({"code": 1, "routes": routes, "count": len(routes)})


@api_bp.route('/api/reachability', methods=['POST'])
def get_reachability():
    data = _json_body()
    start = _iata(data.get('start'))
    max_stops = _int_field(data, 'max_stops', default=2, low=1, high=4)

    if start not in airport_names:
        return _error("Airport IATA not found!")

    reachable = find_reachable_airports_bfs(start, max_stops)

    if not reachable:
        return _error("No reachable airports found.")

    for airports in reachable.values():
        for ap in airports:
            ap["coords"] = coords_dict[ap["iata"]]

    result = {str(k): v for k, v in reachable.items()}

    return jsonify({
        "code": 1,
        "reachable": result,
        "start": start,
        "start_name": airport_names[start],
        "start_coords": coords_dict[start]
    })


@api_bp.route('/api/multi_city', methods=['POST'])
def get_multi_city_route():
    data = _json_body()
    itinerary = data.get('itinerary')

    if not isinstance(itinerary, list) or len(itinerary) < 2:
        return _error("Need at least 2 destinations to plan a route.")

    itinerary = [_iata(stop) for stop in itinerary]
    for stop in itinerary:
        if stop not in airport_names:
            return _error(f"Airport IATA '{stop}' not found!")
    for stop, next_stop in zip(itinerary, itinerary[1:]):
        if stop == next_stop:
            return _error(f"{stop} is entered twice in a row!")

    path, tot_time, tot_dist, tot_price = plan_multi_city_route(itinerary, criteria='price')

    if not path:
        return _error("Could not find a valid continuous route connecting all these cities.")

    route_data = {
        "path": path,
        "path_names": [airport_names[iata] for iata in path],
        "total_time": tot_time,
        "total_distance": tot_dist,
        "total_price": tot_price,
        "coords": {iata: coords_dict[iata] for iata in path},
        "requested_stops": itinerary
    }

    return jsonify({"code": 1, "route": route_data})
