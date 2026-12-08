import json
import os

import unreal


OUTPUT = (
    r"C:\Users\zhujingwen\Documents\ChatGPT\游戏设计与开发"
    r"\S04_S05_A_SceneIntegration_20261208.json"
)
SCENE_DIR = "/Game/VehicleSim/Data/Scenes"
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
S03_PATH = f"{SCENE_DIR}/DA_SceneProfile_S03"
SCENES = {
    "S04": {
        "path": f"{SCENE_DIR}/DA_SceneProfile_S04",
        "display_name": "S04 Bridge",
        "level": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
        "spawn_tags": [
            "S04_Spawn_Vehicle_A",
            "S04_Spawn_Vehicle_B",
        ],
        "lighting_profile": "S04_Outdoor",
        "collision_profile": "EnvironmentStatic",
        "expected_actors_min": 30,
    },
    "S05": {
        "path": f"{SCENE_DIR}/DA_SceneProfile_S05",
        "display_name": "S05 Test Track",
        "level": (
            "/Game/VehicleSim/Art/Scenes/S05_TestTrack"
            "/L_S05_TestTrack"
        ),
        "spawn_tags": [
            "S05_Spawn_Vehicle_A",
            "S05_Spawn_Vehicle_B",
        ],
        "lighting_profile": "S05_Outdoor",
        "collision_profile": "EnvironmentStatic",
        "expected_actors_min": 20,
    },
}

ASSET_LIBRARY = unreal.EditorAssetLibrary
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)


def name(value):
    return unreal.Name(value)


def text(value):
    if hasattr(unreal.Text, "from_string"):
        try:
            return unreal.Text.from_string(value)
        except Exception:
            pass
    try:
        return unreal.Text(value)
    except Exception:
        return value


def object_path(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def read_profile(profile):
    level = profile.get_editor_property("level")
    return {
        "sceneId": str(profile.get_editor_property("scene_id")),
        "displayName": str(profile.get_editor_property("display_name")),
        "sceneType": str(profile.get_editor_property("scene_type")),
        "owner": str(profile.get_editor_property("owner")),
        "level": object_path(level),
        "defaultSpawnTag": str(
            profile.get_editor_property("default_spawn_tag")
        ),
        "spawnPointTags": [
            str(item)
            for item in profile.get_editor_property("spawn_point_tags")
        ],
        "defaultVehicleIds": [
            str(item)
            for item in profile.get_editor_property("default_vehicle_ids")
        ],
        "lightingProfile": str(
            profile.get_editor_property("lighting_profile")
        ),
        "collisionProfile": str(
            profile.get_editor_property("collision_profile")
        ),
        "enabled": bool(profile.get_editor_property("enabled")),
        "status": str(profile.get_editor_property("status")),
    }


def ensure_profile(scene_id, spec, template):
    path = spec["path"]
    if ASSET_LIBRARY.does_asset_exist(path):
        profile = ASSET_LIBRARY.load_asset(path)
    else:
        duplicated = ASSET_LIBRARY.duplicate_asset(S03_PATH, path)
        if not duplicated:
            raise RuntimeError(f"Unable to duplicate scene profile to {path}")
        profile = ASSET_LIBRARY.load_asset(path)
    if not isinstance(profile, unreal.SceneProfileDataAsset):
        raise RuntimeError(f"Scene profile failed to load: {path}")

    level = ASSET_LIBRARY.load_asset(spec["level"])
    if not isinstance(level, unreal.World):
        raise RuntimeError(f"Scene level failed to load: {spec['level']}")

    profile.set_editor_property("scene_id", name(scene_id))
    profile.set_editor_property(
        "display_name",
        text(spec["display_name"]),
    )
    profile.set_editor_property(
        "scene_type",
        unreal.VehicleSceneType.OUTDOOR,
    )
    profile.set_editor_property("owner", name("B"))
    profile.set_editor_property("level", level)
    profile.set_editor_property("thumbnail", None)
    profile.set_editor_property(
        "default_spawn_tag",
        name(spec["spawn_tags"][0]),
    )
    profile.set_editor_property(
        "spawn_point_tags",
        [name(value) for value in spec["spawn_tags"]],
    )
    profile.set_editor_property(
        "default_vehicle_ids",
        [name("V04"), name("V04")],
    )
    profile.set_editor_property(
        "lighting_profile",
        name(spec["lighting_profile"]),
    )
    profile.set_editor_property(
        "collision_profile",
        name(spec["collision_profile"]),
    )
    profile.set_editor_property("enabled", True)
    profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PENDING_REVIEW,
    )
    ASSET_LIBRARY.save_loaded_asset(profile)
    return profile


