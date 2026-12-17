from __future__ import annotations

import copy
import math
import random
import string
from typing import Any, Sequence

import numpy as np

try:
    from constants import TILESIZE
except ImportError:  # přímé spuštění souboru mimo složku hry
    TILESIZE = 80

# Mozek jede po naučené trase. NPZ obsahuje řídicí body trasy (v dlaždicích),
# násobitele rychlosti v zatáčkách a tři konstanty řízení.
# Pojistka: trasa platí jen pro okruh DefaultRace. Mozek proto v každém kroku porovná paprsky
# s tím, co by na DefaultRace naměřil. Když nesedí, je na jiné trati a řízení natrvalo převezme
# malá neuronová síť, která jezdí jen podle paprsků a rychlosti (váhy net_W, net_U, net_V v NPZ).
# Výchozí trasa vede středy dlaždic okruhu DefaultRace, (řádek, sloupec) od startu.
ROUTE = [(8, 4), (8, 3), (8, 2), (8, 1), (7, 1), (6, 1), (5, 1), (5, 2), (5, 3), (5, 4), (5, 5), (4, 5),
         (3, 5), (3, 4), (3, 3), (3, 2), (2, 2), (2, 1), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6),
         (1, 7), (2, 7), (3, 7), (3, 8), (2, 8), (1, 8), (0, 8), (0, 9), (1, 9), (2, 9), (3, 9), (4, 9),
         (5, 9), (5, 8), (4, 8), (4, 7), (5, 7), (6, 7), (6, 8), (7, 8), (8, 8), (8, 7), (8, 6), (8, 5)]
TURN = math.radians(100.0)   # rychlost zatáčení auta v rad/s
ACCEL = 100.0                # zrychlení i brzdění v px/s²
MAX_SPEED = 500.0
STEP = 1.0 / 45.0
SAMPLES = 8                  # bodů trasy na jeden řídicí bod
WINDOW = 4 * SAMPLES         # jak daleko dopředu hledáme nejbližší bod trasy
RAY_ANGLES = np.radians([-90, -45, -20, -5, 0, 5, 20, 45, 90])
MAP_SIZE = 10 * TILESIZE
RAY_STEPS = np.arange(1, int(math.hypot(MAP_SIZE, MAP_SIZE)) + 1)   # hra měří paprsek po pixelech
RAY_TOLERANCE = 0.1          # dlaždice; o víc se paprsek na DefaultRace od výpočtu neliší


def default_race_walls() -> np.ndarray:
    """Mapa mantinelů okruhu DefaultRace po pixelech, stejná jako maska ve hře."""
    # Průjezdné jsou jen hrany mezi sousedními dlaždicemi okruhu. Každá jiná hrana je mantinel.
    is_open = {pair for a, b in zip(ROUTE, ROUTE[1:] + ROUTE[:1]) for pair in ((a, b), (b, a))}
    walls = np.zeros((MAP_SIZE + 2, MAP_SIZE + 2), dtype=bool)
    for row in range(10):
        for col in range(10):
            top, left = row * TILESIZE, col * TILESIZE
            if ((row, col), (row - 1, col)) not in is_open:
                walls[top:top + 2, left:left + TILESIZE] = True
            if ((row, col), (row + 1, col)) not in is_open:
                walls[top + TILESIZE - 1:top + TILESIZE + 1, left:left + TILESIZE] = True
            if ((row, col), (row, col - 1)) not in is_open:
                walls[top:top + TILESIZE, left:left + 2] = True
            if ((row, col), (row, col + 1)) not in is_open:
                walls[top:top + TILESIZE, left + TILESIZE - 1:left + TILESIZE + 1] = True
    return walls[:MAP_SIZE, :MAP_SIZE]


WALLS = default_race_walls()
SAFE_SPEED = 80.0            # px/s
NET_SHAPES = {"net_W": (4, 12), "net_U": (8, 12), "net_V": (4, 8)}


