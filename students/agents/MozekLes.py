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

# Mozek s náhodným lesem (random forest). Les je uložený v NPZ jako pole uzlů všech stromů.
# Uzel i: pokud left[i] < 0, je to list a value[i] jsou čtyři povely (podíl "zapnuto").
# Jinak platí: vstup[feature[i]] <= threshold[i] → uzel left[i], jinak uzel right[i].
# roots obsahuje kořen každého stromu. Výstup lesa je průměr listů všech stromů.
N_RAYS = 9
N_ACTIONS = 4
# vstupy: 9 paprsků, rychlost / 100, rozdíly levé a pravé strany pro úhly 45°, 20° a 90°
N_FEATURES = N_RAYS + 4


def features(data: Sequence[float], speed: float) -> np.ndarray:
    rays = np.zeros(N_RAYS)
    values = np.asarray(data, dtype=float).ravel()[:N_RAYS]
    rays[:values.size] = values
    extra = [speed / 100.0, rays[7] - rays[1], rays[6] - rays[2], rays[8] - rays[0]]
    return np.concatenate([rays, extra]).astype(np.float32)


class MozekLes:
    def __init__(self) -> None:
        self.score = 0.0
        self.x = self.y = self.speed = 0.0
        # Krátkodobá paměť jedné jízdy, nedědí se.
        self.tiles: list[tuple[int, int]] = []
        self.progress = 0
        self.progress_time = 0.0
        self.init_param()

    def init_param(self) -> None:
        # Výchozí les má jeden ručně napsaný strom: zatáčet tam, kde je víc místa,
        # a držet rychlost kolem 100 px/s.
        self.feature = np.array([10, 9, 9, -2, -2, -2, -2])
        self.threshold = np.array([0.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0])
        self.left = np.array([1, 3, 5, -1, -1, -1, -1])
        self.right = np.array([2, 4, 6, -1, -1, -1, -1])
        self.value = np.array([[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0],
                               [1, 0, 0, 1], [0, 0, 0, 1], [1, 0, 1, 0], [0, 0, 1, 0]], dtype=float)
        self.roots = np.array([0])
        self.sigma = 0.05
        self.NAME = "MozekLes"
        self.store()

    def decide(self, data: Sequence[float]) -> np.ndarray:
        x = features(data, self.speed)
        node = self.roots.copy()
        while True:
            split = self.left[node] >= 0
            if not split.any():
                return self.value[node].mean(axis=0)
            go_left = x[self.feature[node]] <= self.threshold[node]
            node = np.where(split, np.where(go_left, self.left[node], self.right[node]), node)

    def mutate(self) -> None:
        # Mutace posouvá prahy a hodnoty listů. Tvar stromů se nemění.
        self.sigma = float(np.clip(self.sigma * np.exp(0.3 * np.random.randn()), 0.002, 0.3))
        self.threshold = self.threshold + self.sigma * np.random.randn(*self.threshold.shape)
        self.value = np.clip(self.value + self.sigma * np.random.randn(*self.value.shape), 0.0, 1.0)
        self.NAME = "MozekLes_" + "".join(random.choices(string.ascii_letters + string.digits, k=4))
        self.store()

    def store(self) -> None:
        self.parameters = copy.deepcopy({
            "feature": self.feature, "threshold": self.threshold, "left": self.left, "right": self.right,
            "value": self.value, "roots": self.roots, "sigma": self.sigma, "NAME": self.NAME})

    def get_parameters(self) -> dict[str, Any]:
        self.store()
        return copy.deepcopy(self.parameters)

    def set_parameters(self, parameters: Any) -> None:
        feature, left, right, roots = (np.array(parameters[key], dtype=np.int64, copy=True)
                                       for key in ("feature", "left", "right", "roots"))
        threshold = np.array(parameters["threshold"], dtype=float, copy=True)
        value = np.array(parameters["value"], dtype=float, copy=True)
        sigma = float(np.asarray(parameters["sigma"]))
        count = len(feature)
        if count == 0 or not all(a.shape == (count,) for a in (feature, left, right, threshold)):
            raise ValueError("feature, threshold, left a right musí být stejně dlouhé vektory.")
        if value.shape != (count, N_ACTIONS) or roots.ndim != 1 or roots.size == 0:
            raise ValueError(f"value musí mít tvar ({count}, {N_ACTIONS}) a roots aspoň jeden kořen.")
        if not np.isfinite(threshold).all() or not np.isfinite(value).all() or not np.isfinite(sigma) or sigma <= 0:
            raise ValueError("Prahy a hodnoty musí být konečná čísla a sigma kladné.")
        split = left >= 0
        index = np.arange(count)
        # Potomek má vždy vyšší číslo než rodič. Průchod stromem proto vždy skončí.
        if (not ((roots >= 0) & (roots < count)).all()
                or not ((left[split] > index[split]) & (left[split] < count)).all()
                or not ((right[split] > index[split]) & (right[split] < count)).all()
                or not ((feature[split] >= 0) & (feature[split] < N_FEATURES)).all()):
            raise ValueError("Stromy v NPZ nemají platné odkazy na uzly nebo vstupy.")
        self.feature, self.threshold, self.left, self.right = feature, threshold, left, right
        self.value, self.roots, self.sigma = value, roots, sigma
        self.NAME = str(parameters["NAME"])
        self.store()

    def passcardata(self, x: float, y: float, speed: float) -> None:
        self.x, self.y, self.speed = x, y, speed

    def calculate_score(self, distance: float, time: float, no: int) -> None:
        # Odměňujeme nové dlaždice. Při shodě vyhrává rychlejší auto.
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
    brain = MozekLes()
    brain.passcardata(360.0, 680.0, 50.0)
    more_room_left = [1, 1, 1, 3, 3, 3, 2, 2, 2]
    assert list(brain.decide(more_room_left) > 0.5) == [True, False, True, False]
    assert list(brain.decide(more_room_left[::-1]) > 0.5) == [True, False, False, True]
    brain.passcardata(360.0, 680.0, 150.0)
    assert list(brain.decide(more_room_left) > 0.5) == [False, False, True, False]
    brain.mutate()
    other = MozekLes()
    other.set_parameters(brain.get_parameters())
    other.passcardata(360.0, 680.0, 150.0)
    assert np.array_equal(brain.decide(more_room_left), other.decide(more_room_left))
    broken = brain.get_parameters()
    broken["left"][0] = 0   # smyčka ve stromu
    try:
        other.set_parameters(broken)
        raise AssertionError("neplatný strom prošel kontrolou")
    except ValueError:
        pass
    print("MozekLes v pořádku, uzlů:", len(brain.feature))
