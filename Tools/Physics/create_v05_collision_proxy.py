"""Create a C-owned V05 physics proxy with simple collision geometry."""

import json
import os

import unreal


SOURCE_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/Collision/"
    "SM_V05_Collision"
)
DESTINATION_PATH = "/Game/VehicleSim/Data/Collision/SM_V05_PhysicsProxy"
PHYSICS_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"
REPORT_PATH = os.path.join(
    unreal.Paths.project_dir(),
    "Docs",
    "Reports",
    "C",
    "V05CollisionProxy.json",
)


def main():
    asset_library = unreal.EditorAssetLibrary
    package_path = DESTINATION_PATH.rsplit("/", 1)[0]
    asset_library.make_directory(package_path)

    source = asset_library.load_asset(SOURCE_PATH)
    if not isinstance(source, unreal.StaticMesh):
        raise RuntimeError(f"Missing source static mesh {SOURCE_PATH}")

    proxy = asset_library.load_asset(DESTINATION_PATH)
    if proxy is None:
        proxy = asset_library.duplicate_asset(SOURCE_PATH, DESTINATION_PATH)
    if not isinstance(proxy, unreal.StaticMesh):
        raise RuntimeError(f"Failed to create {DESTINATION_PATH}")

    proxy.modify()
    body_setup = proxy.get_editor_property("body_setup")
    body_setup.modify()
    agg_geom = body_setup.get_editor_property("agg_geom")
    bounds = proxy.get_bounding_box()
    length = bounds.max.x - bounds.min.x
    width = bounds.max.y - bounds.min.y

    box_specs = (
        ("V05_COL_Chassis", (0.0, 0.0, 36.0), (length * 0.94, width * 0.82, 48.0)),
        ("V05_COL_Cabin", (0.0, -25.0, 78.0), (length * 0.72, width * 0.34, 48.0)),
        ("V05_COL_Front", (bounds.max.x - 35.0, 0.0, 42.0), (length * 0.88, 62.0, 48.0)),
        ("V05_COL_Rear", (bounds.min.x + 34.0, 0.0, 46.0), (length * 0.92, 62.0, 52.0)),
    )
    boxes = []
    for name, center, dimensions in box_specs:
        box = unreal.KBoxElem()
        box.set_editor_property("name", name)
        box.set_editor_property("center", unreal.Vector(*center))
        box.set_editor_property("x", dimensions[0])
        box.set_editor_property("y", dimensions[1])
        box.set_editor_property("z", dimensions[2])
        box.set_editor_property(
            "collision_enabled",
            unreal.CollisionEnabled.QUERY_AND_PHYSICS,
        )
        box.set_editor_property("contribute_to_mass", True)
        boxes.append(box)
    agg_geom.set_editor_property("box_elems", boxes)
    agg_geom.set_editor_property("convex_elems", [])
    body_setup.set_editor_property("agg_geom", agg_geom)
    body_setup.set_editor_property(
        "collision_trace_flag",
        unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX,
    )
    box_count = len(agg_geom.get_editor_property("box_elems"))
    convex_count = len(agg_geom.get_editor_property("convex_elems"))
    trace_flag = str(body_setup.get_editor_property("collision_trace_flag"))
    asset_library.save_loaded_asset(proxy, False)
    saved_body_setup = proxy.get_editor_property("body_setup")
    saved_agg_geom = saved_body_setup.get_editor_property("agg_geom")
    collision_count = len(saved_agg_geom.get_editor_property("box_elems")) + len(
        saved_agg_geom.get_editor_property("convex_elems")
    )
    if collision_count != box_count:
        raise RuntimeError(
            "Saved V05 simple collision count does not match authored boxes"
        )

    physics_profile = asset_library.load_asset(PHYSICS_PROFILE_PATH)
    if physics_profile is None:
        raise RuntimeError(f"Missing {PHYSICS_PROFILE_PATH}")
    physics_profile.modify()
    physics_profile.set_editor_property("chassis_collision_mesh", proxy)
    asset_library.save_loaded_asset(physics_profile, False)

    report = {
        "status": "PASS" if collision_count >= 4 else "FAIL",
        "source": SOURCE_PATH,
        "proxy": proxy.get_path_name(),
        "collisionAuthoredBy": "BodySetup.AggGeom",
        "simpleCollisionCount": collision_count,
        "boxCount": box_count,
        "convexCount": convex_count,
        "collisionTraceFlag": trace_flag,
        "triangles": proxy.get_num_triangles(0),
        "boundsCm": {
            "min": [bounds.min.x, bounds.min.y, bounds.min.z],
            "max": [bounds.max.x, bounds.max.y, bounds.max.z],
        },
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)

    unreal.log(
        "V05_COLLISION_PROXY="
        f"{report['status']} proxy={proxy.get_path_name()} "
        f"simpleCollision={collision_count} boxes={box_count} "
        f"convex={convex_count} "
        f"report={REPORT_PATH}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("V05 collision proxy does not contain four hulls")


main()
