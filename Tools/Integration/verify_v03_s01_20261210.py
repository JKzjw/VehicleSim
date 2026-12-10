"""Verify persisted V03/S01 registry entries after an editor restart."""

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
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
VEHICLE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03"
)
VEHICLE_PHYSICS_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V03"
)
VEHICLE_BLUEPRINT_PATH = (
    "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
)
VEHICLE_BODY_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/Meshes/SM_V03_Body"
)
VEHICLE_COLLISION_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V03_Hatchback"
    "/Collision/SM_V03_Collision"
)
SCENE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S01"
)
SCENE_LEVEL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
)
REPORT_REPO_PATH = (
    "Docs/Reports/A/V03_S01_A_PersistedVerify_2026-12-10.json"
)
REPORT_EVIDENCE_PATH = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\06_测试与验收\V03_S01_A_2026-12-10"
    r"\V03_S01_A_PersistedVerify_2026-12-10.json"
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
        if profile:
            output.append(profile)
    return registry, output


registry, vehicles = load_entries("vehicle_profiles")
_, scenes = load_entries("scene_profiles")
vehicle_profile = ASSET_LIBRARY.load_asset(VEHICLE_PROFILE_PATH)
vehicle_physics = ASSET_LIBRARY.load_asset(VEHICLE_PHYSICS_PATH)
vehicle_blueprint = ASSET_LIBRARY.load_asset(VEHICLE_BLUEPRINT_PATH)
vehicle_body = ASSET_LIBRARY.load_asset(VEHICLE_BODY_PATH)
vehicle_collision = ASSET_LIBRARY.load_asset(VEHICLE_COLLISION_PATH)
physics_collision_reference = vehicle_physics.get_editor_property(
    "chassis_collision_mesh"
)
physics_collision = (
    physics_collision_reference.load_synchronous()
    if hasattr(physics_collision_reference, "load_synchronous")
    else physics_collision_reference
)
scene_profile = ASSET_LIBRARY.load_asset(SCENE_PROFILE_PATH)

