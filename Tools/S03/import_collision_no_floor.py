import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
COLLISION_PATH = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Collision"
)
COLLISION_ASSET = f"{COLLISION_PATH}/SM_S03_Collision"
MATERIAL_PATH = f"{COLLISION_PATH}/MI_S03_CollisionPreview"
SOURCE_FBX = (
    r"C:\Users\lhjnc\Documents\Codex\2026-12-05\b-s03-floor"
    r"\work\VehicleSim_s03_floor\Docs\S03\SM_S03_Collision_NoFloor.fbx"
)
REPORT_PATH = os.path.join(
    unreal.Paths.project_dir(),
    "Saved",
    "S03",
    "CollisionNoFloorImport.json",
)


def main():
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    editor_asset = unreal.EditorAssetLibrary
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")

    unreal.SystemLibrary.execute_console_command(
        None, "Interchange.FeatureFlags.Import.FBX 0"
    )
    task = unreal.AssetImportTask()
    task.filename = SOURCE_FBX
    task.destination_path = COLLISION_PATH
    task.destination_name = "SM_S03_Collision"
    task.automated = True
    task.replace_existing = True
    task.save = True

    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_as_skeletal = False
    options.import_rigid_mesh = True
    options.import_animations = False
    options.import_materials = False
    options.import_textures = False
    data = options.static_mesh_import_data
    data.combine_meshes = True
    data.generate_lightmap_u_vs = True
    data.transform_vertex_to_absolute = False
    data.bake_pivot_in_vertex = False
    data.convert_scene = True
    data.convert_scene_unit = True
    data.import_uniform_scale = 1.0
    data.force_front_x_axis = False
    data.auto_generate_collision = False
    data.build_nanite = False
    data.remove_degenerates = True
    data.normal_import_method = (
        unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    )
    task.options = options
    asset_tools.import_asset_tasks([task])

    imported_meshes = [
        obj
        for obj in task.get_objects()
        if isinstance(obj, unreal.StaticMesh)
    ]
    if not imported_meshes:
        raise RuntimeError("Collision FBX produced no static mesh")
    mesh = imported_meshes[0]
    preview_material = unreal.load_asset(MATERIAL_PATH)
    if preview_material is None:
        raise RuntimeError(f"Missing collision preview material {MATERIAL_PATH}")
    for index in range(mesh.get_num_sections(0)):
        mesh.set_material(index, preview_material)

    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
    level_subsystem.save_current_level()

    bounds = mesh.get_bounding_box()
    report = {
        "status": "PASS",
        "levelPath": LEVEL_PATH,
        "sourceFbx": SOURCE_FBX,
        "assetPath": mesh.get_path_name(),
        "triangleCount": int(mesh.get_num_triangles(0)),
        "materialSlots": int(mesh.get_num_sections(0)),
        "boundsMinCm": [
            round(float(bounds.min.x), 3),
            round(float(bounds.min.y), 3),
            round(float(bounds.min.z), 3),
        ],
        "boundsMaxCm": [
            round(float(bounds.max.x), 3),
            round(float(bounds.max.y), 3),
            round(float(bounds.max.z), 3),
        ],
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"S03_COLLISION_NO_FLOOR_IMPORT_OK={REPORT_PATH}")


main()
