"""Build V06 material instances, import source textures, and assign slots."""

import json
import os
import re

import unreal


TASK_ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V06_ROOT = os.path.join(TASK_ROOT, r"02_车辆资产\V06_MPV")
SOURCE_TEXTURE_DIR = os.path.join(V06_ROOT, r"03_贴图\源贴图")
SOURCE_STRUCTURE = os.path.join(
    V06_ROOT, r"06_交接资料\V06源结构完整检查_2026-12-03.json"
)
IMPORT_REPORT = os.path.join(V06_ROOT, r"06_交接资料\UE静态导入.json")
REPORT_PATH = os.path.join(
    V06_ROOT, r"06_交接资料\UE材质分配.json"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V06_MPV"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
COLLISION_PATH = f"{BASE_PATH}/Collision"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"

PART_NAMES = (
    "V06_Body",
    "V06_Door_FL",
    "V06_Door_FR",
    "V06_Door_RL",
    "V06_Door_RR",
    "V06_Hood",
    "V06_Trunk",
    "V06_SteeringWheel",
    "V06_Wheel_FL",
    "V06_Wheel_FR",
    "V06_Wheel_RL",
    "V06_Wheel_RR",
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


def compact_name(value):
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def texture_role(filename):
    lower = filename.lower()
    if "normal" in lower or "nrml" in lower:
        return "normal"
    if any(
        token in lower
        for token in (
            "orm",
            "metallicroughness",
            "roughness_metalness",
            "roughness",
            "gloss",
        )
    ):
        return "orm"
    if any(token in lower for token in ("emitter", "emissive")):
        return "emissive"
    if any(
        token in lower
        for token in ("basecolor", "diffuse", "_diff")
    ):
        return "base_color"
    return "surface"


def parent_path_for(slot_name):
    name = slot_name.upper()
    if "METALICPAINT_LIGHTSILVER" in name:
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    if "SHARED_75___EMITTER_CH1_005" in name:
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    if any(token in name for token in ("GLASS", "WINDOW", "GLS_")):
        return f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass"
    if any(
        token in name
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
        return f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights"
    if any(token in name for token in ("TIRE", "RUBBER", "RUBBERTRIM")):
        return f"{MASTER_PATH}/MM_VehicleRubber.MM_VehicleRubber"
    if any(token in name for token in ("CARPAINT", " PAINT", "_PAINT", "LIVERY")):
        return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"
    if any(
        token in name
        for token in (
            "INTERIOR",
            "CARPET",
            "FABRIC",
            "SEAT",
            "STITCH",
            "CONSOLE",
            "DASH",
            "FLOOR",
            "PLASTIC",
            "LEATHER",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
    return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"


def tint_for(name):
    upper = name.upper()
    if "SHARED_75___EMITTER_CH1_005" in upper:
        return unreal.LinearColor(0.025, 0.028, 0.032, 1.0)
    if "METALICPAINT_LIGHTSILVER" in upper:
        return unreal.LinearColor(0.82, 0.84, 0.88, 1.0)
    if any(
        token in upper for token in ("GLASS", "WINDOW", "GLS_")
    ):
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
    if any(token in upper for token in ("RED", "BRAKE")):
        return unreal.LinearColor(0.80, 0.03, 0.02, 1.0)
    if any(token in upper for token in ("INTERIOR", "CARPET", "FABRIC", "SEAT")):
        return unreal.LinearColor(0.055, 0.05, 0.045, 1.0)
    return unreal.LinearColor(0.28, 0.30, 0.33, 1.0)


for path in (MATERIAL_PATH, TEXTURE_PATH):
    ensure_directory(path)

with open(SOURCE_STRUCTURE, "r", encoding="utf-8") as handle:
    source_structure = json.load(handle)
with open(IMPORT_REPORT, "r", encoding="utf-8") as handle:
    import_report = json.load(handle)

source_materials = source_structure["materials"]
source_by_compact = {
    compact_name(item["name"]): item for item in source_materials
}

texture_files = {}
for filename in sorted(os.listdir(SOURCE_TEXTURE_DIR)):
    if not filename.lower().endswith((".png", ".jpg", ".jpeg", ".tga")):
        continue
    stem = os.path.splitext(filename)[0]
    texture_files[compact_name(stem)] = {
        "filename": filename,
        "stem": stem,
        "role": texture_role(stem),
    }

imported_textures = {}
texture_rows = []
for key, item in sorted(texture_files.items()):
    asset_name = f"T_V06_{safe_name(item['stem'])}"
    asset_path = f"{TEXTURE_PATH}/{asset_name}"
    texture = (
        editor_asset.load_asset(asset_path)
        if editor_asset.does_asset_exist(asset_path)
        else None
    )
    if not isinstance(texture, unreal.Texture2D):
        task = unreal.AssetImportTask()
        task.filename = os.path.join(SOURCE_TEXTURE_DIR, item["filename"])
        task.destination_path = TEXTURE_PATH
        task.destination_name = asset_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        asset_tools.import_asset_tasks([task])
        candidates = [
            obj for obj in task.get_objects()
            if isinstance(obj, unreal.Texture2D)
        ]
        if not candidates:
            raise RuntimeError(f"Texture import failed: {item['filename']}")
        texture = candidates[0]
    role = item["role"]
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
    imported_textures[key] = {
        "asset": texture,
        "role": role,
        "stem": item["stem"],
        "source": item["filename"],
    }
    texture_rows.append(
        {
            "source": item["filename"],
            "asset": texture.get_path_name(),
            "role": role,
        }
    )


def source_material_for(slot_name):
    compact = compact_name(slot_name)
    if compact in source_by_compact:
        return source_by_compact[compact]
    candidates = [
        (key, value)
        for key, value in source_by_compact.items()
        if compact.startswith(key) or key.startswith(compact)
    ]
    if candidates:
        candidates.sort(key=lambda item: len(item[0]), reverse=True)
        return candidates[0][1]
    return None


def texture_for_image(image_name, role):
    key = compact_name(image_name)
    exact = imported_textures.get(key)
    if exact and (role == "surface" or exact["role"] == role):
        return exact["asset"]
    candidates = [
        item
        for item in imported_textures.values()
        if compact_name(item["stem"]).startswith(key)
    ]
    if role != "surface":
        candidates = [
            item for item in candidates if item["role"] == role
        ]
    if not candidates:
        return None
    return candidates[0]["asset"]


slot_names_by_part = {}
all_slot_names = set()
for part_name in PART_NAMES:
    slot_names = [
        item["name"]
        for item in import_report["baseAssets"][part_name]["materials"]
    ]
    slot_names_by_part[part_name] = slot_names
    all_slot_names.update(name for name in slot_names if name)

instances = {}
material_rows = {}
for slot_name in sorted(all_slot_names):
    print(f"V06_MATERIAL_BUILD={slot_name}", flush=True)
    instance_name = f"MI_V06_{safe_name(slot_name)}"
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
    tint = tint_for(slot_name)
    material_library.set_material_instance_vector_parameter_value(
        instance, "BaseColorTint", tint
    )

    source_material = source_material_for(slot_name)
    image_names = source_material["images"] if source_material else []
    assignments = {}
    if any(token in parent_path for token in ("Lights",)):
        material_library.set_material_instance_vector_parameter_value(
            instance, "EmissiveColor", tint
        )
        material_library.set_material_instance_scalar_parameter_value(
            instance, "EmissiveStrength", 0.35
        )
        emissive = next(
            (
                texture_for_image(name, "emissive")
                or texture_for_image(name, "base_color")
                for name in image_names
            ),
            None,
        )
        if emissive:
            material_library.set_material_instance_texture_parameter_value(
                instance, "EmissiveTexture", emissive
            )
            assignments["EmissiveTexture"] = emissive.get_path_name()
    else:
        for image_name in image_names:
            role = texture_role(image_name)
            texture = texture_for_image(image_name, role)
            if not texture:
                continue
            if (
                role == "base_color"
                and "BaseColorTexture" not in assignments
            ):
                material_library.set_material_instance_texture_parameter_value(
                    instance, "BaseColorTexture", texture
                )
                assignments["BaseColorTexture"] = texture.get_path_name()
            elif role == "normal" and "NormalTexture" not in assignments:
                material_library.set_material_instance_texture_parameter_value(
                    instance, "NormalTexture", texture
                )
                assignments["NormalTexture"] = texture.get_path_name()
            elif role == "orm" and "ORMTexture" not in assignments:
                material_library.set_material_instance_texture_parameter_value(
                    instance, "ORMTexture", texture
                )
                assignments["ORMTexture"] = texture.get_path_name()
        if "Glass" in parent_path:
            material_library.set_material_instance_scalar_parameter_value(
                instance, "Opacity", 0.22
            )
    editor_asset.save_loaded_asset(instance, only_if_is_dirty=True)
    instances[slot_name] = instance
    material_rows[slot_name] = {
        "instance": instance.get_path_name(),
        "parent": parent.get_path_name(),
        "sourceMaterial": source_material["name"] if source_material else None,
        "textures": assignments,
    }

assignment_report = {}
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Unable to load SM_{part_name}")
    assignments = []
    for index, slot_name in enumerate(slot_names_by_part[part_name]):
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

collision_mesh = editor_asset.load_asset(
    f"{COLLISION_PATH}/SM_V06_Collision"
)
basic_material = editor_asset.load_asset(
    "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
)
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError("Missing SM_V06_Collision")
for index in range(static_mesh_subsystem.get_number_materials(collision_mesh)):
    collision_mesh.set_material(index, basic_material)
editor_asset.save_loaded_asset(collision_mesh, only_if_is_dirty=True)

report = {
    "status": (
        "PASS"
        if instances
        and all(
            len(assignment_report[part_name])
            == len(slot_names_by_part[part_name])
            for part_name in PART_NAMES
        )
        else "FAIL"
    ),
    "textureCount": len(imported_textures),
    "materialInstanceCount": len(instances),
    "textures": texture_rows,
    "materials": material_rows,
    "assignments": assignment_report,
    "collisionMaterial": basic_material.get_path_name()
    if basic_material
    else None,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V06_UNREAL_MATERIALS_OK=" + REPORT_PATH)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
