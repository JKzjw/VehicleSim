"""Verify S02 assets and editor-level S01-S05 level switching."""

import gc
import json
import os

import unreal


ASSET_LIBRARY = unreal.EditorAssetLibrary
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)
STATIC_MESH_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
SCENE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S02"
)
VISUAL_MESH_PATH = (
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/Meshes/SM_S02_Visual"
)
COLLISION_MESH_PATH = (
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/"
    "Collision/SM_S02_Collision"
)
SCENES = [
    (
        "S01",
        "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage",
    ),
    (
        "S02",
        "/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad",
    ),
    (
        "S03",
        "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom",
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
        "S01_Return",
        "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage",
    ),
]
REPORT_REPO_PATH = (
    "Docs/Reports/A/S02_AccuCities_LevelSwitch_2026-12-11.json"
)


def path_name(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def load_entries(property_name):
    registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
    if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        raise RuntimeError(f"Missing registry {REGISTRY_PATH}")
    output = []
    for entry in registry.get_editor_property(property_name):
        profile = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        if profile is not None:
            output.append(profile)
    return registry, output


def material_slots(mesh):
    count = STATIC_MESH_SUBSYSTEM.get_number_materials(mesh)
    values = [mesh.get_material(index) for index in range(count)]
    return {
        "count": count,
        "missing": [
            index for index, value in enumerate(values) if value is None
        ],
    }


registry, vehicles = load_entries("vehicle_profiles")
_, scenes = load_entries("scene_profiles")
profile = ASSET_LIBRARY.load_asset(SCENE_PROFILE_PATH)
visual = ASSET_LIBRARY.load_asset(VISUAL_MESH_PATH)
collision = ASSET_LIBRARY.load_asset(COLLISION_MESH_PATH)
if not isinstance(profile, unreal.SceneProfileDataAsset):
    raise RuntimeError(f"Missing S02 profile {SCENE_PROFILE_PATH}")
if not isinstance(visual, unreal.StaticMesh):
    raise RuntimeError(f"Missing S02 visual {VISUAL_MESH_PATH}")
if not isinstance(collision, unreal.StaticMesh):
    raise RuntimeError(f"Missing S02 collision {COLLISION_MESH_PATH}")

scene_ids = [
    str(item.get_editor_property("scene_id")) for item in scenes
]
vehicle_ids = [
    str(item.get_editor_property("asset_id")) for item in vehicles
]
spawn_tags = [
    str(item) for item in profile.get_editor_property("spawn_point_tags")
]
default_vehicle_ids = [
    str(item)
    for item in profile.get_editor_property("default_vehicle_ids")
]
collision_profile = str(
    profile.get_editor_property("collision_profile")
)

results = []
previous_prefix = None
for scene_id, level_path in SCENES:
    loaded = LEVEL_SUBSYSTEM.load_level(level_path)
    if not loaded:
        results.append(
            {
                "sceneId": scene_id,
                "level": level_path,
                "loaded": False,
            }
        )
        continue
    actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
    labels = sorted(actor.get_actor_label() for actor in actors)
    tags = {
        str(tag)
        for actor in actors
        for tag in actor.get_editor_property("tags")
    }
    class_counts = {}
    for actor in actors:
        actor_class = actor.get_class().get_name()
        class_counts[actor_class] = class_counts.get(actor_class, 0) + 1
    residual = (
        0
        if previous_prefix is None
        else sum(label.startswith(previous_prefix) for label in labels)
    )
    result = {
        "sceneId": scene_id,
        "level": level_path,
        "loaded": True,
        "actorCount": len(actors),
        "classCounts": class_counts,
        "playerStarts": class_counts.get("PlayerStart", 0),
        "cameraCount": class_counts.get("CameraActor", 0),
        "previousSceneResidualActors": residual,
        "labels": labels,
    }
    if scene_id in {"S02", "S01", "S01_Return"}:
        result["hasExpectedSpawnTags"] = {
            f"{scene_id.replace('_Return', '')}_Spawn_Vehicle_A",
            f"{scene_id.replace('_Return', '')}_Spawn_Vehicle_B",
        }.issubset(tags)
    results.append(result)
    prefix_scene = scene_id.replace("_Return", "")
    previous_prefix = f"{prefix_scene}_"
    actors.clear()
    del actors
    gc.collect()

s02_result = next(item for item in results if item["sceneId"] == "S02")
visual_slots = material_slots(visual)
collision_slots = material_slots(collision)
checks = {
    "s02ProfileExists": ASSET_LIBRARY.does_asset_exist(
        SCENE_PROFILE_PATH
    ),
    "s02ProfileId": (
        str(profile.get_editor_property("scene_id")) == "S02"
    ),
    "s02Outdoor": (
        profile.get_editor_property("scene_type")
        == unreal.VehicleSceneType.OUTDOOR
    ),
    "s02Level": (
        path_name(profile.get_editor_property("level"))
        == "/Game/VehicleSim/Art/Scenes/S02_CityRoad/"
        "L_S02_CityRoad.L_S02_CityRoad"
    ),
    "s02DefaultSpawn": (
        str(profile.get_editor_property("default_spawn_tag"))
        == "S02_Spawn_Vehicle_A"
    ),
    "s02SpawnTags": spawn_tags
    == ["S02_Spawn_Vehicle_A", "S02_Spawn_Vehicle_B"],
    "s02DefaultVehicle": default_vehicle_ids == ["V04"],
    "s02Lighting": (
        str(profile.get_editor_property("lighting_profile"))
        == "Outdoor_City_Day"
    ),
    "s02CollisionNotFrozen": collision_profile in {"None", ""},
    "s02Registered": "S02" in scene_ids,
    "sceneIdsUnique": len(scene_ids) == len(set(scene_ids)),
    "vehicleIdsUnique": len(vehicle_ids) == len(set(vehicle_ids)),
    "s02Loaded": s02_result.get("loaded", False),
    "s02TwoPlayerStarts": s02_result.get("playerStarts") == 2,
    "s02FiveCameras": s02_result.get("cameraCount") == 5,
    "s02SpawnTagsPresent": s02_result.get(
        "hasExpectedSpawnTags",
        False,
    ),
    "s02VisualMaterials": (
        visual_slots["count"] == 77
        and not visual_slots["missing"]
    ),
    "s02CollisionMaterial": (
        collision_slots["count"] == 1
        and not collision_slots["missing"]
    ),
    "allScenesAndReturnLoaded": all(
        item.get("loaded", False) for item in results
    ),
    "allSceneCallsHaveNoPriorSceneActors": all(
        item.get("previousSceneResidualActors", 0) == 0
        for item in results
    ),
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "sceneProfile": SCENE_PROFILE_PATH,
    "sceneType": str(profile.get_editor_property("scene_type")),
    "defaultSpawnTag": str(
        profile.get_editor_property("default_spawn_tag")
    ),
    "spawnPointTags": spawn_tags,
    "defaultVehicleIds": default_vehicle_ids,
    "lightingProfile": str(
        profile.get_editor_property("lighting_profile")
    ),
    "collisionProfile": collision_profile,
    "collisionPolicy": (
        "NOT_FROZEN_PENDING_C_EXPLICIT_CHANNEL_OR_PROXY_SPLIT"
    ),
    "registrySceneIds": sorted(scene_ids),
    "visualTriangles": visual.get_num_triangles(0),
    "collisionTriangles": collision.get_num_triangles(0),
    "visualMaterialSlots": visual_slots,
    "collisionMaterialSlots": collision_slots,
    "sequence": ["S01", "S02", "S03", "S04", "S05", "S01"],
    "results": results,
    "runtimeVehicleSpawnBoundary": (
        "Vehicle spawn is verified separately by the runtime "
        "S01-S05 scene switch runner."
    ),
}
absolute_report = os.path.join(
    unreal.Paths.project_dir(),
    REPORT_REPO_PATH,
)
os.makedirs(os.path.dirname(absolute_report), exist_ok=True)
with open(absolute_report, "w", encoding="utf-8") as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)

unreal.log(
    f"S02_LEVEL_SWITCH_VERIFY={report['status']} "
    f"scenes={sorted(scene_ids)}"
)
if report["status"] != "PASS":
    raise RuntimeError(f"S02 verification failed: {checks}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
