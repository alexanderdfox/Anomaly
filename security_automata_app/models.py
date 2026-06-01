from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal

Direction = Literal[0, 1, 2, 3]  # 0=N, 1=E, 2=S, 3=W
InjectionMode = Literal["ant", "random"]


@dataclass
class SimulationConfig:
    width: int = 20
    height: int = 12
    ants: int = 3
    steps: int = 20
    corrupt_every: int = 5
    injection_mode: InjectionMode = "ant"
    render_every: int = 1
    max_anomaly_log: int = 200
    seed: int | None = 42

    def validate(self) -> None:
        if self.width < 3 or self.height < 3:
            raise ValueError("width and height must be >= 3")
        if self.ants < 1:
            raise ValueError("ants must be >= 1")
        if self.steps < 1:
            raise ValueError("steps must be >= 1")
        if self.corrupt_every < 1:
            raise ValueError("corrupt_every must be >= 1")
        if self.render_every < 1:
            raise ValueError("render_every must be >= 1")
        if self.max_anomaly_log < 0:
            raise ValueError("max_anomaly_log must be >= 0")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Ant:
    x: int
    y: int
    facing: Direction


@dataclass
class AnomalyEvent:
    step: int
    ant_id: int
    x: int
    y: int
    observed: int
    expected: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class InjectionEvent:
    step: int
    x: int
    y: int
    mode: InjectionMode

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
