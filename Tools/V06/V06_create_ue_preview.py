"""Build a static UE preview level for the V06 MPV."""

import json
import os
import time

import unreal


TASK_V06 = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV"
)
EXPORT_INDEX = os.path.join(
    TASK_V06, r"06_交接资料\Unreal部件导出.json"
)
ASSET_ROOT = "/Game/VehicleSim/Art/Vehicles/V06_MPV"
MESH_PATH = f"{ASSET_ROOT}/Meshes"
LEVEL_PATH = f"{ASSET_ROOT}/L_V06_MPVPreview"
RENDER_PATH = os.path.join(
    TASK_V06, r"05_渲染\V06_UE_静态预览_2026-12-03.png"
)
REPORT_PATH = os.path.join(
    TASK_V06, r"06_交接资料\UE静态预览.json"
)
MATERIAL_REPORT = os.path.join(
    TASK_V06, r"06_交接资料\UE材质分配.json"
)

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

editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

editor_asset.make_directory(ASSET_ROOT)
if editor_asset.does_asset_exist(LEVEL_PATH):
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")
else:
    if not level_subsystem.new_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to create {LEVEL_PATH}")
world = editor_subsystem.get_editor_world()

for actor in list(actor_subsystem.get_all_level_actors()):
    label = actor.get_actor_label()
    if label.startswith("V06_") or label == "V06_PreviewFloor":
        actor_subsystem.destroy_actor(actor)

with open(EXPORT_INDEX, "r", encoding="utf-8") as handle:
    export_index = json.load(handle)

spawned = []
for part_name in PART_NAMES:
    part = export_index["parts"][part_name]
    location = unreal.Vector(*part["unrealActorLocationCm"])
    actor = actor_subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor,
        location,
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    actor.set_actor_label(part_name)
    component = actor.static_mesh_component
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    if not mesh:
        raise RuntimeError(f"Missing SM_{part_name}")
    component.set_static_mesh(mesh)
    component.set_mobility(unreal.ComponentMobility.MOVABLE)
    component.set_world_scale3d(unreal.Vector(1.0, 1.0, 1.0))
    component.set_editor_property("reverse_culling", False)
    for index in range(component.get_num_materials()):
        component.set_material(index, mesh.get_material(index))
    spawned.append(actor.get_actor_label())

floor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(-150.0, 0.0, -2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
floor.set_actor_label("V06_PreviewFloor")
floor_mesh = editor_asset.load_asset("/Engine/BasicShapes/Plane.Plane")
floor.static_mesh_component.set_static_mesh(floor_mesh)
with open(MATERIAL_REPORT, "r", encoding="utf-8") as handle:
    material_report = json.load(handle)
floor_material = editor_asset.load_asset(
    "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
)
for name, item in material_report["materials"].items():
    if "carpet_006" in name.lower():
        candidate = editor_asset.load_asset(item["instance"].split(".", 1)[0])
        if candidate:
            floor_material = candidate
            break
floor.static_mesh_component.set_material(0, floor_material)
floor.set_actor_scale3d(unreal.Vector(12.0, 12.0, 1.0))
floor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

sky_light = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 500.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
sky_light.set_actor_label("V06_PreviewSkyLight")
sky_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sky_light.light_component.set_intensity(2.0)

key_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 800.0),
    unreal.Rotator(-35.0, -30.0, 0.0),
)
key_light.set_actor_label("V06_PreviewKeyLight")
key_light.light_component.set_intensity(26.0)
key_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

fill_location = unreal.Vector(-300.0, -600.0, 320.0)
fill_rotation = unreal.MathLibrary.find_look_at_rotation(
    fill_location, unreal.Vector(0.0, 0.0, 90.0)
)
fill_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    fill_location,
    fill_rotation,
)
fill_light.set_actor_label("V06_PreviewFillLight")
fill_light.light_component.set_intensity(6.0)
fill_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

front_fill = actor_subsystem.spawn_actor_from_class(
    unreal.PointLight,
    unreal.Vector(620.0, 560.0, 380.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
front_fill.set_actor_label("V06_PreviewFrontFill")
front_fill.light_component.set_intensity(1200.0)
front_fill.light_component.set_attenuation_radius(2200.0)
front_fill.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

camera_location = unreal.Vector(570.0, 610.0, 285.0)
camera_target = unreal.Vector(-20.0, 0.0, 88.0)
camera_rotation = unreal.MathLibrary.find_look_at_rotation(
    camera_location, camera_target
)
camera = actor_subsystem.spawn_actor_from_class(
    unreal.CameraActor, camera_location, camera_rotation
)
camera.set_actor_label("V06_PreviewCamera")
camera.camera_component.set_field_of_view(52.0)

render_target = unreal.RenderingLibrary.create_render_target2d(
    world,
    1600,
    900,
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
capture = actor_subsystem.spawn_actor_from_class(
    unreal.SceneCapture2D, camera_location, camera_rotation
)
capture.set_actor_label("V06_PreviewCapture")
capture_component = capture.capture_component2d
capture_component.set_editor_property("fov_angle", 52.0)
capture_component.texture_target = render_target
capture_component.set_editor_property(
    "capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
)
capture_component.set_editor_property("capture_every_frame", False)
settings = capture_component.get_editor_property("post_process_settings")
settings.set_editor_property("override_auto_exposure_min_brightness", True)
settings.set_editor_property("auto_exposure_min_brightness", 1.0)
settings.set_editor_property("override_auto_exposure_max_brightness", True)
settings.set_editor_property("auto_exposure_max_brightness", 1.0)
settings.set_editor_property("override_auto_exposure_bias", True)
settings.set_editor_property("auto_exposure_bias", -2.5)
capture_component.set_editor_property("post_process_blend_weight", 1.0)
capture_component.set_editor_property("post_process_settings", settings)

for master_name in (
    "MM_VehiclePaint",
    "MM_VehicleGlass",
    "MM_VehicleMetal",
    "MM_VehicleRubber",
    "MM_VehicleInterior",
    "MM_VehicleLights",
):
    master = editor_asset.load_asset(
        f"/Game/VehicleSim/Art/Materials/{master_name}"
    )
    if master:
        unreal.MaterialEditingLibrary.recompile_material(master)

for _ in range(12):
    capture_component.capture_scene()
    time.sleep(1.0)

os.makedirs(os.path.dirname(RENDER_PATH), exist_ok=True)
render_exported = unreal.RenderingLibrary.export_render_target(
    world,
    render_target,
    os.path.dirname(RENDER_PATH),
    os.path.basename(RENDER_PATH),
)
level_subsystem.save_current_level()

report = {
    "status": "PASS" if os.path.isfile(RENDER_PATH) else "PARTIAL",
    "level": LEVEL_PATH,
    "spawnedParts": spawned,
    "renderPath": RENDER_PATH,
    "renderExported": render_exported,
    "cameraLocationCm": [
        camera_location.x,
        camera_location.y,
        camera_location.z,
    ],
    "cameraRotation": [
        camera_rotation.pitch,
        camera_rotation.yaw,
        camera_rotation.roll,
    ],
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V06_UNREAL_PREVIEW_OK=" + REPORT_PATH)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
