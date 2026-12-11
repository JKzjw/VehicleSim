import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V05_DIR = TASK_ROOT / "02_车辆资产" / "V05_跑车"
OUTPUT = V05_DIR / "06_交接资料" / "V05_部件可见性修复.json"

BASE = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
MATERIAL_PATH = f"{BASE}/Materials"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"
COLLISION_PATH = f"{BASE}/Collision/SM_V05_Collision"
PARTS = (
    "Body",
    "Door_FL",
    "Door_FR",
    "Door_RL",
    "Door_RR",
    "Hood",
    "Trunk",
    "SteeringWheel",
    "Wheel_FL",
    "Wheel_FR",
    "Wheel_RL",
    "Wheel_RR",
)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary
subobject_subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
subobject_library = unreal.SubobjectDataBlueprintFunctionLibrary

blueprint = asset_library.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError("BP_Vehicle_V05 missing")

blueprint.modify()
handles = subobject_subsystem.k2_gather_subobject_data_for_blueprint(
    blueprint
)
visibility = {}
for handle in handles:
    data = subobject_subsystem.k2_find_subobject_data_from_handle(handle)
    if data is None:
        continue
    name = str(subobject_library.get_variable_name(data))
    component = subobject_library.get_object_for_blueprint(
        data,
        blueprint,
    )
    if name not in PARTS or not isinstance(
        component,
        unreal.StaticMeshComponent,
    ):
        continue
    component.modify()
    component.set_visibility(True, True)
    visibility[name] = component.is_visible()

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
asset_library.save_loaded_asset(blueprint, False)

collision_instance_path = (
    f"{MATERIAL_PATH}/MI_V05_CollisionPreview"
)
collision_instance = asset_library.load_asset(collision_instance_path)
if not isinstance(collision_instance, unreal.MaterialInstanceConstant):
    collision_instance = asset_tools.create_asset(
        "MI_V05_CollisionPreview",
        MATERIAL_PATH,
        unreal.MaterialInstanceConstant,
        unreal.MaterialInstanceConstantFactoryNew(),
    )
    parent = asset_library.load_asset(
        f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"
    )
    material_library.set_material_instance_parent(
        collision_instance,
        parent,
    )
    material_library.set_material_instance_vector_parameter_value(
        collision_instance,
        "BaseColorTint",
        unreal.LinearColor(0.02, 0.65, 0.08, 1.0),
    )
    asset_library.save_loaded_asset(collision_instance, False)

collision_mesh = asset_library.load_asset(COLLISION_PATH)
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError("SM_V05_Collision missing")
collision_mesh.set_material(0, collision_instance)
asset_library.save_loaded_asset(
    collision_mesh,
    only_if_is_dirty=True,
)

result = {
    "status": (
        "PASS"
        if len(visibility) == 12
        and all(visibility.values())
        else "FAIL"
    ),
    "visibility": visibility,
    "collisionMaterial": collision_instance.get_path_name(),
    "collisionMaterialAssigned": (
        collision_mesh.get_material(0) == collision_instance
    ),
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V05_VISIBILITY_FIX={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
