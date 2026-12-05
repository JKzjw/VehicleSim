"""Audit the V04 Blueprint hierarchy and physics-facing defaults."""

import json
import os

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V04"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V04"
DATA_ROOTS = (
    "/Game/VehicleSim/Data/Physics",
    "/Game/VehicleSim/Data/Vehicles",
)


PROPERTY_NAMES = (
    "mass",
    "mass_kg",
    "masskg",
    "center_of_mass",
    "center_of_mass_offset",
    "center_of_mass_offset_cm",
    "b_enable_center_of_mass_override",
    "center_of_mass_override",
    "chassis_width",
    "chassis_height",
    "chassis_width_cm",
    "chassis_height_cm",
    "chassis_collision_mesh",
    "suspension_stiffness_front",
    "suspension_stiffness_rear",
    "suspension_damping_front",
    "suspension_damping_rear",
    "front_suspension_stiffness",
    "rear_suspension_stiffness",
    "front_suspension_damping",
    "rear_suspension_damping",
    "suspension_travel_cm",
    "spring_rate",
    "spring_preload",
    "suspension_max_raise",
    "suspension_max_drop",
    "wheel_radius",
    "wheel_radius_meters",
    "wheel_radius_cm",
    "wheel_width_cm",
    "wheel_mass_kg",
    "wheel_base",
    "wheelbase",
    "max_engine_torque_nm",
    "max_engine_rpm",
    "engine_idle_rpm",
    "max_brake_torque_nm",
    "max_handbrake_torque_nm",
    "tire_friction_front",
    "tire_friction_rear",
    "front_tire_friction",
    "rear_tire_friction",
    "engine_torque",
    "max_steering_angle_degrees",
    "max_front_wheel_steer_angle_degrees",
    "steering_wheel_rotation_multiplier",
    "wheel_spin_direction",
    "drag_coefficient",
    "downforce_coefficient",
    "front_left_wheel_offset",
    "front_right_wheel_offset",
    "rear_left_wheel_offset",
    "rear_right_wheel_offset",
    "b_mechanical_sim_enabled",
    "b_suspension_enabled",
    "b_wheel_friction_enabled",
    "vehicle_profile",
    "vehicle_physics_component",
)


def safe_get(obj, property_name):
    try:
        value = obj.get_editor_property(property_name)
    except Exception:
        return None
    return normalize(value)


def normalize(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, unreal.Vector):
        return [value.x, value.y, value.z]
    if isinstance(value, unreal.Rotator):
        return [value.pitch, value.yaw, value.roll]
    if isinstance(value, unreal.Name):
        return str(value)
    if isinstance(value, unreal.Text):
        return str(value)
    if isinstance(value, list):
        return [normalize(item) for item in value]
    if hasattr(value, "get_path_name"):
        try:
            return value.get_path_name()
        except Exception:
            pass
    if hasattr(value, "get_name"):
        try:
            return value.get_name()
        except Exception:
            pass
    return repr(value)


def split_asset_path(path):
    package_path, name = path.rsplit("/", 1)
    return package_path, name


def ensure_asset(path, asset_class, factory):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing
    package_path, name = split_asset_path(path)
    unreal.EditorAssetLibrary.make_directory(package_path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name,
        package_path,
        asset_class,
        factory,
    )


def get_component(owner, property_name):
    direct = getattr(owner, property_name, None)
    if direct is not None:
        return direct
    normalized = property_name.replace("_", "").lower()
    for component in owner.get_components_by_class(unreal.SceneComponent):
        if component.get_name().replace("_", "").lower() == normalized:
            return component
    return None


def component_record(component):
    record = {
        "name": component.get_name(),
        "class": component.get_class().get_name(),
    }
    for prop_name, key in (
        ("relative_location", "relativeLocation"),
        ("relative_rotation", "relativeRotation"),
        ("relative_scale", "relativeScale"),
    ):
        value = safe_get(component, prop_name)
        if value is not None:
            record[key] = value

    parent = component.get_attach_parent()
    record["parent"] = parent.get_name() if parent else None

    if isinstance(component, unreal.StaticMeshComponent):
        mesh = safe_get(component, "static_mesh")
        record["staticMesh"] = mesh
        collision_enabled = safe_get(component, "collision_enabled")
        if collision_enabled is not None:
            record["collisionEnabled"] = str(collision_enabled)
        try:
            bounds = component.bounds
            record["boundsOrigin"] = [
                bounds.origin.x,
                bounds.origin.y,
                bounds.origin.z,
            ]
            record["boundsExtent"] = [
                bounds.box_extent.x,
                bounds.box_extent.y,
                bounds.box_extent.z,
            ]
        except Exception:
            pass

    properties = {}
    for prop_name in PROPERTY_NAMES:
        value = safe_get(component, prop_name)
        if value is not None:
            properties[prop_name] = value
    record["physicsProperties"] = properties
    return record


