import json
import re
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S01_DIR = PROJECT / "03_场景资产" / "S01_地下车库"
TEXTURE_DIR = S01_DIR / "03_贴图" / "源贴图"
SLOT_REPORT = S01_DIR / "07_交接资料" / "S01_MaterialSlots.json"
PROPERTIES_REPORT = S01_DIR / "07_交接资料" / "S01_MaterialProperties.json"
OUTPUT = S01_DIR / "07_交接资料" / "S01_UE材质检查.json"
BASE_PATH = "/Game/VehicleSim/Art/Scenes/S01_Garage"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = f"{BASE_PATH}/Collision"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"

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


def parent_for(name):
    upper = name.upper()
    if "GLASS" in upper:
        return f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass"
    if any(token in upper for token in ("RED", "LIGHT", "GLOW")):
        return f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights"
    if any(token in upper for token in ("METAL", "STEEL", "CHROME")):
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    if any(
        token in upper
        for token in ("DOOR", "WOOD", "INTERIOR", "CARBON")
    ):
        return f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
    return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"


def import_texture(path):
    kind = "normal" if "normal" in path.stem.lower() or "_n" in path.stem.lower() else "color"
    asset_name = f"T_S01_{safe_name(path.stem)}"
    task = unreal.AssetImportTask()
    task.filename = str(path)
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    textures = [
        obj for obj in task.get_objects()
        if isinstance(obj, unreal.Texture2D)
    ]
    if not textures:
        raise RuntimeError(f"Texture import failed: {path}")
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
    textures[filename.name] = texture

slot_report = json.loads(SLOT_REPORT.read_text(encoding="utf-8"))
properties = json.loads(
    PROPERTIES_REPORT.read_text(encoding="utf-8")
)["materials"]

instances = {}
material_rows = []
for material_name in slot_report["usedMaterialNames"]:
    instance_name = f"MI_S01_{safe_name(material_name)}"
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
    props = properties[material_name]
    base = props.get("baseColor", [0.35, 0.38, 0.42, 1.0])
    color = unreal.LinearColor(
        max(0.008, float(base[0])),
        max(0.008, float(base[1])),
        max(0.008, float(base[2])),
        float(base[3]) if len(base) > 3 else 1.0,
    )
    material_library.set_material_instance_vector_parameter_value(
        instance,
        "BaseColorTint",
        color,
    )
    assignments = {}
    for role, parameter in (
        ("baseColor", "BaseColorTexture"),
        ("normal", "NormalTexture"),
    ):
        filename = props.get("textures", {}).get(role)
        if filename and filename in textures:
            texture = textures[filename]
            material_library.set_material_instance_texture_parameter_value(
                instance,
                parameter,
                texture,
            )
            assignments[parameter] = texture.get_path_name()
    if parent_path.endswith("MM_VehicleLights"):
        material_library.set_material_instance_vector_parameter_value(
            instance,
            "EmissiveColor",
            color,
        )
        material_library.set_material_instance_scalar_parameter_value(
            instance,
            "EmissiveStrength",
            1.5,
        )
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

mesh = asset_library.load_asset(f"{MESH_PATH}/SM_S01_Garage")
if not isinstance(mesh, unreal.StaticMesh):
    raise RuntimeError("SM_S01_Garage missing")
part = slot_report["parts"]["S01_Garage"]
used_slots = part["usedSlots"]
slot_count = static_mesh_subsystem.get_number_materials(mesh)
assigned = []
if slot_count == part["slotCount"]:
    by_index = {slot["index"]: slot for slot in used_slots}
    for index in range(slot_count):
        slot = by_index.get(index)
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
elif slot_count == len(used_slots):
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
        f"S01 slot mismatch UE={slot_count}, "
        f"used={len(used_slots)}, original={part['slotCount']}"
    )
asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)

collision_instance_name = "MI_S01_CollisionPreview"
collision_instance_path = f"{COLLISION_PATH}/{collision_instance_name}"
if asset_library.does_asset_exist(collision_instance_path):
    asset_library.delete_asset(collision_instance_path)
collision_instance = asset_tools.create_asset(
    collision_instance_name,
    COLLISION_PATH,
    unreal.MaterialInstanceConstant,
    unreal.MaterialInstanceConstantFactoryNew(),
)
collision_parent = asset_library.load_asset(
    f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
)
material_library.set_material_instance_parent(
    collision_instance,
    collision_parent,
)
material_library.set_material_instance_vector_parameter_value(
    collision_instance,
    "BaseColorTint",
    unreal.LinearColor(0.02, 0.30, 0.06, 1.0),
)
asset_library.save_loaded_asset(collision_instance, False)
collision_mesh = asset_library.load_asset(
    f"{COLLISION_PATH}/SM_S01_Collision"
)
collision_mesh.set_material(0, collision_instance)
asset_library.save_loaded_asset(collision_mesh, only_if_is_dirty=True)

result = {
    "status": (
        "PASS"
        if len(instances) == len(slot_report["usedMaterialNames"])
        and assigned
        else "FAIL"
    ),
    "materials": material_rows,
    "bindings": assigned,
    "textures": {
        name: texture.get_path_name()
        for name, texture in textures.items()
    },
    "collisionMaterial": collision_instance.get_path_name(),
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"S01_UE_MATERIALS={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
