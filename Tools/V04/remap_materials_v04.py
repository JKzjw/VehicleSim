import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
MESH_PATH = f"{BASE_PATH}/Meshes"
SOURCE_PATH = f"{BASE_PATH}/SourceMaterials"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "material_remap_report.json",
)
PART_NAMES = (
    "V04_Body",
    "V04_Door_FL",
    "V04_Door_FR",
    "V04_Door_RL",
    "V04_Door_RR",
    "V04_Hood",
    "V04_Trunk",
    "V04_Wheel_FL",
    "V04_Wheel_FR",
    "V04_Wheel_RL",
    "V04_Wheel_RR",
    "V04_SteeringWheel",
)

editor_asset = unreal.EditorAssetLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

source_materials = {}
for asset_path in editor_asset.list_assets(SOURCE_PATH, recursive=True):
    asset = editor_asset.load_asset(asset_path)
    if isinstance(asset, unreal.MaterialInterface):
        source_materials[asset.get_name()] = asset

report = {
    "sourceMaterialCount": len(source_materials),
    "parts": {},
    "unmapped": [],
}
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Missing mesh SM_{part_name}")
    material_count = sms.get_number_materials(mesh)
    mappings = []
    for index in range(material_count):
        current = mesh.get_material(index)
        material_name = current.get_name() if current else ""
        source = source_materials.get(material_name)
        if source is None:
            report["unmapped"].append(
                {"part": part_name, "slot": index, "material": material_name}
            )
            continue
        mesh.set_material(index, source)
        mappings.append(
            {
                "slot": index,
                "materialName": material_name,
                "sourcePath": source.get_path_name(),
            }
        )
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
    report["parts"][part_name] = {
        "materialSlots": material_count,
        "mappedSlots": len(mappings),
        "mappings": mappings,
    }

report["status"] = "PASS" if not report["unmapped"] else "PARTIAL"
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_MATERIAL_REMAP_OK=" + REPORT_PATH)
