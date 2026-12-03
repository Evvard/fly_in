"""Moteur de simulation et calcul des distances pour Fly-in."""

import heapq

from zone import Connection, Graph, Zone


class Drone:
    """Represent a drone with its current position."""

    def __init__(self, drone_id: int, start_zone: Zone) -> None:
        """Initialize the drone in the starting zone."""
        self.name: str = f"D{drone_id}"
        self.zone: Zone = start_zone
        # Destination during the first turn of a restricted route.
        self.transit: Zone | None = None


class Simulation:
    """Prepare distances and manage drone movement."""

    def __init__(self, graph: Graph) -> None:
        """Create the drone fleet and calculate distances to the exit."""
        self.graph: Graph = graph
        self.drones: list[Drone] = [
            Drone(i, graph.start) for i in range(1, graph.nb_drones + 1)
        ]
        self.dist: dict[Zone, float] = self._dijkstra()

    def _dijkstra(self) -> dict[Zone, float]:
        """Calculate the minimum number of turns from each zone to end."""
        dist: dict[Zone, float] = {
            zone: float("inf") for zone in self.graph.zones.values()
        }
        dist[self.graph.end] = 0.0

        # Priority queue: (cost, unique counter, zone)
        step = 0
        pq: list[tuple[float, int, Zone]] = [(0.0, step, self.graph.end)]

        while pq:
            cost, _, curr = heapq.heappop(pq)
            if cost > dist[curr]:
                continue

            for conn in curr.connections:
                prev = conn.get_other(curr)
                if prev.zone_type == "blocked":
                    continue

                # The cost depends on the destination, even on a reverse route.
                new_cost = cost + curr.move_cost
                if new_cost < dist[prev]:
                    dist[prev] = new_cost
                    step += 1
                    heapq.heappush(pq, (new_cost, step, prev))

        return dist

    def _find_route(
        self,
        zone_used: dict[tuple[Zone, int], int],
        link_used: dict[tuple[Connection, int], int],
    ) -> list[tuple[Zone, int, Connection | None]]:
        """Find an available route, including the zone and arrival turn."""
        start = (self.graph.start, 0)
        visited: set[tuple[Zone, int]] = {start}
        previous: dict[
            tuple[Zone, int], tuple[tuple[Zone, int], Connection | None]
        ] = {}
        counter = 0
        queue: list[tuple[float, int, int, Zone, int]] = [
            (self.dist[self.graph.start], 1, counter, self.graph.start, 0)
        ]

        while queue:
            _, _, _, current, turn = heapq.heappop(queue)
            if current == self.graph.end:
                route: list[tuple[Zone, int, Connection | None]] = []
                state = (current, turn)
                while state != start:
                    before, connection = previous[state]
                    route.append((state[0], state[1], connection))
                    state = before
                route.reverse()
                return route

            # Wait one turn or use a connection.
            options: list[tuple[Zone, Connection | None]] = [(current, None)]
            options.extend(
                (connection.get_other(current), connection)
                for connection in current.connections
            )
            for target, connection in options:
                if target.zone_type == "blocked":
                    continue
                if self.dist[target] == float("inf"):
                    continue
                duration = target.move_cost if connection is not None else 1
                arrival = turn + duration
                state = (target, arrival)
                if state in visited:
                    continue
                if target not in (self.graph.start, self.graph.end):
                    if zone_used.get(state, 0) >= target.max_drones:
                        continue
                if connection is not None:
                    # The link is available from the transit's arrival turn.
                    used = link_used.get((connection, turn + 1), 0)
                    if used >= connection.capacity:
                        continue

                visited.add(state)
                previous[state] = ((current, turn), connection)
                counter += 1
                heapq.heappush(queue, (
                    arrival + self.dist[target],
                    int(target.zone_type != "priority"),
                    counter, target, arrival,
                ))

        raise ValueError("No available route to end_hub")

    def run(self) -> list[str]:
        """Reserve routes, then apply movements turn by turn."""
        if not self.graph.is_solvable():
            raise ValueError("No path between start_hub and end_hub")

        zone_used: dict[tuple[Zone, int], int] = {}
        link_used: dict[tuple[Connection, int], int] = {}
        schedule: dict[int, list[tuple[Drone, Zone, bool]]] = {}

        for drone in self.drones:
            if drone.zone == self.graph.end:
                continue
            route = self._find_route(zone_used, link_used)
            for target, arrival, connection in route:
                if target not in (self.graph.start, self.graph.end):
                    state = (target, arrival)
                    zone_used[state] = zone_used.get(state, 0) + 1
                if connection is None:
                    continue

                departure = arrival - target.move_cost + 1
                key = (connection, departure)
                link_used[key] = link_used.get(key, 0) + 1
                if target.zone_type == "restricted":
                    schedule.setdefault(departure, []).append(
                        (drone, target, True)
                    )
                schedule.setdefault(arrival, []).append((drone, target, False))

        output: list[str] = []
        for turn in range(1, max(schedule, default=0) + 1):
            moves: list[str] = []
            for drone, target, in_transit in schedule.get(turn, []):
                if in_transit:
                    drone.transit = target
                    moves.append(
                        f"{drone.name}-{drone.zone.name}-{target.name}"
                    )
                else:
                    drone.zone = target
                    drone.transit = None
                    moves.append(f"{drone.name}-{target.name}")
            output.append(" ".join(moves))
        return output
