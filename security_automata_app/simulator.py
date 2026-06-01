from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from .models import AnomalyEvent, Ant, InjectionEvent, SimulationConfig

Grid = list[list[int]]


@dataclass
class SimulationResult:
    config: SimulationConfig
    total_steps: int
    total_injections: int
    total_anomalies_detected: int
    final_alive_cells: int
    injections: list[InjectionEvent]
    anomalies: list[AnomalyEvent]

    def to_dict(self) -> dict[str, Any]:
        return {
            "config": self.config.to_dict(),
            "total_steps": self.total_steps,
            "total_injections": self.total_injections,
            "total_anomalies_detected": self.total_anomalies_detected,
            "final_alive_cells": self.final_alive_cells,
            "injections": [i.to_dict() for i in self.injections],
            "anomalies": [a.to_dict() for a in self.anomalies],
        }


class SecurityAutomataSimulator:
    def __init__(self, cfg: SimulationConfig) -> None:
        self.cfg = cfg
        self.cfg.validate()
        self.rng = random.Random(cfg.seed)
        self.expected = self._initialize_grid()
        self.actual = [row[:] for row in self.expected]
        self.ants = self._initialize_ants()
        self.trail = [[False for _ in range(cfg.width)] for _ in range(cfg.height)]
        self.anomaly_events: list[AnomalyEvent] = []
        self.injections: list[InjectionEvent] = []

    def run(self, quiet: bool = False) -> SimulationResult:
        if not quiet:
            self._print_header()

        for step in range(1, self.cfg.steps + 1):
            self.expected = self._evolve_life(self.expected)
            self.actual = self._evolve_life(self.actual)

            if step % self.cfg.corrupt_every == 0:
                injected = self._inject_anomaly(step)
                self.injections.append(injected)
                if not quiet:
                    print(f"[inject] step={step} mode={injected.mode} cell=({injected.x},{injected.y})")

            step_events = self._ant_step(step)
            self.anomaly_events.extend(step_events)

            if not quiet:
                for event in step_events[: self.cfg.max_anomaly_log]:
                    print(
                        f"[anomaly] step={event.step} ant={event.ant_id} "
                        f"cell=({event.x},{event.y}) observed={event.observed} expected={event.expected}"
                    )
                if len(step_events) > self.cfg.max_anomaly_log:
                    print(
                        f"[anomaly] step={step} ... {len(step_events) - self.cfg.max_anomaly_log} additional events suppressed"
                    )

                if step % self.cfg.render_every == 0:
                    print(f"\nStep {step}")
                    self.print_grid(self.actual, "System Grid:")
                    print()

        return SimulationResult(
            config=self.cfg,
            total_steps=self.cfg.steps,
            total_injections=len(self.injections),
            total_anomalies_detected=len(self.anomaly_events),
            final_alive_cells=sum(sum(row) for row in self.actual),
            injections=self.injections,
            anomalies=self.anomaly_events,
        )

    def _print_header(self) -> None:
        print("Security automata simulation")
        print("Legend: '#' = 1/alive, '.' = 0/dead")
        print(
            f"Config: width={self.cfg.width} height={self.cfg.height} ants={self.cfg.ants} "
            f"steps={self.cfg.steps} corrupt_every={self.cfg.corrupt_every} "
            f"injection_mode={self.cfg.injection_mode}\n"
        )

    def _initialize_grid(self) -> Grid:
        g = [[0 for _ in range(self.cfg.width)] for _ in range(self.cfg.height)]
        seed = [(1, 1), (2, 2), (3, 0), (3, 1), (3, 2), (7, 9), (7, 10), (8, 9), (8, 10)]
        for y, x in seed:
            g[y % self.cfg.height][x % self.cfg.width] = 1
        return g

    def _initialize_ants(self) -> list[Ant]:
        ants: list[Ant] = []
        for i in range(1, self.cfg.ants + 1):
            ants.append(Ant(x=(i * 4) % self.cfg.width, y=(i * 3) % self.cfg.height, facing=0))
        return ants

    def _neighbors(self, g: Grid, x: int, y: int) -> int:
        total = 0
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                total += g[(y + dy) % self.cfg.height][(x + dx) % self.cfg.width]
        return total

    def _evolve_life(self, g: Grid) -> Grid:
        nxt = [[0 for _ in range(self.cfg.width)] for _ in range(self.cfg.height)]
        for y in range(self.cfg.height):
            for x in range(self.cfg.width):
                n = self._neighbors(g, x, y)
                if g[y][x] == 1:
                    nxt[y][x] = 1 if n in (2, 3) else 0
                else:
                    nxt[y][x] = 1 if n == 3 else 0
        return nxt

    def _inject_anomaly(self, step: int) -> InjectionEvent:
        if self.cfg.injection_mode == "ant":
            target_ant = self.ants[(step // self.cfg.corrupt_every) % len(self.ants)]
            x, y = target_ant.x, target_ant.y
        else:
            x, y = self.rng.randrange(self.cfg.width), self.rng.randrange(self.cfg.height)
        self.actual[y][x] = 0 if self.actual[y][x] else 1
        return InjectionEvent(step=step, x=x, y=y, mode=self.cfg.injection_mode)

    def _move_forward(self, ant: Ant) -> None:
        if ant.facing == 0:
            ant.y = (ant.y - 1) % self.cfg.height
        elif ant.facing == 1:
            ant.x = (ant.x + 1) % self.cfg.width
        elif ant.facing == 2:
            ant.y = (ant.y + 1) % self.cfg.height
        else:
            ant.x = (ant.x - 1) % self.cfg.width

    def _ant_step(self, step: int) -> list[AnomalyEvent]:
        events: list[AnomalyEvent] = []
        for idx, ant in enumerate(self.ants, start=1):
            observed = self.actual[ant.y][ant.x]
            expected = self.expected[ant.y][ant.x]
            if observed != expected:
                events.append(
                    AnomalyEvent(
                        step=step,
                        ant_id=idx,
                        x=ant.x,
                        y=ant.y,
                        observed=observed,
                        expected=expected,
                    )
                )
                self.actual[ant.y][ant.x] = expected

            ant.facing = (ant.facing + 1) % 4 if self.trail[ant.y][ant.x] else (ant.facing - 1) % 4
            self.trail[ant.y][ant.x] = not self.trail[ant.y][ant.x]
            self._move_forward(ant)
        return events

    @staticmethod
    def print_grid(g: Grid, title: str) -> None:
        print(title)
        for row in g:
            print("".join("#" if c else "." for c in row))
