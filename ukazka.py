"""Otevře okno hry rovnou se závodem vybraných dvojic. Spouštějte ze složky s main.py.

  .venv/bin/python ukazka.py                                   odevzdávaná síť proti ostatním agentům na DefaultRace
  .venv/bin/python ukazka.py - zk_17                           stejní agenti, jiná trať ze students/maps/
  .venv/bin/python ukazka.py 'MozekSit:sit_1000.npz' Obdelnik  jen vybraná dvojice na vybrané trati

Dvojice se zapisují jako Trida:soubor.npz ze students/saves/ a oddělují se svislou čarou. Pomlčka znamená všechny.
Klávesy v okně: šipka vpravo a vlevo = další a předchozí trať, N = náhodná trať, mezerník = závod znovu,
Esc nebo křížek = konec. Tratě jsou DefaultRace a všechny soubory ze students/maps/.
"""
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

pygame.init()
from constants import (WIDTH, HEIGHT, FPS, TILESIZE, tile_path_png, tile_path_xml,
                       tile_path_default_setting_csv, car_path_png, car_path_xml)
from core.TextureAtlas import TextureAtlas
from core.AgentRegistry import AgentRegistry
from scenes.SceneManager import SceneManager
from scenes.BenchmarkScene import BenchmarkScene

# Soupiska students/ukazka.yaml: odevzdávaná síť (tým skoda_octavia), síť před laděním, agent s trasou zpaměti,
# náhodný les a lineární mozek. Soupiska dává každé dvojici jméno týmu, proto v ní může být dvakrát MozekSit.
VSICHNI = "ukazka.yaml"


def main(dvojice: str = VSICHNI, trat: str = "DefaultRace", snimku: int | None = None) -> None:
    dvojice = VSICHNI if dvojice == "-" else dvojice
    trate = ["DefaultRace"] + sorted(p.stem for p in Path("students/maps").glob("*.csv"))
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    atlas = TextureAtlas(tile_path_png, tile_path_xml, scale_to=(TILESIZE, TILESIZE), scale_mode="smooth")
    atlas.load()
    atlas.convert_all()
    vehicles = TextureAtlas(image_path=car_path_png, xml_path=car_path_xml, add_alias_without_ext=True,
                            scale_to=(64, 128), scale_mode="smooth")
    vehicles.load()
    vehicles.convert_all()
    manager = SceneManager(screen)
    manager.set_atlas_tmap(atlas)
    manager.set_default_tmap_name(tile_path_default_setting_csv)
    manager.set_TILESIZE(TILESIZE)
    manager.set_vehicle_atlas(vehicles)
    manager.add_agent_registry(AgentRegistry().discover(lazy=True))
    scene = BenchmarkScene(manager)
    manager.cur_scene = scene

    def start() -> None:
        # Stejné kroky jako v okně: Trať a NAČÍST, Soupiska nebo Ručně, KONTROLA, START.
        scene.finish_run()                       # zastaví závod, který ještě běží
        pygame.display.set_caption(f"AI Cart: {trat}   |   šipky = jiná trať, N = náhodná, mezerník = znovu, Esc = konec")
        scene.input_map.set_default(trat)
        soupiska = dvojice.endswith((".yaml", ".yml"))
        scene.input_agents_file.set_default(dvojice if soupiska else "")
        scene.input_engines.set_default("" if soupiska else dvojice)
        if not scene.load_map() or not scene.check_roster() or not scene.start_benchmark():
            raise SystemExit("Závod nejde spustit: " + scene.message + " " + "; ".join(str(e.error) for e in scene.entries if e.error))

    clock = pygame.time.Clock()
    try:
        start()
        while snimku is None or snimku > 0:
            dt = clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    return
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_n):
                    i = trate.index(trat) if trat in trate else 0
                    if event.key == pygame.K_n:
                        trat = random.choice(trate)
                    elif event.key != pygame.K_SPACE:
                        trat = trate[(i + (1 if event.key == pygame.K_RIGHT else -1)) % len(trate)]
                    start()
            scene.update(dt, pygame.key.get_pressed())
            scene.draw(screen)
            pygame.display.flip()
            if snimku is not None:
                snimku -= 1
    finally:
        try:
            scene.finish_run()
        finally:
            scene.close()


if __name__ == "__main__":
    main(*sys.argv[1:3])
    pygame.quit()
