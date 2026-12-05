"""Create A's V05 vehicle Blueprint, profile, and registry entry."""

import json
import os

import unreal


MESH_ROOT = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/Meshes"
BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"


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
    max_angle=0.0,
    enabled=True,
):
    part = unreal.VehiclePartDefinition()
    part.set_editor_property("part_id", part_id)
    part.set_editor_property("component_name", component_name)
    part.set_editor_property("motion_type", motion)
    part.set_editor_property("motion_axis", axis)
    part.set_editor_property("default_target", 0.0)
    part.set_editor_property("max_angle_degrees", max_angle)
    part.set_editor_property("enabled", enabled)
    return part


def create_blueprint():
    vehicle_class = unreal.load_class(None, "/Script/VehicleSim.VehicleActor")
    if vehicle_class is None:
        raise RuntimeError("VehicleActor class unavailable")

    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if blueprint is None:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", vehicle_class)
        blueprint = ensure_asset(BP_PATH, unreal.Blueprint, factory)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)

    report_path = os.path.join(
        unreal.Paths.project_dir(),
        "Docs",
        "V05",
        "Unreal部件导出.json",
    )
    with open(report_path, "r", encoding="utf-8") as handle:
        parts = json.load(handle)["parts"]

    specs = {
        "Body": ("V05_Body", "SM_V05_Body", "Body", False),
        "Hinge_Door_FL": ("V05_Door_FL", "SM_V05_Door_FL", "Door_FL", True),
        "Hinge_Door_FR": ("V05_Door_FR", "SM_V05_Door_FR", "Door_FR", True),
        "Hinge_Trunk": ("V05_Trunk", "SM_V05_Trunk", "Trunk", True),
        "SteeringWheelPivot": (
            "V05_SteeringWheel",
            "SM_V05_SteeringWheel",
            "SteeringWheel",
            True,
        ),
        "WheelFL_Steer": ("V05_Wheel_FL", "SM_V05_Wheel_FL", "Wheel_FL", True),
        "WheelFR_Steer": ("V05_Wheel_FR", "SM_V05_Wheel_FR", "Wheel_FR", True),
        "WheelRL_Spin": ("V05_Wheel_RL", "SM_V05_Wheel_RL", "Wheel_RL", True),
        "WheelRR_Spin": ("V05_Wheel_RR", "SM_V05_Wheel_RR", "Wheel_RR", True),
    }

    for pivot_name, (part_key, mesh_name, component_name, has_location) in specs.items():
        mesh = unreal.EditorAssetLibrary.load_asset(
            f"{MESH_ROOT}/{mesh_name}.{mesh_name}"
        )
        if mesh is None:
            raise RuntimeError(f"Missing V05 mesh: {mesh_name}")
        pivot = get_component(cdo, pivot_name)
        location = parts[part_key]["unrealActorLocationCm"]
        set_location(pivot, location if has_location else (0, 0, 0))
        pivot.modify()
        mesh_component = get_component(cdo, component_name)
        mesh_component.set_static_mesh(mesh)
        set_location(mesh_component, (0, 0, 0))
        mesh_component.modify()

    for missing_name in ("Door_RL", "Door_RR", "Hood"):
        component = get_component(cdo, missing_name)
        component.set_visibility(False, True)
        component.modify()

    cdo.set_editor_property("wheel_radius_meters", 0.3369)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    cdo.set_editor_property("wheel_spin_direction", -1.0)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return blueprint, generated_class


