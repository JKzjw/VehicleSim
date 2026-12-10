"""Inspect S01 actor labels, tags, classes, and locations."""

import json
import os

import unreal


LEVEL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
)
OUTPUT = os.path.join(
    unreal.Paths.project_saved_dir(),
    "V03S01",
    "S01_actor_inventory.json",
)

level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)
if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors = []
for actor in actor_subsystem.get_all_level_actors():
    location = actor.get_actor_location()
    actors.append(
        {
            "label": actor.get_actor_label(),
            "class": actor.get_class().get_name(),
            "tags": [
                str(tag) for tag in actor.get_editor_property("tags")
            ],
            "locationCm": [
                round(float(location.x), 3),
                round(float(location.y), 3),
                round(float(location.z), 3),
            ],
        }
    )

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
with open(OUTPUT, "w", encoding="utf-8") as handle:
    json.dump(actors, handle, ensure_ascii=False, indent=2)

unreal.log(f"S01_ACTOR_INVENTORY={OUTPUT} count={len(actors)}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
