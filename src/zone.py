"""Object-oriented model of the zone network and path validation."""

from collections import deque

from parser import ParsingValidation


class Zone:
    """Represent a network hub with its neighbors and capacity."""

    def __init__(
        self,
        name: str,
        x: int,
        y: int,
        zone_type: str,
        color: str | None,
        max_drones: int,
    ) -> None:
        """Initialize a zone."""
        self.name: str = name
        self.x: int = x
        self.y: int = y
        self.zone_type: str = zone_type
        self.color: str | None = color
        self.max_drones: int = max_drones
        self.connections: list["Connection"] = []

    def add_connection(self, connection: "Connection") -> None:
        """Add a connection linked to this zone."""
        self.connections.append(connection)

    @property
    def move_cost(self) -> int:
        """Return the cost in turns to enter this zone."""
        if self.zone_type == "restricted":
            return 2
        return 1


class Connection:
    """Represent a bidirectional link between two Zone objects."""

    def __init__(self, zone1: Zone, zone2: Zone, capacity: int) -> None:
        """Initialize the connection."""
        self.zone1: Zone = zone1
        self.zone2: Zone = zone2
        self.capacity: int = capacity

    def get_other(self, current: Zone) -> Zone:
        """Return the zone at the other end of the link."""
        if current == self.zone1:
            return self.zone2
        if current == self.zone2:
            return self.zone1
        raise ValueError("Zone does not belong to this connection")


class Graph:
    """Contain all zones and validate accessibility."""

    def __init__(self, parser: ParsingValidation) -> None:
        """Build the graph from the parser's validated data."""
        self.nb_drones: int = parser.nb_drone
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []

        # Create zones from the parser data.
        for name, zone_data in parser.zones.items():
            self.zones[name] = Zone(
                name=name,
                x=zone_data["x"],
                y=zone_data["y"],
                zone_type=zone_data["type"],
                color=zone_data["color"],
                max_drones=zone_data["max_drones"],
            )

        self.start: Zone = self.zones[parser.start]
        self.end: Zone = self.zones[parser.end]

        # Link each connection to its two zones.
        for connection_data in parser.connections:
            zone1 = self.zones[connection_data["from"]]
            zone2 = self.zones[connection_data["to"]]
            connection = Connection(zone1, zone2, connection_data["cap"])
            self.connections.append(connection)
            zone1.add_connection(connection)
            zone2.add_connection(connection)

    def is_solvable(self) -> bool:
        """Use BFS to check whether a valid path exists from start to end."""
        if (
            self.start.zone_type == "blocked"
            or self.end.zone_type == "blocked"
        ):
            return False

        visited: set[Zone] = {self.start}
        queue: deque[Zone] = deque([self.start])

        while queue:
            current = queue.popleft()
            if current == self.end:
                return True

            for connection in current.connections:
                neighbor = connection.get_other(current)
                if neighbor in visited or neighbor.zone_type == "blocked":
                    continue
                visited.add(neighbor)
                queue.append(neighbor)
        return False
