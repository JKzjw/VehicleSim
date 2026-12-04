"""Correct V06 instance tints after the TEXTURED/RED substring bug."""

import json
import os
import re

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V06_MPV"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"
REPORT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料\UE材质分配.json"
)
OUTPUT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料\UE材质重着色_2026-12-04.json"
)

editor_asset = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary


def tint_for(name):
    upper = name.upper()
    if "METALICPAINT_LIGHTSILVER" in upper:
        return unreal.LinearColor(0.82, 0.84, 0.88, 1.0)
    if any(token in upper for token in ("GLASS", "WINDOW", "GLS_")):
        return unreal.LinearColor(0.08, 0.13, 0.16, 1.0)
    if any(
        token in upper
        for token in (
            "HEADLIGHT",
            "TAILLIGHT",
            "LIGHT_",
            "_LIGHT",
            "BRAKE",
            "PARKING_LAMP",
            "EMITTER",
            "EMISSIVE",
        )
    ):
        return unreal.LinearColor(1.0, 0.78, 0.42, 1.0)
    if "TIRE" in upper or "RUBBER" in upper:
        return unreal.LinearColor(0.015, 0.018, 0.02, 1.0)
    if "CHROME" in upper:
        return unreal.LinearColor(0.72, 0.76, 0.82, 1.0)
    if "CARPAINT" in upper or "LIVERY" in upper:
        return unreal.LinearColor(0.76, 0.78, 0.80, 1.0)
    if "BRAKE" in upper or re.search(
        r"(?:^|[_\s])RED(?:[_\s]|$)", upper
    ):
        return unreal.LinearColor(0.80, 0.03, 0.02, 1.0)
    if any(token in upper for token in ("INTERIOR", "CARPET", "FABRIC", "SEAT")):
        return unreal.LinearColor(0.055, 0.05, 0.045, 1.0)
    return unreal.LinearColor(0.28, 0.30, 0.33, 1.0)


with open(REPORT_PATH, "r", encoding="utf-8") as handle:
    report = json.load(handle)

rows = []
for name, entry in report["materials"].items():
    asset_path = entry["instance"].split(".", 1)[0]
    material = editor_asset.load_asset(asset_path)
    if not isinstance(material, unreal.MaterialInstanceConstant):
        raise RuntimeError(f"Missing material instance: {asset_path}")
    parent_path = entry["parent"].split(".", 1)[0]
    parent = editor_asset.load_asset(parent_path)
    if not parent:
        raise RuntimeError(f"Missing parent material: {parent_path}")
    material_library.set_material_instance_parent(material, parent)
    overrides = material.get_editor_property("base_property_overrides")
    overrides.set_editor_property("two_sided", True)
    material.set_editor_property("base_property_overrides", overrides)
    for parameter, texture_path in entry.get("textures", {}).items():
        texture = editor_asset.load_asset(texture_path.split(".", 1)[0])
        if not texture:
            raise RuntimeError(f"Missing texture: {texture_path}")
        material_library.set_material_instance_texture_parameter_value(
            material, parameter, texture
        )
    tint = tint_for(name)
    material_library.set_material_instance_vector_parameter_value(
        material, "BaseColorTint", tint
    )
    if parent_path.endswith("MM_VehicleLights"):
        material_library.set_material_instance_vector_parameter_value(
            material,
            "EmissiveColor",
            unreal.LinearColor(1.0, 0.55, 0.18, 1.0),
        )
        material_library.set_material_instance_scalar_parameter_value(
            material, "EmissiveStrength", 0.35
        )
    else:
        material_library.set_material_instance_scalar_parameter_value(
            material, "EmissiveStrength", 0.0
        )
    if parent_path.endswith("MM_VehicleGlass"):
        material_library.set_material_instance_scalar_parameter_value(
            material, "Opacity", 0.22
        )
    material_library.update_material_instance(material)
    editor_asset.save_loaded_asset(material, only_if_is_dirty=True)
    rows.append(
        {
            "name": name,
            "parent": parent_path,
            "tint": [tint.r, tint.g, tint.b, tint.a],
        }
    )

output = {
    "status": "PASS",
    "materialCount": len(rows),
    "tintedRedCount": sum(
        1
        for row in rows
        if row["tint"][0] > row["tint"][1] * 2
        and row["tint"][0] > row["tint"][2] * 2
    ),
    "materials": rows,
}
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    json.dump(output, handle, ensure_ascii=False, indent=2)
unreal.log("V06_RETINT_OK=" + OUTPUT_PATH)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
