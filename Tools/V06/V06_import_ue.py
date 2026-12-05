"""Import V06 meshes, LODs, and collision into Unreal Engine."""

import json
import os
import re

import unreal


SOURCE_DIR = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\04_导出\UnrealParts"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V06_MPV"
MESH_PATH = f"{BASE_PATH}/Meshes"
LOD_SOURCE_PATH = f"{BASE_PATH}/LODSources"
COLLISION_PATH = f"{BASE_PATH}/Collision"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
REPORT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料\UE静态导入.json"
)

PART_NAMES = (
    "V06_Body",
    "V06_Door_FL",
    "V06_Door_FR",
    "V06_Door_RL",
    "V06_Door_RR",
    "V06_Hood",
    "V06_Trunk",
    "V06_SteeringWheel",
    "V06_Wheel_FL",
    "V06_Wheel_FR",
    "V06_Wheel_RL",
    "V06_Wheel_RR",
)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
material_library = unreal.MaterialEditingLibrary
if static_mesh_subsystem is None:
    raise RuntimeError("StaticMeshEditorSubsystem is unavailable")

unreal.SystemLibrary.execute_console_command(
    None, "Interchange.FeatureFlags.Import.FBX 0"
)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Material"


def import_fbx(filename, destination_path, asset_name):
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = destination_path
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True

    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_as_skeletal = False
    options.import_rigid_mesh = True
    options.import_animations = False
    options.import_materials = True
    options.import_textures = True
    options.static_mesh_import_data.combine_meshes = True
    options.static_mesh_import_data.generate_lightmap_u_vs = True
    options.static_mesh_import_data.transform_vertex_to_absolute = False
    options.static_mesh_import_data.bake_pivot_in_vertex = False
    options.static_mesh_import_data.convert_scene = True
    options.static_mesh_import_data.convert_scene_unit = False
    options.static_mesh_import_data.import_uniform_scale = 1.0
    options.static_mesh_import_data.force_front_x_axis = False
    options.static_mesh_import_data.auto_generate_collision = False
    options.static_mesh_import_data.build_nanite = False
    options.static_mesh_import_data.remove_degenerates = False
    options.static_mesh_import_data.normal_import_method = (
        unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    )
    task.options = options

    asset_tools.import_asset_tasks([task])
    imported = list(task.get_objects())
    if not imported:
        raise RuntimeError(f"Import produced no object: {filename}")
    return imported


def find_static_mesh(imported, expected_name):
    candidates = [
        obj for obj in imported if isinstance(obj, unreal.StaticMesh)
    ]
    if not candidates:
        raise RuntimeError(f"No StaticMesh in import result for {expected_name}")
    for candidate in candidates:
        if candidate.get_name() == expected_name:
            return candidate
    return candidates[0]


def mesh_record(mesh):
    bounds = mesh.get_bounding_box()
    materials = []
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        material = mesh.get_material(index)
        materials.append(
            {
                "slot": index,
                "name": material.get_name() if material else None,
                "path": material.get_path_name() if material else None,
            }
        )
    return {
        "assetPath": mesh.get_path_name(),
        "triangles": mesh.get_num_triangles(0),
        "vertices": mesh.get_num_vertices(0),
        "boundsMin": [bounds.min.x, bounds.min.y, bounds.min.z],
        "boundsMax": [bounds.max.x, bounds.max.y, bounds.max.z],
        "materials": materials,
    }


if editor_asset.does_directory_exist(BASE_PATH):
    for asset_path in list(editor_asset.list_assets(BASE_PATH, recursive=True)):
        if not editor_asset.delete_asset(asset_path):
            raise RuntimeError(f"Unable to clear generated asset {asset_path}")

for path in (MESH_PATH, LOD_SOURCE_PATH, COLLISION_PATH, MATERIAL_PATH):
    ensure_directory(path)

report = {
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "baseAssets": {},
    "lods": {},
    "collisionAssets": [],
    "warnings": [],
}

for part_name in PART_NAMES:
    print(f"V06_UE_IMPORT_BASE={part_name}", flush=True)
    asset_name = f"SM_{part_name}"
    filename = os.path.join(SOURCE_DIR, f"{asset_name}.fbx")
    imported = import_fbx(filename, MESH_PATH, asset_name)
    mesh = find_static_mesh(imported, asset_name)
    report["baseAssets"][part_name] = mesh_record(mesh)

