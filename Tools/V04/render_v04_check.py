import json
import os
import time

import unreal


LEVEL_PATH = "/Game/VehicleSim/Tests/V04/L_V04_ImportCheck"
MESH_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup/Meshes"
SOURCE_REPORT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\02_车辆资产\V04_皮卡\06_交接资料\Unreal部件导出.json"
RENDER_PATH = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\02_车辆资产\V04_皮卡\05_渲染\V04_UE_检查渲染.png"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "unreal_render_report.json",
)
PART_NAMES = (
    "V04_Body",
    "V04_Door_FL",
    "V04_Door_FR",
    "V04_Door_RL",
    "V04_Door_RR",
    "V04_Hood",
    "V04_Trunk",
    "V04_Wheel_FL",
    "V04_Wheel_FR",
    "V04_Wheel_RL",
    "V04_Wheel_RR",
    "V04_SteeringWheel",
)

editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if level_subsystem is None or actor_subsystem is None:
    raise RuntimeError("Editor level/actor subsystems unavailable")

if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")
time.sleep(3.0)

for actor in actor_subsystem.get_all_level_actors():
    if (
        actor.get_actor_label().startswith("V04_Render_")
        or actor.get_actor_label().startswith("V04_ImportCheck_")
    ):
        actor_subsystem.destroy_actor(actor)

world = level_subsystem.get_current_level().get_world()
render_dir = "/Game/VehicleSim/Tests/V04/Render"
if not editor_asset.does_directory_exist(render_dir):
    editor_asset.make_directory(render_dir)

with open(SOURCE_REPORT, "r", encoding="utf-8") as handle:
    source_report = json.load(handle)

vehicle_actors = {}
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    location_cm = source_report["parts"][part_name]["unrealActorLocationCm"]
    actor = actor_subsystem.spawn_actor_from_object(
        mesh,
        unreal.Vector(
            float(location_cm[0]),
            float(location_cm[1]),
            float(location_cm[2]),
        ),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    actor.modify()
    actor.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    actor.set_actor_transform(
        unreal.Transform(
            location=unreal.Vector(
                float(location_cm[0]),
                float(location_cm[1]),
                float(location_cm[2]),
            ),
            rotation=unreal.Rotator(0.0, 0.0, 0.0),
            scale=unreal.Vector(1.0, 1.0, 1.0),
        ),
        False,
        True,
    )
    actor.set_actor_label(f"V04_RenderCheck_{part_name}")
    vehicle_actors[part_name] = actor

camera_location = unreal.Vector(620.0, -620.0, 260.0)
look_target = unreal.Vector(-190.0, 0.0, 105.0)
camera_rotation = unreal.MathLibrary.find_look_at_rotation(
    camera_location, look_target
)

camera = actor_subsystem.spawn_actor_from_class(
    unreal.CameraActor, camera_location, camera_rotation
)
camera.set_actor_label("V04_Render_Camera")
camera.camera_component.set_editor_property("field_of_view", 38.0)

sun = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 600.0),
    unreal.Rotator(-42.0, -25.0, 25.0),
)
sun.set_actor_label("V04_Render_Sun")
sun.light_component.set_editor_property("intensity", 35.0)

sky = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 300.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
sky.set_actor_label("V04_Render_SkyLight")
sky.light_component.set_editor_property("intensity", 6.0)
sky.light_component.set_editor_property("real_time_capture", True)

floor_mesh = editor_asset.load_asset("/Engine/BasicShapes/Plane")
if floor_mesh:
    floor = actor_subsystem.spawn_actor_from_object(
        floor_mesh,
        unreal.Vector(-200.0, 0.0, -1.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    floor.set_actor_label("V04_Render_Floor")
    floor.set_actor_scale3d(unreal.Vector(20.0, 20.0, 1.0))

post = actor_subsystem.spawn_actor_from_class(
    unreal.PostProcessVolume,
    unreal.Vector(0.0, 0.0, 0.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
post.set_actor_label("V04_Render_PostProcess")
post.set_editor_property("unbound", True)
settings = post.get_editor_property("settings")
settings.set_editor_property("override_auto_exposure_min_brightness", True)
settings.set_editor_property("auto_exposure_min_brightness", 1.0)
settings.set_editor_property("override_auto_exposure_max_brightness", True)
settings.set_editor_property("auto_exposure_max_brightness", 1.0)
settings.set_editor_property("override_auto_exposure_bias", True)
settings.set_editor_property("auto_exposure_bias", 8.0)
post.set_editor_property("settings", settings)

render_target_path = f"{render_dir}/RT_V04_Check"
render_target = editor_asset.load_asset(render_target_path)
if render_target is None:
    factory = unreal.TextureRenderTargetFactoryNew()
    render_target = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "RT_V04_Check",
        render_dir,
        unreal.TextureRenderTarget2D,
        factory,
    )
render_target.set_editor_property("size_x", 1600)
render_target.set_editor_property("size_y", 900)
render_target.set_editor_property(
    "render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8
)
render_target.set_editor_property("clear_color", unreal.LinearColor(0.03, 0.03, 0.03, 1.0))

scene_capture = actor_subsystem.spawn_actor_from_class(
    unreal.SceneCapture2D, camera_location, camera_rotation
)
scene_capture.set_actor_label("V04_Render_SceneCapture")
capture_component = scene_capture.capture_component2d
capture_component.set_editor_property("texture_target", render_target)
capture_component.set_editor_property("fov_angle", 38.0)
capture_component.set_editor_property("capture_every_frame", False)
capture_component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
capture_component.capture_scene()
time.sleep(3.0)

os.makedirs(os.path.dirname(RENDER_PATH), exist_ok=True)
exported = unreal.RenderingLibrary.export_render_target(
    world,
    render_target,
    os.path.dirname(RENDER_PATH),
    os.path.basename(RENDER_PATH),
)
editor_asset.save_loaded_asset(render_target, only_if_is_dirty=True)
level_subsystem.save_current_level()

report = {
    "levelPath": LEVEL_PATH,
    "cameraLocation": [620.0, -620.0, 260.0],
    "lookTarget": [-190.0, 0.0, 105.0],
    "renderTarget": render_target.get_path_name(),
    "renderPath": RENDER_PATH,
    "exported": bool(exported),
    "renderExists": os.path.exists(RENDER_PATH),
    "levelActors": [],
}
for part_name, actor in vehicle_actors.items():
    origin, extent = actor.get_actor_bounds(False)
    report["levelActors"].append(
        {
            "label": actor.get_actor_label(),
            "actorTransformLocation": [
                round(float(actor.get_actor_location().x), 3),
                round(float(actor.get_actor_location().y), 3),
                round(float(actor.get_actor_location().z), 3),
            ],
            "location": [
                round(float(origin.x), 3),
                round(float(origin.y), 3),
                round(float(origin.z), 3),
            ],
            "extent": [
                round(float(extent.x), 3),
                round(float(extent.y), 3),
                round(float(extent.z), 3),
            ],
        }
    )
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_UNREAL_RENDER_OK=" + REPORT_PATH)
