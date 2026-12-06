"""Import V01 PBR textures, build material instances, and install LODs."""

import json
import os
import re

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"
LOCAL_PART_DIR = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\04_加工模型\UnrealParts"
)
LOCAL_TEXTURE_REPORT = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\04_加工模型\Textures\V01_texture_report.json"
)
LOCAL_LOD_REPORT = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\04_加工模型\UnrealLODs\V01_lod_report.json"
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V01",
    "pbr_material_lod_build.json",
)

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

SLOT_SPECS = {
    "Tozzo98_Bodymat": {
        "asset": "MI_V01_BodyPaint",
        "materialKey": "Body",
        "parent": f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint",
        "tint": (0.88, 0.90, 0.92, 1.0),
    },
    "UCB_Interiors_2": {
        "asset": "MI_V01_Interior",
        "materialKey": "Interior",
        "parent": f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior",
        "tint": (0.18, 0.16, 0.14, 1.0),
    },
    "UCB_Lights_and_Glass_Transperent": {
        "asset": "MI_V01_Glass",
        "materialKey": "Glass",
        "parent": f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass",
        "tint": (0.08, 0.13, 0.17, 1.0),
        "opacity": 0.62,
    },
    "UCB_Lights_and_Glass": {
        "asset": "MI_V01_Lights",
        "materialKey": "Lights",
        "parent": f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights",
        "tint": (1.0, 0.78, 0.42, 1.0),
        "emissiveStrength": 3.5,
    },
    "UCB_BOTTOM_LT": {
        "asset": "MI_V01_Trim",
        "materialKey": "Trim",
        "parent": f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal",
        "tint": (0.18, 0.20, 0.22, 1.0),
    },
    "Numberplates_Misk_U": {
        "asset": "MI_V01_Numberplate",
        "materialKey": "Numberplate",
        "parent": f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal",
        "tint": (0.78, 0.80, 0.82, 1.0),
    },
    "Carbadges_misc_U": {
        "asset": "MI_V01_Badge",
        "materialKey": "Badge",
        "parent": f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal",
        "tint": (0.62, 0.65, 0.68, 1.0),
    },
    "RB1c_Tire_1k": {
        "asset": "MI_V01_Tire",
        "materialKey": "Tire",
        "parent": f"{MASTER_PATH}/MM_VehicleRubber.MM_VehicleRubber",
        "tint": (0.025, 0.027, 0.030, 1.0),
    },
}

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def texture_role(filename):
    lowered = filename.lower()
    if "_normal." in lowered:
        return "normal"
    if "_orm." in lowered:
        return "orm"
    return "base_color"


def import_texture(filename):
    stem = os.path.splitext(os.path.basename(filename))[0]
    asset_name = re.sub(r"[^A-Za-z0-9_]+", "_", stem)
    asset_path = f"{TEXTURE_PATH}/{asset_name}"
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    textures = [
        item for item in task.get_objects()
        if isinstance(item, unreal.Texture2D)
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
    return asset_path, role, texture


def create_instance(slot_name, spec, textures):
    asset_path = f"{MATERIAL_PATH}/{spec['asset']}"
    if editor_asset.does_asset_exist(asset_path):
        editor_asset.delete_asset(asset_path)
    instance = asset_tools.create_asset(
        spec["asset"],
        MATERIAL_PATH,
        unreal.MaterialInstanceConstant,
        unreal.MaterialInstanceConstantFactoryNew(),
    )
    if not instance:
        raise RuntimeError(f"Unable to create {asset_path}")
    parent = editor_asset.load_asset(spec["parent"])
    if not isinstance(parent, unreal.Material):
        raise RuntimeError(f"Missing master material {spec['parent']}")
    material_library.set_material_instance_parent(instance, parent)
    overrides = instance.get_editor_property("base_property_overrides")
    overrides.set_editor_property(
        "two_sided",
        spec["materialKey"] == "Glass",
    )
    instance.set_editor_property("base_property_overrides", overrides)
    material_library.set_material_instance_vector_parameter_value(
        instance,
        "BaseColorTint",
        unreal.LinearColor(*spec["tint"]),
    )

    material_entry = textures.get(spec["materialKey"], {})
    if spec["materialKey"] == "Lights":
        material_library.set_material_instance_vector_parameter_value(
            instance,
            "EmissiveColor",
            unreal.LinearColor(*spec["tint"]),
        )
        material_library.set_material_instance_scalar_parameter_value(
            instance,
            "EmissiveStrength",
            spec["emissiveStrength"],
        )
    else:
        if "base_color" in material_entry:
            material_library.set_material_instance_texture_parameter_value(
                instance,
                "BaseColorTexture",
                material_entry["base_color"],
            )
        if "normal" in material_entry:
            material_library.set_material_instance_texture_parameter_value(
                instance,
                "NormalTexture",
                material_entry["normal"],
            )
        if spec["materialKey"] == "Glass":
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "Opacity",
                spec["opacity"],
            )
        else:
            if "orm" in material_entry:
                material_library.set_material_instance_texture_parameter_value(
                    instance,
                    "ORMTexture",
                    material_entry["orm"],
                )
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "RoughnessScale",
                1.0,
            )
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "MetallicScale",
                1.0,
            )
    editor_asset.save_loaded_asset(instance, only_if_is_dirty=True)
    return instance


