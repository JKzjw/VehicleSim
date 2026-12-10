"""Create a C-only V03/S01 registry without changing A's official registry."""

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
    / "v03_s01_test_registry.json"
)
ASSET_LIBRARY = unreal.EditorAssetLibrary

OFFICIAL_REGISTRY = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
TEST_REGISTRY = (
    "/Game/VehicleSim/Data/Systems/C_Audit/"
    "DA_VehicleSceneRegistry_C_V03S01"
)
S01_PROFILE = (
    "/Game/VehicleSim/Data/Scenes/C_Audit/"
    "DA_SceneProfile_S01_C_Audit"
)
S01_LEVEL = "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
V03_PROFILE = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03"


def split_asset_path(path):
    package_path, asset_name = path.rsplit("/", 1)
    return package_path, asset_name


def ensure_asset(path, asset_class, factory):
    existing = ASSET_LIBRARY.load_asset(path)
    if existing:
        return existing
    package_path, asset_name = split_asset_path(path)
    ASSET_LIBRARY.make_directory(package_path)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        package_path,
        asset_class,
        factory,
    )
    if not asset:
        raise RuntimeError(f"Unable to create {path}")
    return asset


def normalized_path(entry):
    text = (
        entry.get_path_name()
        if hasattr(entry, "get_path_name")
        else str(entry)
    )
    return text.split(".")[0]


def append_unique(entries, asset):
    path = normalized_path(asset)
    output = [
        entry for entry in entries
        if normalized_path(entry) != path
    ]
    output.append(asset)
    return output


level = ASSET_LIBRARY.load_asset(
    f"{S01_LEVEL}.L_S01_Garage"
)
if not isinstance(level, unreal.World):
    raise RuntimeError(f"Missing S01 level {S01_LEVEL}")
v03_profile = ASSET_LIBRARY.load_asset(V03_PROFILE)
if not isinstance(v03_profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError(f"Missing V03 profile {V03_PROFILE}")

scene_factory = unreal.DataAssetFactory()
scene_factory.set_editor_property(
    "data_asset_class",
    unreal.SceneProfileDataAsset,
)
scene_profile = ensure_asset(
    S01_PROFILE,
    unreal.SceneProfileDataAsset,
    scene_factory,
)
scene_profile.modify()
scene_profile.set_editor_property("scene_id", "S01")
scene_profile.set_editor_property(
    "display_name",
    "Basement Parking Garage (C Audit)",
)
scene_profile.set_editor_property(
    "scene_type",
    unreal.VehicleSceneType.INDOOR,
)
scene_profile.set_editor_property("owner", "C")
scene_profile.set_editor_property("level", level)
scene_profile.set_editor_property(
    "default_spawn_tag",
    "S01_Spawn_Vehicle_A",
)
scene_profile.set_editor_property(
    "spawn_point_tags",
    ["S01_Spawn_Vehicle_A", "S01_Spawn_Vehicle_B"],
)
scene_profile.set_editor_property("default_vehicle_ids", ["V03"])
scene_profile.set_editor_property("lighting_profile", "S01_Garage")
scene_profile.set_editor_property(
    "collision_profile",
    "EnvironmentStatic",
)
scene_profile.set_editor_property("enabled", True)
scene_profile.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PASS,
)
ASSET_LIBRARY.save_loaded_asset(scene_profile, False)

official = ASSET_LIBRARY.load_asset(OFFICIAL_REGISTRY)
if not isinstance(official, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Missing official registry {OFFICIAL_REGISTRY}")
if ASSET_LIBRARY.does_asset_exist(TEST_REGISTRY):
    test_registry = ASSET_LIBRARY.load_asset(TEST_REGISTRY)
else:
    test_registry = ASSET_LIBRARY.duplicate_asset(
        OFFICIAL_REGISTRY,
        TEST_REGISTRY,
    )
if not isinstance(test_registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Unable to create {TEST_REGISTRY}")

vehicles = [
    entry for entry in test_registry.get_editor_property("vehicle_profiles")
    if normalized_path(entry) not in {"None", ""}
]
vehicles = append_unique(vehicles, v03_profile)
scenes = [
    entry for entry in test_registry.get_editor_property("scene_profiles")
    if normalized_path(entry) not in {"None", ""}
]
scenes = append_unique(scenes, scene_profile)
test_registry.modify()
test_registry.set_editor_property("vehicle_profiles", vehicles)
test_registry.set_editor_property("scene_profiles", scenes)
ASSET_LIBRARY.save_loaded_asset(test_registry, False)

errors = []
vehicles = list(test_registry.get_editor_property("vehicle_profiles"))
scenes = list(test_registry.get_editor_property("scene_profiles"))
valid = (
    any("DA_VehicleProfile_V03" in str(entry) for entry in vehicles)
    and any("DA_SceneProfile_S01_C_Audit" in str(entry) for entry in scenes)
)
if not valid:
    errors.append("V03 or S01 entry missing after save.")
report = {
    "status": "PASS" if valid else "FAIL",
    "registry": test_registry.get_path_name(),
    "sceneProfile": scene_profile.get_path_name(),
    "vehicleProfile": v03_profile.get_path_name(),
    "vehicleEntries": [str(entry) for entry in vehicles],
    "sceneEntries": [str(entry) for entry in scenes],
    "validationErrors": errors,
}
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(
    f"C_V03_S01_TEST_REGISTRY={report['status']} "
    f"report={REPORT_PATH}"
)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
