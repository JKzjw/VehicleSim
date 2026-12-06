"""Create V01 UE preview level and capture reliable closed/open views."""

import hashlib
import json
import os
import time

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
SOURCE_LEVEL = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
)
LEVEL_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V01_Sedan/L_V01_SedanPreview"
)
RENDER_DIR = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\05_UE预览"
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V01",
    "ue_preview.json",
)


def actor_by_label(label):
    for actor in unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    ).get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError(f"Missing actor {label}")


def look_at(location, target):
    return unreal.MathLibrary.find_look_at_rotation(location, target)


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
    capture_component = capture.capture_component2d
    capture_component.texture_target = render_target
    capture_component.set_editor_property(
        "capture_source",
        unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
    )
    capture_component.set_editor_property(
        "capture_every_frame",
        False,
    )
    for _ in range(12):
        capture_component.capture_scene()
        time.sleep(0.15)
    os.makedirs(RENDER_DIR, exist_ok=True)
    output_path = os.path.join(RENDER_DIR, filename)
    if os.path.exists(output_path):
        os.remove(output_path)
    unreal.RenderingLibrary.export_render_target(
        world,
        render_target,
        RENDER_DIR,
        filename,
    )
    exported = (
        os.path.isfile(output_path)
        and os.path.getsize(output_path) > 0
    )
    return exported, output_path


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
            SOURCE_LEVEL,
        ):
            raise RuntimeError(f"Unable to create {LEVEL_PATH}")

    for actor in list(actor_subsystem.get_all_level_actors()):
        if actor.get_actor_label().startswith("V01_Preview"):
            actor_subsystem.destroy_actor(actor)

    vehicle_class = unreal.load_class(
        None,
        f"{BP_PATH}.BP_Vehicle_V01_C",
    )
    if vehicle_class is None:
        blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
        vehicle_class = unreal.BlueprintEditorLibrary.generated_class(
            blueprint
        )
    spawn = actor_by_label("S03_Spawn_Vehicle_A")
    spawn_transform = spawn.get_actor_transform()
    preview_location = spawn_transform.translation + unreal.Vector(
        0.0,
        0.0,
        5.0,
    )
    vehicle = actor_subsystem.spawn_actor_from_class(
        vehicle_class,
        preview_location,
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if vehicle is None:
        raise RuntimeError("Unable to spawn V01")
    vehicle.set_actor_label("V01_PreviewVehicle")
    vehicle.refresh_part_bindings()
    controller = vehicle.get_editor_property("vehicle_part_controller")

    focus = preview_location + unreal.Vector(-80.0, 0.0, 70.0)
    camera_location = preview_location + unreal.Vector(
        550.0,
        -150.0,
        265.0,
    )
    camera_rotation = look_at(camera_location, focus)
    capture = actor_subsystem.spawn_actor_from_class(
        unreal.SceneCapture2D,
        camera_location,
        camera_rotation,
    )
    capture.set_actor_label("V01_PreviewCapture")
    capture_component = capture.capture_component2d
    capture_component.set_editor_property("fov_angle", 48.0)
    capture_component.set_editor_property("post_process_blend_weight", 1.0)

    world = editor_subsystem.get_editor_world()
    closed_exported, closed_path = export_capture(
        world,
        capture,
        "V01_UE_Closed.png",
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
    open_exported, open_path = export_capture(
        world,
        capture,
        "V01_UE_Open.png",
    )
    controller.reset_all_parts()

    if not level_subsystem.save_current_level():
        raise RuntimeError("Unable to save V01 preview level")
    closed_hash = sha256(closed_path) if closed_exported else None
    open_hash = sha256(open_path) if open_exported else None
    report = {
        "status": (
            "PASS"
            if closed_exported
            and open_exported
            and closed_hash
            and open_hash
            and closed_hash != open_hash
            else "FAIL"
        ),
        "level": LEVEL_PATH,
        "vehicleClass": vehicle_class.get_name(),
        "closedPreview": closed_path,
        "openPreview": open_path,
        "closedExport": closed_exported,
        "openExport": open_exported,
        "closedSha256": closed_hash,
        "openSha256": open_hash,
        "cameraLocation": [
            round(float(camera_location.x), 3),
            round(float(camera_location.y), 3),
            round(float(camera_location.z), 3),
        ],
        "spawnLabel": spawn.get_actor_label(),
        "spawnLocation": [
            round(float(preview_location.x), 3),
            round(float(preview_location.y), 3),
            round(float(preview_location.z), 3),
        ],
        "partTargetsApplied": 6,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"V01_UE_PREVIEW_OK={REPORT_PATH}")


main()
