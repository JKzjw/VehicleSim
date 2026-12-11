import json
import re
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S02_DIR = PROJECT / "03_场景资产" / "S02_城市道路"
TEXTURE_DIR = (
    S02_DIR
    / "01_源模型"
    / "AccuCities_Textured_Sample_2026-12-11"
    / "Extracted_TQ3280NE"
    / "Textured_Sample_Model_FBXs"
    / "FBXs"
    / "SM_TQ3280NE"
)
EXPORT_REPORT = (
    S02_DIR
    / "07_交接资料"
    / "S02_AccuCities_NE_导出检查.json"
)
REPORT = (
    S02_DIR
    / "07_交接资料"
    / "S02_AccuCities_NE_材质检查.json"
)

BASE_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
COLLISION_PATH = f"{BASE_PATH}/Collision"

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
    return cleaned or "Texture"


def create_master():
    path = f"{MATERIAL_PATH}/M_S02_BakedSurface"
    if asset_library.does_asset_exist(path):
        asset_library.delete_asset(path)
    material = asset_tools.create_asset(
        "M_S02_BakedSurface",
        MATERIAL_PATH,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )
    material.set_editor_property("two_sided", True)
    texture = material_library.create_material_expression(
        material,
        unreal.MaterialExpressionTextureSampleParameter2D,
        -700,
        -100,
    )
    texture.set_editor_property("parameter_name", "BaseColorTexture")
    texture.set_editor_property(
        "texture",
        asset_library.load_asset(
            "/Engine/EngineResources/WhiteSquareTexture"
            ".WhiteSquareTexture"
        ),
    )
    tint = material_library.create_material_expression(
        material,
        unreal.MaterialExpressionVectorParameter,
        -700,
        160,
    )
    tint.set_editor_property("parameter_name", "BaseColorTint")
    tint.set_editor_property(
        "default_value",
        unreal.LinearColor(1.0, 1.0, 1.0, 1.0),
    )
    multiply = material_library.create_material_expression(
        material,
        unreal.MaterialExpressionMultiply,
        -350,
        0,
    )
    material_library.connect_material_expressions(
        texture,
        "RGB",
        multiply,
        "A",
    )
    material_library.connect_material_expressions(
        tint,
        "RGB",
        multiply,
        "B",
    )
    material_library.connect_material_property(
        multiply,
        "",
        unreal.MaterialProperty.MP_BASE_COLOR,
    )
    roughness = material_library.create_material_expression(
        material,
        unreal.MaterialExpressionScalarParameter,
        -350,
        260,
    )
    roughness.set_editor_property("parameter_name", "Roughness")
    roughness.set_editor_property("default_value", 0.68)
    material_library.connect_material_property(
        roughness,
        "",
        unreal.MaterialProperty.MP_ROUGHNESS,
    )
    specular = material_library.create_material_expression(
        material,
        unreal.MaterialExpressionScalarParameter,
        -350,
        400,
    )
    specular.set_editor_property("parameter_name", "Specular")
    specular.set_editor_property("default_value", 0.35)
    material_library.connect_material_property(
        specular,
        "",
        unreal.MaterialProperty.MP_SPECULAR,
    )
    material_library.layout_material_expressions(material)
    material_library.recompile_material(material)
    asset_library.save_loaded_asset(material, only_if_is_dirty=True)
    return material


ensure_directory(MATERIAL_PATH)
ensure_directory(TEXTURE_PATH)
ensure_directory(COLLISION_PATH)

master = create_master()

tasks = []
texture_paths = {}
for filename in sorted(TEXTURE_DIR.glob("*.jpg")):
    asset_name = f"T_S02_{safe_name(filename.stem)}"
    existing_path = f"{TEXTURE_PATH}/{asset_name}"
    if asset_library.does_asset_exist(existing_path):
        texture_paths[filename.stem] = asset_name
        continue
    task = unreal.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    tasks.append(task)
    texture_paths[filename.stem] = asset_name
if tasks:
    asset_tools.import_asset_tasks(tasks)

