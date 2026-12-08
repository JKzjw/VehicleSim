"""Create and register the S04/S05 scene profiles for C acceptance."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_S04_S05_2026-12-08"
    / "scene_profiles.json"
)
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"

SCENES = {
    "S04": {
        "asset": "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S04",
        "level": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
        "display": "S04 Bridge",
        "lighting": "S04_Bridge_Day",
        "spawns": ["S04_Spawn_Vehicle_A", "S04_Spawn_Vehicle_B"],
    },
    "S05": {
        "asset": "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S05",
        "level": "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
        "display": "S05 Test Track",
        "lighting": "S05_TestTrack_Day",
        # Spawn A is on an elevated source section above the current coarse
        # collision proxy. Use ground-level B first and keep A for the second
        # vehicle / future refined elevated collision.
        "spawns": ["S05_Spawn_Vehicle_B", "S05_Spawn_Vehicle_A"],
    },
}

VEHICLE_PROFILE_PATHS = {
    vehicle_id: (
        f"/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_{vehicle_id}"
    )
    for vehicle_id in (
        "V01",
        "V04",
        "V05",
        "V06",
        "V07",
        "V08",
        "V09",
        "V10",
    )
}


def split_asset_path(path):
    package_path, asset_name = path.rsplit("/", 1)
    return package_path, asset_name


def ensure_asset(path, asset_class, factory):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing
    package_path, asset_name = split_asset_path(path)
    unreal.EditorAssetLibrary.make_directory(package_path)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        package_path,
        asset_class,
        factory,
    )
    if not asset:
        raise RuntimeError(f"Unable to create {path}")
    return asset


def normalized_asset_path(entry):
    path = (
        entry.get_path_name()
        if hasattr(entry, "get_path_name")
        else str(entry)
    )
    return path.split(".")[0]


def append_unique(entries, asset):
    path = normalized_asset_path(asset.get_path_name())
    output = [
        entry
        for entry in entries
        if normalized_asset_path(entry) != path
    ]
    output.append(asset)
    return output


def create_scene_profile(scene_id, spec, level):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property(
        "data_asset_class",
        unreal.SceneProfileDataAsset,
    )
    profile = ensure_asset(
        spec["asset"],
        unreal.SceneProfileDataAsset,
        factory,
    )
    profile.modify()
    profile.set_editor_property("scene_id", scene_id)
    profile.set_editor_property("display_name", spec["display"])
    profile.set_editor_property(
        "scene_type",
        unreal.VehicleSceneType.OUTDOOR,
    )
    profile.set_editor_property("owner", "C")
    profile.set_editor_property("level", level)
    profile.set_editor_property("default_spawn_tag", spec["spawns"][0])
    profile.set_editor_property("spawn_point_tags", spec["spawns"])
    profile.set_editor_property("default_vehicle_ids", ["V04"])
    profile.set_editor_property("lighting_profile", spec["lighting"])
    profile.set_editor_property(
        "collision_profile",
        "EnvironmentStatic",
    )
    profile.set_editor_property("enabled", True)
    profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PASS,
    )
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)
    return profile


def main():
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        raise RuntimeError(f"Missing registry: {REGISTRY_PATH}")

    vehicles = list(registry.get_editor_property("vehicle_profiles"))
    registered_vehicles = []
    missing_vehicles = []
    for vehicle_id, path in VEHICLE_PROFILE_PATHS.items():
        profile = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(profile, unreal.VehicleProfileDataAsset):
            vehicles = append_unique(vehicles, profile)
            registered_vehicles.append(vehicle_id)
        else:
            missing_vehicles.append(vehicle_id)

    scenes = list(registry.get_editor_property("scene_profiles"))
    scene_rows = []
    for scene_id, spec in SCENES.items():
        level = unreal.EditorAssetLibrary.load_asset(
            f"{spec['level']}.{spec['level'].rsplit('/', 1)[-1]}"
        )
        if not isinstance(level, unreal.World):
            raise RuntimeError(f"Missing scene level: {spec['level']}")
        profile = create_scene_profile(scene_id, spec, level)
        scenes = append_unique(scenes, profile)
        scene_rows.append(
            {
                "sceneId": scene_id,
                "profile": profile.get_path_name(),
                "level": level.get_path_name(),
                "spawnPointTags": spec["spawns"],
                "defaultVehicleIds": ["V04"],
                "status": "PASS",
            }
        )

    registry.modify()
    registry.set_editor_property("vehicle_profiles", vehicles)
    registry.set_editor_property("scene_profiles", scenes)
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)

    report = {
        "status": "PASS" if not missing_vehicles else "PARTIAL",
        "registry": registry.get_path_name(),
        "registeredVehicles": registered_vehicles,
        "missingVehicles": missing_vehicles,
        "scenes": scene_rows,
        "registryVehicleEntries": [str(entry) for entry in vehicles],
        "registrySceneEntries": [str(entry) for entry in scenes],
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        "C_S04_S05_SCENE_PROFILES="
        f"{report['status']} scenes={scene_rows} "
        f"missingVehicles={missing_vehicles} report={REPORT_PATH}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