class MozekTrasa:
    def __init__(self) -> None:
        self.score = 0.0
        self.x = self.y = self.speed = 0.0
        # Krátkodobá paměť jedné jízdy, nedědí se.
        self.previous: tuple[float, float] | None = None
        self.heading = math.pi          # v závodě auto startuje směrem doleva
        self.index: int | None = None
        self.travel = 0
        self.strikes = 0                # kolik kroků po sobě paprsky neodpovídaly DefaultRace
        self.fallback = False           # True = jiná trať, řídí síť
        self.slowing = True             # síť po převzetí nejdřív zpomalí na SAFE_SPEED
        self.init_param()

    def init_param(self) -> None:
        self.ctrl = np.array([(col + 0.5, row + 0.5) for row, col in ROUTE], dtype=float)
        self.vmul = np.full(len(ROUTE), 0.7)
        # dohled v dlaždicích, přírůstek dohledu na 100 px/s, podíl využitého brzdění
        self.gains = np.array([0.4, 0.15, 0.9])
        self.sigma = 0.03
        self.net: dict[str, np.ndarray] = {}    # bez vah sítě pojistka nefunguje, mozek jen sleduje trasu
        self.NAME = "MozekTrasa"
        self.build()
        self.store()

    def build(self) -> None:
        """Z řídicích bodů spočítat hustou uzavřenou trasu a rychlost pro každý její bod."""
        u = (np.arange(SAMPLES) / SAMPLES)[:, None]
        basis = np.hstack([(1 - u) ** 3, 3 * u ** 3 - 6 * u ** 2 + 4,
                           -3 * u ** 3 + 3 * u ** 2 + 3 * u + 1, u ** 3]) / 6

        def spline(values: np.ndarray) -> np.ndarray:
            parts = np.stack([np.roll(values, 1 - k, axis=0) for k in range(4)])
            return np.einsum("sk,kid->isd", basis, parts).reshape(-1, values.shape[1])

        path = spline(self.ctrl) * TILESIZE
        mul = spline(self.vmul[:, None])[:, 0]
        segment = np.roll(path, -1, axis=0) - path
        ds = np.maximum(np.hypot(segment[:, 0], segment[:, 1]), 1e-6)
        angle = np.arctan2(segment[:, 1], segment[:, 0])
        bend = np.abs((angle - np.roll(angle, 1) + math.pi) % (2 * math.pi) - math.pi)
        curvature = bend / (0.5 * (ds + np.roll(ds, 1)))
        # V zatáčce o křivosti k lze jet nejvýš rychlostí TURN / k.
        speed = np.clip(mul * TURN / np.maximum(curvature, 1e-6), 40.0, MAX_SPEED)
        decel = ACCEL * float(np.clip(self.gains[2], 0.3, 1.0))
        count = len(path)
        for i in range(2 * count - 1, -1, -1):   # brzdit včas před každou zatáčkou
            here, ahead = i % count, (i + 1) % count
            speed[here] = min(speed[here], math.sqrt(speed[ahead] ** 2 + 2 * decel * ds[here]))
        self.path, self.target, self.spacing = path, speed, float(ds.mean())

    def decide(self, data: Sequence[float]) -> list[float]:
        x, y, speed = self.x, self.y, self.speed
        if self.previous is not None:
            dx, dy = x - self.previous[0], y - self.previous[1]
            if dx * dx + dy * dy > 1e-9:
                self.heading = math.atan2(-dy, dx)
        self.previous = (x, y)

        if self.net:
            if not self.fallback and any(data):
                seen = np.asarray(data, dtype=float).ravel()[:len(RAY_ANGLES)]
                wrong = seen.size != len(RAY_ANGLES) or (np.abs(seen - self.expected_rays(x, y)) > RAY_TOLERANCE).any()
                self.strikes = self.strikes + 1 if wrong else 0
                self.fallback = self.strikes >= 2
            if self.fallback:
                return self.drive_by_rays(data)

        count = len(self.path)
        if self.index is None:
            self.index = int(np.argmin(((self.path - (x, y)) ** 2).sum(axis=1)))
        else:
            window = (self.index + np.arange(WINDOW)) % count
            moved = int(np.argmin(((self.path[window] - (x, y)) ** 2).sum(axis=1)))
            self.index = int(window[moved])
            self.travel += moved

        look = (self.gains[0] + self.gains[1] * speed / 100.0) * TILESIZE
        tx, ty = self.path[(self.index + max(1, int(look / self.spacing))) % count]
        error = (math.atan2(-(ty - y), tx - x) - self.heading + math.pi) % (2 * math.pi) - math.pi
        dead = TURN * STEP / 2
        target = self.target[(self.index + 1) % count]
        return [float(speed < target), float(speed > target + 2.0), float(error > dead), float(error < -dead)]

    def expected_rays(self, x: float, y: float) -> np.ndarray:
        """Délky paprsků, které by auto naměřilo v této poloze a směru na okruhu DefaultRace."""
        angles = self.heading + RAY_ANGLES
        xs = x + np.outer(np.cos(angles), RAY_STEPS)
        ys = y - np.outer(np.sin(angles), RAY_STEPS)
        inside = (xs >= 0) & (xs < MAP_SIZE) & (ys >= 0) & (ys < MAP_SIZE)
        hit = ~inside | WALLS[np.clip(ys, 0, MAP_SIZE - 1).astype(int), np.clip(xs, 0, MAP_SIZE - 1).astype(int)]
        return RAY_STEPS[hit.argmax(axis=1)] / TILESIZE

    def drive_by_rays(self, data: Sequence[float]) -> list[float]:
        rays = np.zeros(len(RAY_ANGLES))
        values = np.asarray(data, dtype=float).ravel()[:len(RAY_ANGLES)]
        rays[:values.size] = values
        features = np.concatenate([rays, [np.sqrt(max(rays[4], 0.0)), self.speed / 100.0, 1.0]])
        out = [float(v) for v in self.net["net_W"] @ features + self.net["net_V"] @ np.tanh(self.net["net_U"] @ features)]
        # Trasa mohla auto rozjet rychleji, než jak síť jezdí. Po převzetí proto nejdřív přibrzdit.
        self.slowing = self.slowing and self.speed > SAFE_SPEED
        return [0.0, 1.0] + out[2:] if self.slowing else out

    def mutate(self) -> None:
        self.sigma = float(np.clip(self.sigma * np.exp(0.3 * np.random.randn()), 0.002, 0.2))
        self.ctrl = self.ctrl + self.sigma * np.random.randn(*self.ctrl.shape)
        self.vmul = self.vmul + self.sigma * np.random.randn(*self.vmul.shape)
        self.gains = self.gains + 0.3 * self.sigma * np.random.randn(*self.gains.shape)
        self.NAME = "MozekTrasa_" + "".join(random.choices(string.ascii_letters + string.digits, k=4))
        self.build()
        self.store()

    def store(self) -> None:
        self.parameters = copy.deepcopy({"ctrl": self.ctrl, "vmul": self.vmul, "gains": self.gains,
                                         "sigma": self.sigma, "NAME": self.NAME, **self.net})

    def get_parameters(self) -> dict[str, Any]:
        self.store()
        return copy.deepcopy(self.parameters)

    def set_parameters(self, parameters: Any) -> None:
        ctrl = np.array(parameters["ctrl"], dtype=float, copy=True)
        vmul = np.array(parameters["vmul"], dtype=float, copy=True)
        gains = np.array(parameters["gains"], dtype=float, copy=True)
        sigma = float(np.asarray(parameters["sigma"]))
        if ctrl.ndim != 2 or ctrl.shape[1] != 2 or len(ctrl) < 4:
            raise ValueError("ctrl musí obsahovat alespoň čtyři body trasy se dvěma souřadnicemi.")
        if vmul.shape != (len(ctrl),) or gains.shape != (3,):
            raise ValueError("vmul musí mít jednu hodnotu na bod trasy a gains tři hodnoty.")
        if not all(np.isfinite(a).all() for a in (ctrl, vmul, gains)) or not np.isfinite(sigma) or sigma <= 0:
            raise ValueError("Parametry musí být konečná čísla a sigma kladné.")
        net = {}
        if any(key in parameters for key in NET_SHAPES):     # váhy sítě jsou nepovinné, ale jen všechny naráz
            net = {key: np.array(parameters[key], dtype=float, copy=True) for key in NET_SHAPES}
            for key, shape in NET_SHAPES.items():
                if net[key].shape != shape or not np.isfinite(net[key]).all():
                    raise ValueError(f"{key} musí být konečná matice tvaru {shape}.")
        self.ctrl, self.vmul, self.gains, self.sigma, self.net = ctrl, vmul, gains, sigma, net
        self.NAME = str(parameters["NAME"])
        self.build()
        self.store()

    def passcardata(self, x: float, y: float, speed: float) -> None:
        self.x, self.y, self.speed = x, y, speed

    def calculate_score(self, distance: float, time: float, no: int) -> None:
        # Postup po trase, při shodě vyhrává rychlejší auto.
        self.score = self.travel - 0.001 * time

    def getscore(self) -> float:
        return self.score


