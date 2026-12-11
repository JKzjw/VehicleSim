from __future__ import annotations

import json
import math
from pathlib import Path

import unreal


PROJECT = Path(unreal.Paths.project_dir())
REPORT = (
    PROJECT
    / "Docs"
    / "Reports"
    / "B"
    / "C_Feedback_2026-12-11"
    / "B_Vehicle_Parts_After.json"
)

VEHICLES = {
    "V04": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V04",
        "profile": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V04",
        "root": "VehicleRoot",
    },
    "V05": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05",
        "profile": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05",
        "root": "VehicleRoot",
    },
    "V09": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V09",
        "profile": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V09",
        "root": "VehicleRoot",
    },
    "V10": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V10",
        "profile": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V10",
        "root": "VehicleRoot",
    },
}

PART_NAMES = (
    "Body",
    "Door_FL",
    "Door_FR",
    "Door_RL",
    "Door_RR",
    "Hood",
    "Trunk",
    "SteeringWheel",
    "Wheel_FL",
    "Wheel_FR",
    "Wheel_RL",
    "Wheel_RR",
)

PIVOT_NAMES = {
    "door_fl": "Hinge_Door_FL",
    "door_fr": "Hinge_Door_FR",
    "door_rl": "Hinge_Door_RL",
    "door_rr": "Hinge_Door_RR",
    "hood": "Hinge_Hood",
    "trunk": "Hinge_Trunk",
    "steering_wheel": "SteeringWheelPivot",
}


def vec(value):
    return [round(float(value.x), 6), round(float(value.y), 6), round(float(value.z), 6)]


def rot(value):
    return [
        round(float(value.roll), 6),
        round(float(value.pitch), 6),
        round(float(value.yaw), 6),
    ]


def transform_data(component):
    if component is None:
        return None
    relative = component.get_relative_transform()
    world = component.get_world_transform()
    return {
        "relativeLocation": vec(relative.translation),
        "relativeRotation": rot(relative.rotation.rotator()),
        "relativeScale": vec(relative.scale3d),
        "worldLocation": vec(world.translation),
        "parent": component.get_attach_parent().get_name()
        if component.get_attach_parent()
        else None,
    }


def bounds_data(component):
    if component is None or not hasattr(component, "get_local_bounds"):
        return None
    local_min, local_max = component.get_local_bounds()
    center = (local_min + local_max) * 0.5
    return {
        "localMin": vec(local_min),
        "localMax": vec(local_max),
        "localCenter": vec(center),
        "worldCenter": vec(
            component.get_world_transform().transform_location(center)
        ),
    }


def load_soft(value):
    if value is None:
        return None
    if hasattr(value, "load_synchronous"):
        return value.load_synchronous()
    return value


def path_of(value):
    if value is None:
        return None
    if hasattr(value, "get_path_name"):
        return value.get_path_name()
    return str(value)


def component_map(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(unreal.SceneComponent)
    }


