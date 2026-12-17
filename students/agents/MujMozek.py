from __future__ import annotations

import copy
import random
import string
from typing import Any, Sequence

import numpy as np

try:
    from constants import TILESIZE
except ImportError:  # přímé spuštění souboru mimo složku hry
    TILESIZE = 80

# Vstupy: 9 paprsků, odmocnina vzdálenosti vpředu, rychlost / 100, konstanta 1.
N_RAYS = 9
N_FEATURES = N_RAYS + 3
N_ACTIONS = 4  # plyn, brzda, doleva, doprava


def default_weights() -> np.ndarray:
    """Rozumný výchozí řidič. Evoluce ho dál ladí, všechny váhy jsou v NPZ."""
    W = np.zeros((N_ACTIONS, N_FEATURES))
    front, speed, one = N_RAYS, N_RAYS + 1, N_RAYS + 2
    # Cílová rychlost roste s odmocninou volné vzdálenosti vpředu (brzdná dráha ~ v²).
    c0, c1 = -0.2, 1.1
    W[0, [front, speed, one]] = 2 * c1, -2.0, 0.5 + 2 * c0          # plyn pod cílovou rychlostí
    W[1, [front, speed, one]] = -2 * c1, 2.0, 0.5 - 2 * c0 - 0.3    # brzda nad ní
    # Zatáčet na stranu, kde je víc místa. data[8] míří doleva, data[0] doprava.
    for left, right, weight in ((7, 1, 1.0), (6, 2, 0.5), (8, 0, 0.3)):
        W[2, [left, right]] = weight, -weight
        W[3, [left, right]] = -weight, weight
    W[2:, one] = 0.45
    return W


class MujMozek:
    def __init__(self) -> None:
        self.score = 0.0
        self.x = self.y = self.speed = 0.0
        # Krátkodobá paměť jedné jízdy, nedědí se.
        self.tiles: list[tuple[int, int]] = []
        self.progress = 0
        self.progress_time = 0.0
        self.init_param()

    def init_param(self) -> None:
        self.W = default_weights()
        self.sigma = 0.05
        self.NAME = "MujMozek"
        self.store()

    def decide(self, data: Sequence[float]) -> np.ndarray:
        rays = np.zeros(N_RAYS)
        values = np.asarray(data, dtype=float).ravel()[:N_RAYS]
        rays[:values.size] = values
        features = np.concatenate([rays, [np.sqrt(max(rays[4], 0.0)), self.speed / 100.0, 1.0]])
        return self.W @ features

    def mutate(self) -> None:
        # Velikost mutace se dědí a sama se přizpůsobuje.
        self.sigma = float(np.clip(self.sigma * np.exp(0.3 * np.random.randn()), 0.002, 0.3))
        self.W = self.W + self.sigma * np.random.randn(*self.W.shape)
        self.NAME = "MujMozek_" + "".join(random.choices(string.ascii_letters + string.digits, k=4))
        self.store()

    def store(self) -> None:
        self.parameters = copy.deepcopy({"W": self.W, "sigma": self.sigma, "NAME": self.NAME})

    def get_parameters(self) -> dict[str, Any]:
        self.store()
        return copy.deepcopy(self.parameters)

    def set_parameters(self, parameters: Any) -> None:
        W = np.array(parameters["W"], dtype=float, copy=True)
        sigma = float(np.asarray(parameters["sigma"]))
        if W.shape != (N_ACTIONS, N_FEATURES) or not np.isfinite(W).all():
            raise ValueError(f"W musí být konečná matice tvaru {(N_ACTIONS, N_FEATURES)}.")
        if not np.isfinite(sigma) or sigma <= 0:
            raise ValueError("sigma musí být kladné konečné číslo.")
        self.W, self.sigma, self.NAME = W, sigma, str(parameters["NAME"])
        self.store()

    def passcardata(self, x: float, y: float, speed: float) -> None:
        self.x, self.y, self.speed = x, y, speed

    def calculate_score(self, distance: float, time: float, no: int) -> None:
        # Odměňujeme nové dlaždice, ne ujetou vzdálenost. Kroužení ani couvání
        # mezi dvěma dlaždicemi nepomůže. Při shodě vyhrává rychlejší auto.
        tile = (int(self.y // TILESIZE), int(self.x // TILESIZE))
        if tile not in self.tiles[-2:]:
            if self.tiles:
                self.progress += 1
                self.progress_time = time
            self.tiles = self.tiles[-1:] + [tile]
        self.score = self.progress - 0.001 * self.progress_time

    def getscore(self) -> float:
        return self.score


if __name__ == "__main__":
    brain = MujMozek()
    # Obnova do nového objektu musí dát stejné výstupy.
    copy_ = MujMozek()
    copy_.W += 1.0
    copy_.set_parameters(brain.get_parameters())
    for i in range(3):
        rays = [float(i)] * N_RAYS
        assert np.array_equal(brain.decide(rays), copy_.decide(rays))
    print(brain.decide(np.ones(N_RAYS)))
