import json
import os

import unreal


TASK_V07 = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V07_旅行车"
)
EXPORT_INDEX = os.path.join(
    TASK_V07, r"06_交接资料\Unreal部件导出.json"
)
ASSET_ROOT = "/Game/VehicleSim/Art/Vehicles/V07_Wagon"
MESH_PATH = f"{ASSET_ROOT}/Meshes"
LEVEL_PATH = f"{ASSET_ROOT}/L_V07_WagonPreview"
RENDER_PATH = os.path.join(
    TASK_V07, r"05_渲染\V07_UE_静态预览_2026-12-01.png"
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "preview_report.json",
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

editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
editor_subsystem = unreal.get_editor_subsystem(
    unreal.UnrealEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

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
    if label.startswith("V07_") or label == "V07_PreviewFloor":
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
    spawned.append(actor.get_actor_label())

floor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(-150.0, 0.0, -2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
floor.set_actor_label("V07_PreviewFloor")
floor_mesh = editor_asset.load_asset(
    "/Engine/BasicShapes/Plane.Plane"
)
floor.static_mesh_component.set_static_mesh(floor_mesh)
floor.set_actor_scale3d(unreal.Vector(12.0, 12.0, 1.0))
floor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

sky_light = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 500.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
sky_light.set_actor_label("V07_PreviewSkyLight")
sky_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sky_light.light_component.set_intensity(2.0)

key_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 800.0),
    unreal.Rotator(-35.0, -30.0, 0.0),
)
key_light.set_actor_label("V07_PreviewKeyLight")
key_light.light_component.set_intensity(35.0)
key_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

camera_location = unreal.Vector(800.0, 750.0, 330.0)
camera_target = unreal.Vector(-50.0, 0.0, 80.0)
camera_rotation = unreal.MathLibrary.find_look_at_rotation(
    camera_location, camera_target
)
camera = actor_subsystem.spawn_actor_from_class(
    unreal.CameraActor, camera_location, camera_rotation
)
camera.set_actor_label("V07_PreviewCamera")
camera.camera_component.set_field_of_view(48.0)

render_target = unreal.RenderingLibrary.create_render_target2d(
    world, 1600, 900, unreal.TextureRenderTargetFormat.RTF_RGBA8
)
capture = actor_subsystem.spawn_actor_from_class(
    unreal.SceneCapture2D, camera_location, camera_rotation
)
capture.set_actor_label("V07_PreviewCapture")
capture_component = capture.capture_component2d
capture_component.set_editor_property("fov_angle", 48.0)
capture_component.texture_target = render_target
capture_component.set_editor_property(
    "capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
)
if hasattr(capture_component, "set_editor_property"):
    try:
        capture_component.set_editor_property("capture_every_frame", False)
    except Exception:
        pass
capture_component.capture_scene()

os.makedirs(os.path.dirname(RENDER_PATH), exist_ok=True)
render_exported = unreal.RenderingLibrary.export_render_target(
    world,
    render_target,
    os.path.dirname(RENDER_PATH),
    os.path.basename(RENDER_PATH),
)
if not level_subsystem.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")

report = {
    "status": "PASS" if os.path.isfile(RENDER_PATH) else "PARTIAL",
    "level": LEVEL_PATH,
    "spawnedParts": spawned,
    "renderPath": RENDER_PATH,
    "renderExported": render_exported,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V07_UNREAL_PREVIEW_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
