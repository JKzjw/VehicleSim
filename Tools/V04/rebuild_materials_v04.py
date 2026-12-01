import json
import os
import re

import unreal


GLB = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\02_车辆资产\V04_皮卡\04_导出\V04_Pickup_Validation.glb"
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
MESH_PATH = f"{BASE_PATH}/Meshes"
SOURCE_PATH = f"{BASE_PATH}/SourceMaterials"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "material_rebuild_report.json",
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

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset = unreal.EditorAssetLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def safe_texture_name(name):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_")
    if not cleaned:
        cleaned = "Texture"
    return cleaned if cleaned.startswith("T_V04_") else f"T_V04_{cleaned}"


for path in (MATERIAL_PATH, TEXTURE_PATH):
    if editor_asset.does_directory_exist(path):
        editor_asset.delete_directory(path)
    ensure_directory(path)
if editor_asset.does_directory_exist(SOURCE_PATH):
    editor_asset.delete_directory(SOURCE_PATH)
ensure_directory(SOURCE_PATH)

task = unreal.AssetImportTask()
task.filename = GLB
task.destination_path = SOURCE_PATH
task.destination_name = "V04_MaterialSource"
task.automated = True
task.replace_existing = True
task.save = True
asset_tools.import_asset_tasks([task])

source_materials = []
source_textures = []
for asset_path in editor_asset.list_assets(SOURCE_PATH, recursive=True):
    asset = editor_asset.load_asset(asset_path)
    if isinstance(asset, unreal.MaterialInstance):
        source_materials.append(asset)
    elif isinstance(asset, unreal.Texture2D):
        source_textures.append(asset)

report = {
    "sourceMaterials": len(source_materials),
    "sourceTextures": len(source_textures),
    "textureCopies": [],
    "materialCopies": [],
    "materialMappings": {},
    "failures": [],
}

texture_map = {}
used_names = set()
for texture in source_textures:
    base_name = safe_texture_name(texture.get_name())
    final_name = base_name
    index = 2
    while final_name.lower() in used_names:
        final_name = f"{base_name}_{index:02d}"
        index += 1
    used_names.add(final_name.lower())
    destination = f"{TEXTURE_PATH}/{final_name}"
    copied = asset_tools.duplicate_asset(final_name, TEXTURE_PATH, texture)
    if copied is None:
        report["failures"].append(f"texture {texture.get_name()}")
        continue
    editor_asset.save_loaded_asset(copied, only_if_is_dirty=True)
    texture_map[texture.get_path_name()] = copied
    report["textureCopies"].append(destination)

material_map = {}
for material in source_materials:
    destination = f"{MATERIAL_PATH}/{material.get_name()}"
    copied = asset_tools.duplicate_asset(
        material.get_name(), MATERIAL_PATH, material
    )
    if copied is None:
        report["failures"].append(f"material {material.get_name()}")
        continue
    parameter_map = {}
    for parameter_object in unreal.MaterialEditingLibrary.get_texture_parameter_names(
        material
    ):
        parameter = str(parameter_object)
        source_texture = (
            unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
                material, parameter
            )
        )
        if not source_texture:
            continue
        source_path = source_texture.get_path_name()
        target_texture = texture_map.get(source_path)
        if target_texture is None:
            continue
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
            copied, parameter, target_texture
        )
        parameter_map[parameter] = target_texture.get_path_name()
    editor_asset.save_loaded_asset(copied, only_if_is_dirty=True)
    material_map[material.get_name()] = copied
    report["materialCopies"].append(destination)
    report["materialMappings"][material.get_name()] = parameter_map

for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        report["failures"].append(f"mesh SM_{part_name}")
        continue
    for index in range(sms.get_number_materials(mesh)):
        current = mesh.get_material(index)
        material_name = current.get_name() if current else ""
        replacement = material_map.get(material_name)
        if replacement is None:
            report["failures"].append(
                f"slot {part_name}[{index}] material {material_name}"
            )
            continue
        mesh.set_material(index, replacement)
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)

if editor_asset.does_directory_exist(SOURCE_PATH):
    editor_asset.delete_directory(SOURCE_PATH)

report["finalMaterials"] = len(
    editor_asset.list_assets(MATERIAL_PATH, recursive=True)
)
report["finalTextures"] = len(
    editor_asset.list_assets(TEXTURE_PATH, recursive=True)
)
report["status"] = "PASS" if not report["failures"] else "PARTIAL"
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_MATERIAL_REBUILD_OK=" + REPORT_PATH)
