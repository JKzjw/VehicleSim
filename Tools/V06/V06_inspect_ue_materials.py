"""Inspect Unreal-generated V06 materials and texture assets."""

import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V06_MPV"
REPORT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料"
    r"\UE材质依赖检查_2026-12-03.json"
)

editor_asset = unreal.EditorAssetLibrary
asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
assets = []
for path in editor_asset.list_assets(BASE_PATH, recursive=True):
    asset = editor_asset.load_asset(path)
    assets.append(
        {
            "path": path,
            "name": path.rsplit("/", 1)[-1].split(".", 1)[0],
            "class": asset.get_class().get_name() if asset else None,
        }
    )

mesh_materials = {}
textures = [item for item in assets if item["class"] == "Texture2D"]
for path in editor_asset.list_assets(f"{BASE_PATH}/Meshes", recursive=False):
    asset = editor_asset.load_asset(path)
    if not isinstance(asset, unreal.StaticMesh):
        continue
    slots = []
    for index in range(asset.get_num_sections(0)):
        material = asset.get_material(index)
        slots.append(
            {
                "slot": index,
                "path": material.get_path_name() if material else None,
                "class": (
                    material.get_class().get_name() if material else None
                ),
            }
        )
    mesh_materials[asset.get_name()] = slots

report = {
    "basePath": BASE_PATH,
    "assetCount": len(assets),
    "classCounts": {
        class_name: sum(
            1 for item in assets if item["class"] == class_name
        )
        for class_name in sorted(
            {str(item["class"]) for item in assets}
        )
    },
    "textures": textures,
    "meshMaterials": mesh_materials,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V06_UE_MATERIAL_INSPECT_OK=" + REPORT_PATH)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
