"""Inspect the V04 runtime collision proxy without modifying it."""

import unreal


PROXY_PATH = "/Game/VehicleSim/Data/Collision/SM_V04_PhysicsProxy"


mesh = unreal.EditorAssetLibrary.load_asset(PROXY_PATH)
if not isinstance(mesh, unreal.StaticMesh):
    raise RuntimeError(f"Missing static mesh {PROXY_PATH}")

bounds = mesh.get_bounding_box()
unreal.log(
    "V04_PROXY_BOUNDS="
    f"min=({bounds.min.x:.3f},{bounds.min.y:.3f},{bounds.min.z:.3f}) "
    f"max=({bounds.max.x:.3f},{bounds.max.y:.3f},{bounds.max.z:.3f})"
)

body_setup = mesh.get_editor_property("body_setup")
unreal.log(f"V04_PROXY_BODY_SETUP={body_setup}")
if body_setup:
    agg_geom = body_setup.get_editor_property("agg_geom")
    boxes = agg_geom.get_editor_property("box_elems")
    for index, box in enumerate(boxes):
        center = box.get_editor_property("center")
        extent = (
            box.get_editor_property("x"),
            box.get_editor_property("y"),
            box.get_editor_property("z"),
        )
        unreal.log(
            f"V04_PROXY_BOX[{index}] "
            f"center=({center.x:.3f},{center.y:.3f},{center.z:.3f}) "
            f"size=({extent[0]:.3f},{extent[1]:.3f},{extent[2]:.3f})"
        )
