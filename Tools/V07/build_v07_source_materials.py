import json
import os
import re

import unreal


SOURCE_GLTF = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V07_旅行车\01_源模型"
    r"\V07_Volvo_V60_Original\source\extracted\scene.gltf"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
SOURCE_PATH = f"{BASE_PATH}/MaterialSource"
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
    "source_material_build.json",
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

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Material"


def delete_directory_assets(path):
    if not editor_asset.does_directory_exist(path):
        return
    for asset_path in list(editor_asset.list_assets(path, recursive=True)):
        editor_asset.delete_asset(asset_path)
    editor_asset.delete_directory(path)


def rename_asset(source, destination):
    if source == destination:
        return True
    if editor_asset.does_asset_exist(destination):
        editor_asset.delete_asset(destination)
    return bool(editor_asset.rename_asset(source, destination))


delete_directory_assets(SOURCE_PATH)
delete_directory_assets(MATERIAL_PATH)
delete_directory_assets(TEXTURE_PATH)
ensure_directory(SOURCE_PATH)
ensure_directory(MATERIAL_PATH)
ensure_directory(TEXTURE_PATH)

task = unreal.AssetImportTask()
task.filename = SOURCE_GLTF
task.destination_path = SOURCE_PATH
task.destination_name = "V07_MaterialSource"
task.automated = True
task.replace_existing = True
task.save = True
asset_tools.import_asset_tasks([task])

materials = []
textures = []
source_meshes = []
for asset_path in list(editor_asset.list_assets(SOURCE_PATH, recursive=True)):
    asset = editor_asset.load_asset(asset_path)
    if isinstance(asset, unreal.MaterialInterface):
        materials.append(asset)
    elif isinstance(asset, unreal.Texture2D):
        textures.append(asset)
    elif isinstance(asset, unreal.StaticMesh):
        source_meshes.append(asset_path)

report = {
    "sourceMaterials": len(materials),
    "sourceTextures": len(textures),
    "materials": [],
    "textures": [],
    "assignments": {},
    "failures": [],
}

used_texture_names = set()
for texture in textures:
    base_name = f"T_V07_{safe_name(texture.get_name())}"
    final_name = base_name
    suffix = 2
    while final_name.lower() in used_texture_names:
        final_name = f"{base_name}_{suffix:02d}"
        suffix += 1
    used_texture_names.add(final_name.lower())
    old_path = texture.get_path_name().split(".")[0]
    new_path = f"{TEXTURE_PATH}/{final_name}"
    if rename_asset(old_path, new_path):
        report["textures"].append(new_path)
    else:
        report["failures"].append(f"texture {old_path}")

material_map = {}
used_material_names = set()
for material in materials:
    source_material_name = material.get_name()
    base_name = f"MI_V07_{safe_name(material.get_name())}"
    final_name = base_name
    suffix = 2
    while final_name.lower() in used_material_names:
        final_name = f"{base_name}_{suffix:02d}"
        suffix += 1
    used_material_names.add(final_name.lower())
    old_path = material.get_path_name().split(".")[0]
    new_path = f"{MATERIAL_PATH}/{final_name}"
    if rename_asset(old_path, new_path):
        renamed = editor_asset.load_asset(new_path)
        material_map[source_material_name] = renamed
        report["materials"].append(new_path)
    else:
        report["failures"].append(f"material {old_path}")

for mesh_path in source_meshes:
    editor_asset.delete_asset(mesh_path)
if editor_asset.does_directory_exist(SOURCE_PATH):
    for asset_path in list(
        editor_asset.list_assets(SOURCE_PATH, recursive=True)
    ):
        editor_asset.delete_asset(asset_path)
    editor_asset.delete_directory(SOURCE_PATH)

slot_report = json.loads(
    open(SLOT_REPORT_PATH, "r", encoding="utf-8").read()
)
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        report["failures"].append(f"mesh SM_{part_name}")
        continue
    assignments = []
    slot_names = [
        item["name"]
        for item in slot_report["baseAssets"][part_name]["materials"]
    ]
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        slot_name = (
            slot_names[index]
            if index < len(slot_names)
            else f"Slot_{index}"
        )
        source_name = re.sub(r"^V07_", "", slot_name)
        material = material_map.get(source_name)
        if material is None and source_name.startswith("CarPaint"):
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
unreal.log("V07_SOURCE_MATERIALS_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
