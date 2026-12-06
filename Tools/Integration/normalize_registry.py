"""Normalize the merged vehicle/scene registry to unique non-null entries."""

import json
import os

import unreal


REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
REPORT_PATH = "Docs/Reports/C/RegistryNormalization_2026-12-06.json"


def entry_path(entry):
    if hasattr(entry, "get_path_name"):
        return entry.get_path_name()
    return str(entry)


def unique_entries(entries):
    output = []
    seen = set()
    removed = []
    for entry in entries:
        path = entry_path(entry)
        normalized = path.split(".")[0]
        if not path or path == "None" or normalized in seen:
            removed.append(path)
            continue
        seen.add(normalized)
        output.append(entry)
    return output, removed


def main():
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if registry is None:
        raise RuntimeError(f"Missing {REGISTRY_PATH}")

    vehicles = list(registry.get_editor_property("vehicle_profiles"))
    scenes = list(registry.get_editor_property("scene_profiles"))
    normalized_vehicles, removed_vehicles = unique_entries(vehicles)
    normalized_scenes, removed_scenes = unique_entries(scenes)

    registry.modify()
    registry.set_editor_property(
        "vehicle_profiles",
        normalized_vehicles,
    )
    registry.set_editor_property(
        "scene_profiles",
        normalized_scenes,
    )
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)

    vehicle_paths = [entry_path(entry) for entry in normalized_vehicles]
    scene_paths = [entry_path(entry) for entry in normalized_scenes]
    expected_vehicle_names = [
        "DA_VehicleProfile_V04",
        "DA_VehicleProfile_V05",
        "DA_VehicleProfile_V06",
    ]
    checks = {
        "vehiclesUnique": len(vehicle_paths) == len(set(vehicle_paths)),
        "scenesUnique": len(scene_paths) == len(set(scene_paths)),
        "hasV04": any("V04" in path for path in vehicle_paths),
        "hasV05": any("V05" in path for path in vehicle_paths),
        "hasV06": any("V06" in path for path in vehicle_paths),
        "hasS03": any("S03" in path for path in scene_paths),
        "vehicleCountThree": len(vehicle_paths) == 3,
        "sceneCountOne": len(scene_paths) == 1,
    }
    report = {
        "status": "PASS" if all(checks.values()) else "FAIL",
        "registry": registry.get_path_name(),
        "vehicles": vehicle_paths,
        "scenes": scene_paths,
        "removedVehicles": removed_vehicles,
        "removedScenes": removed_scenes,
        "checks": checks,
    }
    report_path = os.path.join(unreal.Paths.project_dir(), REPORT_PATH)
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    unreal.log(
        "REGISTRY_NORMALIZE="
        f"{report['status']} vehicles={vehicle_paths} "
        f"scenes={scene_paths} report={report_path}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("Registry normalization failed")
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
