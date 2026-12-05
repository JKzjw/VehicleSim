"""Inspect S03 visual and collision proxy meshes without modifying them."""

import unreal


MESH_PATHS = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Meshes/SM_S03_Showroom",
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Collision/SM_S03_Collision",
)


for mesh_path in MESH_PATHS:
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
    if not isinstance(mesh, unreal.StaticMesh):
        unreal.log_error(f"S03_INSPECT missing static mesh {mesh_path}")
        continue

    bounds = mesh.get_bounding_box()
    body_setup = mesh.get_editor_property("body_setup")
    unreal.log(
        "S03_MESH "
        f"path={mesh_path} "
        f"min=({bounds.min.x:.3f},{bounds.min.y:.3f},{bounds.min.z:.3f}) "
        f"max=({bounds.max.x:.3f},{bounds.max.y:.3f},{bounds.max.z:.3f}) "
        f"body_setup={body_setup}"
    )
    if not body_setup:
        continue

    try:
        trace_flag = body_setup.get_editor_property("collision_trace_flag")
    except Exception as error:
        trace_flag = f"unavailable: {error}"
    agg_geom = body_setup.get_editor_property("agg_geom")
    element_counts = {}
    for property_name in (
        "box_elems",
        "convex_elems",
        "sphere_elems",
        "sphyl_elems",
        "tapered_capsule_elems",
    ):
        try:
            element_counts[property_name] = len(
                agg_geom.get_editor_property(property_name)
            )
        except Exception:
            element_counts[property_name] = "missing"
    unreal.log(
        "S03_MESH_COLLISION "
        f"path={mesh_path} trace_flag={trace_flag} "
        f"elements={element_counts}"
    )
