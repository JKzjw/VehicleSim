import json
import os
import re

import unreal


SOURCE_TEXTURE_DIR = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V07_旅行车\01_源模型"
    r"\V07_Volvo_V60_Original\source\extracted\textures"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "material_build.json",
)
SLOT_REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "unreal_import_report.json",
)

PART_NAMES = (
    "V07_Body",
    "V07_Door_FL",
    "V07_Door_FR",
    "V07_Door_RL",
    "V07_Door_RR",
    "V07_Hood",
    "V07_Trunk",
    "V07_SteeringWheel",
    "V07_Wheel_FL",
    "V07_Wheel_FR",
    "V07_Wheel_RL",
    "V07_Wheel_RR",
)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Asset"


def texture_role(filename):
    lowered = filename.lower()
    if "normal" in lowered:
        return "normal"
    if "metallicroughness" in lowered:
        return "orm"
    if "emissive" in lowered:
        return "emissive"
    if "basecolor" in lowered:
        return "base_color"
    return "base_color"


def import_texture(filename):
    stem = os.path.splitext(os.path.basename(filename))[0]
    asset_name = f"T_V07_{safe_name(stem)}"
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    textures = [
        obj for obj in task.get_objects() if isinstance(obj, unreal.Texture2D)
    ]
    if not textures:
        raise RuntimeError(f"Texture import failed: {filename}")
    texture = textures[0]
    role = texture_role(filename)
    if role == "normal":
        texture.set_editor_property("srgb", False)
        texture.set_editor_property(
            "compression_settings",
            unreal.TextureCompressionSettings.TC_NORMALMAP,
        )
    elif role == "orm":
        texture.set_editor_property("srgb", False)
        texture.set_editor_property(
            "compression_settings",
            unreal.TextureCompressionSettings.TC_MASKS,
        )
    else:
        texture.set_editor_property("srgb", True)
        texture.set_editor_property(
            "compression_settings",
            unreal.TextureCompressionSettings.TC_DEFAULT,
        )
    editor_asset.save_loaded_asset(texture, only_if_is_dirty=True)
    return asset_name, role, texture


def parent_path_for(slot_name):
    name = slot_name.upper()
    if "GLASS" in name or "WINDOE" in name or "WINDOW" in name:
        return f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass"
    if "LIGHT" in name:
        return f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights"
    if "TIRE" in name or "RUBBER" in name:
        return f"{MASTER_PATH}/MM_VehicleRubber.MM_VehicleRubber"
    if "CARPAINT" in name or "PAINT" in name:
        return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"
    if "STEERING" in name:
        return f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
    if any(
        token in name
        for token in ("CHROME", "METAL", "MIRROR", "BREAKS", "ENGINE", "ENG_PLAS")
    ):
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    if any(
        token in name
        for token in ("INT_", "INT_CAB", "A_CAB", "DASH", "WOOD", "MATERIAL_21")
    ):
        return f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
    return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"


def tint_for(parent_path):
    if parent_path.endswith("MM_VehicleGlass"):
        return unreal.LinearColor(0.18, 0.28, 0.34, 1.0)
    if parent_path.endswith("MM_VehicleLights"):
        return unreal.LinearColor(1.0, 0.82, 0.55, 1.0)
    if parent_path.endswith("MM_VehicleRubber"):
        return unreal.LinearColor(0.018, 0.02, 0.022, 1.0)
    if parent_path.endswith("MM_VehicleMetal"):
        return unreal.LinearColor(0.42, 0.45, 0.5, 1.0)
    if parent_path.endswith("MM_VehicleInterior"):
        return unreal.LinearColor(0.09, 0.075, 0.065, 1.0)
    return unreal.LinearColor(0.72, 0.76, 0.82, 1.0)


def texture_prefix_for(slot_name):
    raw = re.sub(r"^V07_", "", slot_name)
    if raw.startswith("CarPaint"):
        raw = "CarPaint_2"
    return raw


def set_texture_if_available(instance, parameter, textures, prefix, role):
    suffix = {
        "base_color": "_basecolor",
        "normal": "_normal",
        "orm": "_metallicroughness",
    }[role]
    prefix_lower = prefix.lower()
    for asset_name, item in textures.items():
        source_stem = asset_name.removeprefix("T_V07_")
        if (
            item["role"] == role
            and source_stem.lower().startswith(prefix_lower + "_")
            and source_stem.lower().endswith(suffix)
            and (
                prefix_lower != "material"
                or not source_stem.lower().startswith("material_1")
                and not source_stem.lower().startswith("material_2")
            )
        ):
            material_library.set_material_instance_texture_parameter_value(
                instance, parameter, item["asset"]
            )
            return item["asset"].get_path_name()
    return None


