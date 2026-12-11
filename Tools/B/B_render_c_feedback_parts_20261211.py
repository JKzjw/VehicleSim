from __future__ import annotations

import json
import time
from pathlib import Path

import unreal


PROJECT = Path(unreal.Paths.project_dir())
REPORT = (
    PROJECT
    / "Docs"
    / "Reports"
    / "B"
    / "C_Feedback_2026-12-11"
    / "B_C_Feedback_Render_Report.json"
)
RENDER_DIR = (
    PROJECT
    / "Docs"
    / "Images"
    / "B"
    / "C_Feedback_2026-12-11"
)
PREVIEW_LEVEL = "/Game/VehicleSim/Tests/L_B_CFeedbackPreview"

VEHICLES = {
    "V04": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V04",
        "location": unreal.Vector(0.0, 0.0, -60.0),
        "camera": unreal.Vector(720.0, -720.0, 330.0),
        "target": unreal.Vector(-205.0, 0.0, 95.0),
    },
    "V05": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05",
        "location": unreal.Vector(0.0, 0.0, 0.0),
        "camera": unreal.Vector(700.0, -700.0, 330.0),
        "target": unreal.Vector(-162.0, 0.0, 85.0),
    },
    "V09": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V09",
        "location": unreal.Vector(0.0, 0.0, 0.0),
        "camera": unreal.Vector(700.0, -700.0, 340.0),
        "target": unreal.Vector(-20.0, 0.0, 95.0),
    },
    "V10": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V10",
        "location": unreal.Vector(0.0, 0.0, 0.0),
        "camera": unreal.Vector(700.0, -700.0, 340.0),
        "target": unreal.Vector(-20.0, 0.0, 95.0),
    },
}

PART_IDS = (
    unreal.VehiclePartId.DOOR_FL,
    unreal.VehiclePartId.DOOR_FR,
    unreal.VehiclePartId.DOOR_RL,
    unreal.VehiclePartId.DOOR_RR,
    unreal.VehiclePartId.HOOD,
    unreal.VehiclePartId.TRUNK,
)

level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
editor_subsystem = unreal.get_editor_subsystem(
    unreal.UnrealEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

if unreal.EditorAssetLibrary.does_asset_exist(PREVIEW_LEVEL):
    if not level_subsystem.load_level(PREVIEW_LEVEL):
        raise RuntimeError(f"Unable to load {PREVIEW_LEVEL}")
    for existing in list(actor_subsystem.get_all_level_actors()):
        actor_subsystem.destroy_actor(existing)
else:
    if not level_subsystem.new_level(PREVIEW_LEVEL):
        raise RuntimeError(f"Unable to create {PREVIEW_LEVEL}")
world = editor_subsystem.get_editor_world()

floor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(0.0, 0.0, -2.0),
    unreal.Rotator(),
)
floor.static_mesh_component.set_static_mesh(
    unreal.EditorAssetLibrary.load_asset(
        "/Engine/BasicShapes/Plane.Plane"
    )
)
floor.set_actor_scale3d(unreal.Vector(20.0, 20.0, 1.0))
floor.set_actor_label("B_CFeedback_Floor")

key_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 600.0),
    unreal.Rotator(-35.0, -30.0, 0.0),
)
key_light.set_actor_label("B_CFeedback_KeyLight")
key_light.light_component.set_intensity(12.0)

sky_light = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 400.0),
    unreal.Rotator(),
)
sky_light.set_actor_label("B_CFeedback_SkyLight")
sky_light.light_component.set_intensity(1.2)

capture = actor_subsystem.spawn_actor_from_class(
    unreal.SceneCapture2D,
    unreal.Vector(0.0, 0.0, 300.0),
    unreal.Rotator(),
)
capture.set_actor_label("B_CFeedback_Capture")
capture_component = capture.capture_component2d
capture_component.set_editor_property("capture_every_frame", False)
capture_component.set_editor_property(
    "capture_source",
    unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
)
capture_component.set_editor_property("fov_angle", 48.0)
RENDER_DIR.mkdir(parents=True, exist_ok=True)


def look_from(location, target):
    capture.set_actor_location(location, False, False)
    capture.set_actor_rotation(
        unreal.MathLibrary.find_look_at_rotation(location, target),
        False,
    )


def render(filename):
    render_target = unreal.RenderingLibrary.create_render_target2d(
        world,
        1600,
        900,
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    capture_component.texture_target = render_target
    for _ in range(3):
        capture_component.capture_scene()
        time.sleep(0.75)
    unreal.RenderingLibrary.export_render_target(
        world,
        render_target,
        str(RENDER_DIR),
        filename,
    )
    return str(RENDER_DIR / filename)


def main():
    result = {"status": "PASS", "vehicles": {}, "failures": []}
    basic_material = unreal.EditorAssetLibrary.load_asset(
        "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
    )
    for vehicle_id, config in VEHICLES.items():
        blueprint = unreal.EditorAssetLibrary.load_asset(
            config["blueprint"]
        )
        generated_class = unreal.BlueprintEditorLibrary.generated_class(
            blueprint
        )
        vehicle = actor_subsystem.spawn_actor_from_class(
            generated_class,
            config["location"],
            unreal.Rotator(),
        )
        vehicle.set_actor_label(f"B_CFeedback_{vehicle_id}")
        vehicle.set_actor_hidden_in_game(False)
        vehicle.refresh_part_bindings()

        visual_components = {}
        for component in vehicle.get_components_by_class(
            unreal.StaticMeshComponent
        ):
            mesh = component.get_editor_property("static_mesh")
            if (
                mesh is not None
                and f"/{vehicle_id}_" in mesh.get_path_name()
                and "/Collision/" not in mesh.get_path_name()
            ):
                component.set_visibility(True, True)
                component.set_editor_property("hidden_in_game", False)
                for index in range(component.get_num_materials()):
                    component.set_material(index, basic_material)
                visual_components[component.get_name()] = component

        controller = vehicle.get_editor_property(
            "vehicle_part_controller"
        )
        look_from(config["camera"], config["target"])
        closed = render(f"{vehicle_id}_Closed.png")
        for part_id in PART_IDS:
            if not controller.set_part_target(part_id, 1.0, True):
                result["failures"].append(
                    f"{vehicle_id} failed to open {part_id}"
                )
        open_image = render(f"{vehicle_id}_Open.png")
        component_visibility = {
            name: bool(component.is_visible())
            for name, component in visual_components.items()
            if name != "VehicleRoot"
        }
        actor_subsystem.destroy_actor(vehicle)

        result["vehicles"][vehicle_id] = {
            "componentCount": len(visual_components),
            "allVisible": all(component_visibility.values()),
            "closedImage": closed,
            "openImage": open_image,
        }

    if result["failures"]:
        result["status"] = "FAIL"
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(f"B_C_FEEDBACK_RENDER={result['status']} {REPORT}")
    unreal.SystemLibrary.quit_editor()


main()
