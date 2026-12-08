import json
import time
from pathlib import Path

import unreal


TASK_ROOT = Path(
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
)
ASSET_ROOT = "/Game/VehicleSim/Art/Vehicles/V08_CompactCar"
LEVEL_PATH = f"{ASSET_ROOT}/L_V08_CompactCarPreview"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V08"
RENDER_PATH = (
    TASK_ROOT
    / "02_车辆资产"
    / "V08_紧凑车"
    / "05_渲染"
    / "V08_UE_静态预览_2026-12-08.png"
)
REPORT = (
    TASK_ROOT
    / "02_车辆资产"
    / "V08_紧凑车"
    / "06_交接资料"
    / "V08_UE预览检查.json"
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
    if label.startswith("V08_"):
        actor_subsystem.destroy_actor(actor)

blueprint = editor_asset.load_asset(BLUEPRINT_PATH)
generated_class = unreal.BlueprintEditorLibrary.generated_class(
    blueprint
)
vehicle = actor_subsystem.spawn_actor_from_class(
    generated_class,
    unreal.Vector(0.0, 0.0, 2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
vehicle.set_actor_label("V08_VehiclePreview")
for component in vehicle.get_components_by_class(
    unreal.StaticMeshComponent
):
    mesh = component.get_editor_property("static_mesh")
    component.set_editor_property("reverse_culling", False)
    if mesh:
        for index in range(component.get_num_materials()):
            component.set_material(index, mesh.get_material(index))

floor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(0.0, 0.0, -2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
floor.set_actor_label("V08_PreviewFloor")
floor_mesh = editor_asset.load_asset(
    "/Engine/BasicShapes/Plane.Plane"
)
floor.static_mesh_component.set_static_mesh(floor_mesh)
floor.set_actor_scale3d(unreal.Vector(14.0, 14.0, 1.0))
floor.static_mesh_component.set_mobility(
    unreal.ComponentMobility.STATIC
)

sky_light = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 500.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
sky_light.set_actor_label("V08_PreviewSkyLight")
sky_light.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)
sky_light.light_component.set_intensity(1.5)

key_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 800.0),
    unreal.Rotator(-35.0, -30.0, 0.0),
)
key_light.set_actor_label("V08_PreviewKeyLight")
key_light.light_component.set_intensity(16.0)
key_light.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)

camera_location = unreal.Vector(700.0, 650.0, 310.0)
camera_target = unreal.Vector(-30.0, 0.0, 75.0)
camera_rotation = unreal.MathLibrary.find_look_at_rotation(
    camera_location,
    camera_target,
)
camera = actor_subsystem.spawn_actor_from_class(
    unreal.CameraActor,
    camera_location,
    camera_rotation,
)
camera.set_actor_label("V08_PreviewCamera")
camera.camera_component.set_field_of_view(46.0)

fill_light = actor_subsystem.spawn_actor_from_class(
    unreal.PointLight,
    unreal.Vector(450.0, 500.0, 350.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
fill_light.set_actor_label("V08_PreviewFillLight")
fill_light.point_light_component.set_intensity(1800.0)
fill_light.point_light_component.set_attenuation_radius(1800.0)
fill_light.point_light_component.set_light_color(
    unreal.LinearColor(1.0, 0.94, 0.86, 1.0)
)

render_target = unreal.RenderingLibrary.create_render_target2d(
    world,
    1600,
    900,
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
capture = actor_subsystem.spawn_actor_from_class(
    unreal.SceneCapture2D,
    camera_location,
    camera_rotation,
)
capture.set_actor_label("V08_PreviewCapture")
capture_component = capture.capture_component2d
capture_component.set_editor_property("fov_angle", 46.0)
capture_component.texture_target = render_target
capture_component.set_editor_property(
    "capture_source",
    unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
)
try:
    capture_component.set_editor_property(
        "capture_every_frame",
        False,
    )
except Exception:
    pass

RENDER_PATH.parent.mkdir(parents=True, exist_ok=True)
for _ in range(4):
    capture_component.capture_scene()
    time.sleep(2.0)
exported = unreal.RenderingLibrary.export_render_target(
    world,
    render_target,
    str(RENDER_PATH.parent),
    RENDER_PATH.name,
)
if not level_subsystem.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")

components = []
for component in vehicle.get_components_by_class(
    unreal.StaticMeshComponent
):
    mesh = component.get_editor_property("static_mesh")
    components.append(
        {
            "name": component.get_name(),
            "mesh": mesh.get_path_name() if mesh else None,
            "visible": component.is_visible(),
        }
    )

result = {
    "status": (
        "PASS"
        if RENDER_PATH.exists()
        and len(
            [
                item
                for item in components
                if item["mesh"]
                and "V08_CompactCar" in item["mesh"]
            ]
        )
        >= 12
        else "FAIL"
    ),
    "level": LEVEL_PATH,
    "blueprint": BLUEPRINT_PATH,
    "renderPath": str(RENDER_PATH),
    "renderExported": exported,
    "components": components,
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V08_UNREAL_PREVIEW={REPORT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