def list_data_assets():
    assets = []
    for root in DATA_ROOTS:
        for path in unreal.EditorAssetLibrary.list_assets(
            root,
            recursive=True,
            include_folder=False,
        ):
            asset = unreal.EditorAssetLibrary.load_asset(path)
            if not asset:
                continue
            record = {
                "path": path,
                "class": asset.get_class().get_name(),
            }
            properties = {}
            for prop_name in PROPERTY_NAMES:
                value = safe_get(asset, prop_name)
                if value is not None:
                    properties[prop_name] = value
            record["physicsProperties"] = properties
            assets.append(record)
    return assets


def main():
    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if blueprint is None:
        raise RuntimeError(f"Missing V04 Blueprint: {BP_PATH}")

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        raise RuntimeError("V04 Blueprint has no generated class")
    cdo = unreal.get_default_object(generated_class)

    component_objects = {}
    for component_class in (unreal.SceneComponent, unreal.ActorComponent):
        for component in cdo.get_components_by_class(component_class):
            component_objects[component.get_name()] = component
    components = [
        component_record(component)
        for component in component_objects.values()
    ]
    component_by_name = {
        component["name"]: component
        for component in components
    }

    wheel_names = (
        "WheelFL_Steer",
        "WheelFR_Steer",
        "WheelRL_Spin",
        "WheelRR_Spin",
    )
    wheel_centers = {
        name: component_by_name.get(name, {}).get("relativeLocation")
        for name in wheel_names
    }

    front = [wheel_centers["WheelFL_Steer"], wheel_centers["WheelFR_Steer"]]
    rear = [wheel_centers["WheelRL_Spin"], wheel_centers["WheelRR_Spin"]]
    derived = {}
    if all(isinstance(value, list) and len(value) == 3 for value in front + rear):
        derived["wheelbaseCm"] = abs(
            ((front[0][0] + front[1][0]) * 0.5)
            - ((rear[0][0] + rear[1][0]) * 0.5)
        )
        derived["frontTrackCm"] = abs(front[0][1] - front[1][1])
        derived["rearTrackCm"] = abs(rear[0][1] - rear[1][1])
        derived["recommendedCenterOfMassXYCm"] = [
            ((front[0][0] + front[1][0]) * 0.5)
            + (((rear[0][0] + rear[1][0]) * 0.5)
               - ((front[0][0] + front[1][0]) * 0.5)) * 0.5,
            ((front[0][1] + front[1][1] + rear[0][1] + rear[1][1]) * 0.25),
        ]

    cdo_properties = {}
    for prop_name in PROPERTY_NAMES:
        value = safe_get(cdo, prop_name)
        if value is not None:
            cdo_properties[prop_name] = value

    profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
    profile_record = None
    if profile:
        profile_record = {
            "path": profile.get_path_name(),
            "class": profile.get_class().get_name(),
            "physicsProperties": {
                prop_name: safe_get(profile, prop_name)
                for prop_name in PROPERTY_NAMES
                if safe_get(profile, prop_name) is not None
            },
        }

    report = {
        "blueprint": blueprint.get_path_name(),
        "generatedClass": generated_class.get_path_name(),
        "cdoProperties": cdo_properties,
        "wheelCenters": wheel_centers,
        "derivedGeometry": derived,
        "profile": profile_record,
        "components": components,
        "dataAssets": list_data_assets(),
    }

    output_dir = os.path.join(unreal.Paths.project_saved_dir(), "V04")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "A_V04PhysicsAudit.json")
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

    unreal.log(
        "V04_PHYSICS_AUDIT: "
        f"output={output_path} "
        f"wheelbase={derived.get('wheelbaseCm')} "
        f"frontTrack={derived.get('frontTrackCm')} "
        f"rearTrack={derived.get('rearTrackCm')}"
    )


main()
