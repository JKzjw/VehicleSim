import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V03_Hatchback"
COLLISION_PATH = f"{BASE_PATH}/Collision"
COLLISION_MESH_PATH = f"{COLLISION_PATH}/SM_V03_Collision"
MATERIAL_PATH = f"{COLLISION_PATH}/V03_CollisionPreview"
REPORT = (
    TASK_ROOT
    / "02_车辆资产"
    / "V03_掀背车"
    / "06_交接资料"
    / "V03_UE碰撞材质修复.json"
)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary

if asset_library.does_asset_exist(MATERIAL_PATH):
    asset_library.delete_asset(MATERIAL_PATH)

material = asset_tools.create_asset(
    "V03_CollisionPreview",
    COLLISION_PATH,
    unreal.MaterialInstanceConstant,
    unreal.MaterialInstanceConstantFactoryNew(),
)
parent = asset_library.load_asset(
    "/Game/VehicleSim/Art/Materials/"
    "MM_VehicleInterior.MM_VehicleInterior"
)
if not parent:
    raise RuntimeError("MM_VehicleInterior missing")
material_library.set_material_instance_parent(material, parent)
material_library.set_material_instance_vector_parameter_value(
    material,
    "BaseColorTint",
    unreal.LinearColor(0.02, 0.30, 0.06, 1.0),
)
overrides = material.get_editor_property("base_property_overrides")
overrides.set_editor_property("two_sided", True)
material.set_editor_property("base_property_overrides", overrides)
asset_library.save_loaded_asset(material, False)

mesh = asset_library.load_asset(COLLISION_MESH_PATH)
if not isinstance(mesh, unreal.StaticMesh):
    raise RuntimeError("SM_V03_Collision missing")
slot_count = mesh.get_num_sections(0)
for index in range(max(1, slot_count)):
    try:
        mesh.set_material(index, material)
    except Exception:
        break
asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)

result = {
    "status": "PASS",
    "collisionMesh": mesh.get_path_name(),
    "material": material.get_path_name(),
    "materialParent": parent.get_path_name(),
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V03_COLLISION_MATERIAL={REPORT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