def assign_materials(instances):
    assignments = {}
    for part_name in PART_NAMES:
        mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_V01_{part_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing SM_V01_{part_name}")
        part_assignments = []
        for index, slot in enumerate(
            mesh.get_editor_property("static_materials")
        ):
            slot_name = str(slot.get_editor_property("material_slot_name"))
            instance = instances.get(slot_name)
            if instance is None:
                raise RuntimeError(
                    f"No material instance mapping for slot {slot_name}"
                )
            mesh.set_material(index, instance)
            part_assignments.append(
                {
                    "slot": index,
                    "sourceSlot": slot_name,
                    "material": instance.get_path_name(),
                }
            )
        editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
        assignments[part_name] = part_assignments
    return assignments


def import_lods(lod_report):
    results = {}
    for part_name in PART_NAMES:
        mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_V01_{part_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing SM_V01_{part_name}")
        entry = lod_report["parts"][f"SM_V01_{part_name}"]
        imported = {}
        for lod_name in ("LOD1", "LOD2"):
            lod_index = 1 if lod_name == "LOD1" else 2
            source = entry["lods"][lod_name]["file"]
            result = static_mesh_subsystem.import_lod(
                mesh,
                lod_index,
                source,
            )
            imported[lod_name] = {
                "requestedIndex": lod_index,
                "result": result,
                "source": source,
            }
        static_mesh_subsystem.set_lod_screen_sizes(
            mesh,
            [1.0, 0.55, 0.20],
        )
        editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)
        results[part_name] = {
            "lodCount": static_mesh_subsystem.get_lod_count(mesh),
            "imports": imported,
        }
    return results


def main():
    ensure_directory(MATERIAL_PATH)
    ensure_directory(TEXTURE_PATH)
    with open(LOCAL_TEXTURE_REPORT, "r", encoding="utf-8") as handle:
        local_texture_report = json.load(handle)
    with open(LOCAL_LOD_REPORT, "r", encoding="utf-8") as handle:
        local_lod_report = json.load(handle)

    textures = {}
    texture_report = []
    for material_key, entry in local_texture_report["materials"].items():
        material_entry = {}
        for role in ("baseColor", "normal", "orm"):
            if role not in entry:
                continue
            path, role_name, texture = import_texture(
                entry[role]["output"]
            )
            key = "base_color" if role == "baseColor" else role
            material_entry[key] = texture
            texture_report.append(
                {
                    "materialKey": material_key,
                    "role": role_name,
                    "path": path,
                    "srgb": texture.get_editor_property("srgb"),
                    "compression": str(
                        texture.get_editor_property(
                            "compression_settings"
                        )
                    ),
                }
            )
        textures[material_key] = material_entry

    instances = {}
    instance_report = {}
    for slot_name, spec in SLOT_SPECS.items():
        instance = create_instance(slot_name, spec, textures)
        instances[slot_name] = instance
        instance_report[slot_name] = {
            "asset": instance.get_path_name(),
            "parent": spec["parent"],
            "materialKey": spec["materialKey"],
        }

    assignments = assign_materials(instances)
    lod_results = import_lods(local_lod_report)
    all_lods_ready = all(
        item["lodCount"] >= 3 for item in lod_results.values()
    )
    report = {
        "status": "PASS" if all_lods_ready else "FAIL",
        "assetId": "V01",
        "textureCount": len(texture_report),
        "textures": texture_report,
        "materials": instance_report,
        "assignments": assignments,
        "lods": lod_results,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"V01_PBR_LOD_BUILD_OK={REPORT_PATH}")
    unreal.SystemLibrary.quit_editor()


main()
