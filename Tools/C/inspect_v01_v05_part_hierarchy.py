"""Inspect the remaining V01 and V05 door/hood hierarchy issues."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_TenVehicleParts_2026-12-10"
    / "v01_v05_hierarchy.json"
)
VEHICLES = {
    "V01": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01",
        "parts": {
            "Door_FL": "Hinge_Door_FL",
            "Door_FR": "Hinge_Door_FR",
            "Door_RL": "Hinge_Door_RL",
            "Door_RR": "Hinge_Door_RR",
            "Hood": "Hinge_Hood",
        },
    },
    "V05": {
        "blueprint": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05",
        "parts": {
            "Door_FL": "Hinge_Door_FL",
            "Door_FR": "Hinge_Door_FR",
            "Door_RL": "Hinge_Door_RL",
            "Door_RR": "Hinge_Door_RR",
            "Hood": "Hinge_Hood",
        },
    },
}


def values(vector):
    return [
        round(float(vector.x), 4),
        round(float(vector.y), 4),
        round(float(vector.z), 4),
    ]


def transform_values(transform):
    return {
        "location": values(transform.translation),
        "rotation": [
            round(float(transform.rotation.x), 6),
            round(float(transform.rotation.y), 6),
            round(float(transform.rotation.z), 6),
            round(float(transform.rotation.w), 6),
        ],
        "scale": values(transform.scale3d),
    }


def bounds_center(component):
    origin, extent = component.get_local_bounds()
    center = component.get_world_transform().transform_location(origin)
    return values(center), values(extent)


def component_map(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(unreal.SceneComponent)
    }


def main():
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    report = {"vehicles": []}
    for index, (vehicle_id, spec) in enumerate(VEHICLES.items()):
        blueprint = unreal.EditorAssetLibrary.load_asset(spec["blueprint"])
        if not isinstance(blueprint, unreal.Blueprint):
            raise RuntimeError(f"Missing {spec['blueprint']}")
        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
        actor = actor_subsystem.spawn_actor_from_class(
            generated_class,
            unreal.Vector(0.0, 0.0, 10000.0 + index * 1000.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        actor.set_actor_label(f"G2_Hierarchy_{vehicle_id}")
        actor.refresh_part_bindings()
        components = component_map(actor)
        result = {"vehicleId": vehicle_id, "parts": {}}
        for mesh_name, pivot_name in spec["parts"].items():
            mesh = components.get(mesh_name)
            pivot = components.get(pivot_name)
            if mesh is None:
                result["parts"][mesh_name] = {
                    "meshMissing": True,
                    "pivot": pivot_name,
                    "pivotExists": pivot is not None,
                }
                continue
            result["parts"][mesh_name] = {
                "meshMissing": False,
                "meshVisible": bool(mesh.is_visible()),
                "meshParent": (
                    mesh.get_attach_parent().get_name()
                    if mesh.get_attach_parent()
                    else None
                ),
                "meshRelativeTransform": transform_values(
                    mesh.get_relative_transform()
                ),
                "meshBoundsCenterWorld": bounds_center(mesh),
                "pivot": pivot_name,
                "pivotExists": pivot is not None,
                "pivotParent": (
                    pivot.get_attach_parent().get_name()
                    if pivot and pivot.get_attach_parent()
                    else None
                ),
                "pivotRelativeTransform": (
                    transform_values(pivot.get_relative_transform())
                    if pivot
                    else None
                ),
            }
        report["vehicles"].append(result)
        actor_subsystem.destroy_actor(actor)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(f"G2_V01_V05_HIERARCHY={REPORT_PATH}")
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
