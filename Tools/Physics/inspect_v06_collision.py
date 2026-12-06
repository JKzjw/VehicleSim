"""Inspect V06 collision geometry before creating its Chaos profile."""

import json
import os

import unreal


COLLISION_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V06_MPV/Collision/"
    "SM_V06_Collision.SM_V06_Collision"
)
WHEEL_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V06_MPV/Meshes/"
    "SM_V06_Wheel_FL.SM_V06_Wheel_FL"
)
BODY_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V06_MPV/Meshes/"
    "SM_V06_Body.SM_V06_Body"
)
REPORT_PATH = "Docs/Reports/C/V06CollisionInspection.json"


def vector_values(value):
    return [value.x, value.y, value.z]


def main():
    collision = unreal.EditorAssetLibrary.load_asset(COLLISION_PATH)
    if collision is None:
        raise RuntimeError(f"Missing collision mesh {COLLISION_PATH}")

    wheel = unreal.EditorAssetLibrary.load_asset(WHEEL_PATH)
    body = unreal.EditorAssetLibrary.load_asset(BODY_PATH)
    if wheel is None:
        raise RuntimeError("Missing V06 wheel mesh")

    bounds = collision.get_bounds()
    wheel_bounds = wheel.get_bounds()
    body_setup = collision.get_editor_property("body_setup")
    agg_geom = body_setup.get_editor_property("agg_geom")
    boxes = list(agg_geom.get_editor_property("box_elems"))
    convex = list(agg_geom.get_editor_property("convex_elems"))
    spheres = list(agg_geom.get_editor_property("sphere_elems"))
    capsules = list(agg_geom.get_editor_property("sphyl_elems"))

    report = {
        "status": "PASS",
        "collisionMesh": collision.get_path_name(),
        "triangles": collision.get_num_triangles(0),
        "bounds": {
            "origin": vector_values(bounds.origin),
            "extent": vector_values(bounds.box_extent),
            "min": vector_values(bounds.origin - bounds.box_extent),
            "max": vector_values(bounds.origin + bounds.box_extent),
        },
        "wheelBounds": {
            "origin": vector_values(wheel_bounds.origin),
            "extent": vector_values(wheel_bounds.box_extent),
        },
        "bodyBounds": None,
        "simpleCollision": {
            "boxes": len(boxes),
            "convex": len(convex),
            "spheres": len(spheres),
            "capsules": len(capsules),
        },
    }
    if body is not None:
        body_bounds = body.get_bounds()
        report["bodyBounds"] = {
            "origin": vector_values(body_bounds.origin),
            "extent": vector_values(body_bounds.box_extent),
        }
    report_path = os.path.join(
        unreal.Paths.project_dir(),
        REPORT_PATH,
    )
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    unreal.log(
        "V06_COLLISION_INSPECTION="
        f"{report_path} triangles={report['triangles']} "
        f"boxes={len(boxes)} convex={len(convex)} "
        f"min={report['bounds']['min']} max={report['bounds']['max']}"
    )

    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
