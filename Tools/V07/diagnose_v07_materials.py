import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon"
MESH_PATH = f"{BASE_PATH}/Meshes"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"
DIAGNOSTIC_PATH = f"{BASE_PATH}/Diagnostics"
LEVEL_PATH = f"{BASE_PATH}/L_V07_WagonPreview"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "material_diagnostic.json",
)
IMAGE_DIR = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "material_diagnostics",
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
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def ensure_asset_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def capture(name):
    render_target = unreal.RenderingLibrary.create_render_target2d(
        editor_subsystem.get_editor_world(),
        1600,
        900,
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    actors = {
        actor.get_actor_label(): actor
        for actor in actor_subsystem.get_all_level_actors()
    }
    capture_actor = actors.get("V07_PreviewCapture")
    if not isinstance(capture_actor, unreal.SceneCapture2D):
        raise RuntimeError("V07_PreviewCapture is missing")
    capture_component = capture_actor.capture_component2d
    capture_component.set_editor_property("capture_every_frame", False)
    capture_component.set_editor_property(
        "capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
    )
    capture_component.texture_target = render_target
    capture_component.capture_scene()
    unreal.RenderingLibrary.export_render_target(
        editor_subsystem.get_editor_world(),
        render_target,
        IMAGE_DIR,
        f"{name}.png",
    )
    return os.path.join(IMAGE_DIR, f"{name}.png")


def set_all_slots(material):
    for label in PART_NAMES:
        actor = actors_by_label[label]
        component = actor.static_mesh_component
        for index in range(component.get_num_materials()):
            component.set_material(index, material)


def set_reverse_culling(enabled):
    for label in PART_NAMES:
        component = actors_by_label[label].static_mesh_component
        component.set_editor_property("reverse_culling", enabled)


def material_summary(material):
    if material is None:
        return None
    item = {
        "name": material.get_name(),
        "path": material.get_path_name(),
        "class": material.get_class().get_name(),
    }
    for property_name in (
        "blend_mode",
        "shading_model",
        "two_sided",
        "opacity_mask_clip_value",
    ):
        try:
            item[property_name] = str(material.get_editor_property(property_name))
        except Exception as error:
            item[property_name] = f"UNAVAILABLE: {error}"
    return item


if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors_by_label = {
    actor.get_actor_label(): actor
    for actor in actor_subsystem.get_all_level_actors()
}
missing_parts = [label for label in PART_NAMES if label not in actors_by_label]
if missing_parts:
    raise RuntimeError(f"Missing preview actors: {missing_parts}")

os.makedirs(IMAGE_DIR, exist_ok=True)
ensure_asset_directory(DIAGNOSTIC_PATH)

basic_material = editor_asset.load_asset(
    "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
)
source_material = editor_asset.load_asset(
    f"{BASE_PATH}/Materials/MI_V07_CarPaint_2.MI_V07_CarPaint_2"
)
master_material = editor_asset.load_asset(
    f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"
)
if not basic_material or not source_material or not master_material:
    raise RuntimeError("Basic, source or master diagnostic material is missing")

diagnostic_name = "M_V07_DiagnosticRed"
diagnostic_material_path = f"{DIAGNOSTIC_PATH}/{diagnostic_name}"
if editor_asset.does_asset_exist(diagnostic_material_path):
    editor_asset.delete_asset(diagnostic_material_path)
diagnostic_material = asset_tools.create_asset(
    diagnostic_name,
    DIAGNOSTIC_PATH,
    unreal.Material,
    unreal.MaterialFactoryNew(),
)
diagnostic_material.set_editor_property(
    "material_domain", unreal.MaterialDomain.MD_SURFACE
)
diagnostic_material.set_editor_property(
    "blend_mode", unreal.BlendMode.BLEND_OPAQUE
)
diagnostic_material.set_editor_property(
    "shading_model", unreal.MaterialShadingModel.MSM_UNLIT
)
diagnostic_material.set_editor_property("two_sided", True)
red = material_library.create_material_expression(
    diagnostic_material,
    unreal.MaterialExpressionVectorParameter,
    -350,
    0,
)
red.set_editor_property("parameter_name", "Color")
red.set_editor_property(
    "default_value", unreal.LinearColor(1.0, 0.02, 0.01, 1.0)
)
material_library.connect_material_property(
    red, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR
)
diagnostic_errors = list(
    material_library.recompile_material(diagnostic_material)
)
editor_asset.save_loaded_asset(
    diagnostic_material, only_if_is_dirty=True
)

lit_red_name = "M_V07_DiagnosticLitRed"
lit_red_path = f"{DIAGNOSTIC_PATH}/{lit_red_name}"
if editor_asset.does_asset_exist(lit_red_path):
    editor_asset.delete_asset(lit_red_path)
lit_red_material = asset_tools.create_asset(
    lit_red_name,
    DIAGNOSTIC_PATH,
    unreal.Material,
    unreal.MaterialFactoryNew(),
)
lit_red_material.set_editor_property(
    "material_domain", unreal.MaterialDomain.MD_SURFACE
)
lit_red_material.set_editor_property(
    "blend_mode", unreal.BlendMode.BLEND_OPAQUE
)
lit_red_material.set_editor_property(
    "shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT
)
lit_red = material_library.create_material_expression(
    lit_red_material,
    unreal.MaterialExpressionVectorParameter,
    -350,
    0,
)
lit_red.set_editor_property("parameter_name", "BaseColor")
lit_red.set_editor_property(
    "default_value", unreal.LinearColor(1.0, 0.02, 0.01, 1.0)
)
material_library.connect_material_property(
    lit_red, "", unreal.MaterialProperty.MP_BASE_COLOR
)
lit_red_roughness = material_library.create_material_expression(
    lit_red_material,
    unreal.MaterialExpressionScalarParameter,
    -350,
    250,
)
lit_red_roughness.set_editor_property("parameter_name", "Roughness")
lit_red_roughness.set_editor_property("default_value", 0.8)
material_library.connect_material_property(
    lit_red_roughness, "", unreal.MaterialProperty.MP_ROUGHNESS
)
lit_red_errors = list(
    material_library.recompile_material(lit_red_material)
)
editor_asset.save_loaded_asset(
    lit_red_material, only_if_is_dirty=True
)

master_errors = {}
for name in (
    "MM_VehiclePaint",
    "MM_VehicleGlass",
    "MM_VehicleMetal",
    "MM_VehicleRubber",
    "MM_VehicleInterior",
    "MM_VehicleLights",
):
    material = editor_asset.load_asset(f"{MASTER_PATH}/{name}.{name}")
    master_errors[name] = (
        list(material_library.recompile_material(material))
        if material
        else ["Missing material"]
    )

actor_state = {}
for label in PART_NAMES:
    actor = actors_by_label[label]
    component = actor.static_mesh_component
    mesh = component.static_mesh
    mesh_bounds = mesh.get_bounding_box()
    actor_state[label] = {
        "location": [
            actor.get_actor_location().x,
            actor.get_actor_location().y,
            actor.get_actor_location().z,
        ],
        "scale": [
            actor.get_actor_scale3d().x,
            actor.get_actor_scale3d().y,
            actor.get_actor_scale3d().z,
        ],
        "meshBoundsMin": [
            mesh_bounds.min.x,
            mesh_bounds.min.y,
            mesh_bounds.min.z,
        ],
        "meshBoundsMax": [
            mesh_bounds.max.x,
            mesh_bounds.max.y,
            mesh_bounds.max.z,
        ],
        "materials": [
            material_summary(component.get_material(index))
            for index in range(component.get_num_materials())
        ],
        "visible": component.is_visible(),
    }

captured = {}
set_reverse_culling(True)
set_all_slots(basic_material)
captured["basic"] = capture("01_basic")

set_all_slots(diagnostic_material)
captured["diagnostic"] = capture("02_diagnostic_unlit_red")

set_all_slots(lit_red_material)
captured["litRedReverseTrue"] = capture("03_lit_red_reverse_true")

set_reverse_culling(False)
captured["litRedReverseFalse"] = capture("04_lit_red_reverse_false")

set_all_slots(basic_material)
captured["basicReverseFalse"] = capture("05_basic_reverse_false")

set_reverse_culling(True)
set_all_slots(source_material)
captured["sourcePaint"] = capture("06_source_paint")

set_all_slots(master_material)
captured["masterPaint"] = capture("07_master_paint")

set_reverse_culling(False)
set_all_slots(source_material)
captured["sourcePaintReverseFalse"] = capture(
    "08_source_paint_reverse_false"
)

set_all_slots(master_material)
captured["masterPaintReverseFalse"] = capture(
    "09_master_paint_reverse_false"
)

master_texture_parameters = {}
for parameter in ("BaseColorTexture", "NormalTexture", "ORMTexture"):
    texture = material_library.get_material_default_texture_parameter_value(
        master_material, parameter
    )
    master_texture_parameters[parameter] = (
        {
            "name": texture.get_name(),
            "path": texture.get_path_name(),
        }
        if texture
        else None
    )

source_parameters = {}
for parameter in ("BaseColorTexture", "NormalTexture", "ORMTexture"):
    texture = material_library.get_material_instance_texture_parameter_value(
        source_material, parameter
    )
    source_parameters[parameter] = (
        {
            "name": texture.get_name(),
            "path": texture.get_path_name(),
        }
        if texture
        else None
    )

report = {
    "status": "PASS" if all(os.path.isfile(path) for path in captured.values()) else "FAIL",
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "level": LEVEL_PATH,
    "diagnosticMaterial": material_summary(diagnostic_material),
    "diagnosticCompileErrors": diagnostic_errors,
    "litRedMaterial": material_summary(lit_red_material),
    "litRedCompileErrors": lit_red_errors,
    "masterCompileErrors": master_errors,
    "masterTextureParameters": master_texture_parameters,
    "sourceTextureParameters": source_parameters,
    "actors": actor_state,
    "captures": captured,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("V07_MATERIAL_DIAGNOSTIC_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
