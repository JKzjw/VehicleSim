import json
import math
import os
import time

import unreal


TASK_S03 = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\03_场景资产\S03_车辆展厅"
OUTPUT_PATH = os.path.join(TASK_S03, r"05_渲染\S03_Showroom_UE_Check.png")
REPORT_PATH = os.path.join(TASK_S03, r"07_交接资料\UE场景检查渲染.json")
LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
RENDER_DIR = "/Game/VehicleSim/Art/Scenes/S03_Showroom/Render"

editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if level_subsystem is None or actor_subsystem is None:
    raise RuntimeError("Unreal level/editor actor subsystem is unavailable")

if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")
time.sleep(2.0)

unreal.SystemLibrary.execute_console_command(
    None, "r.SceneCapture.CullByDetailMode 0"
)
unreal.SystemLibrary.execute_console_command(
    None, "r.EyeAdaptationQuality 0"
)
unreal.SystemLibrary.execute_console_command(
    None, "r.ScreenPercentage 100"
)

for actor in actor_subsystem.get_all_level_actors():
    if actor.get_actor_label().startswith("S03_Render_"):
        actor_subsystem.destroy_actor(actor)

preview_camera = None
for actor in actor_subsystem.get_all_level_actors():
    if actor.get_actor_label() == "S03_Camera_Preview":
        preview_camera = actor
        break
if preview_camera is None:
    raise RuntimeError("S03_Camera_Preview was not found in the level")

camera_location = preview_camera.get_actor_location()
camera_rotation = preview_camera.get_actor_rotation()
camera_forward = unreal.MathLibrary.get_forward_vector(camera_rotation)
target_direction_raw = unreal.Vector(0.0, 0.0, 112.0) - camera_location
target_length = math.sqrt(
    target_direction_raw.x * target_direction_raw.x
    + target_direction_raw.y * target_direction_raw.y
    + target_direction_raw.z * target_direction_raw.z
)
target_direction = unreal.Vector(
    target_direction_raw.x / target_length,
    target_direction_raw.y / target_length,
    target_direction_raw.z / target_length,
)
forward_dot_target = (
    camera_forward.x * target_direction.x
    + camera_forward.y * target_direction.y
    + camera_forward.z * target_direction.z
)

if not editor_asset.does_directory_exist(RENDER_DIR):
    editor_asset.make_directory(RENDER_DIR)

render_target_path = f"{RENDER_DIR}/RT_S03_Check"
render_target = editor_asset.load_asset(render_target_path)
if render_target is None:
    factory = unreal.TextureRenderTargetFactoryNew()
    render_target = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "RT_S03_Check",
        RENDER_DIR,
        unreal.TextureRenderTarget2D,
        factory,
    )
render_target.set_editor_property("size_x", 1600)
render_target.set_editor_property("size_y", 900)
render_target.set_editor_property(
    "render_target_format",
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
render_target.set_editor_property(
    "clear_color", unreal.LinearColor(0.005, 0.008, 0.015, 1.0)
)

scene_capture = actor_subsystem.spawn_actor_from_class(
    unreal.SceneCapture2D,
    camera_location,
    camera_rotation,
)
scene_capture.set_actor_label("S03_Render_SceneCapture")
scene_capture.set_actor_location(camera_location, False, False)
scene_capture.set_actor_rotation(camera_rotation, False)
capture_component = scene_capture.capture_component2d
component_location = scene_capture.get_actor_location()
component_rotation = scene_capture.get_actor_rotation()
capture_component.set_editor_property("texture_target", render_target)
capture_component.set_editor_property("fov_angle", 58.0)
capture_component.set_editor_property("capture_every_frame", True)
capture_component.set_editor_property("capture_on_movement", False)
capture_component.set_editor_property(
    "capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
)
post_process = capture_component.get_editor_property("post_process_settings")
post_process.set_editor_property(
    "override_auto_exposure_min_brightness", True
)
post_process.set_editor_property("auto_exposure_min_brightness", 1.0)
post_process.set_editor_property(
    "override_auto_exposure_max_brightness", True
)
post_process.set_editor_property("auto_exposure_max_brightness", 1.0)
post_process.set_editor_property("override_auto_exposure_bias", True)
post_process.set_editor_property("auto_exposure_bias", 8.0)
capture_component.set_editor_property(
    "post_process_blend_weight", 1.0
)
capture_component.set_editor_property(
    "post_process_settings", post_process
)
for _ in range(12):
    capture_component.capture_scene()
    time.sleep(1.5)

os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
exported = unreal.RenderingLibrary.export_render_target(
    level_subsystem.get_current_level().get_world(),
    render_target,
    os.path.dirname(OUTPUT_PATH),
    os.path.basename(OUTPUT_PATH),
)
editor_asset.save_loaded_asset(render_target, only_if_is_dirty=True)

report = {
    "status": "PASS" if os.path.exists(OUTPUT_PATH) else "FAIL",
    "levelPath": LEVEL_PATH,
    "cameraActor": "S03_Camera_Preview",
    "cameraLocationCm": [
        round(float(camera_location.x), 3),
        round(float(camera_location.y), 3),
        round(float(camera_location.z), 3),
    ],
    "cameraRotationDegrees": [
        round(float(camera_rotation.roll), 3),
        round(float(camera_rotation.pitch), 3),
        round(float(camera_rotation.yaw), 3),
    ],
    "sceneCaptureLocationCm": [
        round(float(component_location.x), 3),
        round(float(component_location.y), 3),
        round(float(component_location.z), 3),
    ],
    "sceneCaptureRotationDegrees": [
        round(float(component_rotation.roll), 3),
        round(float(component_rotation.pitch), 3),
        round(float(component_rotation.yaw), 3),
    ],
    "cameraForward": [
        round(float(camera_forward.x), 4),
        round(float(camera_forward.y), 4),
        round(float(camera_forward.z), 4),
    ],
    "forwardDotTarget": round(float(forward_dot_target), 4),
    "renderTarget": render_target.get_path_name(),
    "outputPath": OUTPUT_PATH,
    "exported": bool(exported),
    "renderExists": os.path.exists(OUTPUT_PATH),
}
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("S03_UNREAL_RENDER_OK=" + REPORT_PATH)
