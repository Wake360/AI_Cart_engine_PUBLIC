from __future__ import annotations

import copy
import math
import random
import string
from typing import Any, Sequence

import numpy as np

# Neuronová síť s mapou. Mozek si za jízdy kreslí mapu: zná svou polohu a z devíti paprsků si zapisuje,
# které hrany dlaždic jsou zeď a které jsou volné. Z mapy pozná trasu několik dlaždic dopředu.
# Síť potom dostane 12 běžných vstupů (9 paprsků, odmocnina vzdálenosti vpředu, rychlost / 100, konstanta 1)
# a 5 vstupů z mapy: směr příští zatáčky před ní, směr zatáčky v ní, její blízkost, směr té další a jejich vztah.
# výstup = W @ vstupy + V @ tanh(U @ vstupy); výstupy: plyn, brzda, doleva, doprava
T = 80                                  # dlaždice v px
QUANT = math.radians(100.0) / 45.0      # auto se otáčí jen po těchto krocích
RAYS = np.radians([-90, -45, -20, -5, 0, 5, 20, 45, 90])
N_MAP = 5
N_FEATURES = len(RAYS) + 3 + N_MAP
SHAPES = {"W": (4, N_FEATURES), "U": (8, N_FEATURES), "V": (4, 8)}
MAP_GAIN = 2.0                          # vstupy z mapy mají podobnou velikost jako paprsky


def centre(tile: tuple[int, int]) -> np.ndarray:
    return np.array([(tile[1] + 0.5) * T, (tile[0] + 0.5) * T])