for path in (MATERIAL_PATH, TEXTURE_PATH):
    ensure_directory(path)

texture_report = []
textures = {}
for filename in sorted(os.listdir(SOURCE_TEXTURE_DIR)):
    if not filename.lower().endswith(".png"):
        continue
    asset_name, role, texture = import_texture(
        os.path.join(SOURCE_TEXTURE_DIR, filename)
    )
    textures[asset_name] = {"role": role, "asset": texture}
    texture_report.append(
        {
            "source": filename,
            "asset": texture.get_path_name(),
            "role": role,
        }
    )

with open(SLOT_REPORT_PATH, "r", encoding="utf-8") as handle:
    slot_report = json.load(handle)
slot_names_by_part = {}
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    report_names = [
        item["name"]
        for item in slot_report["baseAssets"][part_name]["materials"]
    ]
    names = []
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        material = mesh.get_material(index)
        name = material.get_name() if material else ""
        if not name and index < len(report_names):
            name = report_names[index]
        names.append(name or f"V07_Unmapped_{part_name}_{index:02d}")
    slot_names_by_part[part_name] = names
slot_names = {
    name for names in slot_names_by_part.values() for name in names if name
}

material_report = {}
instances = {}
for slot_name in sorted(slot_names):
    instance_name = f"MI_V07_{safe_name(re.sub('^V07_', '', slot_name))}"
    asset_path = f"{MATERIAL_PATH}/{instance_name}"
    if editor_asset.does_asset_exist(asset_path):
        editor_asset.delete_asset(asset_path)
    instance = asset_tools.create_asset(
        instance_name,
        MATERIAL_PATH,
        unreal.MaterialInstanceConstant,
        unreal.MaterialInstanceConstantFactoryNew(),
    )
    parent_path = parent_path_for(slot_name)
    parent = editor_asset.load_asset(parent_path)
    if not parent:
        raise RuntimeError(f"Missing master material {parent_path}")
    material_library.set_material_instance_parent(instance, parent)
    overrides = instance.get_editor_property("base_property_overrides")
    overrides.set_editor_property("two_sided", True)
    instance.set_editor_property("base_property_overrides", overrides)
    material_library.set_material_instance_vector_parameter_value(
        instance, "BaseColorTint", tint_for(parent_path)
    )

    prefix = texture_prefix_for(slot_name)
    assignments = {}
    if parent_path.endswith("MM_VehicleLights"):
        material_library.set_material_instance_vector_parameter_value(
            instance, "EmissiveColor", tint_for(parent_path)
        )
        material_library.set_material_instance_scalar_parameter_value(
            instance, "EmissiveStrength", 5.0
        )
    else:
        assignments["BaseColorTexture"] = set_texture_if_available(
            instance, "BaseColorTexture", textures, prefix, "base_color"
        )
        assignments["NormalTexture"] = set_texture_if_available(
            instance, "NormalTexture", textures, prefix, "normal"
        )
        if not parent_path.endswith("MM_VehicleGlass"):
            assignments["ORMTexture"] = set_texture_if_available(
                instance, "ORMTexture", textures, prefix, "orm"
            )
        else:
            material_library.set_material_instance_scalar_parameter_value(
                instance, "Opacity", 0.22
            )
    editor_asset.save_loaded_asset(instance, only_if_is_dirty=True)
    instances[slot_name] = instance
    material_report[slot_name] = {
        "instance": instance.get_path_name(),
        "parent": parent.get_path_name(),
        "textures": assignments,
    }

assignment_report = {}
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    assignments = []
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        slot_name = slot_names_by_part[part_name][index]
        replacement = instances.get(slot_name)
        if replacement:
            mesh.set_material(index, replacement)
            assignments.append(
                {
                    "slot": index,
                    "sourceSlot": slot_name,
                    "material": replacement.get_path_name(),
                }
            )
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
    assignment_report[part_name] = assignments

report = {
    "status": (
        "PASS"
        if instances
        and all(
            len(assignment_report[part_name]) > 0 for part_name in PART_NAMES
        )
        else "FAIL"
    ),
    "textureCount": len(textures),
    "materialInstanceCount": len(instances),
    "textures": texture_report,
    "materials": material_report,
    "assignments": assignment_report,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V07_UNREAL_MATERIALS_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