def create_profile(blueprint, generated_class):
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
    body_mesh = unreal.EditorAssetLibrary.load_asset(
        f"{MESH_ROOT}/SM_V05_Body.SM_V05_Body"
    )
    profile.set_editor_property("asset_id", "V05")
    profile.set_editor_property("display_name", "V05 SportsCar")
    profile.set_editor_property("vehicle_class", "SportsCar")
    profile.set_editor_property("owner", "B")
    profile.set_editor_property("vehicle_blueprint", generated_class)
    profile.set_editor_property("body_mesh", body_mesh)
    profile.set_editor_property("enabled", True)
    profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PENDING_REVIEW,
    )

    body = make_part(
        unreal.VehiclePartId.BODY,
        "Body",
        unreal.VehiclePartMotionType.STATIC,
        unreal.VehicleMotionAxis.Z,
    )
    door_fl = make_part(
        unreal.VehiclePartId.DOOR_FL,
        "Door_FL",
        unreal.VehiclePartMotionType.HINGE,
        unreal.VehicleMotionAxis.Z,
        -60.0,
    )
    door_fr = make_part(
        unreal.VehiclePartId.DOOR_FR,
        "Door_FR",
        unreal.VehiclePartMotionType.HINGE,
        unreal.VehicleMotionAxis.Z,
        60.0,
    )
    trunk = make_part(
        unreal.VehiclePartId.TRUNK,
        "Trunk",
        unreal.VehiclePartMotionType.HINGE,
        unreal.VehicleMotionAxis.Y,
        55.0,
    )
    wheel_fl = make_part(
        unreal.VehiclePartId.WHEEL_FL,
        "Wheel_FL",
        unreal.VehiclePartMotionType.STEER_SPIN,
        unreal.VehicleMotionAxis.Y,
    )
    wheel_fr = make_part(
        unreal.VehiclePartId.WHEEL_FR,
        "Wheel_FR",
        unreal.VehiclePartMotionType.STEER_SPIN,
        unreal.VehicleMotionAxis.Y,
    )
    wheel_rl = make_part(
        unreal.VehiclePartId.WHEEL_RL,
        "Wheel_RL",
        unreal.VehiclePartMotionType.SPIN,
        unreal.VehicleMotionAxis.Y,
    )
    wheel_rr = make_part(
        unreal.VehiclePartId.WHEEL_RR,
        "Wheel_RR",
        unreal.VehiclePartMotionType.SPIN,
        unreal.VehicleMotionAxis.Y,
    )
    steering = make_part(
        unreal.VehiclePartId.STEERING_WHEEL,
        "SteeringWheel",
        unreal.VehiclePartMotionType.ROTATE,
        unreal.VehicleMotionAxis.X,
        180.0,
    )
    hood = make_part(
        unreal.VehiclePartId.HOOD,
        "Hood",
        unreal.VehiclePartMotionType.HINGE,
        unreal.VehicleMotionAxis.Y,
        enabled=False,
    )
    door_rl = make_part(
        unreal.VehiclePartId.DOOR_RL,
        "Door_RL",
        unreal.VehiclePartMotionType.HINGE,
        unreal.VehicleMotionAxis.Z,
        enabled=False,
    )
    door_rr = make_part(
        unreal.VehiclePartId.DOOR_RR,
        "Door_RR",
        unreal.VehiclePartMotionType.HINGE,
        unreal.VehicleMotionAxis.Z,
        enabled=False,
    )
    profile.set_editor_property(
        "parts",
        [
            body,
            door_fl,
            door_fr,
            trunk,
            wheel_fl,
            wheel_fr,
            wheel_rl,
            wheel_rr,
            steering,
            hood,
            door_rl,
            door_rr,
        ],
    )
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)
    return profile


def register_profile(profile):
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if registry is None:
        raise RuntimeError(f"Missing registry: {REGISTRY_PATH}")
    existing = list(registry.get_editor_property("vehicle_profiles"))
    if not any(
        entry.get_asset_name() == "DA_VehicleProfile_V05"
        for entry in existing
        if hasattr(entry, "get_asset_name")
    ):
        existing.append(profile)
    registry.set_editor_property("vehicle_profiles", existing)
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)


def bind_profile_to_blueprint(blueprint, generated_class, profile):
    cdo = unreal.get_default_object(generated_class)
    cdo.set_editor_property("vehicle_profile", profile)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)


def main():
    blueprint, generated_class = create_blueprint()
    profile = create_profile(blueprint, generated_class)
    bind_profile_to_blueprint(blueprint, generated_class, profile)
    register_profile(profile)
    unreal.log(
        "V05_A_INTEGRATION: "
        f"blueprint={blueprint.get_path_name()} profile={profile.get_path_name()}"
    )


main()
