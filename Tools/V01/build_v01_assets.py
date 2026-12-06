"""Build V01 materials, physics profile, vehicle Blueprint, and registry data."""

import json
import os
import re

import unreal


SOURCE_TEXTURE_DIR = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\02_解包\textures"
)
PREVIEW_TEXTURE = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\03_预览图\V01_Sedan_studio_hero.png"
)
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V01"
PHYSICS_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V01"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V01",
    "integration_build.json",
)

PART_NAMES = (
    "Body",
    "Door_FL",
    "Door_FR",
    "Door_RL",
    "Door_RR",
    "Hood",
    "Trunk",
    "Wheel_FL",
    "Wheel_FR",
    "Wheel_RL",
    "Wheel_RR",
    "SteeringWheel",
)

PIVOTS = {
    "Hinge_Door_FL": (112.3621, -70.0, 82.0),
    "Hinge_Door_FR": (112.3622, 70.0, 82.0),
    "Hinge_Door_RL": (-119.4536, -70.0, 82.0),
    "Hinge_Door_RR": (-119.4536, 70.0, 82.0),
    "Hinge_Hood": (73.8304, -0.0176, 82.0),
    "Hinge_Trunk": (-84.5691, -0.0176, 82.0),
    "SteeringWheelPivot": (34.5315, 34.8219, 76.0995),
    "WheelFL_Steer": (129.4496, -71.9176, 30.5644),
    "WheelFR_Steer": (129.4496, 71.9176, 30.5644),
    "WheelRL_Spin": (-129.4496, -71.9176, 30.5644),
    "WheelRR_Spin": (-129.4496, 71.9176, 30.5644),
}


def ensure_directory(path):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Asset"


def ensure_asset(path, asset_class, factory):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing
    package_path, asset_name = path.rsplit("/", 1)
    ensure_directory(package_path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        package_path,
        asset_class,
        factory,
    )


def import_texture(filename, prefix):
    stem = os.path.splitext(os.path.basename(filename))[0]
    asset_name = f"T_{prefix}_{safe_name(stem)}"
    asset_path = f"{TEXTURE_PATH}/{asset_name}"
    existing = unreal.EditorAssetLibrary.load_asset(asset_path)
    if isinstance(existing, unreal.Texture2D):
        return asset_name, existing

    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    textures = [
        obj for obj in task.get_objects()
        if isinstance(obj, unreal.Texture2D)
    ]
    if not textures:
        raise RuntimeError(f"Texture import failed: {filename}")
    texture = textures[0]
    texture.set_editor_property("srgb", True)
    texture.set_editor_property(
        "compression_settings",
        unreal.TextureCompressionSettings.TC_DEFAULT,
    )
    unreal.EditorAssetLibrary.save_loaded_asset(texture, False)
    return asset_name, texture


def import_all_textures():
    imported = {}
    for filename in sorted(os.listdir(SOURCE_TEXTURE_DIR)):
        if not filename.lower().endswith(
            (".png", ".jpg", ".jpeg", ".tga", ".bmp")
        ):
            continue
        path = os.path.join(SOURCE_TEXTURE_DIR, filename)
        asset_name, texture = import_texture(path, "V01")
        imported[filename.lower()] = {
            "assetName": asset_name,
            "asset": texture,
        }
    _, thumbnail = import_texture(PREVIEW_TEXTURE, "V01")
    return imported, thumbnail


def material_texture(slot_name, textures):
    slot = slot_name.lower()
    mappings = (
        (("tozzo98_bodymat",), "generic_bodymat_dif.jpg"),
        (("carbadges",), "carbadges_misc_u_dif.png"),
        (("numberplates",), "numberplates_misk_u_dif.png"),
        (("rb1c_tire",), "rb1c_tire_1k_dif.jpg"),
        (("bottom",), "ucb_bottom_lt_dif.jpg"),
        (("interior",), "ucb_interiors_2_dif.jpg"),
        (("lights_and_glass",), "ucb_lights_and_glass_dif.jpg"),
    )
    for tokens, filename in mappings:
        if any(token in slot for token in tokens):
            return textures.get(filename)
    return None


