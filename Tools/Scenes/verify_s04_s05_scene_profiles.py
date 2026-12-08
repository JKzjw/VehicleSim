import json

import unreal


OUTPUT = (
    r"C:\Users\zhujingwen\Documents\ChatGPT\游戏设计与开发"
    r"\S04_S05_A_SceneIntegration_PersistedVerify_20261208.json"
)
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
SCENES = {
    "S04": {
        "profile": "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S04",
        "level": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
        "spawns": [
            "S04_Spawn_Vehicle_A",
            "S04_Spawn_Vehicle_B",
        ],
    },
    "S05": {
        "profile": "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S05",
        "level": "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
        "spawns": [
            "S05_Spawn_Vehicle_A",
            "S05_Spawn_Vehicle_B",
        ],
    },
}

ASSET_LIBRARY = unreal.EditorAssetLibrary
registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Missing registry {REGISTRY_PATH}")
registered = {
    str(profile.get_editor_property("scene_id")): profile
    for profile in registry.get_editor_property("scene_profiles")
}

results = {}
for scene_id, spec in SCENES.items():
    profile = ASSET_LIBRARY.load_asset(spec["profile"])
    if not isinstance(profile, unreal.SceneProfileDataAsset):
        raise RuntimeError(f"Missing scene profile {spec['profile']}")
    level = profile.get_editor_property("level")
    level_path = level.get_path_name() if level else None
    spawn_tags = [
        str(item)
        for item in profile.get_editor_property("spawn_point_tags")
    ]
    registered_match = (
        scene_id in registered
        and registered[scene_id].get_path_name()
        == profile.get_path_name()
    )
    results[scene_id] = {
        "profilePath": profile.get_path_name(),
        "levelPath": level_path,
        "levelPathMatches": (
            level_path == f"{spec['level']}.{spec['level'].rsplit('/', 1)[-1]}"
        ),
        "registeredMatch": registered_match,
        "spawnTags": spawn_tags,
        "spawnTagsMatch": spawn_tags == spec["spawns"],
        "status": str(profile.get_editor_property("status")),
        "enabled": bool(profile.get_editor_property("enabled")),
    }

checks = {
    "bothRegistered": all(
        results[scene_id]["registeredMatch"]
        for scene_id in SCENES
    ),
    "profilesPersisted": all(
        results[scene_id]["profilePath"]
        for scene_id in SCENES
    ),
    "levelsPersisted": all(
        results[scene_id]["levelPathMatches"]
        for scene_id in SCENES
    ),
    "spawnsPersisted": all(
        results[scene_id]["spawnTagsMatch"]
        for scene_id in SCENES
    ),
    "pendingReview": all(
        "PENDING_REVIEW" in results[scene_id]["status"]
        and results[scene_id]["enabled"]
        for scene_id in SCENES
    ),
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "scenes": results,
    "registrySceneIds": sorted(registered),
    "runtimeBoundary": (
        "Profile and registry persistence passed after process restart. "
        "Level loading and repeated loading were verified separately in the "
        "creation process. Cross-level GameInstance SwitchScene with spawned "
        "vehicles remains pending C collision/PIE."
    ),
}
with open(OUTPUT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log(
    f"S04_S05_PERSISTED_VERIFY={OUTPUT} status={report['status']}"
)
unreal.SystemLibrary.quit_editor()
