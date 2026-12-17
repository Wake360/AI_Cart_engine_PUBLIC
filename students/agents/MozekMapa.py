from __future__ import annotations

import copy
import math
import random
import string
from typing import Any, Sequence

import numpy as np

# Mozek si za jízdy kreslí mapu. Zná svou polohu, z devíti paprsků si zapisuje, které hrany dlaždic
# jsou zeď a které jsou volné. Z mapy pozná trasu několik dlaždic dopředu, proloží jí hladkou stopu
# (nejmenší možné zakřivení při odstupu od zdí) a rychlost určí z křivosti stopy.
# Kde trasu ještě nezná, řídí malá neuronová síť jen podle paprsků (váhy W, U, V v NPZ).
T = 80                       # dlaždice v px
TURN = math.radians(100.0)   # zatáčení v rad/s
ACCEL = 100.0                # zrychlení i brzdění v px/s²
STEP = 1.0 / 45.0
QUANT = TURN * STEP          # auto se otáčí jen po těchto krocích
RAYS = np.radians([-90, -45, -20, -5, 0, 5, 20, 45, 90])
ITER = 40                    # kroků vyhlazení stopy na každé úrovni
NET = {"W": (4, 12), "U": (8, 12), "V": (4, 8)}
# odstup středu auta od zdi (px), odstup od vnitřního rohu zatáčky (px), využitý podíl mezní rychlosti,
# dohled (dlaždice), přírůstek dohledu na 100 px/s, rychlost na konci známé trasy (px/s), podíl brzdění
P0 = [24.0, 27.0, 0.85, 0.35, 0.12, 100.0, 0.9]

def centre(tile: tuple[int, int]) -> np.ndarray:
    return np.array([(tile[1] + 0.5) * T, (tile[0] + 0.5) * T])


