import json
import os
import re

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
SLOT_REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V07",
    "unreal_import_report.json",
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V07",
    "source_material_assignment.json",
)

PART_NAMES = (
    "V07_Body",
    "V07_Door_FL",
    "V07_Door_FR",
    "V07_Door_RL",
    "V07_Door_RR",
    "V07_Hood",
    "V07_Trunk",
    "V07_SteeringWheel",
    "V07_Wheel_FL",
    "V07_Wheel_FR",
    "V07_Wheel_RL",
    "V07_Wheel_RR",
)

editor_asset = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Material"


slot_report = json.loads(
    open(SLOT_REPORT_PATH, "r", encoding="utf-8").read()
)
material_map = {}
for asset_path in editor_asset.list_assets(MATERIAL_PATH, recursive=True):
    material = editor_asset.load_asset(asset_path)
    if not isinstance(material, unreal.MaterialInterface):
        continue
    key = material.get_name()
    if key.startswith("MI_V07_"):
        key = key[len("MI_V07_") :]
    material_map[key] = material

report = {"status": "FAIL", "assignments": {}, "failures": []}
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        report["failures"].append(f"mesh SM_{part_name}")
        continue
    slot_names = [
        item["name"]
        for item in slot_report["baseAssets"][part_name]["materials"]
    ]
    assignments = []
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        slot_name = (
            slot_names[index]
            if index < len(slot_names)
            else f"Slot_{index}"
        )
        key = safe_name(re.sub(r"^V07_", "", slot_name))
        material = material_map.get(key)
        if material is None and key.startswith("CarPaint"):
            material = material_map.get("CarPaint_2")
        if material is None:
            report["failures"].append(
                f"{part_name}[{index}] missing material {slot_name}"
            )
            continue
        mesh.set_material(index, material)
        assignments.append(
            {
                "slot": index,
                "sourceSlot": slot_name,
                "material": material.get_path_name(),
            }
        )
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
    report["assignments"][part_name] = assignments

report["status"] = "PASS" if not report["failures"] else "PARTIAL"
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V07_SOURCE_MATERIAL_ASSIGN_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
