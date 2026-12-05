"""Verify the V05 physics profile, Blueprint, and collision mesh bindings."""

import json
import os

import unreal


PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"
VEHICLE_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
EXPECTED_COLLISION = "V05"
EXPECTED_PHYSICS_COLLISION = "SM_V05_PhysicsProxy"


def object_path(value):
    if not value:
        return ""
    return value.get_path_name()


def vector_values(value):
    return [value.x, value.y, value.z]


def main():
    profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
    vehicle_profile = unreal.EditorAssetLibrary.load_asset(
        VEHICLE_PROFILE_PATH
    )
    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
    if profile is None or vehicle_profile is None or blueprint is None:
        raise RuntimeError("Missing V05 physics, profile, or Blueprint asset")

    collision = profile.get_editor_property("chassis_collision_mesh")
    collision_path = object_path(collision)
    profile_physics = vehicle_profile.get_editor_property("physics_profile")
    profile_physics_path = object_path(profile_physics)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    blueprint_vehicle_profile = cdo.get_editor_property("vehicle_profile")

    values = {
        "massKg": profile.get_editor_property("mass_kg"),
        "centerOfMass": vector_values(
            profile.get_editor_property("center_of_mass")
        ),
        "chassisWidthCm": profile.get_editor_property("chassis_width_cm"),
        "chassisHeightCm": profile.get_editor_property("chassis_height_cm"),
        "chassisFloorClearanceCm": profile.get_editor_property(
            "chassis_floor_clearance_cm"
        ),
        "frontLeftWheelOffset": vector_values(
            profile.get_editor_property("front_left_wheel_offset")
        ),
        "frontRightWheelOffset": vector_values(
            profile.get_editor_property("front_right_wheel_offset")
        ),
        "rearLeftWheelOffset": vector_values(
            profile.get_editor_property("rear_left_wheel_offset")
        ),
        "rearRightWheelOffset": vector_values(
            profile.get_editor_property("rear_right_wheel_offset")
        ),
        "wheelRadiusCm": profile.get_editor_property("wheel_radius_cm"),
        "wheelWidthCm": profile.get_editor_property("wheel_width_cm"),
        "maxEngineTorqueNm": profile.get_editor_property(
            "max_engine_torque_nm"
        ),
        "maxBrakeTorqueNm": profile.get_editor_property(
            "max_brake_torque_nm"
        ),
        "frontTireFriction": profile.get_editor_property(
            "front_tire_friction"
        ),
        "rearTireFriction": profile.get_editor_property(
            "rear_tire_friction"
        ),
        "wheelLoadRatio": profile.get_editor_property(
            "wheel_load_ratio"
        ),
        "maxSteeringAngleDegrees": profile.get_editor_property(
            "max_steering_angle_degrees"
        ),
    }

    collision_body_setup = collision.get_editor_property("body_setup")
    collision_agg_geom = collision_body_setup.get_editor_property("agg_geom")
    collision_box_count = len(
        collision_agg_geom.get_editor_property("box_elems")
    )
    collision_convex_count = len(
        collision_agg_geom.get_editor_property("convex_elems")
    )
    simple_collision_count = (
        collision_box_count + collision_convex_count
    )

    checks = {
        "profileClass": isinstance(
            profile,
            unreal.VehiclePhysicsProfileDataAsset,
        ),
        "profileBoundToVehicle": profile_physics_path == PROFILE_PATH + "." + PROFILE_PATH.rsplit("/", 1)[1],
        "blueprintBoundToVehicleProfile": object_path(
            blueprint_vehicle_profile
        ) == VEHICLE_PROFILE_PATH + "." + VEHICLE_PROFILE_PATH.rsplit("/", 1)[1],
        "collisionMeshIsV05": EXPECTED_COLLISION in collision_path,
        "collisionMeshIsCPhysicsProxy": (
            EXPECTED_PHYSICS_COLLISION in collision_path
        ),
        "collisionTriangles48": collision.get_num_triangles(0) == 48,
        "simpleCollisionAtLeast4": simple_collision_count >= 4,
        "floorClearance12Cm": abs(
            values["chassisFloorClearanceCm"] - 12.0
        ) <= 0.01,
        "mass1995Kg": abs(values["massKg"] - 1995.0) <= 0.01,
        "wheelLoadRatio05": abs(
            values["wheelLoadRatio"] - 0.5
        ) <= 0.01,
        "torqueCalibrated900Nm": abs(
            values["maxEngineTorqueNm"] - 900.0
        ) <= 0.01,
        "frontFrictionCalibrated12": abs(
            values["frontTireFriction"] - 1.2
        ) <= 0.01,
        "rearFrictionCalibrated14": abs(
            values["rearTireFriction"] - 1.4
        ) <= 0.01,
        "centerOfMassX20Cm": abs(
            values["centerOfMass"][0] - 20.0
        ) <= 0.01,
        "centerOfMassZ25Cm": abs(
            values["centerOfMass"][2] - 25.0
        ) <= 0.01,
        "steeringCalibrated18Deg": abs(
            values["maxSteeringAngleDegrees"] - 18.0
        ) <= 0.01,
    }
    report = {
        "status": "PASS" if all(checks.values()) else "FAIL",
        "profile": profile.get_path_name(),
        "vehicleProfile": vehicle_profile.get_path_name(),
        "blueprint": blueprint.get_path_name(),
        "collisionMesh": collision_path,
        "collisionTriangles": collision.get_num_triangles(0),
        "simpleCollisionCount": simple_collision_count,
        "simpleCollisionBoxCount": collision_box_count,
        "simpleCollisionConvexCount": collision_convex_count,
        "values": values,
        "checks": checks,
    }

    report_path = os.path.join(
        unreal.Paths.project_dir(),
        "Docs",
        "Reports",
        "C",
        "V05PhysicsIntegration.json",
    )
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    unreal.log(
        "V05_PHYSICS_VERIFY="
        f"{report['status']} report={report_path} "
        f"collision={collision_path} checks={checks}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("V05 physics integration verification failed")


main()
