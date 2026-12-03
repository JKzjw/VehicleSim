import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Materials"
PROJECT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)
)
REPORT_PATH = os.path.join(
    PROJECT_DIR, "Saved", "Materials", "MasterMaterials.json"
)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def create_material(name, translucent=False, unlit=False):
    asset_path = f"{BASE_PATH}/{name}"
    if editor_asset.does_asset_exist(asset_path):
        editor_asset.delete_asset(asset_path)
    material = asset_tools.create_asset(
        name,
        BASE_PATH,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )
    if material is None:
        raise RuntimeError(f"Unable to create {asset_path}")
    material.set_editor_property(
        "material_domain", unreal.MaterialDomain.MD_SURFACE
    )
    material.set_editor_property(
        "blend_mode",
        unreal.BlendMode.BLEND_TRANSLUCENT
        if translucent
        else unreal.BlendMode.BLEND_OPAQUE,
    )
    material.set_editor_property(
        "shading_model",
        unreal.MaterialShadingModel.MSM_UNLIT
        if unlit
        else unreal.MaterialShadingModel.MSM_DEFAULT_LIT,
    )
    material.set_editor_property("two_sided", translucent)
    return material


def vector_parameter(material, name, value, x, y):
    node = material_library.create_material_expression(
        material, unreal.MaterialExpressionVectorParameter, x, y
    )
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", unreal.LinearColor(*value))
    return node


def scalar_parameter(material, name, value, x, y):
    node = material_library.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, x, y
    )
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", value)
    return node


def texture_parameter(material, name, sampler_type, x, y):
    node = material_library.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, x, y
    )
    node.set_editor_property("parameter_name", name)
    if hasattr(unreal, "MaterialSamplerType"):
        node.set_editor_property("sampler_type", sampler_type)
    default_texture_path = (
        "/Engine/EngineMaterials/DefaultNormal.DefaultNormal"
        if sampler_type == unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
        else "/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture"
    )
    node.set_editor_property(
        "texture", editor_asset.load_asset(default_texture_path)
    )
    return node


def multiply(material, left, right, x, y, left_output="", right_output=""):
    node = material_library.create_material_expression(
        material, unreal.MaterialExpressionMultiply, x, y
    )
    material_library.connect_material_expressions(
        left, left_output, node, "A"
    )
    material_library.connect_material_expressions(
        right, right_output, node, "B"
    )
    return node


def mask(material, texture_node, r=False, g=False, b=False):
    node = material_library.create_material_expression(
        material, unreal.MaterialExpressionComponentMask, -60, 0
    )
    node.set_editor_property("r", r)
    node.set_editor_property("g", g)
    node.set_editor_property("b", b)
    node.set_editor_property("a", False)
    material_library.connect_material_expressions(
        texture_node, "RGB", node, ""
    )
    return node


def add_lit_texture_inputs(material, roughness_default, metallic_default):
    base_texture = texture_parameter(
        material,
        "BaseColorTexture",
        unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
        -650,
        100,
    )
    base_tint = vector_parameter(
        material, "BaseColorTint", (1.0, 1.0, 1.0, 1.0), -650, -60
    )
    base_mul = multiply(
        material, base_texture, base_tint, -350, 40, "RGB", ""
    )
    material_library.connect_material_property(
        base_mul, "", unreal.MaterialProperty.MP_BASE_COLOR
    )

    normal_texture = texture_parameter(
        material,
        "NormalTexture",
        unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL,
        -650,
        300,
    )
    material_library.connect_material_property(
        normal_texture, "RGB", unreal.MaterialProperty.MP_NORMAL
    )

    orm_texture = texture_parameter(
        material,
        "ORMTexture",
        unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
        -650,
        500,
    )
    rough_mask = mask(material, orm_texture, g=True)
    rough_scale = scalar_parameter(
        material, "RoughnessScale", roughness_default, -350, 500
    )
    rough_mul = multiply(
        material, rough_mask, rough_scale, -120, 500
    )
    material_library.connect_material_property(
        rough_mul, "", unreal.MaterialProperty.MP_ROUGHNESS
    )
    metal_mask = mask(material, orm_texture, b=True)
    metal_scale = scalar_parameter(
        material, "MetallicScale", metallic_default, -350, 650
    )
    metal_mul = multiply(
        material, metal_mask, metal_scale, -120, 650
    )
    material_library.connect_material_property(
        metal_mul, "", unreal.MaterialProperty.MP_METALLIC
    )
    ao_mask = mask(material, orm_texture, r=True)
    material_library.connect_material_property(
        ao_mask, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION
    )


