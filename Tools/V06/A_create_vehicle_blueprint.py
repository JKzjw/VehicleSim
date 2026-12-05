"""Create and register A's V06 MPV Blueprint and vehicle profile."""

import json
import math
import os

import unreal


MESH_ROOT = "/Game/VehicleSim/Art/Vehicles/V06_MPV/Meshes"
BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V06"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V06"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
PART_REPORT_PATH = "Docs/V06/Unreal部件导出.json"


def ensure_asset(path, asset_class, factory):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing
    package_path, name = path.rsplit("/", 1)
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
    raise AttributeError(f"Component not found: {property_name}")


def set_location(component, location):
    component.set_relative_location(unreal.Vector(*location), False, False)
    component.set_relative_rotation(unreal.Rotator(), False, False)
    component.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))


def make_part(
    part_id,
    component_name,
    motion,
    axis,
    max_value=0.0,
    enabled=True,
):
    part = unreal.VehiclePartDefinition()
    part.set_editor_property("part_id", part_id)
    part.set_editor_property("component_name", component_name)
    part.set_editor_property("motion_type", motion)
    part.set_editor_property("motion_axis", axis)
    part.set_editor_property("default_target", 0.0)
    part.set_editor_property("max_angle_degrees", max_value)
    part.set_editor_property("enabled", enabled)
    return part


def load_parts():
    report_path = os.path.join(
        unreal.Paths.project_dir(),
        PART_REPORT_PATH,
    )
    with open(report_path, "r", encoding="utf-8") as handle:
        return json.load(handle)["parts"]


def wheel_radius_from_mesh(mesh):
    bounds = mesh.get_bounding_box()
    minimum = bounds.min
    maximum = bounds.max
    extent = (maximum - minimum) * 0.5
    return max(extent.x, extent.z) / 100.0


def create_blueprint():
    vehicle_class = unreal.load_class(None, "/Script/VehicleSim.VehicleActor")
    if vehicle_class is None:
        raise RuntimeError("VehicleActor class unavailable")

    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if blueprint is None:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", vehicle_class)
        blueprint = ensure_asset(BP_PATH, unreal.Blueprint, factory)
    if blueprint is None:
        raise RuntimeError(f"Unable to create {BP_PATH}")

    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    parts = load_parts()

    specs = {
        "Body": ("V06_Body", "SM_V06_Body", "Body", False),
        "Hinge_Door_FL": (
            "V06_Door_FL",
            "SM_V06_Door_FL",
            "Door_FL",
            True,
        ),
        "Hinge_Door_FR": (
            "V06_Door_FR",
            "SM_V06_Door_FR",
            "Door_FR",
            True,
        ),
        "Hinge_Door_RL": (
            "V06_Door_RL",
            "SM_V06_Door_RL",
            "Door_RL",
            True,
        ),
        "Hinge_Door_RR": (
            "V06_Door_RR",
            "SM_V06_Door_RR",
            "Door_RR",
            True,
        ),
        "Hinge_Hood": ("V06_Hood", "SM_V06_Hood", "Hood", True),
        "Hinge_Trunk": ("V06_Trunk", "SM_V06_Trunk", "Trunk", True),
        "SteeringWheelPivot": (
            "V06_SteeringWheel",
            "SM_V06_SteeringWheel",
            "SteeringWheel",
            True,
        ),
        "WheelFL_Steer": (
            "V06_Wheel_FL",
            "SM_V06_Wheel_FL",
            "Wheel_FL",
            True,
        ),
        "WheelFR_Steer": (
            "V06_Wheel_FR",
            "SM_V06_Wheel_FR",
            "Wheel_FR",
            True,
        ),
        "WheelRL_Spin": (
            "V06_Wheel_RL",
            "SM_V06_Wheel_RL",
            "Wheel_RL",
            True,
        ),
        "WheelRR_Spin": (
            "V06_Wheel_RR",
            "SM_V06_Wheel_RR",
            "Wheel_RR",
            True,
        ),
    }

    wheel_radius = 0.35
    for pivot_name, (
        part_key,
        mesh_name,
        component_name,
        has_location,
    ) in specs.items():
        mesh = unreal.EditorAssetLibrary.load_asset(
            f"{MESH_ROOT}/{mesh_name}.{mesh_name}"
        )
        if mesh is None:
            raise RuntimeError(f"Missing V06 mesh: {mesh_name}")
        if part_key == "V06_Wheel_FL":
            wheel_radius = wheel_radius_from_mesh(mesh)

        pivot = get_component(cdo, pivot_name)
        location = parts[part_key]["unrealActorLocationCm"]
        set_location(pivot, location if has_location else (0, 0, 0))
        pivot.modify()

        mesh_component = get_component(cdo, component_name)
        mesh_component.set_static_mesh(mesh)
        set_location(mesh_component, (0, 0, 0))
        mesh_component.modify()

    cdo.set_editor_property("wheel_radius_meters", wheel_radius)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    cdo.set_editor_property("wheel_spin_direction", -1.0)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return blueprint, generated_class, wheel_radius


