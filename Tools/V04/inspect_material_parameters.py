import json
import os

import unreal


SOURCE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup/Materials"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "material_parameter_inspection.json",
)

editor_asset = unreal.EditorAssetLibrary
report = []
for asset_path in editor_asset.list_assets(SOURCE_PATH, recursive=True):
    material = editor_asset.load_asset(asset_path)
    if not isinstance(material, unreal.MaterialInterface):
        continue
    texture_names = [
        str(name)
        for name in unreal.MaterialEditingLibrary.get_texture_parameter_names(material)
    ]
    texture_values = {}
    for parameter in texture_names:
        try:
            value = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
                material, parameter
            )
            texture_values[parameter] = value.get_path_name() if value else None
        except Exception as error:
            texture_values[parameter] = f"ERROR: {error}"
    parent = None
    if isinstance(material, unreal.MaterialInstance):
        try:
            parent = material.get_editor_property("parent")
        except Exception:
            parent = None
    report.append(
        {
            "name": material.get_name(),
            "path": asset_path,
            "class": material.get_class().get_name(),
            "parent": parent.get_path_name() if parent else None,
            "textureParameters": texture_names,
            "textureValues": texture_values,
        }
    )

os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_MATERIAL_PARAMS_OK=" + REPORT_PATH)