def add_glass_inputs(material):
    base_texture = texture_parameter(
        material,
        "BaseColorTexture",
        unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
        -650,
        100,
    )
    base_tint = vector_parameter(
        material, "BaseColorTint", (0.45, 0.65, 0.72, 1.0), -650, -60
    )
    base_mul = multiply(
        material, base_texture, base_tint, -350, 40, "RGB", ""
    )
    material_library.connect_material_property(
        base_mul, "", unreal.MaterialProperty.MP_BASE_COLOR
    )
    normal_texture = texture_parameter(
        material,
        "NormalTexture",
        unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL,
        -650,
        300,
    )
    material_library.connect_material_property(
        normal_texture, "RGB", unreal.MaterialProperty.MP_NORMAL
    )
    roughness = scalar_parameter(
        material, "RoughnessScale", 0.08, -350, 450
    )
    material_library.connect_material_property(
        roughness, "", unreal.MaterialProperty.MP_ROUGHNESS
    )
    opacity = scalar_parameter(
        material, "Opacity", 0.25, -350, 600
    )
    material_library.connect_material_property(
        opacity, "", unreal.MaterialProperty.MP_OPACITY
    )


def add_light_inputs(material):
    color = vector_parameter(
        material,
        "EmissiveColor",
        (1.0, 0.82, 0.55, 1.0),
        -500,
        100,
    )
    strength = scalar_parameter(
        material, "EmissiveStrength", 8.0, -500, 300
    )
    output = multiply(
        material, color, strength, -220, 180, "RGB", ""
    )
    material_library.connect_material_property(
        output, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR
    )


ensure_directory(BASE_PATH)

specs = (
    ("MM_VehiclePaint", False, False, 0.28, 0.35),
    ("MM_VehicleGlass", True, False, 0.08, 0.0),
    ("MM_VehicleMetal", False, False, 0.24, 0.9),
    ("MM_VehicleRubber", False, False, 0.88, 0.0),
    ("MM_VehicleInterior", False, False, 0.62, 0.0),
    ("MM_VehicleLights", False, True, 0.25, 0.0),
)

report = {"materials": []}
for name, translucent, unlit, roughness, metallic in specs:
    material = create_material(name, translucent, unlit)
    if name == "MM_VehicleGlass":
        add_glass_inputs(material)
    elif name == "MM_VehicleLights":
        add_light_inputs(material)
    else:
        add_lit_texture_inputs(material, roughness, metallic)
    material_library.layout_material_expressions(material)
    material_library.recompile_material(material)
    editor_asset.save_loaded_asset(material, only_if_is_dirty=True)
    report["materials"].append(
        {
            "name": name,
            "path": material.get_path_name(),
            "translucent": translucent,
            "unlit": unlit,
            "defaultRoughnessScale": roughness,
            "defaultMetallicScale": metallic,
            "parameters": (
                ["EmissiveColor", "EmissiveStrength"]
                if name == "MM_VehicleLights"
                else (
                    [
                        "BaseColorTexture",
                        "BaseColorTint",
                        "NormalTexture",
                        "RoughnessScale",
                        "Opacity",
                    ]
                    if name == "MM_VehicleGlass"
                    else [
                        "BaseColorTexture",
                        "BaseColorTint",
                        "NormalTexture",
                        "ORMTexture",
                        "RoughnessScale",
                        "MetallicScale",
                    ]
                )
            ),
        }
    )

report["count"] = len(report["materials"])
report["status"] = "PASS" if report["count"] == 6 else "FAIL"
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("VEHICLE_MASTER_MATERIALS_OK=" + REPORT_PATH)
