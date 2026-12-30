# Flight Path Finder

[![Tests](https://github.com/colossalcap/dsa-airline-project/actions/workflows/tests.yml/badge.svg)](https://github.com/colossalcap/dsa-airline-project/actions/workflows/tests.yml)

A web app that finds flight routes between 3,769 airports over 55,627 connections and draws them on an interactive map. It was built as a team project on data structures and algorithms, so the heap, the queue, the sort and every search are written from scratch in Python.

![The cheapest route from Brisbane to Shymkent, drawn on the map](docs/optimal-route.png)

## Features

| Panel | What it does | How it works |
|---|---|---|
| **Optimal Route** | Finds the cheapest, fastest and shortest routes, and the one with the fewest stops | Dijkstra's algorithm with a binary min-heap |
| **Alternative Routes** | Lists up to 10 routes, cheapest first, within a limit on stops | Yen's K-shortest paths algorithm |
| **Where Can I Go?** | Shows every airport within 1 to 4 flights of a starting point | Breadth-first search with an unrolled linked list as the queue |
| **Multi-City** | Plans one trip through up to 8 stops, in order | Dijkstra's algorithm on each leg |

You can also pick airports by clicking the map, open a timeline of any route, and switch to dark mode.

## Getting started

You need [Python](https://www.python.org/downloads/) 3.10 or newer.

```bash
git clone https://github.com/colossalcap/dsa-airline-project.git
cd dsa-airline-project
python -m venv venv
```

Activate the virtual environment with the command for your system:

| System | Command |
|---|---|
| Windows (PowerShell) | `venv\Scripts\Activate.ps1` |
| Windows (Command Prompt) | `venv\Scripts\activate` |
| macOS or Linux | `source venv/bin/activate` |

Then install the dependencies and start the app:

```bash
pip install -r requirements.txt
python RunApp.py
```

Open <http://127.0.0.1:5000> in your browser. Press `Ctrl + C` in the terminal to stop the app. The map tiles and icons load from the internet, so you need to be online.

## How it works

At startup, the app reads `data/airline_routes.json` into a graph held in memory. Airports are the nodes, and each flight is an edge with a duration, a distance and a price.

- **Distance** is the great-circle distance between the two airports.
- **Price** is an estimate, because the dataset has no fares: $50 per flight, plus $0.12 per km and $0.05 per minute.
- **Total time** is time in the air. It does not include waiting between flights.

| Algorithm | Code | Notes |
|---|---|---|
| Dijkstra | [`dijkstra.py`](app/services/dijkstra.py) | The same search handles all four criteria by changing the edge weight. |
| Yen | [`yen.py`](app/services/yen.py) | Each search respects the limit on stops, and uses the cheapest price left to the destination to skip airports that lead away from it. |
| BFS | [`bfs.py`](app/services/bfs.py) | The queue stores items in linked blocks of 64, so adding and removing are both O(1). |
| Quick Sort | [`sorting.py`](app/services/sorting.py) | Sorts the airport list. A random pivot avoids the worst case on sorted input, and the call depth stays within O(log n). |

![Airports within two flights of Brisbane](docs/reachability.png)

## Project structure

```
├── RunApp.py               Starts the app
├── app/
│   ├── routes/             Home page and JSON API
│   ├── services/           Algorithms and data loading
│   ├── static/             Styles, map library and JavaScript modules
│   └── templates/          The page
├── data/                   Airport and route dataset
├── scripts/                Benchmarks and a one-step setup script
└── tests/                  Automated tests
```

## API

All responses are JSON. `code` is `1` when the request worked, and `0` when it did not, with the reason in `msg`.

| Endpoint | Method | Request body |
|---|---|---|
| `/api/airport_options` | GET | None |
| `/api/get_shortest_route` | POST | `{"start": "SIN", "end": "JFK"}` |
| `/api/alternative_routes` | POST | `{"start": "SIN", "end": "JFK", "max_connections": 2}` |
| `/api/reachability` | POST | `{"start": "SIN", "max_stops": 2}` |
| `/api/multi_city` | POST | `{"itinerary": ["SIN", "NRT", "LAX"]}` |

`max_connections` is the number of stops between the two airports (0 to 5). `max_stops` is the number of flights (1 to 4).

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests compare each algorithm with a simpler, slower way of getting the same answer, such as listing every possible route on small random graphs. They also run the API on the real dataset.

## Benchmarks

```bash
python scripts/Dijkstra_benchmarking/benchmark_pathfinding.py
python scripts/BFS_benchmarking/benchmark_bfs.py
```

The first compares our Dijkstra with a version using Python's `heapq`, Bellman-Ford and BFS. The second compares the BFS queue with a plain Python list. Run `pip install matplotlib` first if you want the second one to redraw its [charts](scripts/BFS_benchmarking/benchmark_results).

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized | On Windows, reinstall Python and tick **Add Python to PATH**. On macOS or Linux, use `python3`. |
| PowerShell says running scripts is disabled | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`, then activate again. |
| `No module named 'flask'` | Activate the virtual environment, then run `pip install -r requirements.txt` again. |
| Port 5000 is already in use | Change the port in `RunApp.py`, for example `app.run(port=5001)`. |

## Team

Built as a team project. See the [contributors](https://github.com/colossalcap/dsa-airline-project/graphs/contributors).
