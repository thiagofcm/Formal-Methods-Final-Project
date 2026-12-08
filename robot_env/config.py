"""Environment configuration: dataclasses, YAML loading and validation.

A configuration fully determines the MDP (layout, corridor energy-cost
distributions, battery capacity, initial state). Room positions are only
used by the visualization.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml

PROB_TOLERANCE = 1e-9


class ConfigError(ValueError):
    """Raised when a configuration is malformed or inconsistent."""


@dataclass(frozen=True)
class RoomConfig:
    name: str
    charger: bool = False
    pos: tuple[float, float] | None = None  # normalized [0, 1] drawing coordinates


@dataclass(frozen=True)
class CorridorConfig:
    """Bidirectional corridor with a symmetric energy-cost distribution."""

    endpoints: tuple[str, str]
    cost_distribution: tuple[tuple[int, float], ...]  # ((cost, probability), ...) sorted by cost


@dataclass(frozen=True)
class EnvConfig:
    rooms: tuple[RoomConfig, ...]
    corridors: tuple[CorridorConfig, ...]
    battery_capacity: int
    initial_location: str
    initial_battery: int
    max_steps: int | None = None  # optional episode truncation

    def __post_init__(self) -> None:
        _validate(self)

    @property
    def room_names(self) -> tuple[str, ...]:
        return tuple(r.name for r in self.rooms)

    def with_initial(self, location: str | None = None, battery: int | None = None) -> "EnvConfig":
        """Return a copy with a different initial location and/or battery."""
        return EnvConfig(
            rooms=self.rooms,
            corridors=self.corridors,
            battery_capacity=self.battery_capacity,
            initial_location=self.initial_location if location is None else location,
            initial_battery=self.initial_battery if battery is None else battery,
            max_steps=self.max_steps,
        )

    # ------------------------------------------------------------------ parsing
    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EnvConfig":
        try:
            battery = data["battery"]
            initial = data["initial"]
            rooms_raw = data["rooms"]
            corridors_raw = data["corridors"]
        except (KeyError, TypeError) as exc:
            raise ConfigError(f"missing top-level section: {exc}") from None

        if not isinstance(rooms_raw, Mapping) or not rooms_raw:
            raise ConfigError("'rooms' must be a non-empty mapping of room name -> properties")
        rooms = []
        for name, props in rooms_raw.items():
            props = props or {}
            pos = props.get("pos")
            rooms.append(
                RoomConfig(
                    name=str(name),
                    charger=bool(props.get("charger", False)),
                    pos=None if pos is None else (float(pos[0]), float(pos[1])),
                )
            )

        corridors = []
        for i, c in enumerate(corridors_raw or []):
            try:
                a, b = c["between"]
                dist = c["cost"]
            except (KeyError, TypeError, ValueError):
                raise ConfigError(
                    f"corridor #{i}: expected {{between: [U, V], cost: {{cost: prob, ...}}}}"
                ) from None
            if not isinstance(dist, Mapping) or not dist:
                raise ConfigError(f"corridor {a}-{b}: 'cost' must be a non-empty mapping cost -> prob")
            pairs = []
            for cost, prob in dist.items():
                if isinstance(cost, bool) or not isinstance(cost, int):
                    raise ConfigError(f"corridor {a}-{b}: cost {cost!r} must be an integer")
                pairs.append((cost, float(prob)))
            corridors.append(
                CorridorConfig(endpoints=(str(a), str(b)), cost_distribution=tuple(sorted(pairs)))
            )

        return cls(
            rooms=tuple(rooms),
            corridors=tuple(corridors),
            battery_capacity=battery.get("capacity") if isinstance(battery, Mapping) else None,
            initial_location=str(initial.get("location")),
            initial_battery=initial.get("battery"),
            max_steps=data.get("max_steps"),
        )


def load_config(path: str | Path) -> EnvConfig:
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return EnvConfig.from_dict(data)


# ---------------------------------------------------------------------- validation
def _is_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _validate(cfg: EnvConfig) -> None:
    names = [r.name for r in cfg.rooms]
    if len(set(names)) != len(names):
        raise ConfigError("room names must be unique")
    if not any(r.charger for r in cfg.rooms):
        raise ConfigError("at least one room must be a charging station (charger: true)")

    if not _is_int(cfg.battery_capacity) or cfg.battery_capacity <= 0:
        raise ConfigError("battery.capacity must be a positive integer")
    if cfg.initial_location not in names:
        raise ConfigError(f"initial location {cfg.initial_location!r} is not a room")
    if not _is_int(cfg.initial_battery) or not 0 <= cfg.initial_battery <= cfg.battery_capacity:
        raise ConfigError(f"initial battery must be an integer in [0, {cfg.battery_capacity}]")
    if cfg.max_steps is not None and (not _is_int(cfg.max_steps) or cfg.max_steps <= 0):
        raise ConfigError("max_steps must be a positive integer or null")

    seen: set[frozenset[str]] = set()
    for c in cfg.corridors:
        a, b = c.endpoints
        for end in (a, b):
            if end not in names:
                raise ConfigError(f"corridor {a}-{b}: unknown room {end!r}")
        if a == b:
            raise ConfigError(f"corridor {a}-{b}: self-loops are not allowed")
        key = frozenset((a, b))
        if key in seen:
            raise ConfigError(f"corridor {a}-{b} is declared more than once")
        seen.add(key)

        costs = [cost for cost, _ in c.cost_distribution]
        if len(set(costs)) != len(costs):
            raise ConfigError(f"corridor {a}-{b}: duplicate cost values")
        for cost, prob in c.cost_distribution:
            if not _is_int(cost) or cost < 0:
                raise ConfigError(f"corridor {a}-{b}: cost {cost!r} must be a non-negative integer")
            if not 0.0 < prob <= 1.0:
                raise ConfigError(f"corridor {a}-{b}: probability {prob} must be in (0, 1]")
        total = sum(p for _, p in c.cost_distribution)
        if abs(total - 1.0) > PROB_TOLERANCE:
            raise ConfigError(f"corridor {a}-{b}: probabilities sum to {total}, expected 1")