textures = {}
for stem, asset_name in texture_paths.items():
    texture = asset_library.load_asset(
        f"{TEXTURE_PATH}/{asset_name}"
    )
    if not isinstance(texture, unreal.Texture2D):
        raise RuntimeError(f"Texture import failed: {stem}")
    asset_library.save_loaded_asset(texture, only_if_is_dirty=True)
    textures[stem] = texture

export_report = json.loads(
    EXPORT_REPORT.read_text(encoding="utf-8")
)
material_order = export_report["visual"]["materialOrder"]
instances = {}
material_rows = []
for index, source_name in enumerate(material_order):
    source_stem = (
        f"T_{source_name[2:]}"
        if source_name and source_name.startswith("M_")
        else None
    )
    texture = textures.get(source_stem)
    instance_name = (
        f"MI_S02_{safe_name(source_name)}"
        if source_name
        else f"MI_S02_Default_{index:02d}"
    )
    path = f"{MATERIAL_PATH}/{instance_name}"
    if asset_library.does_asset_exist(path):
        instance = asset_library.load_asset(path)
    else:
        instance = asset_tools.create_asset(
            instance_name,
            MATERIAL_PATH,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
    material_library.set_material_instance_parent(instance, master)
    tint = unreal.LinearColor(1.0, 1.0, 1.0, 1.0)
    if texture is None:
        tint = unreal.LinearColor(0.24, 0.25, 0.26, 1.0)
    material_library.set_material_instance_vector_parameter_value(
        instance,
        "BaseColorTint",
        tint,
    )
    if texture is not None:
        material_library.set_material_instance_texture_parameter_value(
            instance,
            "BaseColorTexture",
            texture,
        )
    asset_library.save_loaded_asset(instance, only_if_is_dirty=True)
    instances[index] = instance
    material_rows.append(
        {
            "slot": index,
            "sourceMaterial": source_name,
            "instance": instance.get_path_name(),
            "texture": texture.get_path_name() if texture else None,
        }
    )

mesh = asset_library.load_asset(f"{MESH_PATH}/SM_S02_Visual")
if not isinstance(mesh, unreal.StaticMesh):
    raise RuntimeError("SM_S02_Visual missing")
slot_count = static_mesh_subsystem.get_number_materials(mesh)
if slot_count != len(material_order):
    raise RuntimeError(
        f"Slot mismatch: UE={slot_count}, export={len(material_order)}"
    )
static_materials = list(
    mesh.get_editor_property("static_materials")
)
for slot, instance in zip(static_materials, instances.values()):
    slot.set_editor_property("material_interface", instance)
mesh.set_editor_property("static_materials", static_materials)
asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)

collision_instance_path = (
    f"{COLLISION_PATH}/MI_S02_CollisionPreview"
)
if asset_library.does_asset_exist(collision_instance_path):
    asset_library.delete_asset(collision_instance_path)
collision_instance = asset_tools.create_asset(
    "MI_S02_CollisionPreview",
    COLLISION_PATH,
    unreal.MaterialInstanceConstant,
    unreal.MaterialInstanceConstantFactoryNew(),
)
material_library.set_material_instance_parent(
    collision_instance,
    master,
)
material_library.set_material_instance_vector_parameter_value(
    collision_instance,
    "BaseColorTint",
    unreal.LinearColor(0.03, 0.55, 0.10, 1.0),
)
asset_library.save_loaded_asset(
    collision_instance,
    only_if_is_dirty=True,
)
collision_mesh = asset_library.load_asset(
    f"{COLLISION_PATH}/SM_S02_Collision"
)
if isinstance(collision_mesh, unreal.StaticMesh):
    static_materials = list(
        collision_mesh.get_editor_property("static_materials")
    )
    for slot in static_materials:
        slot.set_editor_property(
            "material_interface",
            collision_instance,
        )
    collision_mesh.set_editor_property(
        "static_materials",
        static_materials,
    )
    asset_library.save_loaded_asset(
        collision_mesh,
        only_if_is_dirty=True,
    )

result = {
    "status": "PASS",
    "textureCount": len(textures),
    "materialInstanceCount": len(instances) + 1,
    "materialRows": material_rows,
    "collisionMaterial": collision_instance.get_path_name(),
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"S02_ACCUCITIES_MATERIALS={REPORT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
