"""Dump the vehicle/scene registry entries for conflict inspection."""

import json
import os

import unreal


REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"


def entry_path(entry):
    if hasattr(entry, "get_path_name"):
        return entry.get_path_name()
    return str(entry)


registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
if not registry:
    raise RuntimeError(f"Missing registry: {REGISTRY_PATH}")

report = {
    "path": registry.get_path_name(),
    "vehicleProfiles": [
        entry_path(entry)
        for entry in registry.get_editor_property("vehicle_profiles")
    ],
    "sceneProfiles": [
        entry_path(entry)
        for entry in registry.get_editor_property("scene_profiles")
    ],
}

output_path = os.path.join(
    unreal.Paths.project_saved_dir(),
    "RegistryMerge",
    "registry_entries.json",
)
os.makedirs(os.path.dirname(output_path), exist_ok=True)
with open(output_path, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log(
    "REGISTRY_DUMP: "
    f"vehicles={report['vehicleProfiles']} "
    f"scenes={report['sceneProfiles']} "
    f"report={output_path}"
)
