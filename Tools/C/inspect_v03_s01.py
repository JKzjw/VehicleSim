"""Inspect V03 Chaos inputs and the S01 Garage physics layout."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_V03_S01_2026-12-10"
    / "asset_audit.json"
)
ASSET_LIBRARY = unreal.EditorAssetLibrary
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

V03_PHYSICS = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V03"
V03_PROFILE = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03"
V03_BLUEPRINT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
V03_COLLISION = (
    "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/"
    "Collision/SM_V03_Collision"
)
S01_LEVEL = "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"

PHYSICS_PROPERTIES = (
    "mass_kg",
    "center_of_mass",
    "chassis_width_cm",
    "chassis_height_cm",
    "chassis_floor_clearance_cm",
    "b_center_chassis_collision_x",
    "chassis_collision_center_x_cm",
    "chassis_collision_mesh",
    "drag_coefficient",
    "downforce_coefficient",
    "max_engine_torque_nm",
    "max_engine_rpm",
    "engine_idle_rpm",
    "max_brake_torque_nm",
    "max_handbrake_torque_nm",
    "front_tire_friction",
    "rear_tire_friction",
    "front_suspension_stiffness",
    "rear_suspension_stiffness",
    "front_suspension_damping",
    "rear_suspension_damping",
    "wheel_load_ratio",
    "max_steering_angle_degrees",
    "front_left_wheel_offset",
    "front_right_wheel_offset",
    "rear_left_wheel_offset",
    "rear_right_wheel_offset",
    "wheel_radius_cm",
    "wheel_width_cm",
    "wheel_mass_kg",
)

PROFILE_PROPERTIES = (
    "asset_id",
    "display_name",
    "vehicle_class",
    "owner",
    "vehicle_blueprint",
    "body_mesh",
    "physics_profile",
    "b_enabled",
    "status",
)


def value_text(value):
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    try:
        return [float(value.x), float(value.y), float(value.z)]
    except Exception:
        return str(value)


def property_map(asset, names):
    result = {}
    for name in names:
        try:
            result[name] = value_text(asset.get_editor_property(name))
        except Exception as error:
            result[name] = {"error": str(error)}
    return result


def mesh_record(mesh):
    if not isinstance(mesh, unreal.StaticMesh):
        return {"error": "missing"}
    bounds = mesh.get_bounding_box()
    return {
        "path": mesh.get_path_name(),
        "triangles": mesh.get_num_triangles(0),
        "vertices": mesh.get_num_vertices(0),
        "boundsMin": value_text(bounds.min),
        "boundsMax": value_text(bounds.max),
        "dimensionsCm": [
            float(bounds.max.x - bounds.min.x),
            float(bounds.max.y - bounds.min.y),
            float(bounds.max.z - bounds.min.z),
        ],
    }


def component_record(component):
    row = {
        "name": component.get_name(),
        "class": component.get_class().get_name(),
    }
    for property_name in (
        "relative_location",
        "relative_rotation",
        "relative_scale3d",
        "static_mesh",
    ):
        try:
            row[property_name] = value_text(
                component.get_editor_property(property_name)
            )
        except Exception as error:
            row[property_name] = {"error": str(error)}
    try:
        world_location = component.get_world_location()
        row["worldLocation"] = value_text(world_location)
    except Exception as error:
        row["worldLocationError"] = str(error)
    try:
        bounds_origin, bounds_extent = component.get_local_bounds()
        row["localBoundsOrigin"] = value_text(bounds_origin)
        row["localBoundsExtent"] = value_text(bounds_extent)
    except Exception as error:
        row["boundsError"] = str(error)
    return row


def actor_bounds(actor):
    origin, extent = actor.get_actor_bounds(False)
    return {
        "origin": value_text(origin),
        "extent": value_text(extent),
    }


def process_v03():
    physics = ASSET_LIBRARY.load_asset(V03_PHYSICS)
    profile = ASSET_LIBRARY.load_asset(V03_PROFILE)
    blueprint = ASSET_LIBRARY.load_asset(V03_BLUEPRINT)
    collision = ASSET_LIBRARY.load_asset(V03_COLLISION)
    if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        raise RuntimeError(f"Missing {V03_PHYSICS}")
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        raise RuntimeError(f"Missing {V03_PROFILE}")
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError(f"Missing {V03_BLUEPRINT}")

    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    components = []
    for component in cdo.get_components_by_class(
        unreal.StaticMeshComponent
    ):
        components.append(component_record(component))
    scene_components = [
        component_record(component)
        for component in cdo.get_components_by_class(unreal.SceneComponent)
    ]
    visual_components = [
        row for row in components
        if row["name"] != "VehicleRoot"
    ]

    collision_record = mesh_record(collision)
    if isinstance(collision, unreal.StaticMesh):
        try:
            body_setup = collision.get_editor_property("body_setup")
            aggregate = body_setup.get_editor_property("agg_geom")
            collision_record["simpleBoxes"] = len(
                aggregate.get_editor_property("box_elems")
            )
            collision_record["simpleConvex"] = len(
                aggregate.get_editor_property("convex_elems")
            )
            collision_record["traceFlag"] = str(
                body_setup.get_editor_property("collision_trace_flag")
            )
        except Exception as error:
            collision_record["bodySetupError"] = str(error)

    return {
        "physics": property_map(physics, PHYSICS_PROPERTIES),
        "profile": property_map(profile, PROFILE_PROPERTIES),
        "blueprint": {
            "path": blueprint.get_path_name(),
            "staticMeshComponents": components,
            "componentCount": len(components),
            "visualComponentCount": len(visual_components),
            "sceneComponents": scene_components,
        },
        "collision": collision_record,
        "checks": {
            "twelveVisualComponents": len(visual_components) == 12,
            "collisionMeshPresent": isinstance(collision, unreal.StaticMesh),
            "physicsProfileLoaded": physics is not None,
            "profileLoaded": profile is not None,
            "blueprintGenerated": generated_class is not None,
        },
    }


def process_s01():
    if not LEVEL_SUBSYSTEM.load_level(S01_LEVEL):
        raise RuntimeError(f"Unable to load {S01_LEVEL}")
    actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
    rows = []
    for actor in actors:
        row = {
            "label": actor.get_actor_label(),
            "class": actor.get_class().get_name(),
            "location": value_text(actor.get_actor_location()),
            "rotation": value_text(actor.get_actor_rotation()),
            "scale": value_text(actor.get_actor_scale3d()),
            "tags": [str(tag) for tag in actor.get_editor_property("tags")],
            "bounds": actor_bounds(actor),
        }
        if isinstance(actor, unreal.StaticMeshActor):
            component = actor.static_mesh_component
            mesh = component.get_editor_property("static_mesh")
            row["mesh"] = mesh.get_path_name() if mesh else None
            row["collisionEnabled"] = str(
                component.get_collision_enabled()
            )
            row["collisionProfile"] = str(
                component.get_collision_profile_name()
            )
        rows.append(row)
    spawns = [
        row for row in rows if row["class"] == "PlayerStart"
    ]
    cameras = [
        row for row in rows if row["class"] == "CameraActor"
    ]
    collision_actors = [
        row for row in rows
        if "Collision" in row["label"] and row.get("mesh")
    ]
    return {
        "level": S01_LEVEL,
        "actorCount": len(rows),
        "spawns": spawns,
        "cameras": cameras,
        "collisionActors": collision_actors,
        "actors": rows,
        "checks": {
            "twoSpawns": len(spawns) == 2,
            "spawnTagsPersisted": all(
                row["label"] in row["tags"] for row in spawns
            ),
            "fiveCameras": len(cameras) == 5,
            "collisionActorPresent": len(collision_actors) == 1,
        },
    }


report = {
    "v03": process_v03(),
    "s01": process_s01(),
}
report["status"] = (
    "PASS"
    if all(report["v03"]["checks"].values())
    and all(report["s01"]["checks"].values())
    else "FAIL"
)
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"C_V03_S01_ASSET_AUDIT={report['status']} report={REPORT_PATH}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
