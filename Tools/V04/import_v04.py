import json
import os

import unreal


SOURCE_DIR = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\02_车辆资产\V04_皮卡\04_导出\UnrealParts"
COLLISION_SOURCE = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\02_车辆资产\V04_皮卡\04_导出\UnrealParts\SM_V04_Collision.fbx"
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
MESH_PATH = f"{BASE_PATH}/Meshes"
LOD_SOURCE_PATH = f"{BASE_PATH}/LODSources"
COLLISION_PATH = f"{BASE_PATH}/Collision"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "unreal_import_report.json",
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
static_mesh_subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
if static_mesh_subsystem is None:
    raise RuntimeError("StaticMeshEditorSubsystem is unavailable in this editor context")
unreal.SystemLibrary.execute_console_command(
    None, "Interchange.FeatureFlags.Import.FBX 0"
)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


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
    options.static_mesh_import_data.convert_scene_unit = True
    options.static_mesh_import_data.import_uniform_scale = 1.0
    options.static_mesh_import_data.force_front_x_axis = False
    options.static_mesh_import_data.auto_generate_collision = False
    options.static_mesh_import_data.build_nanite = False
    options.static_mesh_import_data.remove_degenerates = True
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
    candidates = [obj for obj in imported if isinstance(obj, unreal.StaticMesh)]
    if not candidates:
        raise RuntimeError(f"No StaticMesh in import result for {expected_name}")
    for candidate in candidates:
        if candidate.get_name() == expected_name:
            return candidate
    return candidates[0]


for path in (MESH_PATH, LOD_SOURCE_PATH, COLLISION_PATH):
    ensure_directory(path)
if editor_asset.does_directory_exist(LOD_SOURCE_PATH):
    editor_asset.delete_directory(LOD_SOURCE_PATH)
ensure_directory(LOD_SOURCE_PATH)

report = {
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "baseAssets": {},
    "lods": {},
    "collisionAssets": [],
    "warnings": [],
}

for part_name in PART_NAMES:
    asset_name = f"SM_{part_name}"
    filename = os.path.join(SOURCE_DIR, f"{asset_name}.fbx")
    imported = import_fbx(filename, MESH_PATH, asset_name)
    mesh = find_static_mesh(imported, asset_name)
    report["baseAssets"][part_name] = {
        "assetPath": mesh.get_path_name(),
        "objectPath": mesh.get_path_name(),
        "name": mesh.get_name(),
    }

for part_name in PART_NAMES:
    base_asset_path = f"{MESH_PATH}/SM_{part_name}"
    base_mesh = editor_asset.load_asset(base_asset_path)
    if not isinstance(base_mesh, unreal.StaticMesh):
        raise RuntimeError(f"Unable to load base mesh {base_asset_path}")

    part_lods = {}
    for lod_index, suffix in ((1, "LOD1"), (2, "LOD2")):
        filename = os.path.join(SOURCE_DIR, f"SM_{part_name}_{suffix}.fbx")
        result = static_mesh_subsystem.import_lod(base_mesh, lod_index, filename)
        part_lods[suffix] = {
            "sourceFile": filename,
            "assignedIndex": result,
        }
    part_lods["lodCount"] = static_mesh_subsystem.get_lod_count(base_mesh)
    editor_asset.save_loaded_asset(base_mesh, only_if_is_dirty=True)
    report["lods"][part_name] = part_lods

collision_imported = import_fbx(
    COLLISION_SOURCE, COLLISION_PATH, "SM_V04_Collision"
)
for obj in collision_imported:
    if isinstance(obj, unreal.StaticMesh):
        report["collisionAssets"].append(
            {"name": obj.get_name(), "assetPath": obj.get_path_name()}
        )

report["contentAssets"] = editor_asset.list_assets(BASE_PATH, recursive=True)
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("V04_UNREAL_IMPORT_OK=" + REPORT_PATH)
