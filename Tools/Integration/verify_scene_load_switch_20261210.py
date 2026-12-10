"""Verify repeated editor level loading across S03, S01, S04 and S05."""

import gc
import json
import os

import unreal


SCENES = [
    (
        "S03",
        "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom",
    ),
    (
        "S01",
        "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage",
    ),
    (
        "S04",
        "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
    ),
    (
        "S05",
        "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
    ),
    (
        "S01_reload",
        "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage",
    ),
]
REPORT_REPO_PATH = (
    "Docs/Reports/A/SceneLoadSwitchVerify_2026-12-10.json"
)
REPORT_EVIDENCE_PATH = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\06_测试与验收\V03_S01_A_2026-12-10"
    r"\SceneLoadSwitchVerify_2026-12-10.json"
)

level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)


def load_check(scene_id, level_path):
    loaded = level_subsystem.load_level(level_path)
    if not loaded:
        return {
            "sceneId": scene_id,
            "level": level_path,
            "loaded": False,
        }
    actors = list(actor_subsystem.get_all_level_actors())
    class_counts = {}
    labels = set()
    tags = set()
    for actor in actors:
        actor_class = actor.get_class().get_name()
        class_counts[actor_class] = class_counts.get(actor_class, 0) + 1
        labels.add(actor.get_actor_label())
        for tag in actor.get_editor_property("tags"):
            tags.add(str(tag))
    result = {
        "sceneId": scene_id,
        "level": level_path,
        "loaded": True,
        "actorCount": len(actors),
        "classCounts": class_counts,
        "playerStarts": class_counts.get("PlayerStart", 0),
        "cameras": class_counts.get("CameraActor", 0),
        "hasExpectedSpawnLabels": (
            scene_id != "S01"
            and scene_id != "S01_reload"
        )
        or {
            "S01_Spawn_Vehicle_A",
            "S01_Spawn_Vehicle_B",
        }.issubset(labels),
        "hasExpectedSpawnTags": (
            scene_id != "S01"
            and scene_id != "S01_reload"
        )
        or {
            "S01_Spawn_Vehicle_A",
            "S01_Spawn_Vehicle_B",
        }.issubset(tags),
    }
    actors.clear()
    del actors
    gc.collect()
    return result


results = []
for scene_id, level_path in SCENES:
    results.append(load_check(scene_id, level_path))

checks = {
    "allScenesAndReloadLoaded": all(
        item["loaded"] for item in results
    ),
    "s01SpawnLabelsAndTags": all(
        item.get("hasExpectedSpawnLabels", True)
        and item.get("hasExpectedSpawnTags", True)
        for item in results
        if item["sceneId"] in {"S01", "S01_reload"}
    ),
    "s01ReloadHasTwoPlayerStarts": all(
        item.get("playerStarts") == 2
        for item in results
        if item["sceneId"] in {"S01", "S01_reload"}
    ),
    "s01ReloadHasFiveCameras": all(
        item.get("cameras") == 5
        for item in results
        if item["sceneId"] in {"S01", "S01_reload"}
    ),
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "sequence": ["S03", "S01", "S04", "S05", "S01"],
    "results": results,
    "runtimeBoundary": (
        "Direct editor level loading and S01 reload pass. Runtime "
        "GameInstance switching with spawned vehicles and physics remains "
        "for C PIE acceptance."
    ),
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

unreal.log(f"SCENE_LOAD_SWITCH_VERIFY={report['status']}")
if report["status"] != "PASS":
    raise RuntimeError(f"Scene load switch failed: {checks}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
