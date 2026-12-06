"""Move the V04 A spawn marker inside the S03 simple-floor bounds."""

import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
SPAWN_TAG = "S03_Spawn_Vehicle_A"
SAFE_Y_CM = -605.43
REPORT_PATH = "Docs/Reports/C/S03_V04SpawnBoundsFix.json"


def main():
    level_editor = unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem
    )
    if not level_editor.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")

    spawn_actor = None
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.actor_has_tag(SPAWN_TAG):
            spawn_actor = actor
            break

    if spawn_actor is None:
        raise RuntimeError(f"Missing actor tagged {SPAWN_TAG}")

    before = spawn_actor.get_actor_location()
    location = before
    location.y = SAFE_Y_CM
    spawn_actor.set_actor_location(location, False, False)
    spawn_actor.modify()
    if not level_editor.save_current_level():
        raise RuntimeError("Failed to save S03 level")

    after = spawn_actor.get_actor_location()
    report = {
        "status": "PASS",
        "level": LEVEL_PATH,
        "spawnTag": SPAWN_TAG,
        "beforeCm": [before.x, before.y, before.z],
        "afterCm": [after.x, after.y, after.z],
        "reason": (
            "V04 rear extent at the old spawn crossed the S03 simple-floor "
            "Y boundary."
        ),
    }
    report_path = os.path.join(unreal.Paths.project_dir(), REPORT_PATH)
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    unreal.log(
        "V04_SPAWN_BOUNDS_FIX="
        f"PASS report={report_path} before={report['beforeCm']} "
        f"after={report['afterCm']}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
