"""Independent B verification of A's S04/S05 scene registration."""

import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
OUTPUT = (
    TASK_ROOT
    / "04_跨组资产验收"
    / "B_S04_S05_A_Integration_Verification_2026-12-08.json"
)
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
SCENES = {
    "S04": {
        "profile": "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S04",
        "level": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
        "spawns": ["S04_Spawn_Vehicle_A", "S04_Spawn_Vehicle_B"],
        "visual": ["S04_Visual", "S04_Visual_2"],
    },
    "S05": {
        "profile": "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S05",
        "level": "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
        "spawns": ["S05_Spawn_Vehicle_A", "S05_Spawn_Vehicle_B"],
        "visual": ["S05_Visual"],
    },
}

ASSET_LIBRARY = unreal.EditorAssetLibrary
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def world_path(world):
    return world.get_path_name() if world else None


def verify_profile(scene_id, spec):
    profile = ASSET_LIBRARY.load_asset(spec["profile"])
    if not isinstance(profile, unreal.SceneProfileDataAsset):
        raise RuntimeError(f"Unable to load profile {spec['profile']}")
    level_path = world_path(profile.get_editor_property("level"))
    spawn_tags = [
        str(value)
        for value in profile.get_editor_property("spawn_point_tags")
    ]
    vehicle_ids = [
        str(value)
        for value in profile.get_editor_property("default_vehicle_ids")
    ]
    record = {
        "profilePath": profile.get_path_name(),
        "sceneId": str(profile.get_editor_property("scene_id")),
        "displayName": str(profile.get_editor_property("display_name")),
        "sceneType": str(profile.get_editor_property("scene_type")),
        "owner": str(profile.get_editor_property("owner")),
        "levelPath": level_path,
        "spawnTags": spawn_tags,
        "defaultSpawnTag": str(
            profile.get_editor_property("default_spawn_tag")
        ),
        "defaultVehicleIds": vehicle_ids,
        "lightingProfile": str(
            profile.get_editor_property("lighting_profile")
        ),
        "collisionProfileLabel": str(
            profile.get_editor_property("collision_profile")
        ),
        "status": str(profile.get_editor_property("status")),
        "enabled": bool(profile.get_editor_property("enabled")),
    }
    expected_level_path = (
        f"{spec['level']}.{spec['level'].rsplit('/', 1)[-1]}"
    )
    record["checks"] = {
        "sceneId": record["sceneId"] == scene_id,
        "ownerB": record["owner"] == "B",
        "outdoor": "OUTDOOR" in record["sceneType"].upper(),
        "levelMatches": level_path == expected_level_path,
        "spawnTagsMatch": spawn_tags == spec["spawns"],
        "defaultSpawnMatches": record["defaultSpawnTag"] == spec["spawns"][0],
        "defaultV04Pair": vehicle_ids == ["V04", "V04"],
        "pendingReview": "PENDING_REVIEW" in record["status"].upper(),
        "enabled": record["enabled"],
    }
    return record


def verify_level(spec):
    runs = []
    for _ in range(2):
        if not LEVEL_SUBSYSTEM.load_level(spec["level"]):
            raise RuntimeError(f"Unable to load {spec['level']}")
        actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
        by_label = {actor.get_actor_label(): actor for actor in actors}
        spawns = []
        for label in spec["spawns"]:
            actor = by_label.get(label)
            tags = (
                [str(tag) for tag in actor.get_editor_property("tags")]
                if actor
                else []
            )
            spawns.append(
                {
                    "label": label,
                    "found": actor is not None,
                    "class": (
                        actor.get_class().get_name() if actor else None
                    ),
                    "tagMatches": label in tags,
                }
            )
        visual_records = []
        for label in spec["visual"]:
            actor = by_label.get(label)
            if actor is None:
                visual_records.append(
                    {"label": label, "found": False}
                )
                continue
            component = actor.static_mesh_component
            visual_records.append(
                {
                    "label": label,
                    "found": True,
                    "collisionEnabled": str(
                        component.get_collision_enabled()
                    ),
                    "collisionProfile": str(
                        component.get_collision_profile_name()
                    ),
                }
            )
        runs.append(
            {
                "actorCount": len(actors),
                "cameraCount": sum(
                    actor.get_class().get_name() == "CameraActor"
                    for actor in actors
                ),
                "spawns": spawns,
                "visualActors": visual_records,
            }
        )
    return {
        "loadPassed": True,
        "repeatLoadPassed": True,
        "runs": runs,
        "actorCountsEqual": runs[0]["actorCount"] == runs[1]["actorCount"],
        "cameraCountsEqual": (
            runs[0]["cameraCount"] == runs[1]["cameraCount"]
        ),
        "spawnsPassed": all(
            item["found"]
            and item["class"] == "PlayerStart"
            and item["tagMatches"]
            for run in runs
            for item in run["spawns"]
        ),
        "visualCollisionDisabled": all(
            "NO_COLLISION" in item["collisionEnabled"].upper()
            for run in runs
            for item in run["visualActors"]
            if item["found"]
        ),
    }


registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Unable to load registry {REGISTRY_PATH}")
registered = {
    str(profile.get_editor_property("scene_id")): profile
    for profile in registry.get_editor_property("scene_profiles")
}

results = {}
for scene_id, spec in SCENES.items():
    profile = verify_profile(scene_id, spec)
    level = verify_level(spec)
    registered_path = (
        registered[scene_id].get_path_name()
        if scene_id in registered
        else None
    )
    profile["registeredMatch"] = (
        registered_path == profile["profilePath"]
    )
    results[scene_id] = {
        "profile": profile,
        "level": level,
    }

checks = {
    "registryContainsS03S04S05": set(registered) == {"S03", "S04", "S05"},
    "s04Profile": all(results["S04"]["profile"]["checks"].values()),
    "s05Profile": all(results["S05"]["profile"]["checks"].values()),
    "s04Registered": results["S04"]["profile"]["registeredMatch"],
    "s05Registered": results["S05"]["profile"]["registeredMatch"],
    "s04RepeatLoad": results["S04"]["level"]["repeatLoadPassed"],
    "s05RepeatLoad": results["S05"]["level"]["repeatLoadPassed"],
    "s04Layout": (
        results["S04"]["level"]["actorCountsEqual"]
        and results["S04"]["level"]["cameraCountsEqual"]
        and results["S04"]["level"]["spawnsPassed"]
        and results["S04"]["level"]["visualCollisionDisabled"]
    ),
    "s05Layout": (
        results["S05"]["level"]["actorCountsEqual"]
        and results["S05"]["level"]["cameraCountsEqual"]
        and results["S05"]["level"]["spawnsPassed"]
        and results["S05"]["level"]["visualCollisionDisabled"]
    ),
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "branch": "verify/b-s04-s05-a-integration-20261208",
    "sourceCommit": "417afe15f37c62cb9998bd583251233091516e22",
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "checks": checks,
    "registrySceneIds": sorted(registered),
    "scenes": results,
    "boundary": (
        "A Data Asset registration and B visual/spawn/camera layout only. "
        "C collision channels, PIE vehicle spawning and cross-scene reset "
        "remain pending."
    ),
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2, default=str),
    encoding="utf-8",
)
unreal.log(f"B_S04_S05_A_INTEGRATION_STATUS={report['status']}")
unreal.log(f"B_S04_S05_A_INTEGRATION_REPORT={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
