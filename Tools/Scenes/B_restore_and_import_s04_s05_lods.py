"""Restore original scene LOD0 and copy reduced LOD1/LOD2 from staging."""

import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
OUTPUT = (
    TASK_ROOT
    / "04_跨组资产验收"
    / "B_S04_S05_SceneLOD_Restore_2026-12-09.json"
)
ASSETS = {
    "S04_Visual": {
        "asset": "/Game/VehicleSim/Art/Scenes/S04_Bridge/Meshes/SM_S04_Visual",
        "source": (
            TASK_ROOT
            / "03_场景资产"
            / "S04_桥梁"
            / "04_导出"
            / "UnrealScene"
            / "SM_S04_Visual.fbx"
        ),
        "expectedTriangles": 448416,
    },
    "S04_Visual_2": {
        "asset": (
            "/Game/VehicleSim/Art/Scenes/S04_Bridge/Meshes"
            "/SM_S04_Visual_2"
        ),
        "source": (
            TASK_ROOT
            / "03_场景资产"
            / "S04_桥梁"
            / "04_导出"
            / "UnrealScene"
            / "SM_S04_Visual_2.fbx"
        ),
        "expectedTriangles": 558674,
    },
    "S05_Visual": {
        "asset": (
            "/Game/VehicleSim/Art/Scenes/S05_TestTrack/Meshes"
            "/SM_S05_Visual"
        ),
        "source": (
            TASK_ROOT
            / "03_场景资产"
            / "S05_测试场"
            / "04_导出"
            / "UnrealScene"
            / "SM_S05_Visual.fbx"
        ),
        "expectedTriangles": 1366182,
    },
}

ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ASSET_LIBRARY = unreal.EditorAssetLibrary
SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
def import_visual(path, destination_path, destination_name):
    task = unreal.AssetImportTask()
    task.filename = str(path)
    task.destination_path = destination_path
    task.destination_name = destination_name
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
    options.static_mesh_import_data.remove_degenerates = True
    options.static_mesh_import_data.normal_import_method = (
        unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    )
    task.options = options
    ASSET_TOOLS.import_asset_tasks([task])
    return ASSET_LIBRARY.load_asset(
        f"{destination_path}/{destination_name}.{destination_name}"
    )


def saved_materials(mesh):
    materials = []
    count = SUBSYSTEM.get_number_materials(mesh)
    for index in range(count):
        materials.append(mesh.get_material(index))
    return materials


def restore_materials(mesh, materials):
    static_materials = list(mesh.get_editor_property("static_materials"))
    if len(static_materials) != len(materials):
        raise RuntimeError(
            f"Material count mismatch for {mesh.get_name()}: "
            f"slots={len(static_materials)} saved={len(materials)}"
        )
    for slot, material in zip(static_materials, materials):
        slot.set_editor_property("material_interface", material)
    mesh.set_editor_property("static_materials", static_materials)


results = {}
failures = []
for label, spec in ASSETS.items():
    original_path = spec["asset"]
    package_path, asset_name = original_path.rsplit("/", 1)
    mesh = ASSET_LIBRARY.load_asset(original_path)
    if not isinstance(mesh, unreal.StaticMesh):
        failures.append(f"Missing base mesh {original_path}")
        continue
    materials = saved_materials(mesh)
    ASSET_LIBRARY.delete_asset(original_path)
    restored = import_visual(
        spec["source"],
        package_path,
        asset_name,
    )
    if not isinstance(restored, unreal.StaticMesh):
        failures.append(f"Unable to rebuild base FBX {original_path}")
        continue
    restore_materials(restored, materials)
    lod_source_dir = spec["source"].parent.parent / "UnrealSceneLOD"
    lod1_file = lod_source_dir / f"{asset_name}_LOD1.fbx"
    lod2_file = lod_source_dir / f"{asset_name}_LOD2.fbx"
    lod1 = SUBSYSTEM.import_lod(restored, 1, str(lod1_file))
    lod2 = SUBSYSTEM.import_lod(restored, 2, str(lod2_file))
    restore_materials(restored, materials)
    try:
        SUBSYSTEM.set_lod_screen_sizes(
            restored,
            [1.0, 0.50, 0.20],
        )
    except Exception as error:
        failures.append(
            f"Unable to set screen sizes for {original_path}: {error}"
        )
    ASSET_LIBRARY.save_loaded_asset(restored, only_if_is_dirty=True)
    triangles = [
        int(restored.get_num_triangles(index))
        for index in range(SUBSYSTEM.get_lod_count(restored))
    ]
    record = {
        "path": restored.get_path_name(),
        "lodCount": SUBSYSTEM.get_lod_count(restored),
        "lodTriangles": triangles,
        "lod1AssignedIndex": lod1,
        "lod2AssignedIndex": lod2,
        "expectedLod0Triangles": spec["expectedTriangles"],
        "materialSlots": SUBSYSTEM.get_number_materials(restored),
        "missingMaterialSlots": [
            index
            for index in range(
                SUBSYSTEM.get_number_materials(restored)
            )
            if restored.get_material(index) is None
        ],
    }
    record["passed"] = (
        record["lodCount"] == 3
        and triangles[0] == spec["expectedTriangles"]
        and triangles[0] > triangles[1] > triangles[2]
        and not record["missingMaterialSlots"]
    )
    if not record["passed"]:
        failures.append(
            f"LOD restore failed for {original_path}: {record}"
        )
    results[label] = record
    ASSET_LIBRARY.save_loaded_asset(restored, only_if_is_dirty=True)

report = {
    "status": "PASS" if not failures else "FAIL",
    "failures": failures,
    "assets": results,
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2, default=str),
    encoding="utf-8",
)
unreal.log(f"B_S04_S05_SCENE_LOD_RESTORE_STATUS={report['status']}")
unreal.log(f"B_S04_S05_SCENE_LOD_RESTORE_REPORT={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
