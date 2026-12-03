"""Lecture et validation des cartes de simulation Fly-in."""

from typing import Dict, List, Optional, Set, Tuple, TypedDict


class ZoneData(TypedDict):
    """Décrit une zone en conservant son format dictionnaire."""

    x: int
    y: int
    type: str
    color: Optional[str]
    max_drones: int


ConnectionData = TypedDict(
    "ConnectionData", {"from": str, "to": str, "cap": int}
)


class ParsingValidation:
    """Stocke une carte et vérifie sa syntaxe lors de la lecture."""

    def __init__(self) -> None:
        """Initialise les données d'une carte vide."""
        self.nb_drone: int = 0
        self.zones: Dict[str, ZoneData] = {}
        self.connections: List[ConnectionData] = []
        self.start: str = ""
        self.end: str = ""

    def map_parser(self, filepath: str) -> None:
        """Lit une carte UTF-8 et localise les erreurs de syntaxe.

        Args:
            filepath: Chemin du fichier à lire.

        Raises:
            ValueError: Si la carte ne respecte pas le format du sujet.
            OSError: Si le fichier ne peut pas être ouvert ou lu.
            UnicodeError: Si le fichier n'est pas encodé en UTF-8.
        """
        self.nb_drone = 0
        self.zones = {}
        self.connections = []
        self.start = ""
        self.end = ""
        seen_edges: Set[Tuple[str, str]] = set()
        num = 0

        with open(filepath, "r", encoding="utf-8") as f:
            for num, line in enumerate(f, 1):
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                if ":" not in line:
                    raise ValueError(f"Line {num}: missing ':'")
                key, val = [x.strip() for x in line.split(":", 1)]
                # Le bloc de métadonnées vient après les champs obligatoires.
                field_count = 3 if key in {
                    "start_hub", "end_hub", "hub"
                } else 1
                fields = val.split(maxsplit=field_count)
                val = " ".join(fields[:field_count])
                raw_meta = (
                    fields[field_count] if len(fields) > field_count else ""
                )
                # Métadonnées facultatives dans un unique bloc de crochets.
                meta: Dict[str, str] = {}
                if raw_meta:
                    if (
                        raw_meta.count("[") != 1
                        or raw_meta.count("]") != 1
                        or not raw_meta.startswith("[")
                        or not raw_meta.endswith("]")
                    ):
                        raise ValueError(f"Line {num}: invalid brackets")
                    for item in raw_meta[1:-1].split():
                        if item.count("=") != 1:
                            raise ValueError(
                                f"Line {num}: invalid metadata '{item}'"
                            )
                        k, v = item.split("=", 1)
                        if k in meta:
                            raise ValueError(
                                f"Line {num}: duplicate metadata '{k}'"
                            )
                        meta[k] = v
                # Nombre de drones, sur la première ligne utile.
                if self.nb_drone == 0:
                    self._validate_meta(meta, set(), num)
                    if (
                        key != "nb_drones"
                        or not val.isdecimal()
                        or int(val) <= 0
                    ):
                        raise ValueError(f"Line {num}: invalid nb_drones")
                    self.nb_drone = int(val)
                # Zones et capacités d'occupation.
                elif key in {"start_hub", "end_hub", "hub"}:
                    self._validate_meta(
                        meta,
                        {"zone", "color", "max_drones"},
                        num,
                        ignore_max_drones=key != "hub",
                    )
                    z_type = meta.get("zone", "normal")
                    parts = val.split()
                    if (
                        len(parts) != 3
                        or "-" in parts[0]
                        or parts[0] in self.zones
                    ):
                        raise ValueError(
                            f"Line {num}: invalid or duplicate zone"
                        )
                    try:
                        name, x, y = parts[0], int(parts[1]), int(parts[2])
                    except ValueError as error:
                        raise ValueError(
                            f"Line {num}: invalid coordinates "
                            f"'{parts[1]}' '{parts[2]}'"
                        ) from error
                    if key == "start_hub":
                        if self.start:
                            raise ValueError(
                                f"Line {num}: duplicate start_hub"
                            )
                        self.start = name
                    elif key == "end_hub":
                        if self.end:
                            raise ValueError(
                                f"Line {num}: duplicate end_hub"
                            )
                        self.end = name
                    max_d = (
                        int(meta.get("max_drones", "1"))
                        if key == "hub" else self.nb_drone
                    )

                    self.zones[name] = {
                        "x": x,
                        "y": y,
                        "type": z_type,
                        "color": meta.get("color"),
                        "max_drones": max_d,
                    }
                # Connexions bidirectionnelles, sans doublons.
                elif key == "connection":
                    self._validate_meta(meta, {"max_link_capacity"}, num)
                    if val.count("-") != 1:
                        raise ValueError(f"Line {num}: invalid connection")
                    z1, z2 = [z.strip() for z in val.split("-")]
                    edge = (min(z1, z2), max(z1, z2))
                    if (
                        z1 not in self.zones
                        or z2 not in self.zones
                        or z1 == z2
                        or edge in seen_edges
                    ):
                        raise ValueError(
                            f"Line {num}: unknown or duplicate connection"
                        )
                    seen_edges.add(edge)
                    cap = int(meta.get("max_link_capacity", "1"))
                    self.connections.append({"from": z1, "to": z2, "cap": cap})

                else:
                    raise ValueError(f"Line {num}: unknown prefix '{key}'")

        if not (self.nb_drone and self.start and self.end):
            raise ValueError(
                f"Line {num + 1}: incomplete file "
                "(missing nb_drones, start_hub or end_hub)"
            )

    def _validate_meta(
        self,
        meta: Dict[str, str],
        allowed_keys: Set[str],
        num: int,
        ignore_max_drones: bool = False,
    ) -> None:
        """Valide les métadonnées et ignore la capacité de départ/arrivée."""
        for k, v in meta.items():
            if k not in allowed_keys or not v:
                raise ValueError(
                    f"Line {num}: disallowed or empty metadata '{k}'"
                )
            if k == "zone" and v not in {
                "normal", "blocked", "restricted", "priority"
            }:
                raise ValueError(f"Line {num}: invalid zone type '{v}'")
            if k == "max_drones" and ignore_max_drones:
                continue
            if k in {"max_drones", "max_link_capacity"}:
                if not v.isdecimal() or int(v) <= 0:
                    raise ValueError(
                        f"Line {num}: '{k}' must be a positive integer"
                    )
