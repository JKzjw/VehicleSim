"""Persist S01 PlayerStart tags required by the scene manager."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_V03_S01_2026-12-10"
    / "s01_spawn_tags.json"
)
LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
SPAWN_LABELS = (
    "S01_Spawn_Vehicle_A",
    "S01_Spawn_Vehicle_B",
)
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if not LEVEL_SUBSYSTEM.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors = {
    actor.get_actor_label(): actor
    for actor in ACTOR_SUBSYSTEM.get_all_level_actors()
}
records = []
for label in SPAWN_LABELS:
    actor = actors.get(label)
    if actor is None or not isinstance(actor, unreal.PlayerStart):
        raise RuntimeError(f"Missing PlayerStart {label}")
    tags = [
        str(tag)
        for tag in actor.get_editor_property("tags")
    ]
    if label not in tags:
        tags.append(label)
    actor.modify()
    actor.set_editor_property("tags", tags)
    actor.set_editor_property("player_start_tag", label)
    records.append(
        {
            "label": label,
            "tags": tags,
            "playerStartTag": label,
        }
    )

if not LEVEL_SUBSYSTEM.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")

report = {
    "status": "PASS",
    "level": LEVEL_PATH,
    "spawns": records,
}
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"C_S01_SPAWN_TAGS=PASS report={REPORT_PATH}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