def material_settings(slot_name):
    slot = slot_name.upper()
    if "GLASS" in slot:
        return {
            "roughness": 0.10,
            "metallic": 0.05,
            "base": (0.08, 0.12, 0.16),
            "translucent": "TRANSPERENT" in slot,
        }
    if "BOTTOM" in slot:
        return {
            "roughness": 0.62,
            "metallic": 0.2,
            "base": (0.10, 0.11, 0.12),
            "translucent": False,
        }
    if "TIRE" in slot:
        return {
            "roughness": 0.86,
            "metallic": 0.0,
            "base": (0.025, 0.027, 0.03),
            "translucent": False,
        }
    if "INTERIOR" in slot:
        return {
            "roughness": 0.72,
            "metallic": 0.0,
            "base": (0.08, 0.075, 0.07),
            "translucent": False,
        }
    if "BODYMET" in slot or "BODYMAT" in slot:
        return {
            "roughness": 0.28,
            "metallic": 0.52,
            "base": (0.92, 0.93, 0.94),
            "translucent": False,
        }
    if "BADGE" in slot or "NUMBERPLATE" in slot:
        return {
            "roughness": 0.34,
            "metallic": 0.55,
            "base": (0.48, 0.50, 0.53),
            "translucent": False,
        }
    return {
        "roughness": 0.42,
        "metallic": 0.25,
        "base": (0.5, 0.52, 0.55),
        "translucent": False,
    }


def create_material(slot_name, textures):
    safe_slot = safe_name(slot_name)
    material_path = f"{MATERIAL_PATH}/M_V01_{safe_slot}"
    existing = unreal.EditorAssetLibrary.load_asset(material_path)
    if isinstance(existing, unreal.Material):
        return existing
    factory = unreal.MaterialFactoryNew()
    material = ensure_asset(
        material_path,
        unreal.Material,
        factory,
    )
    material.set_editor_property("two_sided", True)
    settings = material_settings(slot_name)
    material.set_editor_property(
        "blend_mode",
        unreal.BlendMode.BLEND_TRANSLUCENT
        if settings["translucent"]
        else unreal.BlendMode.BLEND_OPAQUE,
    )

    library = unreal.MaterialEditingLibrary
    texture_info = material_texture(slot_name, textures)
    if texture_info:
        texture_node = library.create_material_expression(
            material,
            unreal.MaterialExpressionTextureSample,
            -420,
            0,
        )
        texture_node.texture = texture_info["asset"]
        library.connect_material_property(
            texture_node,
            "RGB",
            unreal.MaterialProperty.MP_BASE_COLOR,
        )
    else:
        color_node = library.create_material_expression(
            material,
            unreal.MaterialExpressionConstant3Vector,
            -420,
            0,
        )
        color_node.constant = unreal.LinearColor(
            *settings["base"],
            1.0,
        )
        library.connect_material_property(
            color_node,
            "",
            unreal.MaterialProperty.MP_BASE_COLOR,
        )

    roughness = library.create_material_expression(
        material,
        unreal.MaterialExpressionScalarParameter,
        -350,
        170,
    )
    roughness.set_editor_property("parameter_name", "Roughness")
    roughness.set_editor_property("default_value", settings["roughness"])
    library.connect_material_property(
        roughness,
        "",
        unreal.MaterialProperty.MP_ROUGHNESS,
    )

    metallic = library.create_material_expression(
        material,
        unreal.MaterialExpressionScalarParameter,
        -350,
        250,
    )
    metallic.set_editor_property("parameter_name", "Metallic")
    metallic.set_editor_property("default_value", settings["metallic"])
    library.connect_material_property(
        metallic,
        "",
        unreal.MaterialProperty.MP_METALLIC,
    )

    if settings["translucent"]:
        opacity = library.create_material_expression(
            material,
            unreal.MaterialExpressionScalarParameter,
            -350,
            330,
        )
        opacity.set_editor_property("parameter_name", "Opacity")
        opacity.set_editor_property("default_value", 0.38)
        library.connect_material_property(
            opacity,
            "",
            unreal.MaterialProperty.MP_OPACITY,
        )

    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material, False)
    return material


