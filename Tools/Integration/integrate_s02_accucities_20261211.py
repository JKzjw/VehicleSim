"""Create and register the S02 AccuCities scene profile."""

import json
import os

import unreal


ASSET_LIBRARY = unreal.EditorAssetLibrary
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
SCENE_TEMPLATE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S03"
)
SCENE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S02"
)
SCENE_LEVEL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad"
)
REPORT_REPO_PATH = (
    "Docs/Reports/A/S02_AccuCities_Profile_2026-12-11.json"
)


def name(value):
    return unreal.Name(str(value))


def text(value):
    return unreal.Text(str(value))


def object_path(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def unique_profiles(entries):
    output = []
    seen = set()
    for entry in entries:
        profile = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        if profile is None:
            continue
        path = profile.get_path_name()
        if path not in seen:
            seen.add(path)
            output.append(profile)
    return output


registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
template = ASSET_LIBRARY.load_asset(SCENE_TEMPLATE_PATH)
level = ASSET_LIBRARY.load_asset(SCENE_LEVEL_PATH)
if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Missing registry {REGISTRY_PATH}")
if not isinstance(template, unreal.SceneProfileDataAsset):
    raise RuntimeError(f"Missing scene template {SCENE_TEMPLATE_PATH}")
if not isinstance(level, unreal.World):
    raise RuntimeError(f"Missing S02 level {SCENE_LEVEL_PATH}")

if ASSET_LIBRARY.does_asset_exist(SCENE_PROFILE_PATH):
    profile = ASSET_LIBRARY.load_asset(SCENE_PROFILE_PATH)
else:
    profile = ASSET_LIBRARY.duplicate_asset(
        SCENE_TEMPLATE_PATH,
        SCENE_PROFILE_PATH,
    )
if not isinstance(profile, unreal.SceneProfileDataAsset):
    raise RuntimeError(f"Unable to create {SCENE_PROFILE_PATH}")

profile.modify()
profile.set_editor_property("scene_id", name("S02"))
profile.set_editor_property(
    "display_name",
    text("S02 London City Road - AccuCities TQ3280NE"),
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
    name("S02_Spawn_Vehicle_A"),
)
profile.set_editor_property(
    "spawn_point_tags",
    [
        name("S02_Spawn_Vehicle_A"),
        name("S02_Spawn_Vehicle_B"),
    ],
)
profile.set_editor_property(
    "default_vehicle_ids",
    [name("V04")],
)
profile.set_editor_property(
    "lighting_profile",
    name("Outdoor_City_Day"),
)
# C has not approved the final collision channel or proxy split.
profile.set_editor_property("collision_profile", name("None"))
profile.set_editor_property("enabled", True)
profile.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PENDING_REVIEW,
)
ASSET_LIBRARY.save_loaded_asset(profile)

vehicle_profiles = unique_profiles(
    registry.get_editor_property("vehicle_profiles")
)
scene_profiles = unique_profiles(
    registry.get_editor_property("scene_profiles")
)
if profile not in scene_profiles:
    scene_profiles.append(profile)
registry.modify()
registry.set_editor_property("vehicle_profiles", vehicle_profiles)
registry.set_editor_property("scene_profiles", scene_profiles)
ASSET_LIBRARY.save_loaded_asset(registry)

scene_ids = [
    str(item.get_editor_property("scene_id"))
    for item in scene_profiles
]
vehicle_ids = [
    str(item.get_editor_property("asset_id"))
    for item in vehicle_profiles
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
checks = {
    "profileExists": ASSET_LIBRARY.does_asset_exist(
        SCENE_PROFILE_PATH
    ),
    "profileSceneId": (
        str(profile.get_editor_property("scene_id")) == "S02"
    ),
    "profileOutdoor": (
        profile.get_editor_property("scene_type")
        == unreal.VehicleSceneType.OUTDOOR
    ),
    "levelReference": (
        object_path(profile.get_editor_property("level"))
        == f"{SCENE_LEVEL_PATH}.L_S02_CityRoad"
    ),
    "defaultSpawn": (
        str(profile.get_editor_property("default_spawn_tag"))
        == "S02_Spawn_Vehicle_A"
    ),
    "spawnTags": spawn_tags
    == ["S02_Spawn_Vehicle_A", "S02_Spawn_Vehicle_B"],
    "defaultVehicle": default_vehicle_ids == ["V04"],
    "lightingProfile": (
        str(profile.get_editor_property("lighting_profile"))
        == "Outdoor_City_Day"
    ),
    "collisionNotFrozen": collision_profile in {"None", ""},
    "registered": "S02" in scene_ids,
    "sceneIdsUnique": len(scene_ids) == len(set(scene_ids)),
    "vehicleIdsUnique": len(vehicle_ids) == len(set(vehicle_ids)),
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "sceneProfile": SCENE_PROFILE_PATH,
    "sceneLevel": SCENE_LEVEL_PATH,
    "sceneId": "S02",
    "sceneType": str(profile.get_editor_property("scene_type")),
    "owner": str(profile.get_editor_property("owner")),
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
    "registryVehicleIds": sorted(vehicle_ids),
    "registrySceneIds": sorted(scene_ids),
}
absolute_report = os.path.join(
    unreal.Paths.project_dir(),
    REPORT_REPO_PATH,
)
os.makedirs(os.path.dirname(absolute_report), exist_ok=True)
with open(absolute_report, "w", encoding="utf-8") as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)

unreal.log(
    f"S02_PROFILE_INTEGRATION={report['status']} "
    f"scenes={sorted(scene_ids)} collision={collision_profile}"
)
if report["status"] != "PASS":
    raise RuntimeError(f"S02 profile integration failed: {checks}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
