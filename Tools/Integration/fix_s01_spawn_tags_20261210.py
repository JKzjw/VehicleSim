"""Add scene-manager Actor Tags to the two formal S01 PlayerStarts."""

import json
import os

import unreal


LEVEL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
)
SPAWN_LABELS = [
    "S01_Spawn_Vehicle_A",
    "S01_Spawn_Vehicle_B",
]
REPORT_REPO_PATH = (
    "Docs/Reports/A/S01_SpawnTagFix_2026-12-10.json"
)
REPORT_EVIDENCE_PATH = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\06_测试与验收\V03_S01_A_2026-12-10"
    r"\S01_SpawnTagFix_2026-12-10.json"
)

level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors = list(actor_subsystem.get_all_level_actors())
actors_by_label = {
    actor.get_actor_label(): actor for actor in actors
}
results = []
for spawn_label in SPAWN_LABELS:
    actor = actors_by_label.get(spawn_label)
    if (
        actor is None
        or actor.get_class().get_name() != "PlayerStart"
    ):
        raise RuntimeError(
            f"Missing S01 PlayerStart labeled {spawn_label}"
        )
    tags = [str(tag) for tag in actor.get_editor_property("tags")]
    changed = spawn_label not in tags
    if changed:
        actor.modify()
        actor.set_editor_property(
            "tags",
            [unreal.Name(tag) for tag in tags + [spawn_label]],
        )
    tags_after = [
        str(tag) for tag in actor.get_editor_property("tags")
    ]
    if spawn_label not in tags_after:
        raise RuntimeError(
            f"Failed to add Actor Tag {spawn_label}"
        )
    results.append(
        {
            "label": spawn_label,
            "class": actor.get_class().get_name(),
            "tagsBefore": tags,
            "tagsAfter": tags_after,
            "changed": changed,
        }
    )

if not level_subsystem.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")

report = {
    "status": "PASS",
    "level": LEVEL_PATH,
    "spawns": results,
}
for output_path in (REPORT_REPO_PATH, REPORT_EVIDENCE_PATH):
    absolute_path = (
        os.path.join(unreal.Paths.project_dir(), output_path)
        if not os.path.isabs(output_path)
        else output_path
    )
    os.makedirs(os.path.dirname(absolute_path), exist_ok=True)
    with open(absolute_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log(f"S01_SPAWN_TAG_FIX=PASS level={LEVEL_PATH}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