if __name__ == "__main__":
    brain = MozekTrasa()
    other = MozekTrasa()
    other.ctrl += 1.0
    other.set_parameters(brain.get_parameters())
    for i in range(3):
        for b in (brain, other):
            b.passcardata(360.0 - i, 680.0, float(i))
        assert brain.decide([float(i)] * 9) == other.decide([float(i)] * 9)
    print(brain.decide([1.0] * 9), "bodů trasy:", len(brain.path), "min. rychlost:", round(brain.target.min(), 1))

    # Pojistka: na startu DefaultRace paprsky sedí a mozek drží trasu. Cizí paprsky předají řízení síti.
    with_net = brain.get_parameters()
    with_net.update({key: np.zeros(shape) for key, shape in NET_SHAPES.items()})
    for rays_ok in (True, False):
        guarded = MozekTrasa()
        guarded.set_parameters(with_net)
        for i in range(3):
            guarded.passcardata(360.0 - i, 680.0, float(i))
            guarded.heading = math.pi
            guarded.decide(guarded.expected_rays(360.0 - i, 680.0) if rays_ok else [1.0] * 9)
        assert guarded.fallback == (not rays_ok)
    assert not brain.net and not brain.fallback      # bez vah sítě se pojistka nezapne
    print("pojistka v pořádku")
