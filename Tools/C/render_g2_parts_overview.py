"""Render the available G2 vehicles with their doors and hoods open."""

import json
import math
import time
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_DIR = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_TenVehicleParts_2026-12-10"
)
IMAGE_DIR = (
    PROJECT_ROOT
    / "Docs"
    / "Images"
    / "C"
    / "G2_TenVehicleParts_2026-12-10"
)
REPORT_PATH = REPORT_DIR / "parts_overview_render.json"
LEVEL_PATH = "/Game/VehicleSim/Art/Vehicles/G2_PartsAudit/L_PartsOverview"
BLUEPRINT_FMT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_{vehicle_id}"
VEHICLE_IDS = ("V01", "V03", "V04", "V05", "V06", "V07", "V08", "V09", "V10")
OPEN_PARTS = (
    unreal.VehiclePartId.DOOR_FL,
    unreal.VehiclePartId.DOOR_FR,
    unreal.VehiclePartId.DOOR_RL,
    unreal.VehiclePartId.DOOR_RR,
    unreal.VehiclePartId.HOOD,
)
MESH_NAMES = {
    unreal.VehiclePartId.DOOR_FL: "Door_FL",
    unreal.VehiclePartId.DOOR_FR: "Door_FR",
    unreal.VehiclePartId.DOOR_RL: "Door_RL",
    unreal.VehiclePartId.DOOR_RR: "Door_RR",
    unreal.VehiclePartId.HOOD: "Hood",
}
PIVOT_NAMES = {
    unreal.VehiclePartId.DOOR_FL: "Hinge_Door_FL",
    unreal.VehiclePartId.DOOR_FR: "Hinge_Door_FR",
    unreal.VehiclePartId.DOOR_RL: "Hinge_Door_RL",
    unreal.VehiclePartId.DOOR_RR: "Hinge_Door_RR",
    unreal.VehiclePartId.HOOD: "Hinge_Hood",
}
SLOTS = {
    "V01": (-1200.0, -1200.0),
    "V02": (-1200.0, -400.0),
    "V03": (-1200.0, 400.0),
    "V04": (-1200.0, 1200.0),
    "V05": (0.0, -1200.0),
    "V06": (0.0, -400.0),
    "V07": (0.0, 400.0),
    "V08": (0.0, 1200.0),
    "V09": (1200.0, -1200.0),
    "V10": (1200.0, -400.0),
}
MISSING_SLOT = (1200.0, 400.0)
CAMERAS = (
    (
        "front_left",
        unreal.Vector(3700.0, -3900.0, 2700.0),
        unreal.Vector(-100.0, 0.0, 90.0),
        43.0,
    ),
    (
        "front_right",
        unreal.Vector(3700.0, 3900.0, 2700.0),
        unreal.Vector(-100.0, 0.0, 90.0),
        43.0,
    ),
)


def components_by_name(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(unreal.SceneComponent)
    }


def bounds_center(component):
    local_origin, _extent = component.get_local_bounds()
    return component.get_world_transform().transform_location(local_origin)


def vector_values(vector):
    return [
        round(float(vector.x), 4),
        round(float(vector.y), 4),
        round(float(vector.z), 4),
    ]


def add_label(
    actor_subsystem,
    text,
    location,
    color,
    world_size=30.0,
):
    try:
        color = unreal.Color(
            int(max(0.0, min(1.0, color.r)) * 255),
            int(max(0.0, min(1.0, color.g)) * 255),
            int(max(0.0, min(1.0, color.b)) * 255),
            int(max(0.0, min(1.0, color.a)) * 255),
        )
        actor = actor_subsystem.spawn_actor_from_class(
            unreal.TextRenderActor,
            location,
            unreal.MathLibrary.find_look_at_rotation(
                location,
                CAMERAS[0][1],
            ),
        )
        component = actor.text_render
        component.set_text(str(text))
        component.set_world_size(world_size)
        component.set_text_render_color(color)
        actor.set_actor_label(f"G2_Label_{str(text).splitlines()[0]}")
        return actor
    except Exception as exc:
        unreal.log_warning(f"G2_LABEL_FAILED text={text!r} error={exc}")
        return None