def assign_materials(textures):
    materials = {}
    assignment_report = {}
    for part_name in (*PART_NAMES, "Collision"):
        mesh = unreal.EditorAssetLibrary.load_asset(
            f"{MESH_PATH}/SM_V01_{part_name}"
        )
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing SM_V01_{part_name}")
        assignments = []
        slots = mesh.get_editor_property("static_materials")
        for index, slot in enumerate(slots):
            slot_name = str(
                slot.get_editor_property("material_slot_name")
            )
            if part_name == "Collision":
                material = unreal.EditorAssetLibrary.load_asset(
                    "/Engine/BasicShapes/BasicShapeMaterial"
                )
            else:
                if slot_name not in materials:
                    materials[slot_name] = create_material(
                        slot_name,
                        textures,
                    )
                material = materials[slot_name]
            mesh.set_material(index, material)
            assignments.append(
                {
                    "slot": index,
                    "sourceSlot": slot_name,
                    "material": material.get_path_name(),
                }
            )
        unreal.EditorAssetLibrary.save_loaded_asset(mesh, False)
        assignment_report[part_name] = assignments
    return materials, assignment_report


def set_location(component, location):
    component.set_relative_location(
        unreal.Vector(*location),
        False,
        False,
    )
    component.set_relative_rotation(unreal.Rotator(), False, False)
    component.set_relative_scale3d(unreal.Vector(1, 1, 1))


def get_component(owner, property_name):
    direct = getattr(owner, property_name, None)
    if direct is not None:
        return direct
    normalized = property_name.replace("_", "").lower()
    for component in owner.get_components_by_class(unreal.SceneComponent):
        if component.get_name().replace("_", "").lower() == normalized:
            return component
    raise AttributeError(property_name)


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
    vehicle_class = unreal.load_class(
        None,
        "/Script/VehicleSim.VehicleActor",
    )
    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if blueprint is None:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", vehicle_class)
        blueprint = ensure_asset(BP_PATH, unreal.Blueprint, factory)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        generated_class = unreal.BlueprintEditorLibrary.generated_class(
            blueprint
        )
    cdo = unreal.get_default_object(generated_class)

    mesh_components = {
        "Body": "SM_V01_Body",
        "Door_FL": "SM_V01_Door_FL",
        "Door_FR": "SM_V01_Door_FR",
        "Door_RL": "SM_V01_Door_RL",
        "Door_RR": "SM_V01_Door_RR",
        "Hood": "SM_V01_Hood",
        "Trunk": "SM_V01_Trunk",
        "SteeringWheel": "SM_V01_SteeringWheel",
        "Wheel_FL": "SM_V01_Wheel_FL",
        "Wheel_FR": "SM_V01_Wheel_FR",
        "Wheel_RL": "SM_V01_Wheel_RL",
        "Wheel_RR": "SM_V01_Wheel_RR",
    }
    for component_name, mesh_name in mesh_components.items():
        mesh = unreal.EditorAssetLibrary.load_asset(
            f"{MESH_PATH}/{mesh_name}"
        )
        if mesh is None:
            raise RuntimeError(f"Missing {mesh_name}")
        component = get_component(cdo, component_name)
        component.set_static_mesh(mesh)
        component.set_relative_location(
            unreal.Vector(0, 0, 0),
            False,
            False,
        )
        component.set_relative_rotation(unreal.Rotator(), False, False)
        component.set_relative_scale3d(unreal.Vector(1, 1, 1))
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        component.modify()

    for pivot_name, location in PIVOTS.items():
        pivot = get_component(cdo, pivot_name)
        set_location(pivot, location)
        pivot.set_mobility(unreal.ComponentMobility.MOVABLE)
        pivot.modify()

    collision = unreal.EditorAssetLibrary.load_asset(
        f"{MESH_PATH}/SM_V01_Collision"
    )
    root = get_component(cdo, "VehicleRoot")
    root.set_static_mesh(collision)
    root.set_collision_profile_name("BlockAll")
    root.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    root.set_mobility(unreal.ComponentMobility.MOVABLE)
    root.modify()

    cdo.set_editor_property("wheel_radius_meters", 0.305644)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    cdo.set_editor_property("steering_wheel_rotation_multiplier", 10.0)
    cdo.set_editor_property("wheel_spin_direction", -1.0)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return blueprint, generated_class