def inspect_vehicle(vehicle_id, config):
    result = {"assetId": vehicle_id, "failures": []}
    blueprint = unreal.EditorAssetLibrary.load_asset(config["blueprint"])
    profile = unreal.EditorAssetLibrary.load_asset(config["profile"])
    if not isinstance(blueprint, unreal.Blueprint):
        result["failures"].append(f"missing blueprint {config['blueprint']}")
        return result
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        result["failures"].append(f"missing profile {config['profile']}")
        return result

    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    components = component_map(cdo)
    result["blueprint"] = config["blueprint"]
    result["profile"] = config["profile"]
    result["components"] = {}
    result["pivots"] = {}
    result["visualMeshes"] = {}
    result["visibility"] = {}

    for name in PART_NAMES:
        component = components.get(name)
        result["components"][name] = transform_data(component)
        if not isinstance(component, unreal.StaticMeshComponent):
            result["failures"].append(f"missing visual mesh component {name}")
            continue
        mesh = component.get_editor_property("static_mesh")
        result["visualMeshes"][name] = path_of(mesh)
        result["visibility"][name] = {
            "componentVisible": bool(component.is_visible()),
            "ownerNoSee": bool(
                component.get_editor_property("owner_no_see")
            ),
            "onlyOwnerSee": bool(
                component.get_editor_property("only_owner_see")
            ),
            "hiddenInGame": bool(
                component.get_editor_property("hidden_in_game")
            ),
            "bounds": bounds_data(component),
        }
        if mesh is None:
            result["failures"].append(f"{name} has no static mesh")

    for part_name in (
        "Hinge_Door_FL",
        "Hinge_Door_FR",
        "Hinge_Door_RL",
        "Hinge_Door_RR",
        "Hinge_Hood",
        "Hinge_Trunk",
        "SteeringWheelPivot",
        "WheelFL_Steer",
        "WheelFL_Spin",
        "WheelFR_Steer",
        "WheelFR_Spin",
        "WheelRL_Spin",
        "WheelRR_Spin",
        "VisualRoot",
        "PhysicsRoot",
    ):
        result["pivots"][part_name] = transform_data(
            components.get(part_name)
        )

    result["profileParts"] = []
    for definition in profile.get_editor_property("parts"):
        result["profileParts"].append(
            {
                "partId": str(definition.get_editor_property("part_id")),
                "componentName": str(
                    definition.get_editor_property("component_name")
                ),
                "motionType": str(
                    definition.get_editor_property("motion_type")
                ),
                "motionAxis": str(
                    definition.get_editor_property("motion_axis")
                ),
                "maxAngleDegrees": float(
                    definition.get_editor_property("max_angle_degrees")
                ),
                "defaultTarget": float(
                    definition.get_editor_property("default_target")
                ),
                "enabled": bool(definition.get_editor_property("enabled")),
            }
        )

    root = components.get(config["root"])
    result["root"] = transform_data(root)
    result["rootBounds"] = bounds_data(root)

    actor_subsystem = unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    )
    actor = actor_subsystem.spawn_actor_from_class(
        generated_class,
        unreal.Vector(0.0, 0.0, 1000.0),
        unreal.Rotator(),
    )
    if actor is None:
        result["failures"].append("spawn class failed")
        return result
    actor.set_actor_label(f"{vehicle_id}_CFeedback_Inspect")
    actor.refresh_part_bindings()
    runtime_components = component_map(actor)
    controller = actor.get_editor_property("vehicle_part_controller")
    result["runtime"] = {
        "actorLocation": vec(actor.get_actor_location()),
        "actorRotation": rot(actor.get_actor_rotation()),
        "actorScale": vec(actor.get_actor_scale3d()),
        "components": {},
        "openMoves": {},
    }
    for name in PART_NAMES:
        component = runtime_components.get(name)
        result["runtime"]["components"][name] = {
            "transform": transform_data(component),
            "bounds": bounds_data(component),
            "visible": bool(component.is_visible()) if component else None,
        }
    for part_key, pivot_name in PIVOT_NAMES.items():
        pivot = runtime_components.get(pivot_name)
        if pivot is None:
            continue
        before = pivot.get_relative_transform()
        # Part keys are mapped explicitly because title-casing does not
        # reproduce identifiers such as Door_FL.
        mesh_names = {
            "door_fl": "Door_FL",
            "door_fr": "Door_FR",
            "door_rl": "Door_RL",
            "door_rr": "Door_RR",
            "hood": "Hood",
            "trunk": "Trunk",
            "steering_wheel": "SteeringWheel",
        }
        mesh_component = runtime_components.get(mesh_names[part_key])
        before_center = (
            bounds_data(mesh_component).get("worldCenter")
            if mesh_component is not None
            else None
        )
        target_enum = getattr(unreal.VehiclePartId, part_key.upper())
        controller.set_part_target(target_enum, 1.0, True)
        after = pivot.get_relative_transform()
        after_center = (
            bounds_data(mesh_component).get("worldCenter")
            if mesh_component is not None
            else None
        )
        result["runtime"]["openMoves"][part_key] = {
            "deltaLocation": vec(
                after.translation - before.translation
            ),
            "beforeRotation": rot(before.rotation.rotator()),
            "afterRotation": rot(after.rotation.rotator()),
            "pivotLocation": vec(after.translation),
            "beforeCenter": before_center,
            "afterCenter": after_center,
        }
    actor_subsystem.destroy_actor(actor)
    return result


def main():
    report = {
        "status": "PASS",
        "vehicles": {},
    }
    for vehicle_id, config in VEHICLES.items():
        try:
            report["vehicles"][vehicle_id] = inspect_vehicle(
                vehicle_id, config
            )
        except Exception as error:
            report["vehicles"][vehicle_id] = {
                "assetId": vehicle_id,
                "failures": [f"{type(error).__name__}: {error}"],
            }
    failures = {
        vehicle_id: data.get("failures", [])
        for vehicle_id, data in report["vehicles"].items()
        if data.get("failures")
    }
    report["failures"] = failures
    report["status"] = "PASS" if not failures else "INSPECTED_WITH_FAILURES"
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(f"B_C_FEEDBACK_INSPECT={REPORT}")
    unreal.SystemLibrary.quit_editor()


main()
