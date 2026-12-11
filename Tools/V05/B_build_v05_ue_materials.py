import json
import re
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V05_DIR = TASK_ROOT / "02_车辆资产" / "V05_跑车"
SLOT_REPORT = V05_DIR / "06_交接资料" / "V05_MaterialSlots.json"
PROPERTIES_REPORT = (
    V05_DIR / "06_交接资料" / "V05_MaterialProperties.json"
)
OUTPUT = V05_DIR / "06_交接资料" / "V05_UE材质检查.json"

BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"

PART_NAMES = (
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
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def ensure_directory(path):
    if not asset_library.does_directory_exist(path):
        asset_library.make_directory(path)


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Material"


def parent_for(source_name):
    name = source_name.lower()
    if any(token in name for token in ("glass", "window", "windshield")):
        return f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass"
    if any(
        token in name
        for token in ("redglass", "orangeglass", "light")
    ):
        return f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights"
    if any(token in name for token in ("tire", "rubber")):
        return f"{MASTER_PATH}/MM_VehicleRubber.MM_VehicleRubber"
    if any(
        token in name
        for token in (
            "chrome",
            "metal",
            "brakedisk",
            "rim",
            "mirror",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    if any(
        token in name
        for token in (
            "interior",
            "seat",
            "dashboard",
            "console",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
    return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"


ensure_directory(MATERIAL_PATH)
slots = json.loads(SLOT_REPORT.read_text(encoding="utf-8"))
properties = json.loads(
    PROPERTIES_REPORT.read_text(encoding="utf-8")
)["materials"]
used_names = slots["usedMaterialNames"]

instances = {}
material_rows = []
for material_name in used_names:
    source_name = properties.get(material_name, {}).get(
        "sourceMaterialName",
        material_name.removeprefix("V05_"),
    )
    instance_name = (
        "MI_V05_" + safe_name(material_name.removeprefix("V05_"))
    )
    asset_path = f"{MATERIAL_PATH}/{instance_name}"
    if asset_library.does_asset_exist(asset_path):
        asset_library.delete_asset(asset_path)
    instance = asset_tools.create_asset(
        instance_name,
        MATERIAL_PATH,
        unreal.MaterialInstanceConstant,
        unreal.MaterialInstanceConstantFactoryNew(),
    )
    parent_path = parent_for(source_name)
    parent = asset_library.load_asset(parent_path)
    if not parent:
        raise RuntimeError(f"Missing master material {parent_path}")
    material_library.set_material_instance_parent(instance, parent)
    overrides = instance.get_editor_property("base_property_overrides")
    overrides.set_editor_property("two_sided", True)
    instance.set_editor_property("base_property_overrides", overrides)

    values = properties.get(material_name, {})
    color = values.get("baseColor", [0.2, 0.2, 0.2, 1.0])
    base_color = unreal.LinearColor(
        max(0.005, float(color[0])),
        max(0.005, float(color[1])),
        max(0.005, float(color[2])),
        float(color[3]) if len(color) > 3 else 1.0,
    )
    material_library.set_material_instance_vector_parameter_value(
        instance,
        "BaseColorTint",
        base_color,
    )
    if parent_path.endswith("MM_VehicleLights"):
        material_library.set_material_instance_vector_parameter_value(
            instance,
            "EmissiveColor",
            base_color,
        )
        material_library.set_material_instance_scalar_parameter_value(
            instance,
            "EmissiveStrength",
            2.0,
        )
    asset_library.save_loaded_asset(instance, False)
    instances[material_name] = instance
    material_rows.append(
        {
            "sourceMaterial": material_name,
            "sourceMaterialName": source_name,
            "instance": instance.get_path_name(),
            "parent": parent_path,
            "baseColor": [
                base_color.r,
                base_color.g,
                base_color.b,
                base_color.a,
            ],
        }
    )

bindings = {}
for part_name in PART_NAMES:
    mesh = asset_library.load_asset(
        f"{MESH_PATH}/SM_V05_{part_name}"
    )
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Missing SM_V05_{part_name}")
    part_data = slots["parts"][f"V05_{part_name}"]
    used_slots = part_data["usedSlots"]
    ue_slot_count = static_mesh_subsystem.get_number_materials(mesh)
    original_slot_count = part_data["slotCount"]
    assigned = []
    if ue_slot_count == original_slot_count:
        by_index = {
            row["index"]: row for row in used_slots
        }
        for index in range(ue_slot_count):
            row = by_index.get(index)
            if row is None:
                raise RuntimeError(
                    f"{part_name} slot {index} has no source material"
                )
            instance = instances[row["material"]]
            mesh.set_material(index, instance)
            assigned.append(
                {
                    "slot": index,
                    "sourceMaterial": row["material"],
                    "instance": instance.get_path_name(),
                }
            )
    elif ue_slot_count == len(used_slots):
        for index, row in enumerate(used_slots):
            instance = instances[row["material"]]
            mesh.set_material(index, instance)
            assigned.append(
                {
                    "slot": index,
                    "sourceMaterial": row["material"],
                    "instance": instance.get_path_name(),
                }
            )
    else:
        raise RuntimeError(
            f"{part_name} slot mismatch: UE={ue_slot_count}, "
            f"Blender used={len(used_slots)}, source={original_slot_count}"
        )
    asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)
    bindings[part_name] = assigned

collision_instance_path = (
    f"{MATERIAL_PATH}/MI_V05_CollisionPreview"
)
if asset_library.does_asset_exist(collision_instance_path):
    asset_library.delete_asset(collision_instance_path)
collision_instance = asset_tools.create_asset(
    "MI_V05_CollisionPreview",
    MATERIAL_PATH,
    unreal.MaterialInstanceConstant,
    unreal.MaterialInstanceConstantFactoryNew(),
)
collision_parent = asset_library.load_asset(
    f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"
)
material_library.set_material_instance_parent(
    collision_instance,
    collision_parent,
)
material_library.set_material_instance_vector_parameter_value(
    collision_instance,
    "BaseColorTint",
    unreal.LinearColor(0.02, 0.65, 0.08, 1.0),
)
asset_library.save_loaded_asset(collision_instance, False)
collision_mesh = asset_library.load_asset(
    f"{BASE_PATH}/Collision/SM_V05_Collision"
)
if isinstance(collision_mesh, unreal.StaticMesh):
    collision_mesh.set_material(0, collision_instance)
    asset_library.save_loaded_asset(
        collision_mesh,
        only_if_is_dirty=True,
    )

result = {
    "status": (
        "PASS"
        if all(bindings.get(name) for name in PART_NAMES)
        and len(instances) == len(used_names)
        else "FAIL"
    ),
    "materialCount": len(instances),
    "collisionMaterial": collision_instance.get_path_name(),
    "materials": material_rows,
    "bindings": bindings,
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V05_UE_MATERIALS={OUTPUT}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
