import json
import os
import time

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon/L_V07_WagonPreview"
TASK_V07 = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V07_旅行车"
)
RENDER_DIR = os.path.join(TASK_V07, "05_渲染", "方向盘占位检查")
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "steering_check.json",
)

level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors = {
    actor.get_actor_label(): actor
    for actor in actor_subsystem.get_all_level_actors()
}
steering = actors.get("V07_SteeringWheel")
capture_actor = actors.get("V07_PreviewCapture")
key_light = actors.get("V07_PreviewKeyLight")
if not isinstance(steering, unreal.StaticMeshActor):
    raise RuntimeError("V07_SteeringWheel actor is missing")
if not isinstance(capture_actor, unreal.SceneCapture2D):
    raise RuntimeError("V07_PreviewCapture actor is missing")

for label, actor in actors.items():
    if label.startswith("V07_") and label not in {
        "V07_SteeringWheel",
        "V07_PreviewCapture",
        "V07_PreviewKeyLight",
        "V07_PreviewSkyLight",
    }:
        try:
            actor.set_actor_hidden_in_game(True)
        except Exception:
            pass

if isinstance(key_light, unreal.DirectionalLight):
    key_light.light_component.set_intensity(80.0)

steering_component = steering.static_mesh_component
steering_component.set_editor_property("reverse_culling", False)
original_materials = []
for index in range(steering_component.get_num_materials()):
    original_materials.append(steering_component.get_material(index))

target = steering.get_actor_location()
camera_location = target + unreal.Vector(12.0, -105.0, 18.0)
camera_rotation = unreal.MathLibrary.find_look_at_rotation(
    camera_location, target
)
capture_actor.set_actor_location(camera_location, False, False)
capture_actor.set_actor_rotation(camera_rotation, False)
component = capture_actor.capture_component2d
component.set_editor_property("fov_angle", 42.0)
component.set_editor_property("capture_every_frame", False)
component.set_editor_property(
    "capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
)

os.makedirs(RENDER_DIR, exist_ok=True)


def render(name):
    target_texture = unreal.RenderingLibrary.create_render_target2d(
        editor_subsystem.get_editor_world(),
        1200,
        900,
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    component.texture_target = target_texture
    for _ in range(3):
        component.capture_scene()
        time.sleep(1.0)
    path = os.path.join(RENDER_DIR, name)
    unreal.RenderingLibrary.export_render_target(
        editor_subsystem.get_editor_world(),
        target_texture,
        RENDER_DIR,
        name,
    )
    return path


material_render = render("V07_SteeringWheel_Material_2026-12-01.png")

basic_material = unreal.EditorAssetLibrary.load_asset(
    "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
)
for index in range(steering_component.get_num_materials()):
    steering_component.set_material(index, basic_material)
geometry_render = render("V07_SteeringWheel_Geometry_2026-12-01.png")

for index, material in enumerate(original_materials):
    steering_component.set_material(index, material)

report = {
    "status": "PASS",
    "actor": "V07_SteeringWheel",
    "materialRender": material_render,
    "geometryRender": geometry_render,
    "cameraLocation": [
        camera_location.x,
        camera_location.y,
        camera_location.z,
    ],
    "cameraRotation": [
        camera_rotation.pitch,
        camera_rotation.yaw,
        camera_rotation.roll,
    ],
    "lodCount": unreal.get_editor_subsystem(
        unreal.StaticMeshEditorSubsystem
    ).get_lod_count(steering_component.static_mesh),
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("V07_STEERING_CHECK_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
