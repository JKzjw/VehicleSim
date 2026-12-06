"""Import processed V01 parts and create its simple chassis collision."""

import json
import os

import unreal


SOURCE_DIR = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\04_加工模型\UnrealParts"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan"
MESH_PATH = f"{BASE_PATH}/Meshes"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V01",
    "unreal_import_report.json",
)

PART_NAMES = (
    "SM_V01_Body",
    "SM_V01_Door_FL",
    "SM_V01_Door_FR",
    "SM_V01_Door_RL",
    "SM_V01_Door_RR",
    "SM_V01_Hood",
    "SM_V01_Trunk",
    "SM_V01_Wheel_FL",
    "SM_V01_Wheel_FR",
    "SM_V01_Wheel_RL",
    "SM_V01_Wheel_RR",
    "SM_V01_SteeringWheel",
    "SM_V01_Collision",
)


def ensure_directory(path):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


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

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported = list(task.get_objects())
    if not imported:
        raise RuntimeError(f"Import produced no objects: {filename}")
    static_meshes = [
        obj for obj in imported if isinstance(obj, unreal.StaticMesh)
    ]
    if not static_meshes:
        raise RuntimeError(f"No StaticMesh in import result: {filename}")
    for mesh in static_meshes:
        if mesh.get_name() == asset_name:
            return mesh
    return static_meshes[0]


def main():
    ensure_directory(MESH_PATH)
    unreal.SystemLibrary.execute_console_command(
        None,
        "Interchange.FeatureFlags.Import.FBX 0",
    )

    imported = {}
    for part_name in PART_NAMES:
        source = os.path.join(SOURCE_DIR, f"{part_name}.fbx")
        if not os.path.exists(source):
            raise RuntimeError(f"Missing processed FBX: {source}")
        imported[part_name] = import_fbx(
            source,
            MESH_PATH,
            part_name,
        )

    collision = imported["SM_V01_Collision"]
    static_mesh_subsystem = unreal.get_editor_subsystem(
        unreal.StaticMeshEditorSubsystem
    )
    static_mesh_subsystem.remove_collisions(collision)
    static_mesh_subsystem.add_simple_collisions_with_notification(
        collision,
        unreal.ScriptCollisionShapeType.BOX,
        True,
    )
    collision_count = static_mesh_subsystem.get_simple_collision_count(
        collision
    )
    if collision_count <= 0:
        raise RuntimeError("V01 collision proxy has no simple collision")

    report = {
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "sourceDirectory": SOURCE_DIR,
        "meshPath": MESH_PATH,
        "assets": {},
        "collisionSimpleCount": collision_count,
    }
    for part_name, mesh in imported.items():
        bounds = mesh.get_bounding_box()
        report["assets"][part_name] = {
            "path": mesh.get_path_name(),
            "boundsMin": [
                round(float(bounds.min.x), 4),
                round(float(bounds.min.y), 4),
                round(float(bounds.min.z), 4),
            ],
            "boundsMax": [
                round(float(bounds.max.x), 4),
                round(float(bounds.max.y), 4),
                round(float(bounds.max.z), 4),
            ],
            "simpleCollisionCount": (
                static_mesh_subsystem.get_simple_collision_count(mesh)
            ),
        }
        unreal.EditorAssetLibrary.save_loaded_asset(mesh, False)

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"V01_UNREAL_IMPORT_OK={REPORT_PATH}")


main()
