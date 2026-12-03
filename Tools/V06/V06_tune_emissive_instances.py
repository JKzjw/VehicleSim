"""Reduce over-bright V06 light materials without rebuilding textures."""

import json
import os

import unreal


REPORT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料\UE材质分配.json"
)

editor_asset = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary

with open(REPORT_PATH, "r", encoding="utf-8") as handle:
    report = json.load(handle)

updated = []
for name, entry in report["materials"].items():
    if not entry["parent"].endswith("MM_VehicleLights.MM_VehicleLights"):
        continue
    asset_path = entry["instance"].split(".", 1)[0]
    instance = editor_asset.load_asset(asset_path)
    if not isinstance(instance, unreal.MaterialInstanceConstant):
        raise RuntimeError(f"Unable to load material instance: {asset_path}")
    if "shared_75___emitter_ch1_005" in name:
        metal_parent = editor_asset.load_asset(
            "/Game/VehicleSim/Art/Materials/"
            "MM_VehicleMetal.MM_VehicleMetal"
        )
        material_library.set_material_instance_parent(
            instance, metal_parent
        )
        material_library.set_material_instance_vector_parameter_value(
            instance,
            "BaseColorTint",
            unreal.LinearColor(0.025, 0.028, 0.032, 1.0),
        )
        editor_asset.save_loaded_asset(instance, only_if_is_dirty=True)
        updated.append(name)
        continue
    material_library.set_material_instance_scalar_parameter_value(
        instance, "EmissiveStrength", 0.35
    )
    material_library.set_material_instance_vector_parameter_value(
        instance,
        "EmissiveColor",
        unreal.LinearColor(1.0, 0.55, 0.18, 1.0),
    )
    editor_asset.save_loaded_asset(instance, only_if_is_dirty=True)
    updated.append(name)

unreal.log(f"V06_EMISSIVE_TUNED={len(updated)}")
unreal.log("V06_EMISSIVE_NAMES=" + ",".join(sorted(updated)))
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
