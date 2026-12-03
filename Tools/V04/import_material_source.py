import json
import os

import unreal


GLB = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\02_车辆资产\V04_皮卡\04_导出\V04_Pickup_Validation.glb"
DEST = "/Game/VehicleSim/Art/Vehicles/V04_Pickup/SourceMaterials"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "material_source_import.json",
)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
edge = unreal.EditorAssetLibrary
if not edge.does_directory_exist(DEST):
    edge.make_directory(DEST)

task = unreal.AssetImportTask()
task.filename = GLB
task.destination_path = DEST
task.destination_name = "V04_MaterialSource"
task.automated = True
task.replace_existing = True
task.save = True
asset_tools.import_asset_tasks([task])

imported_objects = [
    {"name": obj.get_name(), "class": obj.get_class().get_name()}
    for obj in task.get_objects()
]
all_assets = edge.list_assets(DEST, recursive=True)
textures = []
materials = []
meshes = []
for path in all_assets:
    obj = edge.load_asset(path)
    entry = {"path": path, "name": obj.get_name(), "class": obj.get_class().get_name()}
    if isinstance(obj, unreal.Texture2D):
        textures.append(entry)
    if isinstance(obj, unreal.MaterialInterface):
        materials.append(entry)
    if isinstance(obj, unreal.StaticMesh):
        meshes.append(entry)

report = {
    "destination": DEST,
    "importedObjects": imported_objects,
    "allAssetCount": len(all_assets),
    "textureCount": len(textures),
    "materialCount": len(materials),
    "meshCount": len(meshes),
    "textures": textures,
    "materials": materials,
    "meshes": meshes,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_MATERIAL_SOURCE_IMPORT_OK=" + REPORT_PATH)
