"""Restore the complete shared registry after the V01 rebuild."""

import json
import os

import unreal


REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
VEHICLE_PATHS = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V04",
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05",
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V06",
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V01",
)
SCENE_PATHS = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S03",
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V01",
    "registry_repair.json",
)


def load_required(path, asset_class):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if not isinstance(asset, asset_class):
        raise RuntimeError(f"Unable to load required asset: {path}")
    return asset


registry = load_required(
    REGISTRY_PATH,
    unreal.VehicleSceneRegistryDataAsset,
)
vehicles = [
    load_required(path, unreal.VehicleProfileDataAsset)
    for path in VEHICLE_PATHS
]
scenes = [
    load_required(path, unreal.SceneProfileDataAsset)
    for path in SCENE_PATHS
]
registry.set_editor_property("vehicle_profiles", vehicles)
registry.set_editor_property("scene_profiles", scenes)
unreal.EditorAssetLibrary.save_loaded_asset(
    registry,
    only_if_is_dirty=True,
)

report = {
    "status": "PASS",
    "registry": registry.get_path_name(),
    "vehicles": [asset.get_path_name() for asset in vehicles],
    "scenes": [asset.get_path_name() for asset in scenes],
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log(f"V01_REGISTRY_REPAIR_OK={REPORT_PATH}")
unreal.SystemLibrary.quit_editor()