class MozekSitMapa:
    def __init__(self) -> None:
        self.score = 0.0
        self.x = self.y = self.speed = 0.0
        self.tiles: list[tuple[int, int]] = []
        self.progress = 0
        self.progress_time = 0.0
        self.init_param()
        self.reset()

    def init_param(self) -> None:
        self.W = np.zeros(SHAPES["W"])
        self.W[0, [9, 10, 11]] = 2.2, -2.0, 0.1         # plyn podle volné dráhy vpředu a rychlosti
        for left, right, weight in ((7, 1, 1.0), (6, 2, 0.5), (8, 0, 0.3)):
            self.W[2, [left, right]] = weight, -weight   # zatáčet tam, kde je víc místa
            self.W[3, [left, right]] = -weight, weight
        self.W[2:, 11] = 0.45
        self.U = np.zeros(SHAPES["U"])
        self.V = np.zeros(SHAPES["V"])
        self.sigma = 0.05
        self.NAME = "MozekSitMapa"
        self.store()

    def reset(self) -> None:
        """Paměť jedné jízdy."""
        self.previous: tuple[float, float] | None = None
        self.heading = math.pi                      # start je vždy směrem doleva
        self.route = [(8, 4), (8, 3)]               # dlaždice (řádek, sloupec) od startu
        self.at = 0                                 # kde na trase auto je
        self.votes: dict[tuple, list[int]] = {}     # hrana -> [kolikrát volná, kolikrát zeď]

    # ---------- mapa ----------
    def vote(self, axis: int, line: int, along: int, kind: int) -> None:
        a, b = ((along, line - 1), (along, line)) if axis == 0 else ((line - 1, along), (line, along))
        self.votes.setdefault((a, b), [0, 0])[kind] += 1

    def state(self, a: tuple[int, int], b: tuple[int, int]) -> int:
        """1 = hrana mezi dlaždicemi je volná, -1 = zeď, 0 = nevíme."""
        free, wall = self.votes.get((min(a, b), max(a, b)), (0, 0))
        return 1 if free >= 2 and free > 4 * wall else -1 if wall >= 2 and wall > 4 * free else 0

    def see(self, rays: np.ndarray) -> None:
        x, y = self.x, self.y
        for rel, tiles in zip(RAYS, rays):
            length = tiles * T
            if not 2 < length < 1200:
                continue
            ux, uy = math.cos(self.heading + rel), -math.sin(self.heading + rel)
            for axis, (o, u, po, pu) in enumerate(((x, ux, y, uy), (y, uy, x, ux))):
                if abs(u) < 1e-6:
                    continue
                lo, hi = sorted((o / T, (o + u * length) / T))
                for line in range(math.floor(lo) + 1, math.floor(hi) + 1):    # hrany, které paprsek přeletěl
                    t = (line * T - o) / u
                    across = po + pu * t
                    edge = 8 + 0.04 * t                                       # rohům se vyhnout
                    if t < length - 6 and edge < across % T < T - edge:
                        self.vote(axis, line, int(across // T), 0)
            hx, hy = x + ux * length, y + uy * length                         # kde paprsek narazil
            fx, fy = min(hx % T, T - hx % T), min(hy % T, T - hy % T)
            if length < 400:
                if fx < 5 and fy > 10:
                    self.vote(0, round(hx / T), int(hy // T), 1)
                elif fy < 5 and fx > 10:
                    self.vote(1, round(hy / T), int(hx // T), 1)

    def locate(self) -> None:
        here, route = (int(self.y // T), int(self.x // T)), self.route
        was = route[self.at]
        if here == was:
            return
        if here in route[self.at + 1:self.at + 3]:
            self.at = route.index(here, self.at + 1)
        else:                                       # auto vjelo jinam, než mapa čekala: trasu stavíme odtud
            self.votes[(min(was, here), max(was, here))] = [99, 0]
            self.route = route[:self.at + 1] + [here]
            self.at += 1

    def extend(self) -> None:
        while len(self.route) - self.at < 9:
            before, last = self.route[-2], self.route[-1]
            options = [n for n in ((last[0] - 1, last[1]), (last[0] + 1, last[1]), (last[0], last[1] - 1),
                                   (last[0], last[1] + 1)) if n != before and 0 <= n[0] < 10 and 0 <= n[1] < 10]
            free = [n for n in options if self.state(last, n) > 0]
            maybe = [n for n in options if self.state(last, n) >= 0]
            if len(free) == 1:
                self.route.append(free[0])
            elif not free and len(maybe) == 1:      # dvě ze tří hran jsou zeď, třetí musí být výjezd
                self.route.append(maybe[0])
            else:
                return

    def map_features(self) -> list[float]:
        """Příští dvě zatáčky na známé trase: směr (+1 doleva, -1 doprava), blízkost a jejich vztah."""
        route, at = self.route, self.at
        corners = []                                # (pořadí dlaždice na trase, směr)
        for i in range(at, len(route) - 1):
            a = centre(route[i - 1]) if i else centre((8, 5))
            b, c = centre(route[i]), centre(route[i + 1])
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if abs(cross) > 1.0:
                corners.append((i, -1.0 if cross > 0 else 1.0))
                if len(corners) == 2:
                    break
        if not corners:
            return [0.0] * N_MAP
        first, turn1 = corners[0]
        distance = 0.0                              # dlaždic od auta ke vjezdu do zatáčky
        if first > at:
            along = (centre(route[at + 1]) - centre(route[at])) / T
            distance = max(0.0, first - at - 0.5 - float((np.array([self.x, self.y]) - centre(route[at])) @ along) / T)
        near = max(0.0, 1.0 - distance / 2.0)
        inside = float(first == at)                 # auto už je v dlaždici zatáčky
        turn2 = together = 0.0
        if len(corners) == 2:
            turn2 = corners[1][1]
            together = turn1 * turn2 * max(0.0, 1.0 - (corners[1][0] - first - 1) / 2.0)
        return [turn1 * near * (1.0 - inside), turn1 * inside, near, turn2, together]

    def decide(self, data: Sequence[float]) -> np.ndarray:
        x, y = self.x, self.y
        if self.previous is not None:
            dx, dy = x - self.previous[0], y - self.previous[1]
            if dx * dx + dy * dy > 900:             # skok zpět na start = nová jízda
                self.reset()
            elif dx * dx + dy * dy > 1e-9:          # směr jízdy z pohybu, zaokrouhlený na krok otáčení
                self.heading = math.pi + round((math.atan2(-dy, dx) - math.pi) / QUANT) * QUANT
        self.previous = (x, y)
        rays = np.zeros(len(RAYS))
        values = np.asarray(data, dtype=float).ravel()[:len(RAYS)]
        rays[:values.size] = values
        if rays.any():
            self.see(rays)
        self.locate()
        self.extend()
        features = np.concatenate([rays, [math.sqrt(max(rays[4], 0.0)), self.speed / 100.0, 1.0],
                                   MAP_GAIN * np.array(self.map_features())])
        return self.W @ features + self.V @ np.tanh(self.U @ features)

    # ---------- rozhraní hry ----------
    def mutate(self) -> None:
        self.sigma = float(np.clip(self.sigma * np.exp(0.3 * np.random.randn()), 0.002, 0.3))
        for key in SHAPES:
            value = getattr(self, key)
            setattr(self, key, value + self.sigma * np.random.randn(*value.shape))
        self.NAME = "MozekSitMapa_" + "".join(random.choices(string.ascii_letters + string.digits, k=4))
        self.store()

    def store(self) -> None:
        self.parameters = copy.deepcopy({"W": self.W, "U": self.U, "V": self.V, "sigma": self.sigma, "NAME": self.NAME})

    def get_parameters(self) -> dict[str, Any]:
        self.store()
        return copy.deepcopy(self.parameters)

    def set_parameters(self, parameters: Any) -> None:
        loaded = {key: np.array(parameters[key], dtype=float, copy=True) for key in SHAPES}
        for key, shape in SHAPES.items():
            if loaded[key].shape != shape or not np.isfinite(loaded[key]).all():
                raise ValueError(f"{key} musí být konečná matice tvaru {shape}.")
        sigma = float(np.asarray(parameters["sigma"]))
        if not np.isfinite(sigma) or sigma <= 0:
            raise ValueError("sigma musí být kladné konečné číslo.")
        self.W, self.U, self.V = loaded["W"], loaded["U"], loaded["V"]
        self.sigma, self.NAME = sigma, str(parameters["NAME"])
        self.store()

    def passcardata(self, x: float, y: float, speed: float) -> None:
        self.x, self.y, self.speed = x, y, speed

    def calculate_score(self, distance: float, time: float, no: int) -> None:
        # Odměňujeme nové dlaždice. Při shodě vyhrává rychlejší auto.
        tile = (int(self.y // T), int(self.x // T))
        if tile not in self.tiles[-2:]:
            if self.tiles:
                self.progress += 1
                self.progress_time = time
            self.tiles = self.tiles[-1:] + [tile]
        self.score = self.progress - 0.001 * self.progress_time

    def getscore(self) -> float:
        return self.score


if __name__ == "__main__":
    brain = MozekSitMapa()
    # Rovinka doleva od startu: přední paprsek přeletí dvě hrany, boční paprsky narazí do zdí.
    brain.passcardata(360.0, 680.0, 0.0)
    for _ in range(3):
        out = brain.decide([0.5, 0.7, 1.4, 3.4, 3.5, 3.4, 1.4, 0.7, 0.5])
    assert brain.route[:4] == [(8, 4), (8, 3), (8, 2), (8, 1)], brain.route
    assert brain.state((8, 3), (7, 3)) == -1 and brain.state((8, 3), (8, 2)) == 1
    assert brain.map_features() == [0.0] * N_MAP            # na známé trase zatím není zatáčka
    brain.route = [(8, 4), (8, 3), (7, 3), (7, 4)]          # zatáčka doprava a hned další doprava
    assert brain.map_features() == [-0.75, 0.0, 0.75, -1.0, 1.0], brain.map_features()
    other = MozekSitMapa()
    other.set_parameters(brain.get_parameters())
    assert np.array_equal(other.W, brain.W)
    print("síť s mapou v pořádku:", out)