for part_name in PART_NAMES:
    print(f"V06_UE_IMPORT_LODS={part_name}", flush=True)
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Unable to load SM_{part_name}")
    part_lods = {}
    for lod_index, suffix in ((1, "LOD1"), (2, "LOD2")):
        filename = os.path.join(
            SOURCE_DIR, f"SM_{part_name}_{suffix}.fbx"
        )
        result = static_mesh_subsystem.import_lod(mesh, lod_index, filename)
        part_lods[suffix] = {
            "sourceFile": filename,
            "assignedIndex": result,
        }
    part_lods["lodCount"] = static_mesh_subsystem.get_lod_count(mesh)
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
    report["lods"][part_name] = part_lods

for asset_path in list(editor_asset.list_assets(LOD_SOURCE_PATH, recursive=True)):
    editor_asset.delete_asset(asset_path)
if editor_asset.does_directory_exist(LOD_SOURCE_PATH):
    editor_asset.delete_directory(LOD_SOURCE_PATH)

collision_file = os.path.join(SOURCE_DIR, "SM_V06_Collision.fbx")
for obj in import_fbx(
    collision_file, COLLISION_PATH, "SM_V06_Collision"
):
    if isinstance(obj, unreal.StaticMesh):
        report["collisionAssets"].append(mesh_record(obj))

source_materials = []
seen_material_paths = set()
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        material = mesh.get_material(index)
        if material is None:
            continue
        path = material.get_path_name()
        if path not in seen_material_paths:
            seen_material_paths.add(path)
            source_materials.append(material)

material_renames = {}
texture_assets = {}
for index, material in enumerate(sorted(
    source_materials, key=lambda item: item.get_path_name()
)):
    source_path = material.get_path_name()
    editor_asset.save_loaded_asset(material, only_if_is_dirty=False)
    raw_name = material.get_name()
    parts = raw_name.split("___")
    if raw_name.startswith("HON_Odyssey_18_shared_") and len(parts) > 1:
        semantic = parts[1]
    else:
        semantic = parts[0]
    asset_name = f"MI_V06_{index:03d}_{safe_name(semantic)[:56]}"
    destination_path = f"{MATERIAL_PATH}/{asset_name}"
    if editor_asset.does_asset_exist(destination_path):
        editor_asset.delete_asset(destination_path)
    if not editor_asset.rename_asset(source_path, destination_path):
        raise RuntimeError(
            f"Unable to rename source material {source_path} "
            f"to {destination_path}"
        )
    material_renames[source_path] = destination_path
    renamed = editor_asset.load_asset(destination_path)
    try:
        texture_parameters = material_library.get_texture_parameter_names(
            renamed
        )
    except Exception:
        texture_parameters = []
    for parameter_name in texture_parameters:
        texture = material_library.get_texture_parameter_value(
            renamed, parameter_name
        )
        if isinstance(texture, unreal.Texture2D):
            editor_asset.save_loaded_asset(
                texture, only_if_is_dirty=False
            )
            texture_assets[texture.get_path_name()] = (
                texture.get_name()
            )
    editor_asset.save_loaded_asset(renamed, only_if_is_dirty=False)

for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        material = mesh.get_material(index)
        if material is None:
            continue
        renamed = editor_asset.load_asset(
            material.get_path_name().split(".", 1)[0]
        )
        if renamed:
            mesh.set_material(index, renamed)
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)

collision_mesh = editor_asset.load_asset(
    f"{COLLISION_PATH}/SM_V06_Collision"
)
basic_material = editor_asset.load_asset(
    "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
)
if isinstance(collision_mesh, unreal.StaticMesh):
    for index in range(
        static_mesh_subsystem.get_number_materials(collision_mesh)
    ):
        collision_mesh.set_material(index, basic_material)
    editor_asset.save_loaded_asset(collision_mesh, only_if_is_dirty=True)

report["sourceMaterials"] = {
    "count": len(source_materials),
    "renames": material_renames,
    "textureAssets": texture_assets,
}

report["contentAssets"] = list(
    editor_asset.list_assets(BASE_PATH, recursive=True)
)
report["status"] = (
    "PASS"
    if len(report["baseAssets"]) == len(PART_NAMES)
    and all(
        item["lodCount"] == 3 for item in report["lods"].values()
    )
    and len(report["collisionAssets"]) == 1
    else "FAIL"
)
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("V06_UNREAL_IMPORT_OK=" + REPORT_PATH)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
