*This project has been created as part of the 42 curriculum by eolivier.*

# Fly-in

## Description

Fly-in routes a fleet of drones from a start hub to an end hub through an
undirected graph. Drones move simultaneously, while respecting zone capacities,
connection capacities and movement costs. This project implements the mandatory
part only.

The program prints one line per simulation turn. Each token describes a movement:
`D1-roof` means that drone 1 reaches `roof`. A restricted destination takes two
turns: `D1-start-roof` first places the drone on the connection, then `D1-roof`
confirms its arrival on the next turn. Waiting and already delivered drones are
omitted.

## Instructions

Requirements: Python 3.10 or later, Make and
[uv](https://docs.astral.sh/uv/getting-started/installation/).
There are no third-party runtime dependencies. Flake8 and mypy are development
dependencies, installed in `.venv` from `uv.lock`.

Run these commands from the project directory:

```sh
make install
make run
make run MAP=maps/medium_02_circular_loop.txt
uv run python src/main.py maps/example.txt
```

`make run` uses `maps/easy_01_linear_path.txt` by default. You can also run
`python3 src/main.py maps/example.txt` directly with Python 3.10 or later.

```sh
make lint
make lint-strict
make debug MAP=maps/example.txt
make clean
```

`lint` runs flake8 and mypy with the subject's required flags. `lint-strict` adds
mypy's strict checks. `debug` opens pdb (`n`: next line, `c`: continue, `q`: quit).
`clean` removes Python and analysis caches while keeping the virtual environment.

Errors are written in English to standard error. Parsing errors include a line
number and a cause. A valid but disconnected map is reported as unsolvable.
Exit codes are 0 for success, 1 for an input or routing error, and 2 for incorrect
command-line usage.

## Input and example

The first non-comment line declares a positive drone count. Define exactly one
start hub and one end hub, unique zone names and integer coordinates. Connections
must refer to previously declared zones. Names cannot contain spaces or dashes;
`#` starts a comment. Metadata is optional and follows the required fields inside
one bracket block. Tags may appear in any order.

The following map is provided as `maps/example.txt`:

```text
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: middle 1 0 [color=blue]
end_hub: goal 2 0 [color=yellow]
connection: start-middle
connection: middle-goal
```

Expected output from `python3 src/main.py maps/example.txt`:

```text
D1-middle
D1-goal D2-middle
D2-goal
```

Zones default to `zone=normal` and `max_drones=1`. A `restricted` destination costs
two turns, a `priority` destination costs one turn and is preferred when search
scores tie, and a `blocked` zone cannot be entered. Links default to
`max_link_capacity=1`. Start and end hubs have unlimited occupancy; their
`max_drones` metadata is ignored. A connection cannot be repeated in either
direction.

## Algorithm and implementation

The implementation uses classes and Python's standard library, without a graph
library. Python source files are stored in `src/` and map files in `maps/`.

| File | Responsibility |
| --- | --- |
| `src/parser.py` | `ParsingValidation` reads the file and validates its syntax and metadata. |
| `src/zone.py` | `Zone`, `Connection` and `Graph` build the network; BFS checks reachability. |
| `src/simulation.py` | `Drone` stores positions; `Simulation` plans routes and replays turns. |
| `src/main.py` | `Application` handles arguments, errors and terminal output. |

The scheduler works in three steps:

1. **Distances:** reverse Dijkstra computes the minimum travel time from every
   reachable zone to the end. Edge weights use the destination's movement cost.
   These distances are computed once and reused for every drone.
2. **Reservations:** for each drone, A* searches states `(zone, turn)`, considering
   both waiting and movement. The Dijkstra distance estimates the remaining cost.
   The search checks reservations left by earlier drones and reserves the complete
   route before planning the next drone. Priority zones break equal search scores.
3. **Replay:** the reserved routes become simultaneous movement lines. Waiting
   drones occupy their zone. A departing drone frees its place during that turn.
   Restricted transit reserves the link on departure and the destination on the
   following turn, so the link can be reused on the arrival turn.

The fixed drone order keeps the scheduler understandable and avoids changing
previously planned routes. It reaches the reference turn counts on the nine
supplied mandatory maps, but does not guarantee a globally optimal schedule on
every possible map.

For V zones and E connections, BFS costs O(V + E) and Dijkstra costs
O((V + E) log V). Each drone performs a separate search over zone-and-turn states.
If that search visits S states and considers A transitions, its cost is
O((S + A) log S), with O(S) search memory. Longer schedules and larger fleets
increase the search space and reservation storage. Complete routes are not cached
because the available capacities change after each drone.

The included mandatory maps have these reference turn counts:

| Maps, in numbered order | Turns |
| --- | --- |
| Easy | 4, 4, 4 |
| Medium | 8, 10, 6 |
| Hard | 13, 16, 26 |

## Visual representation

In a terminal, movement tokens use the destination zone's `color` metadata.
Supported display names are red, green, yellow, blue, magenta, cyan and gray.
Other single-word color names remain valid input and display as cyan.
Without an explicit color, normal zones display blue, priority zones cyan and
restricted zones yellow. This makes destinations and restricted transit visible
while keeping the required movement format. When output is redirected or piped,
ANSI colors are disabled, making the schedule easy to save and check.

## Resources

- Fly-in subject, version 2.0: input grammar, simulation rules and reference maps.
- [Python heapq documentation](https://docs.python.org/3/library/heapq.html):
  priority queues used by Dijkstra and A*.
- [Python collections documentation](https://docs.python.org/3/library/collections.html#collections.deque):
  the deque used by BFS.
- [MIT 6.006, Dijkstra](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/lecture-13-dijkstra/):
  weighted shortest-path search.
- [Stanford CS221, search](https://web.stanford.edu/class/archive/cs/cs221/cs221.1196/lectures/search2.pdf):
  heuristic search and A*.

**AI use:** OpenAI Codex assisted with explaining the subject, reviewing and fixing
the parser and graph classes, configuring flake8/mypy and writing this README.
