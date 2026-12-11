"""Capture V01 Baird closed/open states from the actual UE Blueprint."""

import hashlib
import json
import os
import time
from pathlib import Path

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
SOURCE_LEVEL = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
LEVEL_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan/L_V01_SedanPreview"
RENDER_DIR = Path(
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Baird_Taxicab\05_UE预览"
)
REPORT_PATH = RENDER_DIR / "V01_Baird_UE_Preview.json"


def actor_by_label(label):
    for actor in unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    ).get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError(f"Missing actor {label}")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def export_capture(world, capture, filename):
    render_target = unreal.RenderingLibrary.create_render_target2d(
        world,
        1600,
        900,
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    component = capture.capture_component2d
    component.texture_target = render_target
    component.set_editor_property(
        "capture_source",
        unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
    )
    component.set_editor_property("capture_every_frame", False)
    for _ in range(12):
        component.capture_scene()
        time.sleep(0.12)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    output_path = RENDER_DIR / filename
    if output_path.exists():
        output_path.unlink()
    unreal.RenderingLibrary.export_render_target(
        world,
        render_target,
        str(RENDER_DIR),
        filename,
    )
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError(f"Screenshot export failed: {output_path}")
    return output_path


def main():
    level_subsystem = unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem
    )
    actor_subsystem = unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    )
    editor_subsystem = unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem
    )

    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL_PATH):
        if not level_subsystem.load_level(LEVEL_PATH):
            raise RuntimeError(f"Unable to load {LEVEL_PATH}")
    elif not level_subsystem.new_level_from_template(
        LEVEL_PATH,
        SOURCE_LEVEL,
    ):
        raise RuntimeError(f"Unable to create {LEVEL_PATH}")

    for actor in list(actor_subsystem.get_all_level_actors()):
        if actor.get_actor_label().startswith("V01_BairdPreview"):
            actor_subsystem.destroy_actor(actor)

    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError(f"Missing blueprint {BP_PATH}")
    vehicle_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if vehicle_class is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        vehicle_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)

    spawn = actor_by_label("S03_Spawn_Vehicle_A")
    spawn_transform = spawn.get_actor_transform()
    preview_location = (
        spawn_transform.translation + unreal.Vector(0.0, 0.0, 5.0)
    )
    vehicle = actor_subsystem.spawn_actor_from_class(
        vehicle_class,
        preview_location,
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if vehicle is None:
        raise RuntimeError("Unable to spawn V01 Baird.")
    vehicle.set_actor_label("V01_BairdPreviewVehicle")
    vehicle.refresh_part_bindings()
    controller = vehicle.get_editor_property("vehicle_part_controller")

    focus = preview_location + unreal.Vector(-20.0, 0.0, 72.0)
    camera_location = preview_location + unreal.Vector(
        520.0,
        -620.0,
        280.0,
    )
    camera_rotation = unreal.MathLibrary.find_look_at_rotation(
        camera_location,
        focus,
    )
    capture = actor_subsystem.spawn_actor_from_class(
        unreal.SceneCapture2D,
        camera_location,
        camera_rotation,
    )
    capture.set_actor_label("V01_BairdPreviewCapture")
    component = capture.capture_component2d
    component.set_editor_property("fov_angle", 50.0)
    component.set_editor_property("post_process_blend_weight", 1.0)

    world = editor_subsystem.get_editor_world()
    closed_path = export_capture(
        world,
        capture,
        "V01_Baird_UE_Closed.png",
    )

    for part_id in (
        unreal.VehiclePartId.DOOR_FL,
        unreal.VehiclePartId.DOOR_FR,
        unreal.VehiclePartId.DOOR_RL,
        unreal.VehiclePartId.DOOR_RR,
        unreal.VehiclePartId.HOOD,
        unreal.VehiclePartId.TRUNK,
    ):
        controller.set_part_target(part_id, 1.0, True)
    open_path = export_capture(
        world,
        capture,
        "V01_Baird_UE_Open.png",
    )
    controller.reset_all_parts()

    level_subsystem.save_current_level()
    report = {
        "status": "PASS",
        "level": LEVEL_PATH,
        "vehicleClass": vehicle_class.get_name(),
        "closedPreview": str(closed_path),
        "openPreview": str(open_path),
        "closedSha256": sha256(closed_path),
        "openSha256": sha256(open_path),
        "partsApplied": 6,
    }
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(f"V01_BAIRD_PREVIEW_OK={REPORT_PATH}")


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