if not isinstance(vehicle_profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError("V03 profile is missing after restart")
if not vehicle_physics:
    raise RuntimeError("V03 physics profile is missing after restart")
if not isinstance(vehicle_blueprint, unreal.Blueprint):
    raise RuntimeError("V03 Blueprint is missing after restart")
if not isinstance(vehicle_body, unreal.StaticMesh):
    raise RuntimeError("V03 body mesh is missing after restart")
if not isinstance(vehicle_collision, unreal.StaticMesh):
    raise RuntimeError("V03 collision mesh is missing after restart")
if not isinstance(physics_collision, unreal.StaticMesh):
    raise RuntimeError(
        "V03 PhysicsProfile collision binding is missing after restart"
    )
if not isinstance(scene_profile, unreal.SceneProfileDataAsset):
    raise RuntimeError("S01 profile is missing after restart")
if not ASSET_LIBRARY.does_asset_exist(SCENE_LEVEL_PATH):
    raise RuntimeError("S01 level is missing after restart")

if not LEVEL_SUBSYSTEM.load_level(SCENE_LEVEL_PATH):
    raise RuntimeError(f"Unable to load S01 level {SCENE_LEVEL_PATH}")
actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
actors_by_tag = {}
for actor in actors:
    for tag in actor.get_editor_property("tags"):
        actors_by_tag[str(tag)] = actor
spawn_checks = []
for spawn_tag in ("S01_Spawn_Vehicle_A", "S01_Spawn_Vehicle_B"):
    actor = actors_by_tag.get(spawn_tag)
    actor_tags = (
        [str(tag) for tag in actor.get_editor_property("tags")]
        if actor
        else []
    )
    passed = (
        actor is not None
        and actor.get_class().get_name() == "PlayerStart"
        and spawn_tag in actor_tags
    )
    if not passed:
        raise RuntimeError(f"S01 spawn point invalid: {spawn_tag}")
    location = actor.get_actor_location()
    spawn_checks.append(
        {
            "tag": spawn_tag,
            "locationCm": [
                round(float(location.x), 3),
                round(float(location.y), 3),
                round(float(location.z), 3),
            ],
        }
    )

class_counts = {}
for actor in actors:
    actor_class = actor.get_class().get_name()
    class_counts[actor_class] = class_counts.get(actor_class, 0) + 1
camera_count = class_counts.get("CameraActor", 0)
if camera_count != 5:
    raise RuntimeError(
        f"Expected 5 S01 CameraActors, found {camera_count}"
    )
for required_class in (
    "SkyLight",
    "DirectionalLight",
    "ExponentialHeightFog",
    "PostProcessVolume",
):
    if class_counts.get(required_class, 0) < 1:
        raise RuntimeError(
            f"Missing required S01 actor class {required_class}"
        )

vehicle_paths = {
    path_name(profile): profile for profile in vehicles
}
scene_paths = {
    path_name(profile): profile for profile in scenes
}
vehicle_ids = [
    str(profile.get_editor_property("asset_id"))
    for profile in vehicles
]
scene_ids = [
    str(profile.get_editor_property("scene_id"))
    for profile in scenes
]
spawn_tags = [
    str(item)
    for item in scene_profile.get_editor_property(
        "spawn_point_tags"
    )
]
default_vehicle_ids = [
    str(item)
    for item in scene_profile.get_editor_property(
        "default_vehicle_ids"
    )
]
parts = list(vehicle_profile.get_editor_property("parts"))

checks = {
    "v03ProfilePersisted": (
        str(vehicle_profile.get_editor_property("asset_id")) == "V03"
    ),
    "v03Registered": (
        vehicle_profile.get_path_name() in vehicle_paths
        and "V03" in vehicle_ids
    ),
    "v03Has12Parts": len(parts) == 12,
    "v03ReferencesValid": (
        path_name(
            vehicle_profile.get_editor_property(
                "vehicle_blueprint"
            )
        )
        is not None
        and path_name(
            vehicle_profile.get_editor_property("body_mesh")
        )
        == vehicle_body.get_path_name()
        and path_name(
            vehicle_profile.get_editor_property("physics_profile")
        )
        == vehicle_physics.get_path_name()
    ),
    "v03CollisionTriangles": vehicle_collision.get_num_triangles(0)
    == 48,
    "v03PhysicsBindingPersisted": (
        physics_collision.get_path_name()
        == vehicle_collision.get_path_name()
    ),
    "s01ProfilePersisted": (
        str(scene_profile.get_editor_property("scene_id")) == "S01"
    ),
    "s01Registered": (
        scene_profile.get_path_name() in scene_paths
        and "S01" in scene_ids
    ),
    "s01LevelReferenceValid": (
        path_name(scene_profile.get_editor_property("level"))
        == f"{SCENE_LEVEL_PATH}.L_S01_Garage"
    ),
    "s01SpawnReferencesValid": spawn_tags
    == ["S01_Spawn_Vehicle_A", "S01_Spawn_Vehicle_B"],
    "s01DefaultsValid": default_vehicle_ids == ["V01", "V03"],
    "s01LevelLoaded": len(actors) > 0,
    "s01SpawnsValid": len(spawn_checks) == 2,
    "s01FiveCameras": camera_count == 5,
    "vehicleIdsUnique": len(vehicle_ids) == len(set(vehicle_ids)),
    "sceneIdsUnique": len(scene_ids) == len(set(scene_ids)),
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "vehicleProfilePath": vehicle_profile.get_path_name(),
    "vehiclePhysicsPath": vehicle_physics.get_path_name(),
    "vehicleBlueprintPath": vehicle_blueprint.get_path_name(),
    "vehicleBodyPath": vehicle_body.get_path_name(),
    "vehicleCollisionPath": vehicle_collision.get_path_name(),
    "physicsCollisionPath": physics_collision.get_path_name(),
    "sceneProfilePath": scene_profile.get_path_name(),
    "sceneLevelPath": SCENE_LEVEL_PATH,
    "partCount": len(parts),
    "collisionTriangles": vehicle_collision.get_num_triangles(0),
    "spawnTags": spawn_tags,
    "spawnPointChecks": spawn_checks,
    "defaultVehicleIds": default_vehicle_ids,
    "sceneActorCount": len(actors),
    "sceneClassCounts": class_counts,
    "registryVehicleIds": sorted(vehicle_ids),
    "registrySceneIds": sorted(scene_ids),
    "runtimeBoundary": (
        "Persistence is verified after process restart. C still owns "
        "Chaos physics, collisions, dual-vehicle PIE, scene switching, "
        "and reset acceptance."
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

unreal.log(
    f"V03_S01_A_PERSISTED_VERIFY={report['status']} "
    f"vehicles={vehicle_ids} scenes={scene_ids}"
)
if report["status"] != "PASS":
    raise RuntimeError(f"Persisted verification failed: {checks}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
