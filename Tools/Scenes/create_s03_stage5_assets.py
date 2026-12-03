"""Create the V04 Blueprint, profiles, and scene registry for Stage 5."""

import json
import os

import unreal


VEHICLE_MESH_ROOT = "/Game/VehicleSim/Art/Vehicles/V04_Pickup/Meshes"
SCENE_ROOT = "/Game/VehicleSim/Art/Scenes/S03_Showroom"
BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V04"
VEHICLE_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V04"
SCENE_PROFILE_PATH = "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S03"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"


def split_asset_path(path):
    package_path, asset_name = path.rsplit("/", 1)
    return package_path, asset_name


def ensure_asset(path, asset_class, factory):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing
    package_path, asset_name = split_asset_path(path)
    unreal.EditorAssetLibrary.make_directory(package_path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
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


def create_vehicle_blueprint():
    vehicle_class = unreal.load_class(None, "/Script/VehicleSim.VehicleActor")
    if vehicle_class is None:
        raise RuntimeError("VehicleActor class is unavailable")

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

    report_file = os.path.join(
        unreal.Paths.project_dir(),
        "Docs",
        "V04",
        "Unreal部件导出.json",
    )
    with open(report_file, "r", encoding="utf-8") as handle:
        part_data = json.load(handle)["parts"]

    component_specs = {
        "Body": ("V04_Body", "SM_V04_Body", "Body", False),
        "Hinge_Door_FL": ("V04_Door_FL", "SM_V04_Door_FL", "Door_FL", True),
        "Hinge_Door_FR": ("V04_Door_FR", "SM_V04_Door_FR", "Door_FR", True),
        "Hinge_Door_RL": ("V04_Door_RL", "SM_V04_Door_RL", "Door_RL", True),
        "Hinge_Door_RR": ("V04_Door_RR", "SM_V04_Door_RR", "Door_RR", True),
        "Hinge_Hood": ("V04_Hood", "SM_V04_Hood", "Hood", True),
        "Hinge_Trunk": ("V04_Trunk", "SM_V04_Trunk", "Trunk", True),
        "SteeringWheelPivot": (
            "V04_SteeringWheel",
            "SM_V04_SteeringWheel",
            "SteeringWheel",
            True,
        ),
        "WheelFL_Steer": ("V04_Wheel_FL", "SM_V04_Wheel_FL", "Wheel_FL", True),
        "WheelFR_Steer": ("V04_Wheel_FR", "SM_V04_Wheel_FR", "Wheel_FR", True),
        "WheelRL_Spin": ("V04_Wheel_RL", "SM_V04_Wheel_RL", "Wheel_RL", True),
        "WheelRR_Spin": ("V04_Wheel_RR", "SM_V04_Wheel_RR", "Wheel_RR", True),
    }

    for pivot_name, (
        part_key,
        mesh_name,
        component_name,
        pivot_has_location,
    ) in component_specs.items():
        mesh_path = f"{VEHICLE_MESH_ROOT}/{mesh_name}.{mesh_name}"
        mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
        if mesh is None:
            raise RuntimeError(f"Missing V04 mesh: {mesh_path}")

        pivot = get_component(cdo, pivot_name)
        location = part_data[part_key]["unrealActorLocationCm"]
        set_location(pivot, location if pivot_has_location else (0, 0, 0))
        pivot.modify()

        mesh_component = get_component(cdo, component_name)
        mesh_component.set_static_mesh(mesh)
        set_location(mesh_component, (0, 0, 0))
        mesh_component.modify()

    cdo.set_editor_property("wheel_radius_meters", 0.47686)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    cdo.set_editor_property("wheel_spin_direction", -1.0)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return blueprint


def create_profiles(blueprint):
    vehicle_factory = unreal.DataAssetFactory()
    vehicle_factory.set_editor_property(
        "data_asset_class",
        unreal.VehicleProfileDataAsset,
    )
    vehicle_profile = ensure_asset(
        VEHICLE_PROFILE_PATH,
        unreal.VehicleProfileDataAsset,
        vehicle_factory,
    )
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    body_mesh = unreal.EditorAssetLibrary.load_asset(
        f"{VEHICLE_MESH_ROOT}/SM_V04_Body.SM_V04_Body"
    )
    vehicle_profile.set_editor_property("asset_id", "V04")
    vehicle_profile.set_editor_property("display_name", "V04 Pickup")
    vehicle_profile.set_editor_property("vehicle_class", "Pickup")
    vehicle_profile.set_editor_property("owner", "B")
    vehicle_profile.set_editor_property("vehicle_blueprint", generated_class)
    vehicle_profile.set_editor_property("body_mesh", body_mesh)
    vehicle_profile.set_editor_property("enabled", True)
    vehicle_profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PENDING_REVIEW,
    )
    unreal.EditorAssetLibrary.save_loaded_asset(vehicle_profile, False)

    scene_factory = unreal.DataAssetFactory()
    scene_factory.set_editor_property(
        "data_asset_class",
        unreal.SceneProfileDataAsset,
    )
    scene_profile = ensure_asset(
        SCENE_PROFILE_PATH,
        unreal.SceneProfileDataAsset,
        scene_factory,
    )
    scene_profile.set_editor_property("scene_id", "S03")
    scene_profile.set_editor_property("display_name", "VehicleSim Showroom")
    scene_profile.set_editor_property(
        "scene_type",
        unreal.VehicleSceneType.INDOOR,
    )
    scene_profile.set_editor_property("owner", "B")
    scene_profile.set_editor_property(
        "level",
        unreal.EditorAssetLibrary.load_asset(
            f"{SCENE_ROOT}/L_S03_Showroom.L_S03_Showroom"
        ),
    )
    scene_profile.set_editor_property(
        "default_spawn_tag",
        "S03_Spawn_Vehicle_A",
    )
    scene_profile.set_editor_property(
        "spawn_point_tags",
        ["S03_Spawn_Vehicle_A", "S03_Spawn_Vehicle_B"],
    )
    scene_profile.set_editor_property(
        "default_vehicle_ids",
        ["V04", "V04"],
    )
    scene_profile.set_editor_property("lighting_profile", "S03_Showroom")
    scene_profile.set_editor_property(
        "collision_profile",
        "EnvironmentStatic",
    )
    scene_profile.set_editor_property("enabled", True)
    scene_profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PENDING_REVIEW,
    )
    unreal.EditorAssetLibrary.save_loaded_asset(scene_profile, False)

    registry_factory = unreal.DataAssetFactory()
    registry_factory.set_editor_property(
        "data_asset_class",
        unreal.VehicleSceneRegistryDataAsset,
    )
    registry = ensure_asset(
        REGISTRY_PATH,
        unreal.VehicleSceneRegistryDataAsset,
        registry_factory,
    )
    registry.set_editor_property("vehicle_profiles", [vehicle_profile])
    registry.set_editor_property("scene_profiles", [scene_profile])
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)

    return vehicle_profile, scene_profile, registry


def main():
    blueprint = create_vehicle_blueprint()
    vehicle_profile, scene_profile, registry = create_profiles(blueprint)
    unreal.log(
        "STAGE5_ASSETS: "
        f"blueprint={blueprint.get_path_name()} "
        f"vehicle={vehicle_profile.get_path_name()} "
        f"scene={scene_profile.get_path_name()} "
        f"registry={registry.get_path_name()}"
    )


main()