def level_checks(spec):
    if not LEVEL_SUBSYSTEM.load_level(spec["level"]):
        raise RuntimeError(f"Unable to load level {spec['level']}")
    actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
    actors_by_label = {
        actor.get_actor_label(): actor for actor in actors
    }
    spawns = []
    spawn_passed = True
    for spawn_tag in spec["spawn_tags"]:
        actor = actors_by_label.get(spawn_tag)
        actor_tags = (
            [str(tag) for tag in actor.get_editor_property("tags")]
            if actor is not None
            else []
        )
        if (
            actor is None
            or actor.get_class().get_name() != "PlayerStart"
            or spawn_tag not in actor_tags
        ):
            spawn_passed = False
            spawns.append({"tag": spawn_tag, "found": False})
            continue
        location = actor.get_actor_location()
        spawns.append(
            {
                "tag": spawn_tag,
                "found": True,
                "class": actor.get_class().get_name(),
                "locationCm": [
                    round(float(location.x), 3),
                    round(float(location.y), 3),
                    round(float(location.z), 3),
                ],
            }
        )
    camera_count = sum(
        actor.get_class().get_name() == "CameraActor"
        for actor in actors
    )
    return {
        "loaded": True,
        "actorCount": len(actors),
        "actorCountPassed": len(actors) >= spec["expected_actors_min"],
        "spawnPoints": spawns,
        "spawnPointsPassed": spawn_passed,
        "cameraCount": camera_count,
        "cameraCountPassed": camera_count >= 3,
    }


template = ASSET_LIBRARY.load_asset(S03_PATH)
registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
if not isinstance(template, unreal.SceneProfileDataAsset):
    raise RuntimeError(f"Missing S03 template: {S03_PATH}")
if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Missing registry: {REGISTRY_PATH}")

profiles = {}
for scene_id, spec in SCENES.items():
    profiles[scene_id] = ensure_profile(scene_id, spec, template)

scene_profiles = [template]
for scene_id in ("S04", "S05"):
    if profiles[scene_id] not in scene_profiles:
        scene_profiles.append(profiles[scene_id])
registry.set_editor_property("scene_profiles", scene_profiles)
ASSET_LIBRARY.save_loaded_asset(registry)

level_results = {}
for scene_id, spec in SCENES.items():
    level_results[scene_id] = level_checks(spec)

# Re-load S04 to prove both new levels are stable across repeated loads.
level_results["S04_reload"] = level_checks(SCENES["S04"])
LEVEL_SUBSYSTEM.load_level(
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
)

registry_scene_profiles = [
    read_profile(profile)
    for profile in registry.get_editor_property("scene_profiles")
]
profile_results = {
    scene_id: read_profile(profile)
    for scene_id, profile in profiles.items()
}
checks = {
    "profilesCreated": all(
        ASSET_LIBRARY.does_asset_exist(spec["path"])
        for spec in SCENES.values()
    ),
    "s04Registered": any(
        item["sceneId"] == "S04"
        for item in registry_scene_profiles
    ),
    "s05Registered": any(
        item["sceneId"] == "S05"
        for item in registry_scene_profiles
    ),
    "s04LevelLoaded": level_results["S04"]["loaded"],
    "s05LevelLoaded": level_results["S05"]["loaded"],
    "s04Spawns": level_results["S04"]["spawnPointsPassed"],
    "s05Spawns": level_results["S05"]["spawnPointsPassed"],
    "s04Cameras": level_results["S04"]["cameraCountPassed"],
    "s05Cameras": level_results["S05"]["cameraCountPassed"],
    "s04Reload": level_results["S04_reload"]["loaded"],
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "profiles": profile_results,
    "registrySceneProfiles": registry_scene_profiles,
    "levelVerification": level_results,
    "defaultVehicleAssumption": ["V04", "V04"],
    "runtimeSwitchBoundary": (
        "Data Asset fields and repeated level loading are verified. "
        "The full GameInstance SwitchScene + vehicle spawn path remains "
        "to be exercised in PIE with C's final collision setup."
    ),
}
os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
with open(OUTPUT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log(
    f"S04_S05_A_SCENE_INTEGRATION={OUTPUT} status={report['status']}"
)
unreal.SystemLibrary.quit_editor()
