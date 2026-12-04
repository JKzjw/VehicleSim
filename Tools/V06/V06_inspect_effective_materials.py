"""Dump effective V06 material parameters without modifying assets."""

import json
import os

import unreal


REPORT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料\UE材质分配.json"
)
OUTPUT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料"
    r"\UE材质生效参数_2026-12-04.json"
)

editor_asset = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary

with open(REPORT_PATH, "r", encoding="utf-8") as handle:
    report = json.load(handle)


def color_value(color):
    if color is None:
        return None
    return [color.r, color.g, color.b, color.a]


rows = {}
for name, entry in report["materials"].items():
    path = entry["instance"].split(".", 1)[0]
    material = editor_asset.load_asset(path)
    if not isinstance(material, unreal.MaterialInstanceConstant):
        rows[name] = {"error": "missing_material_instance"}
        continue
    base_color = material_library.get_material_instance_vector_parameter_value(
        material, "BaseColorTint"
    )
    emissive_color = (
        material_library.get_material_instance_vector_parameter_value(
            material, "EmissiveColor"
        )
    )
    texture_rows = {}
    for parameter in ("BaseColorTexture", "NormalTexture", "ORMTexture", "EmissiveTexture"):
        texture = (
            material_library.get_material_instance_texture_parameter_value(
                material, parameter
            )
        )
        texture_rows[parameter] = (
            texture.get_path_name() if texture else None
        )
    rows[name] = {
        "parent": entry["parent"],
        "baseColorTint": color_value(base_color),
        "emissiveColor": color_value(emissive_color),
        "emissiveStrength": (
            material_library.get_material_instance_scalar_parameter_value(
                material, "EmissiveStrength"
            )
        ),
        "opacity": (
            material_library.get_material_instance_scalar_parameter_value(
                material, "Opacity"
            )
        ),
        "textures": texture_rows,
    }

output = {
    "materialCount": len(rows),
    "materials": rows,
}
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    json.dump(output, handle, ensure_ascii=False, indent=2)
unreal.log("V06_EFFECTIVE_MATERIALS_OK=" + OUTPUT_PATH)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
