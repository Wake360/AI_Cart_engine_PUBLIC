# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

AI Cart V2: a pygame teaching game. Students write a driving agent (a Python class plus an `.npz` parameter file), train it by evolution, and a teacher races the class. The game UI and code comments are in Czech. The docs exist in Czech and English (`*.md` and `*.en.md`); keep both in sync when you change one.

Deeper docs: `PROJECT_STRUCTURE.en.md` (architecture), `AGENT_INTERFACE.en.md` (agent contract), `STUDENT_GUIDE.en.md`.

## Commands

There is no build, linter or test suite. Run from the folder that contains `main.py` (asset and data paths are relative to it).

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pygame-ce numpy   # matplotlib is optional (training plots)
.venv/bin/python main.py
```

Install `pygame-ce`, not `pygame`; install only one of them per environment. Python 3.12 is recommended. Restart the game after editing any agent source file, because agents are imported at startup or on selection.

## Architecture

- `main.py` builds the shared tile atlas, default map and vehicle atlas, creates a `SceneManager`, registers the scenes (menu, map editor, play, training, duel, benchmark) and runs the main loop. During training the loop is paced by `TrainingClock`, not by the FPS cap.
- `constants.py` holds all dimensions, paths, physics values and `RAYCAST_ANGLES`. The simulation step is 1/45 s (`FPS = 45`). The window size derives from `HEIGHT`, and a track is a 10 × 10 tile grid.
- `scenes/` has one class per screen. `SceneManager` routes events, update and draw to the active scene. `SceneManager.prepare_track()` builds a `core/tracks.Track`, which is the one source of the map, obstacles and start position for every scene.
- `core/` holds the simulation:
  - `AgentRegistry` discovers agents in `students/agents/`, then `Brain_template/`. The file stem must equal the class name.
  - `car_manager` runs generations (1/45 s steps, parent selection by the agent's `score`). `parameters.py` handles inheritance and NPZ save/load (`allow_pickle=False`).
  - `training_sensors`, `training_lap`, `training_clock` implement raycasting on the `my_sprites/block.py` wall mask, lap and gate logic, and speed scheduling.
  - `race.py` and `race_worker.py` run each benchmark entrant in a **separate process**. The game owns physics and timing, and the worker returns four control values per step. `roster.py` and `results.py` build the roster and the CSV ranking.
  - `course.py` checks that a circuit is closed. `protocols.py` defines `AgentProtocol`, the eight required methods.
- `my_sprites/` holds the car sprites (`car.py` for manual play, `AI_car.py` for agents) and `block.py`, which builds wall geometry. After any tile change, call `Blocks.constructBG()` to rebuild the mask and clear cached sensor data.

## Agent contract (the part that spans many files)

Each step the car calls `passcardata(x, y, speed)`, then `decide(data)`. `data` holds nine ray distances in tiles. The first four outputs mean accelerate, brake, left and right (above 0.5 triggers the action). Then the car moves and `calculate_score` runs. Each agent defines its own NPZ keys and validates them itself. Changing physics, checkpoints or rules affects every student, so treat `core/` and `constants.py` as shared, and `students/agents/` and `Brain_template/` as per-agent code.

## Data folders and conventions

- `students/saves/`, `students/maps/` and `students/results/` start empty and are written at runtime.
- `students/submissions/<team>/` must hold exactly one `.py` and one `.npz` per team. Loose files outside a team folder cause an error. Custom rosters are YAML files in `students/`.
- A valid map CSV is 10 × 10 and uses names from `tilesides`. Exactly one `road_dirt42` start tile sits at zero-based cell `(8, 4)`. The finish tile is `(8, 5)`.
- `PATH_BENCHMARK_AGENTS` in `constants.py` points at `priklady/historicke_projekty/`, which is not in the repo.
