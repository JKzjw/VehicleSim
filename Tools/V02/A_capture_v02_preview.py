"""Create the formal V02 Impala UE preview level and 1080p captures."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import unreal


PROJECT_DIR = Path(unreal.Paths.project_dir())
LEVEL_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V02_Impala/L_V02_ImpalaPreview"
)
TEMPLATE_LEVEL = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V02"
IMAGE_DIR = PROJECT_DIR / "Docs" / "Images" / "V02"
REPORT_FILE = (
    PROJECT_DIR
    / "Docs"
    / "Reports"
    / "A"
    / "V02_Impala_2026-12-11"
    / "V02_UE_Preview_2026-12-11.json"
)


def look_at(location, target):
    return unreal.MathLibrary.find_look_at_rotation(location, target)


def actor_by_label(label):
    for actor in unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    ).get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def export_capture(world, capture, filename):
    target = unreal.RenderingLibrary.create_render_target2d(
        world,
        1920,
        1080,
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    component = capture.capture_component2d
    component.texture_target = target
    component.set_editor_property(
        "capture_source",
        unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
    )
    component.set_editor_property("capture_every_frame", False)
    component.set_editor_property("post_process_blend_weight", 1.0)
    for _ in range(12):
        component.capture_scene()
        time.sleep(0.2)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    output_path = IMAGE_DIR / filename
    if output_path.exists():
        output_path.unlink()
    unreal.RenderingLibrary.export_render_target(
        world,
        target,
        str(IMAGE_DIR),
        filename,
    )
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError(f"Scene capture did not write {output_path}")
    return {
        "path": str(output_path),
        "bytes": output_path.stat().st_size,
        "sha256": sha256(output_path),
    }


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
    else:
        if not level_subsystem.new_level_from_template(
            LEVEL_PATH,
            TEMPLATE_LEVEL,
        ):
            raise RuntimeError(
                f"Unable to create {LEVEL_PATH} from {TEMPLATE_LEVEL}"
            )

    for actor in list(actor_subsystem.get_all_level_actors()):
        if actor.get_actor_label().startswith("V02_Preview"):
            actor_subsystem.destroy_actor(actor)

    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(
        blueprint
    )
    if generated_class is None:
        raise RuntimeError("BP_Vehicle_V02 generated class is missing")

    spawn = actor_by_label("S03_Spawn_Vehicle_A")
    if spawn is None:
        raise RuntimeError("S03_Spawn_Vehicle_A is missing")
    spawn_transform = spawn.get_actor_transform()
    vehicle_location = spawn_transform.translation + unreal.Vector(
        0.0,
        0.0,
        5.0,
    )
    vehicle = actor_subsystem.spawn_actor_from_class(
        generated_class,
        vehicle_location,
        unreal.Rotator(),
    )
    if vehicle is None:
        raise RuntimeError("Unable to spawn V02 vehicle")
    vehicle.set_actor_label("V02_PreviewVehicle")
    vehicle.refresh_part_bindings()
    controller = vehicle.get_editor_property("vehicle_part_controller")
    if controller is None:
        raise RuntimeError("V02 part controller is missing")

    focus = vehicle_location + unreal.Vector(-90.0, 0.0, 82.0)
    camera_location = vehicle_location + unreal.Vector(
        760.0,
        -650.0,
        340.0,
    )
    capture = actor_subsystem.spawn_actor_from_class(
        unreal.SceneCapture2D,
        camera_location,
        look_at(camera_location, focus),
    )
    capture.set_actor_label("V02_PreviewCapture")
    capture.capture_component2d.set_editor_property("fov_angle", 44.0)

    world = editor_subsystem.get_editor_world()
    closed = export_capture(
        world,
        capture,
        "V02_UE_Preview_Closed_1080p.png",
    )

    movable_parts = (
        unreal.VehiclePartId.DOOR_FL,
        unreal.VehiclePartId.DOOR_FR,
        unreal.VehiclePartId.DOOR_RL,
        unreal.VehiclePartId.DOOR_RR,
        unreal.VehiclePartId.HOOD,
        unreal.VehiclePartId.TRUNK,
        unreal.VehiclePartId.STEERING_WHEEL,
    )
    for part_id in movable_parts:
        controller.set_part_target(part_id, 1.0, True)
    open_capture = export_capture(
        world,
        capture,
        "V02_UE_Preview_PartsOpen_1080p.png",
    )
    controller.reset_all_parts()

    if not level_subsystem.save_current_level():
        raise RuntimeError("Unable to save V02 preview level")

    component_rows = []
    for component in vehicle.get_components_by_class(
        unreal.StaticMeshComponent
    ):
        mesh = component.get_editor_property("static_mesh")
        if mesh and "/V02_Impala/" in mesh.get_path_name():
            component_rows.append(
                {
                    "name": component.get_name(),
                    "mesh": mesh.get_path_name(),
                    "visible": component.is_visible(),
                    "materialSlots": component.get_num_materials(),
                }
            )

    report = {
        "status": (
            "PASS"
            if closed["bytes"] > 0
            and open_capture["bytes"] > 0
            and closed["sha256"] != open_capture["sha256"]
            and len(component_rows) == 12
            else "FAIL"
        ),
        "level": LEVEL_PATH,
        "template": TEMPLATE_LEVEL,
        "width": 1920,
        "height": 1080,
        "vehicleClass": generated_class.get_name(),
        "spawnLocation": [
            float(vehicle_location.x),
            float(vehicle_location.y),
            float(vehicle_location.z),
        ],
        "cameraLocation": [
            float(camera_location.x),
            float(camera_location.y),
            float(camera_location.z),
        ],
        "closedPreview": closed,
        "openPreview": open_capture,
        "partTargetsApplied": len(movable_parts),
        "partsReset": True,
        "components": component_rows,
    }
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V02_UE_PREVIEW={report['status']} report={REPORT_FILE}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("V02 preview capture failed")


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
