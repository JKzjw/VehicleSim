import json
import re
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V03_DIR = TASK_ROOT / "02_车辆资产" / "V03_掀背车"
TEXTURE_DIR = V03_DIR / "03_贴图" / "源贴图"
SLOT_REPORT = V03_DIR / "06_交接资料" / "V03_MaterialSlots.json"
PROPERTIES_REPORT = (
    V03_DIR / "06_交接资料" / "V03_MaterialProperties.json"
)
OUTPUT = V03_DIR / "06_交接资料" / "V03_UE材质检查.json"

BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V03_Hatchback"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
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


def parent_for(material_name):
    name = material_name.upper()
    if any(token in name for token in ("GLASS", "GLAS", "WINDOWS")):
        return f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass"
    if any(
        token in name
        for token in (
            "LIGHT",
            "TAILLIGHT",
            "HEADLIGHT",
            "INDICATOR",
            "REFLECTOR",
            "AMBIENT",
            "AMBIENTLIGHT",
            "SCREEN",
            "RED_PLASTIC",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights"
    if any(token in name for token in ("TIRE", "TIRES", "RUBBER")):
        return f"{MASTER_PATH}/MM_VehicleRubber.MM_VehicleRubber"
    if any(
        token in name
        for token in (
            "CHROME",
            "METAL",
            "BRAKE_ROTOR",
            "SILVER",
            "GOLD",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    if any(
        token in name
        for token in (
            "INT",
            "INTERIOR",
            "LEATHER",
            "FABRIC",
            "SUEDE",
            "PLASTIC",
            "CARPET",
            "SPEAKER",
            "PILLARS",
            "ROOFLINER",
            "SUN_VISOR",
            "AIRBAG",
            "WINDHOUSE",
            "NUB",
            "STITCH",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
    return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"


def texture_kind(filename):
    lowered = filename.lower()
    if "normal" in lowered or "_n_" in lowered:
        return "normal"
    if any(token in lowered for token in ("orm", "rough", "metal")):
        return "mask"
    return "color"


def import_texture(filename):
    kind = texture_kind(filename.name)
    asset_name = f"T_V03_{safe_name(filename.stem)}"
    task = unreal.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    textures = [
        obj
        for obj in task.get_objects()
        if isinstance(obj, unreal.Texture2D)
    ]
    if not textures:
        raise RuntimeError(f"Texture import failed: {filename}")
    texture = textures[0]
    texture.set_editor_property("srgb", kind == "color")
    texture.set_editor_property(
        "compression_settings",
        (
            unreal.TextureCompressionSettings.TC_NORMALMAP
            if kind == "normal"
            else unreal.TextureCompressionSettings.TC_DEFAULT
        ),
    )
    asset_library.save_loaded_asset(texture, only_if_is_dirty=True)
    return asset_name, texture


ensure_directory(MATERIAL_PATH)
ensure_directory(TEXTURE_PATH)

textures = {}
for filename in sorted(TEXTURE_DIR.iterdir()):
    if filename.suffix.lower() != ".png":
        continue
    asset_name, texture = import_texture(filename)
    textures[filename.name] = {
        "assetName": asset_name,
        "object": texture,
    }

slot_report = json.loads(SLOT_REPORT.read_text(encoding="utf-8"))
properties = json.loads(
    PROPERTIES_REPORT.read_text(encoding="utf-8")
)["materials"]
unique_names = slot_report["usedMaterialNames"]

instances = {}
material_rows = []
for material_name in unique_names:
    instance_name = (
        "MI_V03_"
        + safe_name(material_name.removeprefix("V03_"))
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
    parent_path = parent_for(material_name)
    parent = asset_library.load_asset(parent_path)
    if not parent:
        raise RuntimeError(f"Missing master material {parent_path}")
    material_library.set_material_instance_parent(instance, parent)
    overrides = instance.get_editor_property("base_property_overrides")
    overrides.set_editor_property("two_sided", True)
    instance.set_editor_property("base_property_overrides", overrides)

    props = properties[material_name]
    base = props.get("baseColor", [0.72, 0.76, 0.82, 1.0])
    base_color = unreal.LinearColor(
        max(0.008, float(base[0])),
        max(0.008, float(base[1])),
        max(0.008, float(base[2])),
        float(base[3]) if len(base) > 3 else 1.0,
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

    assignments = {}
    role_parameters = {
        "baseColor": "BaseColorTexture",
        "normal": "NormalTexture",
        "orm": "ORMTexture",
    }
    for role, parameter in role_parameters.items():
        filename = props.get("textures", {}).get(role)
        if not filename or filename not in textures:
            continue
        texture = textures[filename]["object"]
        material_library.set_material_instance_texture_parameter_value(
            instance,
            parameter,
            texture,
        )
        assignments[parameter] = texture.get_path_name()

    asset_library.save_loaded_asset(instance, False)
    instances[material_name] = instance
    material_rows.append(
        {
            "sourceMaterial": material_name,
            "instance": instance.get_path_name(),
            "parent": parent_path,
            "assignments": assignments,
        }
    )

bindings = {}
for part_name in PART_NAMES:
    mesh = asset_library.load_asset(
        f"{MESH_PATH}/SM_V03_{part_name}"
    )
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Missing SM_V03_{part_name}")
    part_report = slot_report["parts"][f"V03_{part_name}"]
    used_slots = part_report["usedSlots"]
    ue_slot_count = static_mesh_subsystem.get_number_materials(mesh)
    original_slot_count = part_report["slotCount"]
    assigned = []
    if ue_slot_count == original_slot_count:
        bindings_by_index = {
            slot["index"]: slot for slot in used_slots
        }
        for index in range(ue_slot_count):
            slot = bindings_by_index.get(index)
            if slot is None:
                continue
            instance = instances[slot["material"]]
            mesh.set_material(index, instance)
            assigned.append(
                {
                    "slot": index,
                    "material": slot["material"],
                    "instance": instance.get_path_name(),
                }
            )
    elif ue_slot_count == len(used_slots):
        for index, slot in enumerate(used_slots):
            instance = instances[slot["material"]]
            mesh.set_material(index, instance)
            assigned.append(
                {
                    "slot": index,
                    "material": slot["material"],
                    "instance": instance.get_path_name(),
                }
            )
    else:
        raise RuntimeError(
            f"{part_name} slot mismatch: UE={ue_slot_count}, "
            f"Blender used={len(used_slots)}, original={original_slot_count}"
        )
    asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)
    bindings[part_name] = assigned

result = {
    "status": (
        "PASS"
        if all(bindings.get(name) for name in PART_NAMES)
        and len(instances) == len(unique_names)
        else "FAIL"
    ),
    "materials": material_rows,
    "textures": {
        name: value["object"].get_path_name()
        for name, value in textures.items()
    },
    "bindings": bindings,
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V03_UE_MATERIALS={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