def create_profile(generated_class):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property(
        "data_asset_class",
        unreal.VehicleProfileDataAsset,
    )
    profile = ensure_asset(
        PROFILE_PATH,
        unreal.VehicleProfileDataAsset,
        factory,
    )
    if profile is None:
        raise RuntimeError(f"Unable to create {PROFILE_PATH}")

    body_mesh = unreal.EditorAssetLibrary.load_asset(
        f"{MESH_ROOT}/SM_V06_Body.SM_V06_Body"
    )
    profile.set_editor_property("asset_id", "V06")
    profile.set_editor_property("display_name", "V06 MPV")
    profile.set_editor_property("vehicle_class", "MPV")
    profile.set_editor_property("owner", "B")
    profile.set_editor_property("vehicle_blueprint", generated_class)
    profile.set_editor_property("body_mesh", body_mesh)
    profile.set_editor_property("enabled", True)
    profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PENDING_REVIEW,
    )

    parts = [
        make_part(
            unreal.VehiclePartId.BODY,
            "Body",
            unreal.VehiclePartMotionType.STATIC,
            unreal.VehicleMotionAxis.Z,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_FL,
            "Door_FL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -70.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_FR,
            "Door_FR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            70.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_RL,
            "Door_RL",
            unreal.VehiclePartMotionType.SLIDER,
            unreal.VehicleMotionAxis.Y,
            -70.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_RR,
            "Door_RR",
            unreal.VehiclePartMotionType.SLIDER,
            unreal.VehicleMotionAxis.Y,
            -70.0,
        ),
        make_part(
            unreal.VehiclePartId.HOOD,
            "Hood",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.X,
            55.0,
        ),
        make_part(
            unreal.VehiclePartId.TRUNK,
            "Trunk",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.X,
            80.0,
        ),
        make_part(
            unreal.VehiclePartId.WHEEL_FL,
            "Wheel_FL",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        make_part(
            unreal.VehiclePartId.WHEEL_FR,
            "Wheel_FR",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        make_part(
            unreal.VehiclePartId.WHEEL_RL,
            "Wheel_RL",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        make_part(
            unreal.VehiclePartId.WHEEL_RR,
            "Wheel_RR",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        make_part(
            unreal.VehiclePartId.STEERING_WHEEL,
            "SteeringWheel",
            unreal.VehiclePartMotionType.ROTATE,
            unreal.VehicleMotionAxis.X,
            180.0,
        ),
    ]
    profile.set_editor_property("parts", parts)
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)
    return profile


def register_profile(profile):
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if registry is None:
        raise RuntimeError(f"Missing registry: {REGISTRY_PATH}")
    existing = list(registry.get_editor_property("vehicle_profiles"))
    existing = [
        entry
        for entry in existing
        if not (
            hasattr(entry, "get_asset_name")
            and entry.get_asset_name() == "DA_VehicleProfile_V06"
        )
    ]
    existing.append(profile)
    registry.set_editor_property("vehicle_profiles", existing)
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)


def main():
    blueprint, generated_class, wheel_radius = create_blueprint()
    profile = create_profile(generated_class)
    register_profile(profile)
    unreal.log(
        "V06_A_INTEGRATION: "
        f"blueprint={blueprint.get_path_name()} "
        f"profile={profile.get_path_name()} "
        f"wheelRadiusM={wheel_radius:.6f}"
    )


main()
