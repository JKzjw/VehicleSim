import json
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S01_DIR = PROJECT / "03_场景资产" / "S01_地下车库"
SOURCE_DIR = S01_DIR / "04_导出"
REPORT = S01_DIR / "07_交接资料" / "S01_UE导入检查.json"
BASE_PATH = "/Game/VehicleSim/Art/Scenes/S01_Garage"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = f"{BASE_PATH}/Collision"

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)

unreal.SystemLibrary.execute_console_command(
    None,
    "Interchange.FeatureFlags.Import.FBX 0",
)


def ensure_directory(path):
    if not asset_library.does_directory_exist(path):
        asset_library.make_directory(path)


def import_fbx(filename, destination_path, asset_name):
    task = unreal.AssetImportTask()
    task.filename = str(filename)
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
    options.import_textures = False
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
        raise RuntimeError(f"Import produced no objects: {filename}")
    return imported


def find_static_mesh(imported):
    for obj in imported:
        if isinstance(obj, unreal.StaticMesh):
            return obj
    raise RuntimeError("No StaticMesh in import result")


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


ensure_directory(BASE_PATH)
ensure_directory(MESH_PATH)
ensure_directory(COLLISION_PATH)

visual = find_static_mesh(
    import_fbx(
        SOURCE_DIR / "SM_S01_Garage.fbx",
        MESH_PATH,
        "SM_S01_Garage",
    )
)
collision = find_static_mesh(
    import_fbx(
        SOURCE_DIR / "SM_S01_Collision.fbx",
        COLLISION_PATH,
        "SM_S01_Collision",
    )
)

report = {
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "visual": mesh_record(visual),
    "collision": mesh_record(collision),
    "status": "PASS",
}
REPORT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"S01_UE_IMPORT={REPORT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
