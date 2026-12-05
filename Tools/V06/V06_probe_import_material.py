"""Probe whether FBX-imported source materials can be persisted."""

import json
import os

import unreal


SOURCE = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\04_导出\UnrealParts\SM_V06_Body.fbx"
)
PROBE_PATH = "/Game/VehicleSim/Art/Vehicles/V06_MaterialProbe"
REPORT = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料"
    r"\UE源材质探测_2026-12-03.json"
)

editor_asset = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
if editor_asset.does_directory_exist(PROBE_PATH):
    for asset_path in list(editor_asset.list_assets(PROBE_PATH, recursive=True)):
        editor_asset.delete_asset(asset_path)
editor_asset.make_directory(PROBE_PATH)

task = unreal.AssetImportTask()
task.filename = SOURCE
task.destination_path = PROBE_PATH
task.destination_name = "SM_V06_BodyProbe"
task.automated = True
task.replace_existing = True
task.save = True
options = unreal.FbxImportUI()
options.import_mesh = True
options.import_materials = True
options.import_textures = True
options.static_mesh_import_data.combine_meshes = True
options.static_mesh_import_data.auto_generate_collision = False
options.static_mesh_import_data.build_nanite = False
options.static_mesh_import_data.normal_import_method = (
    unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
)
task.options = options
asset_tools.import_asset_tasks([task])

mesh = next(
    obj for obj in task.get_objects() if isinstance(obj, unreal.StaticMesh)
)
materials = []
for index in range(mesh.get_num_sections(0)):
    material = mesh.get_material(index)
    if material is None:
        materials.append(
            {"slot": index, "path": None, "class": None, "saved": False}
        )
        continue
    path = material.get_path_name()
    saved = editor_asset.save_loaded_asset(material, only_if_is_dirty=False)
    materials.append(
        {
            "slot": index,
            "path": path,
            "class": material.get_class().get_name(),
            "saved": bool(saved),
            "existsAfterSave": editor_asset.does_asset_exist(path),
        }
    )

report = {
    "probePath": PROBE_PATH,
    "materialCount": len(materials),
    "materials": materials,
    "contentAssets": list(editor_asset.list_assets(PROBE_PATH, recursive=True)),
}
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V06_SOURCE_MATERIAL_PROBE_OK=" + REPORT)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
