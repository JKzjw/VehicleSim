import json
import os
import time

import unreal


TASK_V05 = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V05_跑车"
)
EXPORT_INDEX = os.path.join(
    TASK_V05, r"06_交接资料\Unreal部件导出.json"
)
ASSET_ROOT = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
MESH_PATH = f"{ASSET_ROOT}/Meshes"
LEVEL_PATH = f"{ASSET_ROOT}/L_V05_SportsCarPreview"
RENDER_PATH = os.path.join(
    TASK_V05, r"05_渲染\V05_UE_静态预览_2026-12-03.png"
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V05",
    "preview_report.json",
)

PART_NAMES = (
    "V05_Body",
    "V05_Door_FL",
    "V05_Door_FR",
    "V05_Trunk",
    "V05_SteeringWheel",
    "V05_Wheel_FL",
    "V05_Wheel_FR",
    "V05_Wheel_RL",
    "V05_Wheel_RR",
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
    if label.startswith("V05_") or label == "V05_PreviewFloor":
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
floor.set_actor_label("V05_PreviewFloor")
floor_mesh = editor_asset.load_asset("/Engine/BasicShapes/Plane.Plane")
floor.static_mesh_component.set_static_mesh(floor_mesh)
floor_material = editor_asset.load_asset(
    f"{ASSET_ROOT}/Materials/MI_V05_CSR2_Base"
)
if floor_material:
    floor.static_mesh_component.set_material(0, floor_material)
floor.set_actor_scale3d(unreal.Vector(12.0, 12.0, 1.0))
floor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)

sky_light = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 500.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
sky_light.set_actor_label("V05_PreviewSkyLight")
sky_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sky_light.light_component.set_intensity(1.7)

key_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 800.0),
    unreal.Rotator(-35.0, -30.0, 0.0),
)
key_light.set_actor_label("V05_PreviewKeyLight")
key_light.light_component.set_intensity(34.0)
key_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

fill_location = unreal.Vector(-250.0, -500.0, 260.0)
fill_rotation = unreal.MathLibrary.find_look_at_rotation(
    fill_location, unreal.Vector(0.0, 0.0, 70.0)
)
fill_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    fill_location,
    fill_rotation,
)
fill_light.set_actor_label("V05_PreviewFillLight")
fill_light.light_component.set_intensity(4.0)
fill_light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

camera_location = unreal.Vector(520.0, 490.0, 215.0)
camera_target = unreal.Vector(-20.0, 0.0, 70.0)
camera_rotation = unreal.MathLibrary.find_look_at_rotation(
    camera_location, camera_target
)
camera = actor_subsystem.spawn_actor_from_class(
    unreal.CameraActor, camera_location, camera_rotation
)
camera.set_actor_label("V05_PreviewCamera")
camera.camera_component.set_field_of_view(50.0)

render_target = unreal.RenderingLibrary.create_render_target2d(
    world,
    1600,
    900,
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
capture = actor_subsystem.spawn_actor_from_class(
    unreal.SceneCapture2D, camera_location, camera_rotation
)
capture.set_actor_label("V05_PreviewCapture")
capture_component = capture.capture_component2d
capture_component.set_editor_property("fov_angle", 50.0)
capture_component.texture_target = render_target
capture_component.set_editor_property(
    "capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
)
capture_component.set_editor_property("capture_every_frame", False)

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

for _ in range(5):
    capture_component.capture_scene()
    time.sleep(1.0)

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
unreal.log("V05_UNREAL_PREVIEW_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
