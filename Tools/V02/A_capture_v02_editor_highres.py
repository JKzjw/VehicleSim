"""Capture V02 UE preview using the editor viewport HighResShot command."""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

import unreal


PROJECT_DIR = Path(unreal.Paths.project_dir())
LEVEL_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V02_Impala/L_V02_ImpalaPreview"
)
IMAGE_DIR = PROJECT_DIR / "Docs" / "Images" / "V02"
REPORT_FILE = (
    PROJECT_DIR
    / "Docs"
    / "Reports"
    / "A"
    / "V02_Impala_2026-12-11"
    / "V02_UE_EditorHighRes_2026-12-11.json"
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


def newest_screenshot(started_at):
    screenshots = []
    root = PROJECT_DIR / "Saved" / "Screenshots"
    if root.exists():
        screenshots = sorted(
            (
                path
                for path in root.rglob("*.png")
                if path.stat().st_mtime >= started_at
            ),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
    return screenshots[0] if screenshots else None


def take_highres(destination_name):
    before = time.time()
    unreal.SystemLibrary.execute_console_command(
        None,
        "HighResShot 1920x1080",
    )
    deadline = time.time() + 20.0
    source = None
    while time.time() < deadline:
        time.sleep(1.0)
        source = newest_screenshot(before)
        if source is not None and source.stat().st_size > 0:
            break
    if source is None:
        raise RuntimeError("HighResShot did not produce a screenshot")
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    destination = IMAGE_DIR / destination_name
    if destination.exists():
        destination.unlink()
    shutil.copy2(source, destination)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    return {
        "source": str(source),
        "path": str(destination),
        "bytes": destination.stat().st_size,
        "sha256": digest,
    }


def main():
    level_subsystem = unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem
    )
    editor_subsystem = unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem
    )
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")

    vehicle = actor_by_label("V02_PreviewVehicle")
    capture = actor_by_label("V02_PreviewCapture")
    if vehicle is None or capture is None:
        raise RuntimeError("V02 preview actors are missing")

    vehicle_transform = vehicle.get_actor_transform()
    focus = vehicle_transform.translation + unreal.Vector(
        -90.0,
        0.0,
        82.0,
    )
    camera_location = vehicle_transform.translation + unreal.Vector(
        760.0,
        -650.0,
        340.0,
    )
    camera_rotation = look_at(camera_location, focus)
    editor_subsystem.set_level_viewport_camera_info(
        camera_location,
        camera_rotation,
    )
    time.sleep(2.0)
    closed = take_highres("V02_UE_Preview_Closed_1080p.png")

    controller = vehicle.get_editor_property("vehicle_part_controller")
    for part_id in (
        unreal.VehiclePartId.DOOR_FL,
        unreal.VehiclePartId.DOOR_FR,
        unreal.VehiclePartId.DOOR_RL,
        unreal.VehiclePartId.DOOR_RR,
        unreal.VehiclePartId.HOOD,
        unreal.VehiclePartId.TRUNK,
        unreal.VehiclePartId.STEERING_WHEEL,
    ):
        controller.set_part_target(part_id, 1.0, True)
    time.sleep(1.0)
    opened = take_highres("V02_UE_Preview_PartsOpen_1080p.png")
    controller.reset_all_parts()

    report = {
        "status": (
            "PASS"
            if closed["bytes"] > 0
            and opened["bytes"] > 0
            and closed["sha256"] != opened["sha256"]
            else "FAIL"
        ),
        "method": "Editor viewport HighResShot 1920x1080",
        "level": LEVEL_PATH,
        "closed": closed,
        "open": opened,
    }
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V02_UE_EDITOR_HIGHRES={report['status']} report={REPORT_FILE}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("V02 editor HighResShot failed")


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
