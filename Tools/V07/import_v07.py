import json
import os

import unreal


SOURCE_DIR = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V07_旅行车\04_导出\UnrealParts"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon"
MESH_PATH = f"{BASE_PATH}/Meshes"
LOD_SOURCE_PATH = f"{BASE_PATH}/LODSources"
COLLISION_PATH = f"{BASE_PATH}/Collision"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "unreal_import_report.json",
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
if static_mesh_subsystem is None:
    raise RuntimeError("StaticMeshEditorSubsystem is unavailable")

unreal.SystemLibrary.execute_console_command(
    None, "Interchange.FeatureFlags.Import.FBX 0"
)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def import_fbx(
    filename,
    destination_path,
    asset_name,
    import_materials=True,
):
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
    options.import_materials = import_materials
    options.import_textures = import_materials
    options.static_mesh_import_data.combine_meshes = True
    options.static_mesh_import_data.generate_lightmap_u_vs = True
    options.static_mesh_import_data.transform_vertex_to_absolute = False
    options.static_mesh_import_data.bake_pivot_in_vertex = False
    options.static_mesh_import_data.convert_scene = True
    # The exporter has already baked the metre-to-centimetre scale into the
    # vertex coordinates. Preserve those numeric coordinates as Unreal units.
    options.static_mesh_import_data.convert_scene_unit = False
    # The Unreal FBX export now bakes the Blender metre-to-Unreal-centimetre
    # conversion into mesh geometry, so import at 1x without component scaling.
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
    candidates = [obj for obj in imported if isinstance(obj, unreal.StaticMesh)]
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


for path in (MESH_PATH, LOD_SOURCE_PATH, COLLISION_PATH):
    ensure_directory(path)
if editor_asset.does_directory_exist(LOD_SOURCE_PATH):
    editor_asset.delete_directory(LOD_SOURCE_PATH)
ensure_directory(LOD_SOURCE_PATH)
if editor_asset.does_directory_exist(BASE_PATH):
    existing_assets = list(
        editor_asset.list_assets(BASE_PATH, recursive=True)
    )
    for asset_path in existing_assets:
        if not editor_asset.delete_asset(asset_path):
            raise RuntimeError(f"Unable to clear generated asset {asset_path}")
ensure_directory(MESH_PATH)
ensure_directory(COLLISION_PATH)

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
    report["baseAssets"][part_name] = mesh_record(mesh)

for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Unable to load SM_{part_name}")
    part_lods = {}
    for lod_index, suffix in ((1, "LOD1"), (2, "LOD2")):
        filename = os.path.join(SOURCE_DIR, f"SM_{part_name}_{suffix}.fbx")
        result = static_mesh_subsystem.import_lod(
            mesh, lod_index, filename
        )
        part_lods[suffix] = {
            "sourceFile": filename,
            "assignedIndex": result,
        }
    part_lods["lodCount"] = static_mesh_subsystem.get_lod_count(mesh)
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
    report["lods"][part_name] = part_lods

for asset_path in list(
    editor_asset.list_assets(LOD_SOURCE_PATH, recursive=True)
):
    editor_asset.delete_asset(asset_path)
if editor_asset.does_directory_exist(LOD_SOURCE_PATH):
    editor_asset.delete_directory(LOD_SOURCE_PATH)

collision_file = os.path.join(SOURCE_DIR, "SM_V07_Collision.fbx")
for obj in import_fbx(collision_file, COLLISION_PATH, "SM_V07_Collision"):
    if isinstance(obj, unreal.StaticMesh):
        report["collisionAssets"].append(mesh_record(obj))

report["contentAssets"] = list(
    editor_asset.list_assets(BASE_PATH, recursive=True)
)
report["status"] = (
    "PASS"
    if len(report["baseAssets"]) == len(PART_NAMES)
    and len(report["collisionAssets"]) == 1
    else "FAIL"
)
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("V07_UNREAL_IMPORT_OK=" + REPORT_PATH)

MATERIAL_BUILDER = os.path.join(
    os.path.dirname(__file__), "build_v07_materials.py"
)
with open(MATERIAL_BUILDER, "r", encoding="utf-8") as handle:
    exec(compile(handle.read(), MATERIAL_BUILDER, "exec"))

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
