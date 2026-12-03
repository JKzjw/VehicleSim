import json
import os
import re

import unreal


SOURCE_TEXTURE_DIR = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V05_跑车\03_贴图\源贴图"
)
ORM_TEXTURE_DIR = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V05_跑车\03_贴图\ORM"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"
SLOT_REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V05",
    "unreal_import_report.json",
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V05",
    "material_build.json",
)

PART_NAMES = (
    "V05_Body",
    "V05_Door_FL",
    "V05_Door_FR",
    "V05_Trunk",
    "V05_SteeringWheel",
    "V05_Wheel_FL",
    "V05_Wheel_FR",
    "V05_Wheel_RL",
    "V05_Wheel_RR",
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
    if lowered.endswith("_orm.png"):
        return "orm"
    if "nrml" in lowered or "normal" in lowered:
        return "normal"
    if "gloss" in lowered or "roughness" in lowered:
        return "source_surface"
    if "emissive" in lowered:
        return "emissive"
    return "base_color"


def import_texture(filename):
    stem = os.path.splitext(os.path.basename(filename))[0]
    asset_name = f"T_V05_{safe_name(stem)}"
    asset_path = f"{TEXTURE_PATH}/{asset_name}"
    if editor_asset.does_asset_exist(asset_path):
        texture = editor_asset.load_asset(asset_path)
        if isinstance(texture, unreal.Texture2D):
            return asset_name, texture_role(filename), texture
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
    if any(token in name for token in ("GLASS", "WINDOW")):
        return f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass"
    if any(
        token in name
        for token in ("LIGHT", "HEADLIGHT", "BRAKE", "PARK")
    ):
        return f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights"
    if "TIRE" in name or "RUBBER" in name:
        return f"{MASTER_PATH}/MM_VehicleRubber.MM_VehicleRubber"
    if "CARPAINT" in name or "PAINT" in name or "COLOURED" in name:
        return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"
    if any(
        token in name
        for token in (
            "INTERIOR",
            "BOTTONS",
            "MITER",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
    if any(
        token in name
        for token in (
            "BADGE",
            "BASE",
            "CARBON",
            "CALLIPER",
            "GRILLE",
            "METAL",
            "MIRROR",
            "RIM",
            "ROTOR",
        )
    ):
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"


def tint_for(slot_name, parent_path):
    slot = slot_name.upper()
    if "COLOURED" in slot:
        return unreal.LinearColor(0.95, 0.16, 0.03, 1.0)
    if "CARPAINT" in slot:
        return unreal.LinearColor(0.58, 0.62, 0.68, 1.0)
    if parent_path.endswith("MM_VehicleGlass"):
        return unreal.LinearColor(0.08, 0.12, 0.15, 1.0)
    if parent_path.endswith("MM_VehicleLights"):
        return unreal.LinearColor(1.0, 0.83, 0.55, 1.0)
    if parent_path.endswith("MM_VehicleRubber"):
        return unreal.LinearColor(0.018, 0.02, 0.022, 1.0)
    if parent_path.endswith("MM_VehicleMetal"):
        if "CARBON" in slot:
            return unreal.LinearColor(0.16, 0.18, 0.20, 1.0)
        return unreal.LinearColor(0.30, 0.33, 0.36, 1.0)
    if parent_path.endswith("MM_VehicleInterior"):
        return unreal.LinearColor(0.07, 0.06, 0.055, 1.0)
    return unreal.LinearColor(0.44, 0.47, 0.50, 1.0)


def texture_prefix_for(slot_name):
    raw = re.sub(r"^V05_", "", slot_name)
    lowered = raw.lower()
    if "carbon" in lowered:
        return "Carbon_Fiber_001"
    if "wheel1a" in lowered:
        return "Wheel1A"
    if "grille1" in lowered:
        return "Grille1"
    if "grille2" in lowered:
        return "Grille2"
    if "grille3" in lowered:
        return "Grille3"
    if "interior" in lowered:
        return "Interior"
    if any(
        token in lowered
        for token in ("light", "headlight", "brake", "park")
    ):
        return "Light"
    if "calliperbadge" in lowered:
        return "CalliperBadge"
    if "calliperzone" in lowered:
        return "CalliperZone"
    if "badge" in lowered:
        return "Badge"
    if any(token in lowered for token in ("glass", "window")):
        return "glass_dark"
    return None


def set_texture_for_role(
    instance, parameter, textures, prefix, role
):
    if prefix is None:
        return None
    prefix_lower = prefix.lower()
    for asset_name, item in textures.items():
        stem = asset_name.removeprefix("T_V05_").lower()
        if item["role"] != role:
            continue
        if role == "normal" and prefix_lower == "wheel1a":
            if stem == "wheel1_nrml":
                material_library.set_material_instance_texture_parameter_value(
                    instance, parameter, item["asset"]
                )
                return item["asset"].get_path_name()
        if not stem.startswith(prefix_lower + "_"):
            continue
        if role == "base_color" and not any(
            token in stem for token in ("diff", "basecolor", "glass_dark")
        ):
            continue
        if role == "normal" and not any(
            token in stem for token in ("nrml", "normal")
        ):
            continue
        if role == "orm" and not any(
            token in stem for token in ("orm", "gloss", "roughness")
        ):
            continue
        material_library.set_material_instance_texture_parameter_value(
            instance, parameter, item["asset"]
        )
        return item["asset"].get_path_name()
    return None


for path in (MATERIAL_PATH, TEXTURE_PATH):
    ensure_directory(path)

textures = {}
texture_report = []
for filename in sorted(os.listdir(SOURCE_TEXTURE_DIR)):
    if not filename.lower().endswith((".png", ".jpg", ".jpeg")):
        continue
    if filename.lower().startswith("4k-asphalt"):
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

for filename in sorted(os.listdir(ORM_TEXTURE_DIR)):
    if not filename.lower().endswith(".png"):
        continue
    asset_name, role, texture = import_texture(
        os.path.join(ORM_TEXTURE_DIR, filename)
    )
    textures[asset_name] = {"role": role, "asset": texture}
    texture_report.append(
        {
            "source": f"ORM/{filename}",
            "asset": texture.get_path_name(),
            "role": role,
        }
    )

with open(SLOT_REPORT_PATH, "r", encoding="utf-8") as handle:
    slot_report = json.load(handle)

slot_names_by_part = {}
for part_name in PART_NAMES:
    slot_names_by_part[part_name] = [
        item["name"]
        for item in slot_report["baseAssets"][part_name]["materials"]
    ]
slot_names = {
    name
    for names in slot_names_by_part.values()
    for name in names
    if name
}

instances = {}
material_report = {}
for slot_name in sorted(slot_names):
    instance_name = (
        f"MI_V05_{safe_name(re.sub('^V05_', '', slot_name))}"
    )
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
        instance, "BaseColorTint", tint_for(slot_name, parent_path)
    )

    prefix = texture_prefix_for(slot_name)
    assignments = {}
    if parent_path.endswith("MM_VehicleLights"):
        material_library.set_material_instance_vector_parameter_value(
            instance, "EmissiveColor", tint_for(slot_name, parent_path)
        )
        material_library.set_material_instance_scalar_parameter_value(
            instance, "EmissiveStrength", 5.0
        )
    else:
        assignments["BaseColorTexture"] = set_texture_for_role(
            instance,
            "BaseColorTexture",
            textures,
            prefix,
            "base_color",
        )
        assignments["NormalTexture"] = set_texture_for_role(
            instance,
            "NormalTexture",
            textures,
            prefix,
            "normal",
        )
        if not parent_path.endswith("MM_VehicleGlass"):
            assignments["ORMTexture"] = set_texture_for_role(
                instance,
                "ORMTexture",
                textures,
                prefix,
                "orm",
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
    f"{BASE_PATH}/Collision/SM_V05_Collision"
)
basic_material = editor_asset.load_asset(
    "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
)
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError("Missing SM_V05_Collision")
if not basic_material:
    raise RuntimeError("Missing BasicShapeMaterial")
for index in range(
    static_mesh_subsystem.get_number_materials(collision_mesh)
):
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
    "textureCount": len(textures),
    "materialInstanceCount": len(instances),
    "textures": texture_report,
    "materials": material_report,
    "assignments": assignment_report,
    "collisionMaterial": basic_material.get_path_name(),
    "knownMissingSourceMaps": [
        "CalliperZone_diff.png",
        "CalliperZone_gloss.png",
        "CalliperZone_ref.png",
        "Carbon_Fiber_001_normal.jpg",
    ],
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V05_UNREAL_MATERIALS_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