class MozekMapa:
    def __init__(self) -> None:
        self.score = 0.0
        self.x = self.y = self.speed = 0.0
        self.init_param()
        self.reset()

    def init_param(self) -> None:
        self.p = np.array(P0)
        self.net = {key: np.zeros(shape) for key, shape in NET.items()}
        self.sigma = 0.03
        self.NAME = "MozekMapa"
        self.store()

    def reset(self) -> None:
        """Paměť jedné jízdy."""
        self.previous: tuple[float, float] | None = None
        self.heading = math.pi                      # start je vždy směrem doleva
        self.route = [(8, 4), (8, 3)]               # dlaždice (řádek, sloupec) od startu
        self.at = 0                                 # kde na trase auto je
        self.votes: dict[tuple, list[int]] = {}     # hrana -> [kolikrát volná, kolikrát zeď]
        self.key = None
        self.by_net = 0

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

    # ---------- stopa ----------
    def build(self) -> None:
        """Nejhladší stopa od auta po konec známé trasy, která drží odstup od zdí."""
        r, n, at = self.route, len(self.route) - 1, self.at
        margin, radius, share = self.p[0], self.p[1], self.p[2]
        tiles = [r[i] if i >= 0 else (8, 5) for i in range(at - 1, min(n, at + 6) + 1)]
        # Za poslední známou dlaždicí počítáme s rovinkou. Jistí to omezená rychlost na vjezdu do ní.
        tiles.append((2 * tiles[-1][0] - tiles[-2][0], 2 * tiles[-1][1] - tiles[-2][1]))
        before = r[at - 2] if at >= 2 else (2 * tiles[0][0] - tiles[1][0], 2 * tiles[0][1] - tiles[1][1])
        chain = [before] + tiles + [tiles[-1]]
        cs = np.array([centre(t) for t in tiles])
        pos = np.array([self.x, self.y])
        best = (1e9, 0.0)
        for k in range(2):                                   # kde na ose trasy auto je
            d = (cs[k + 1] - cs[k]) / T
            t = float(np.clip((pos - cs[k]) @ d / T, 0.0, 1.0))
            best = min(best, (float(np.linalg.norm(cs[k] + d * T * t - pos)), T * (k + t)))
        end = T * (len(cs) - 1)
        self.path = None
        if end - 120.0 - best[1] < 5.0:                      # auto už je u poslední známé dlaždice
            return
        lo, hi, discs = np.empty((len(tiles), 2)), np.empty((len(tiles), 2)), []
        for j, (row, col) in enumerate(tiles):
            free = {chain[j], chain[j + 2]}
            lo[j] = (col * T + (margin if (row, col - 1) not in free else -T), row * T + (margin if (row - 1, col) not in free else -T))
            hi[j] = ((col + 1) * T - (margin if (row, col + 1) not in free else -T), (row + 1) * T - (margin if (row + 1, col) not in free else -T))
            d_in, d_out = centre((row, col)) - centre(chain[j]), centre(chain[j + 2]) - centre((row, col))
            if abs(d_in @ d_out) < 1.0 and d_in @ d_in > 1.0 and d_out @ d_out > 1.0:
                discs.append(centre((row, col)) + 0.5 * (d_out - d_in))    # vnitřní roh zatáčky
        discs = np.array(discs).reshape(-1, 2)
        ahead = np.array([math.cos(self.heading), -math.sin(self.heading)])
        last = (cs[-1] - cs[-2]) / T
        sa = np.arange(best[1], end + 1e-6, 10.0)            # osa trasy od auta po konec
        ka = np.minimum((sa // T).astype(int), len(cs) - 2)
        q = cs[ka] + (cs[ka + 1] - cs[ka]) * (sa / T - ka)[:, None]
        for h in (40.0, 20.0, 10.0):                         # nejdřív hrubě, potom jemně
            length = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
            even = np.linspace(0.0, length[-1], max(5, int(round(length[-1] / h)) + 1))
            q = np.column_stack([np.interp(even, length, q[:, 0]), np.interp(even, length, q[:, 1])])
            q[0], q[1], q[-2], q[-1] = pos, pos + h * ahead, cs[-1] - h * last, cs[-1]
            anchor = q[[0, 1, -2, -1]].copy()
            owner = ((q[:, None, :] - cs[None]) ** 2).sum(axis=2).argmin(axis=1)
            low, high = lo[owner], hi[owner]
            if len(discs):                                   # ponytail: každý bod hlídá jen nejbližší roh
                corner = discs[((q[:, None, :] - discs[None]) ** 2).sum(axis=2).argmin(axis=1)]
            prev, grad = q.copy(), np.zeros_like(q)
            for it in range(ITER):                           # zrychlený gradient s návratem mezi zdi
                y = q + it / (it + 3.0) * (q - prev)
                d2 = y[:-2] - 2.0 * y[1:-1] + y[2:]
                grad[:] = 0.0
                grad[:-2] += d2
                grad[1:-1] -= 2.0 * d2
                grad[2:] += d2
                new = np.clip(y - grad / 16.0, low, high)
                if len(discs):
                    v = new - corner
                    new = corner + v * np.maximum(1.0, radius / np.maximum(np.hypot(v[:, 0], v[:, 1]), 1e-6))[:, None]
                new[[0, 1, -2, -1]] = anchor
                prev, q = q, new
        seg = np.diff(q, axis=0)
        ds = np.maximum(np.hypot(seg[:, 0], seg[:, 1]), 1e-6)
        angle = np.arctan2(seg[:, 1], seg[:, 0])
        bend = np.abs((np.diff(angle) + math.pi) % (2 * math.pi) - math.pi)
        curvature = np.concatenate([[0.0], bend / (0.5 * (ds[1:] + ds[:-1])), [0.0]])
        speed = np.clip(share * TURN / np.maximum(curvature, 1e-6), 40.0, 500.0)
        entry = cs[-2] - 0.5 * (cs[-1] - cs[-2])             # vjezd do poslední známé dlaždice
        self.tail = int(np.argmax(((q - cs[-2]) @ (cs[-1] - cs[-2]) / T > -40.0)))
        speed[self.tail:] = np.minimum(speed[self.tail:], self.p[5])     # odtud dál trasu neznáme
        decel = ACCEL * float(np.clip(self.p[6], 0.3, 1.0))
        for i in range(len(q) - 2, -1, -1):                  # brzdit včas
            speed[i] = min(speed[i], math.sqrt(speed[i + 1] ** 2 + 2 * decel * ds[i]))
        self.path, self.target = q, speed

    def follow(self) -> list[float] | None:
        key = (self.at, len(self.route))
        if key != self.key:
            self.key = key
            self.build()
        path = self.path
        if path is None:
            return None
        x, y, speed = self.x, self.y, self.speed
        near = int(np.argmin(((path[:16] - (x, y)) ** 2).sum(axis=1)))
        if near >= self.tail:                       # konec známé trasy: předat řízení síti
            return None
        look = (self.p[3] + self.p[4] * speed / 100.0) * T
        tx, ty = path[min(len(path) - 1, near + max(1, int(look / 10)))]
        error = (math.atan2(-(ty - y), tx - x) - self.heading + math.pi) % (2 * math.pi) - math.pi
        target = self.target[min(len(path) - 1, near + 1)]
        return [float(speed < target), float(speed > target + 2.0), float(error > QUANT / 2), float(error < -QUANT / 2)]

    def decide(self, data: Sequence[float]) -> list[float]:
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
        out = self.follow()
        if out is None:
            self.by_net += 1
            f = np.concatenate([rays, [math.sqrt(max(rays[4], 0.0)), self.speed / 100.0, 1.0]])
            out = [float(v) for v in self.net["W"] @ f + self.net["V"] @ np.tanh(self.net["U"] @ f)]
        return out

    # ---------- rozhraní hry ----------
    def mutate(self) -> None:
        self.sigma = float(np.clip(self.sigma * np.exp(0.3 * np.random.randn()), 0.002, 0.2))
        self.p = self.p * (1 + self.sigma * np.random.randn(len(self.p)))
        self.NAME = "MozekMapa_" + "".join(random.choices(string.ascii_letters + string.digits, k=4))
        self.store()

    def store(self) -> None:
        self.parameters = copy.deepcopy({"p": self.p, "sigma": self.sigma, "NAME": self.NAME, **self.net})

    def get_parameters(self) -> dict[str, Any]:
        self.store()
        return copy.deepcopy(self.parameters)

    def set_parameters(self, parameters: Any) -> None:
        p = np.array(parameters["p"], dtype=float, copy=True)
        net = {key: np.array(parameters[key], dtype=float, copy=True) for key in NET}
        sigma = float(np.asarray(parameters["sigma"]))
        if p.shape != (len(P0),) or not np.isfinite(p).all() or not np.isfinite(sigma) or sigma <= 0:
            raise ValueError(f"p musí mít {len(P0)} konečných čísel a sigma musí být kladné.")
        for key, shape in NET.items():
            if net[key].shape != shape or not np.isfinite(net[key]).all():
                raise ValueError(f"{key} musí být konečná matice tvaru {shape}.")
        self.p, self.net, self.sigma, self.NAME = p, net, sigma, str(parameters["NAME"])
        self.key = None
        self.store()

    def passcardata(self, x: float, y: float, speed: float) -> None:
        self.x, self.y, self.speed = x, y, speed

    def calculate_score(self, distance: float, time: float, no: int) -> None:
        self.score = self.at - 0.001 * time

    def getscore(self) -> float:
        return self.score


if __name__ == "__main__":
    brain = MozekMapa()
    # Rovinka doleva od startu: přední paprsek přeletí dvě hrany, boční paprsky narazí do zdí.
    brain.passcardata(360.0, 680.0, 0.0)
    for _ in range(3):
        out = brain.decide([0.5, 0.7, 1.4, 3.4, 3.5, 3.4, 1.4, 0.7, 0.5])
    assert brain.route[:4] == [(8, 4), (8, 3), (8, 2), (8, 1)], brain.route
    assert brain.state((8, 3), (7, 3)) == -1 and brain.state((8, 3), (8, 2)) == 1
    assert out[0] == 1.0 and out[2] == out[3] == 0.0
    other = MozekMapa()
    other.set_parameters(brain.get_parameters())
    assert (other.p == brain.p).all()
    print("mapa v pořádku, trasa:", brain.route)
