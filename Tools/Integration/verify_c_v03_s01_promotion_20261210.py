"""Verify the promoted official V03/S01 registry after a restart."""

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
S01_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S01"
)
V03_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03"
)
V03_PHYSICS_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V03"
)
V03_BLUEPRINT_PATH = (
    "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
)
S01_LEVEL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
)

REPORT_REPO_PATH = (
    "Docs/Reports/A/V03_S01_C_PromotionVerify_2026-12-10.json"
)
REPORT_EVIDENCE_PATH = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\06_测试与验收\V03_S01_C_2026-12-10"
    r"\V03_S01_C_PromotionVerify_2026-12-10.json"
)


def path_name(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def enum_name(value):
    rendered = str(value)
    if "." in rendered:
        rendered = rendered.split(".", 1)[1]
    return rendered.split(":", 1)[0].strip("<>")


registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
s01_profile = ASSET_LIBRARY.load_asset(S01_PROFILE_PATH)
v03_profile = ASSET_LIBRARY.load_asset(V03_PROFILE_PATH)
v03_physics = ASSET_LIBRARY.load_asset(V03_PHYSICS_PATH)
v03_blueprint = ASSET_LIBRARY.load_asset(V03_BLUEPRINT_PATH)

if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Missing registry {REGISTRY_PATH}")
if not isinstance(s01_profile, unreal.SceneProfileDataAsset):
    raise RuntimeError(f"Missing S01 profile {S01_PROFILE_PATH}")
if not isinstance(v03_profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError(f"Missing V03 profile {V03_PROFILE_PATH}")
if not isinstance(
    v03_physics,
    unreal.VehiclePhysicsProfileDataAsset,
):
    raise RuntimeError(f"Missing V03 physics {V03_PHYSICS_PATH}")
if not isinstance(v03_blueprint, unreal.Blueprint):
    raise RuntimeError(f"Missing V03 Blueprint {V03_BLUEPRINT_PATH}")

vehicles = []
for entry in registry.get_editor_property("vehicle_profiles"):
    profile = (
        entry.load_synchronous()
        if hasattr(entry, "load_synchronous")
        else entry
    )
    if profile:
        vehicles.append(profile)
scenes = []
for entry in registry.get_editor_property("scene_profiles"):
    profile = (
        entry.load_synchronous()
        if hasattr(entry, "load_synchronous")
        else entry
    )
    if profile:
        scenes.append(profile)

vehicle_ids = [
    str(profile.get_editor_property("asset_id"))
    for profile in vehicles
]
scene_ids = [
    str(profile.get_editor_property("scene_id"))
    for profile in scenes
]

if not LEVEL_SUBSYSTEM.load_level(S01_LEVEL_PATH):
    raise RuntimeError(f"Unable to load {S01_LEVEL_PATH}")
actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
class_counts = {}
actors_by_tag = {}
labels = set()
for actor in actors:
    class_name = actor.get_class().get_name()
    class_counts[class_name] = class_counts.get(class_name, 0) + 1
    labels.add(actor.get_actor_label())
    for tag in actor.get_editor_property("tags"):
        actors_by_tag[str(tag)] = actor

spawn_results = []
for tag in ("S01_Spawn_Vehicle_A", "S01_Spawn_Vehicle_B"):
    actor = actors_by_tag.get(tag)
    if (
        actor is None
        or actor.get_class().get_name() != "PlayerStart"
    ):
        raise RuntimeError(f"Invalid S01 spawn tag {tag}")
    location = actor.get_actor_location()
    spawn_results.append(
        {
            "tag": tag,
            "label": actor.get_actor_label(),
            "locationCm": [
                round(float(location.x), 3),
                round(float(location.y), 3),
                round(float(location.z), 3),
            ],
        }
    )

expected_vehicle_ids = [
    "V01",
    "V03",
    "V04",
    "V05",
    "V06",
    "V07",
    "V08",
    "V09",
    "V10",
]
expected_scene_ids = ["S01", "S03", "S04", "S05"]
checks = {
    "officialVehicleIdsExact": sorted(vehicle_ids)
    == sorted(expected_vehicle_ids),
    "officialSceneIdsExact": sorted(scene_ids)
    == sorted(expected_scene_ids),
    "vehicleIdsUnique": len(vehicle_ids) == len(set(vehicle_ids)),
    "sceneIdsUnique": len(scene_ids) == len(set(scene_ids)),
    "v03RegisteredPass": (
        "V03" in vehicle_ids
        and enum_name(v03_profile.get_editor_property("status"))
        == "PASS"
    ),
    "s01RegisteredPass": (
        "S01" in scene_ids
        and enum_name(s01_profile.get_editor_property("status"))
        == "PASS"
    ),
    "s01LevelLoaded": len(actors) > 0,
    "s01TwoSpawnTags": len(spawn_results) == 2,
    "s01TwoPlayerStarts": class_counts.get("PlayerStart", 0) == 2,
    "s01FiveCameras": class_counts.get("CameraActor", 0) == 5,
    "s01BothSpawnLabels": {
        "S01_Spawn_Vehicle_A",
        "S01_Spawn_Vehicle_B",
    }.issubset(labels),
    "v03BlueprintPersisted": "BP_Vehicle_V03_C"
    in (
        path_name(
            v03_profile.get_editor_property("vehicle_blueprint")
        )
        or ""
    ),
    "v03CollisionBindingPersisted": path_name(
        v03_physics.get_editor_property("chassis_collision_mesh")
    )
    in {
        "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/"
        "Collision/SM_V03_Collision.SM_V03_Collision",
        "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/"
        "Collision/SM_V03_Collision",
    },
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "registry": REGISTRY_PATH,
    "vehicleIds": sorted(vehicle_ids),
    "sceneIds": sorted(scene_ids),
    "s01ActorCount": len(actors),
    "s01ClassCounts": class_counts,
    "s01SpawnPoints": spawn_results,
    "s01LightingProfile": str(
        s01_profile.get_editor_property("lighting_profile")
    ),
    "s01CollisionProfile": str(
        s01_profile.get_editor_property("collision_profile")
    ),
    "v03MassKg": float(
        v03_physics.get_editor_property("mass_kg")
    ),
    "v03WheelRadiusCm": float(
        v03_physics.get_editor_property("wheel_radius_cm")
    ),
    "runtimeBoundary": (
        "Official registry persistence and S01 loading pass after restart. "
        "The following smoke test uses the official registry in runtime game "
        "mode; cross-scene GameInstance switching remains separately checked."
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
    f"V03_S01_C_PROMOTION_VERIFY={report['status']} "
    f"vehicles={vehicle_ids} scenes={scene_ids}"
)
if report["status"] != "PASS":
    raise RuntimeError(f"C promotion verification failed: {checks}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
