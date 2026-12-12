import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
)
REPORT_PATH = PROJECT_ROOT / "Saved" / "V05" / "hidden_plate_material.json"
MATERIAL_DIR = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/Materials"
MATERIAL_PATH = f"{MATERIAL_DIR}/M_V05_HiddenSection"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
PLATE_SLOTS = (15, 16, 17, 18)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary
subobject_subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
subobject_library = unreal.SubobjectDataBlueprintFunctionLibrary

material = asset_library.load_asset(MATERIAL_PATH)
if not isinstance(material, unreal.Material):
    material = asset_tools.create_asset(
        "M_V05_HiddenSection",
        MATERIAL_DIR,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )
if not isinstance(material, unreal.Material):
    raise RuntimeError("Unable to create hidden section material")

material.modify()
material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
material.set_editor_property(
    "shading_model",
    unreal.MaterialShadingModel.MSM_UNLIT,
)
material.set_editor_property("two_sided", True)

for expression in list(
    unreal.MaterialEditingLibrary.get_material_expressions(material)
):
    unreal.MaterialEditingLibrary.delete_material_expression(material, expression)

opacity = material_library.create_material_expression(
    material,
    unreal.MaterialExpressionConstant,
    -300,
    0,
)
opacity.set_editor_property("r", 0.0)
material_library.connect_material_property(
    opacity,
    "",
    unreal.MaterialProperty.MP_OPACITY,
)
material_library.recompile_material(material)
asset_library.save_loaded_asset(material, False)

blueprint = asset_library.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError(f"Unable to load {BLUEPRINT_PATH}")
blueprint.modify()
handles = subobject_subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
body = None
for handle in handles:
    data = subobject_subsystem.k2_find_subobject_data_from_handle(handle)
    if data is None:
        continue
    name = str(subobject_library.get_variable_name(data))
    if name != "Body":
        continue
    body = subobject_library.get_object_for_blueprint(data, blueprint)
    break
if not isinstance(body, unreal.StaticMeshComponent):
    raise RuntimeError("Unable to find Body StaticMeshComponent")

body.modify()
for slot in PLATE_SLOTS:
    body.set_material(slot, material)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
asset_library.save_loaded_asset(blueprint, False)

REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(
        {
            "status": "PASS",
            "material": material.get_path_name(),
            "hiddenBodySlots": list(PLATE_SLOTS),
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
unreal.log(f"V05_HIDDEN_PLATE_MATERIAL={REPORT_PATH}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