def create_physics_profile():
    factory = unreal.DataAssetFactory()
    factory.set_editor_property(
        "data_asset_class",
        unreal.VehiclePhysicsProfileDataAsset,
    )
    profile = ensure_asset(
        PHYSICS_PROFILE_PATH,
        unreal.VehiclePhysicsProfileDataAsset,
        factory,
    )
    collision = unreal.EditorAssetLibrary.load_asset(
        f"{MESH_PATH}/SM_V01_Collision"
    )
    values = {
        "mass_kg": 1450.0,
        "center_of_mass": unreal.Vector(-5.0, 0.0, 45.0),
        "chassis_width_cm": 169.0,
        "chassis_height_cm": 108.0,
        "chassis_floor_clearance_cm": 29.0,
        "chassis_collision_mesh": collision,
        "drag_coefficient": 0.31,
        "downforce_coefficient": 0.05,
        "max_engine_torque_nm": 240.0,
        "max_engine_rpm": 6200.0,
        "engine_idle_rpm": 800.0,
        "max_brake_torque_nm": 1700.0,
        "max_handbrake_torque_nm": 2300.0,
        "front_tire_friction": 1.8,
        "rear_tire_friction": 1.8,
        "front_suspension_stiffness": 285.0,
        "rear_suspension_stiffness": 260.0,
        "front_suspension_damping": 0.58,
        "rear_suspension_damping": 0.60,
        "max_steering_angle_degrees": 35.0,
        "front_left_wheel_offset": unreal.Vector(140.5, 71.9, 30.5644),
        "front_right_wheel_offset": unreal.Vector(140.5, -71.9, 30.5644),
        "rear_left_wheel_offset": unreal.Vector(-118.4, 71.9, 30.5644),
        "rear_right_wheel_offset": unreal.Vector(-118.4, -71.9, 30.5644),
        "wheel_radius_cm": 30.5644,
        "wheel_width_cm": 22.5628,
        "wheel_mass_kg": 18.0,
        "wheel_load_ratio": 0.5,
    }
    for name, value in values.items():
        profile.set_editor_property(name, value)
    profile.modify()
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)
    return profile


def create_vehicle_profile(blueprint, generated_class, physics, thumbnail):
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
        f"{MESH_PATH}/SM_V01_Body"
    )
    profile.set_editor_property("asset_id", "V01")
    profile.set_editor_property("display_name", "V01 Sedan")
    profile.set_editor_property("vehicle_class", "Sedan")
    profile.set_editor_property("owner", "A")
    profile.set_editor_property("vehicle_blueprint", generated_class)
    profile.set_editor_property("body_mesh", body_mesh)
    profile.set_editor_property("thumbnail", thumbnail)
    profile.set_editor_property("physics_profile", physics)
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
            -62.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_FR,
            "Door_FR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            62.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_RL,
            "Door_RL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -58.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_RR,
            "Door_RR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            58.0,
        ),
        make_part(
            unreal.VehiclePartId.HOOD,
            "Hood",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            -58.0,
        ),
        make_part(
            unreal.VehiclePartId.TRUNK,
            "Trunk",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            58.0,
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

    cdo = unreal.get_default_object(generated_class)
    cdo.set_editor_property("vehicle_profile", profile)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return profile


def register_profile(profile):
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if registry is None:
        raise RuntimeError(f"Missing registry: {REGISTRY_PATH}")
    profiles = list(
        registry.get_editor_property("vehicle_profiles")
    )
    profiles = [
        entry for entry in profiles
        if entry is not None
        and entry.get_name() != "DA_VehicleProfile_V01"
    ]
    profiles.append(profile)
    registry.set_editor_property("vehicle_profiles", profiles)
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)
    return profiles


def main():
    ensure_directory(MATERIAL_PATH)
    ensure_directory(TEXTURE_PATH)
    textures, thumbnail = import_all_textures()
    materials, assignments = assign_materials(textures)
    physics = create_physics_profile()
    blueprint, generated_class = create_blueprint()
    profile = create_vehicle_profile(
        blueprint,
        generated_class,
        physics,
        thumbnail,
    )
    registry_profiles = register_profile(profile)

    report = {
        "status": "PASS",
        "blueprint": blueprint.get_path_name(),
        "vehicleProfile": profile.get_path_name(),
        "physicsProfile": physics.get_path_name(),
        "textureCount": len(textures),
        "materialCount": len(materials),
        "materialAssignments": assignments,
        "registryProfiles": [
            entry.get_name()
            for entry in registry_profiles
        ],
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"V01_ASSET_BUILD_OK={REPORT_PATH}")


main()
