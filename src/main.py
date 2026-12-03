"""Point d'entrée principal de la simulation Fly-in."""

import sys

from parser import ParsingValidation
from simulation import Simulation
from zone import Graph


COLORS: dict[str, str] = {
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "cyan": "\033[96m",
    "gray": "\033[90m",
}
RESET = "\033[0m"
DEFAULT_COLORS = {
    "normal": "blue",
    "priority": "cyan",
    "restricted": "yellow",
    "blocked": "red",
}


class Application:
    """Lit les arguments et coordonne le parsing, le calcul et l'affichage."""

    def colorize_move(self, move: str, graph: Graph) -> str:
        """Colorie un mouvement selon la couleur ou le type de destination."""
        dest_name = move.split("-")[-1]
        zone = graph.zones[dest_name]
        color = zone.color or DEFAULT_COLORS[zone.zone_type]
        code = COLORS.get(color.lower(), COLORS["cyan"])
        return f"{code}{move}{RESET}"

    def run(self) -> int:
        """Lance la simulation et retourne le code de sortie du programme."""
        if len(sys.argv) != 2:
            print("Usage: python src/main.py <map_file>", file=sys.stderr)
            return 2

        try:
            parser = ParsingValidation()
            parser.map_parser(sys.argv[1])
            graph = Graph(parser)
            if not graph.is_solvable():
                print(
                    "Error: no path between start_hub and end_hub",
                    file=sys.stderr,
                )
                return 1

            turns = Simulation(graph).run()
            for line in turns:
                if sys.stdout.isatty():
                    line = " ".join(
                        self.colorize_move(move, graph)
                        for move in line.split()
                    )
                print(line)

        except (OSError, UnicodeError, ValueError) as err:
            print(f"Error: {err}", file=sys.stderr)
            return 1
        return 0


if __name__ == "__main__":
    raise SystemExit(Application().run())