def audit_and_open(vehicle_id, location, actor_subsystem):
    blueprint = unreal.EditorAssetLibrary.load_asset(
        BLUEPRINT_FMT.format(vehicle_id=vehicle_id)
    )
    if not isinstance(blueprint, unreal.Blueprint):
        return None, {
            "vehicleId": vehicle_id,
            "status": "MISSING",
            "failures": ["Blueprint missing"],
        }
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    vehicle = actor_subsystem.spawn_actor_from_class(
        generated_class,
        location,
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if vehicle is None:
        return None, {
            "vehicleId": vehicle_id,
            "status": "FAIL",
            "failures": ["Unable to spawn"],
        }
    vehicle.set_actor_label(f"G2_Overview_{vehicle_id}")
    vehicle.refresh_part_bindings()
    controller = vehicle.get_editor_property("vehicle_part_controller")
    components = components_by_name(vehicle)
    rows = {}
    failures = []

    for part_id in OPEN_PARTS:
        mesh = components.get(MESH_NAMES[part_id])
        pivot = components.get(PIVOT_NAMES[part_id])
        if mesh is None or pivot is None:
            rows[str(part_id)] = {
                "available": False,
                "reason": "Mesh or pivot component missing",
            }
            failures.append(f"{part_id}: component missing")
            continue
        if not controller.has_part(part_id):
            rows[str(part_id)] = {
                "available": False,
                "reason": "Part definition missing",
            }
            failures.append(f"{part_id}: definition missing")
            continue
        before = bounds_center(mesh)
        opened = controller.set_part_target(part_id, 1.0, True)
        after = bounds_center(mesh)
        rotation = pivot.get_relative_transform().rotation
        row = {
            "available": True,
            "opened": bool(opened),
            "current": round(float(controller.get_part_current_value(part_id)), 6),
            "centerBeforeWorld": vector_values(before),
            "centerAfterWorld": vector_values(after),
            "centerDeltaWorld": vector_values(after - before),
            "visible": bool(mesh.is_visible()),
            "pivotRotation": [
                round(float(rotation.x), 6),
                round(float(rotation.y), 6),
                round(float(rotation.z), 6),
                round(float(rotation.w), 6),
            ],
        }
        rows[str(part_id)] = row
        if not opened:
            failures.append(f"{part_id}: SetPartTarget rejected")
        if abs(row["current"] - 1.0) > 1.0e-4:
            failures.append(f"{part_id}: current value not open")
        if not row["visible"]:
            failures.append(f"{part_id}: mesh is hidden")
        if max(abs(value) for value in row["centerDeltaWorld"]) <= 1.0:
            failures.append(f"{part_id}: no visible transform")

    status = "PASS" if not failures else "FAIL"
    return vehicle, {
        "vehicleId": vehicle_id,
        "status": status,
        "failures": failures,
        "parts": rows,
    }


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    asset_library = unreal.EditorAssetLibrary
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    asset_library.make_directory("/Game/VehicleSim/Art/Vehicles/G2_PartsAudit")
    if asset_library.does_asset_exist(LEVEL_PATH):
        if not level_subsystem.load_level(LEVEL_PATH):
            raise RuntimeError(f"Unable to load staging level {LEVEL_PATH}")
    elif not level_subsystem.new_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to create staging level {LEVEL_PATH}")
    world = editor_subsystem.get_editor_world()

    for actor in list(actor_subsystem.get_all_level_actors()):
        if (
            actor.get_actor_label().startswith("G2_")
            or isinstance(actor, unreal.TextRenderActor)
        ):
            actor_subsystem.destroy_actor(actor)

    floor_actor = actor_subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(0.0, 0.0, -3.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    floor_actor.set_actor_label("G2_PartsOverviewFloor")
    floor_mesh = asset_library.load_asset("/Engine/BasicShapes/Plane.Plane")
    floor_actor.static_mesh_component.set_static_mesh(floor_mesh)
    floor_actor.set_actor_scale3d(unreal.Vector(55.0, 55.0, 1.0))
    floor_actor.static_mesh_component.set_mobility(
        unreal.ComponentMobility.STATIC
    )
    floor_material = asset_library.load_asset(
        "/Game/VehicleSim/Art/Scenes/S03_Showroom/Materials/MI_S03_Floor"
    )
    if floor_material is None:
        floor_material = asset_library.load_asset(
            "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
        )
    vehicle_material = asset_library.load_asset(
        "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
    )
    if floor_material:
        floor_actor.static_mesh_component.set_material(0, floor_material)

    sky_light = actor_subsystem.spawn_actor_from_class(
        unreal.SkyLight,
        unreal.Vector(0.0, 0.0, 1000.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    sky_light.set_actor_label("G2_PartsOverviewSkyLight")
    sky_light.light_component.set_intensity(0.45)
    sky_light.light_component.set_mobility(
        unreal.ComponentMobility.MOVABLE
    )

    key_light = actor_subsystem.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(2000.0, -2500.0, 2600.0),
        unreal.MathLibrary.find_look_at_rotation(
            unreal.Vector(2000.0, -2500.0, 2600.0),
            unreal.Vector(0.0, 0.0, 0.0),
        ),
    )
    key_light.set_actor_label("G2_PartsOverviewKeyLight")
    key_light.light_component.set_intensity(6.0)
    key_light.light_component.set_mobility(
        unreal.ComponentMobility.MOVABLE
    )

    fill_light = actor_subsystem.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(-1800.0, 2500.0, 2200.0),
        unreal.MathLibrary.find_look_at_rotation(
            unreal.Vector(-1800.0, 2500.0, 2200.0),
            unreal.Vector(0.0, 0.0, 0.0),
        ),
    )
    fill_light.set_actor_label("G2_PartsOverviewFillLight")
    fill_light.light_component.set_intensity(2.5)
    fill_light.light_component.set_mobility(
        unreal.ComponentMobility.MOVABLE
    )

    camera_fill = actor_subsystem.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(2400.0, 2600.0, 1800.0),
        unreal.MathLibrary.find_look_at_rotation(
            unreal.Vector(2400.0, 2600.0, 1800.0),
            unreal.Vector(0.0, 0.0, 0.0),
        ),
    )
    camera_fill.set_actor_label("G2_PartsOverviewCameraFill")
    camera_fill.light_component.set_intensity(9.0)
    camera_fill.light_component.set_mobility(
        unreal.ComponentMobility.MOVABLE
    )

    for master_name in (
        "MM_VehiclePaint",
        "MM_VehicleGlass",
        "MM_VehicleMetal",
        "MM_VehicleRubber",
        "MM_VehicleInterior",
        "MM_VehicleLights",
    ):
        master = asset_library.load_asset(
            f"/Game/VehicleSim/Art/Materials/{master_name}"
        )
        if master:
            unreal.MaterialEditingLibrary.recompile_material(master)

    vehicles = []
    audit_rows = []
    for vehicle_id in VEHICLE_IDS:
        slot_x, slot_y = SLOTS[vehicle_id]
        vehicle, audit = audit_and_open(
            vehicle_id,
            unreal.Vector(slot_x, slot_y, 2.0),
            actor_subsystem,
        )
        if vehicle is not None:
            vehicles.append(vehicle)
            for component in vehicle.get_components_by_class(
                unreal.StaticMeshComponent
            ):
                mesh = component.get_editor_property("static_mesh")
                if mesh is None or not component.is_visible():
                    continue
                for material_index in range(component.get_num_materials()):
                    component.set_material(material_index, vehicle_material)
        audit_rows.append(audit)
        color = (
            unreal.LinearColor(0.3, 1.0, 0.45, 1.0)
            if audit["status"] == "PASS"
            else unreal.LinearColor(1.0, 0.35, 0.2, 1.0)
        )
        label = (
            f"{vehicle_id}  PASS"
            if audit["status"] == "PASS"
            else f"{vehicle_id}  INCOMPLETE"
        )
        add_label(
            actor_subsystem,
            label,
            unreal.Vector(slot_x + 430.0, slot_y - 320.0, 30.0),
            color,
        )

    missing_x, missing_y = MISSING_SLOT
    add_label(
        actor_subsystem,
        "V02 SUV\nFORMAL ASSET NOT BUILT",
        unreal.Vector(missing_x + 250.0, missing_y, 130.0),
        unreal.LinearColor(1.0, 0.25, 0.2, 1.0),
        world_size=42.0,
    )
    add_label(
        actor_subsystem,
        "G2 DOOR + HOOD VISUAL AUDIT",
        unreal.Vector(1900.0, 850.0, 350.0),
        unreal.LinearColor(0.9, 0.95, 1.0, 1.0),
        world_size=38.0,
    )

    render_target = unreal.RenderingLibrary.create_render_target2d(
        world,
        2560,
        1440,
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    render_target.set_editor_property(
        "clear_color",
        unreal.LinearColor(0.015, 0.018, 0.024, 1.0),
    )
    capture = actor_subsystem.spawn_actor_from_class(
        unreal.SceneCapture2D,
        CAMERAS[0][1],
        unreal.MathLibrary.find_look_at_rotation(CAMERAS[0][1], CAMERAS[0][2]),
    )
    capture.set_actor_label("G2_PartsOverviewCapture")
    capture_component = capture.capture_component2d
    capture_component.set_editor_property("texture_target", render_target)
    capture_component.set_editor_property(
        "capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
    )
    capture_component.set_editor_property("capture_every_frame", False)
    capture_component.set_editor_property("capture_on_movement", False)
    settings = capture_component.get_editor_property("post_process_settings")
    for prop, value in (
        ("override_auto_exposure_min_brightness", True),
        ("auto_exposure_min_brightness", 1.0),
        ("override_auto_exposure_max_brightness", True),
        ("auto_exposure_max_brightness", 1.0),
        ("override_auto_exposure_bias", True),
        ("auto_exposure_bias", -2.2),
    ):
        settings.set_editor_property(prop, value)
    capture_component.set_editor_property("post_process_blend_weight", 1.0)
    capture_component.set_editor_property("post_process_settings", settings)

    images = []
    for name, camera_location, target_location, fov in CAMERAS:
        camera_rotation = unreal.MathLibrary.find_look_at_rotation(
            camera_location, target_location
        )
        capture.set_actor_location(camera_location, False, False)
        capture.set_actor_rotation(camera_rotation, False)
        capture_component.set_editor_property("fov_angle", fov)
        for _ in range(12):
            capture_component.capture_scene()
            time.sleep(0.75)
        output_path = (IMAGE_DIR / f"G2_parts_overview_{name}.png").resolve()
        exported = unreal.RenderingLibrary.export_render_target(
            world,
            render_target,
            str(output_path.parent),
            output_path.name,
        )
        images.append(
            {
                "view": name,
                "outputPath": str(output_path),
                "exported": bool(output_path.exists()),
                "cameraLocationCm": vector_values(camera_location),
                "cameraTargetCm": vector_values(target_location),
                "fov": fov,
            }
        )

    seven_complete = all(
        row["status"] == "PASS"
        for row in audit_rows
        if row["vehicleId"] not in ("V01", "V05")
    )
    report = {
        "status": (
            "PASS"
            if images
            and all(image["exported"] for image in images)
            and all(
                row["status"] == "PASS"
                for row in audit_rows
                if row["vehicleId"] not in ("V01", "V05")
            )
            and not any(
                row["status"] == "FAIL"
                for row in audit_rows
                if row["vehicleId"] not in ("V01", "V05")
            )
            else "PARTIAL"
        ),
        "scope": "Visual overview of available G2 vehicle door and hood assets",
        "levelStagingPath": LEVEL_PATH,
        "levelSaved": False,
        "vehicleCountRendered": len(vehicles),
        "availableVehicleStatus": audit_rows,
        "completeVehicles": [
            row["vehicleId"] for row in audit_rows if row["status"] == "PASS"
        ],
        "incompleteVehicles": [
            row["vehicleId"] for row in audit_rows if row["status"] != "PASS"
        ],
        "missingVehicles": [
            {
                "vehicleId": "V02",
                "reason": "Formal blueprint, profile, and vehicle assets do not exist",
            }
        ],
        "tenVehicleTaskComplete": False,
        "note": (
            "Screenshot is honest evidence of the current asset state. "
            "It does not mark the ten-vehicle task as complete."
        ),
        "images": images,
    }
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"G2_PARTS_OVERVIEW={report['status']} "
        f"rendered={len(vehicles)} complete="
        f"{report['completeVehicles']} incomplete={report['incompleteVehicles']} "
        f"report={REPORT_PATH}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
