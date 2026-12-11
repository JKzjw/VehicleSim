"""Replace the V01 placeholder with the 2008 Baird Silver Coronet Taxicab."""

from __future__ import annotations

import json
from pathlib import Path

import unreal


SOURCE_DIR = Path(
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Baird_Taxicab\04_加工模型"
)
FBX_DIR = SOURCE_DIR / "UnrealLODs"
TEXTURE_DIR = SOURCE_DIR / "Textures"
MAPPING_FILE = SOURCE_DIR / "V01_UE_Material_Mapping.json"
BUILD_FILE = SOURCE_DIR.parent / "V01_Baird_build.json"
BUILD_FILE = SOURCE_DIR / "V01_Baird_build.json"
REPORT_FILE = SOURCE_DIR / "V01_Baird_UE_Integration.json"

BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V01"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V01"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"

PARTS = {
    "Body": "SM_V01_Baird_Body",
    "Door_FL": "SM_V01_Baird_Door_FL",
    "Door_FR": "SM_V01_Baird_Door_FR",
    "Door_RL": "SM_V01_Baird_Door_RL",
    "Door_RR": "SM_V01_Baird_Door_RR",
    "Hood": "SM_V01_Baird_Hood",
    "Trunk": "SM_V01_Baird_Trunk",
    "SteeringWheel": "SM_V01_Baird_SteeringWheel",
    "Wheel_FL": "SM_V01_Baird_Wheel_FL",
    "Wheel_FR": "SM_V01_Baird_Wheel_FR",
    "Wheel_RL": "SM_V01_Baird_Wheel_RL",
    "Wheel_RR": "SM_V01_Baird_Wheel_RR",
}

asset_library = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
material_library = unreal.MaterialEditingLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
subobject_subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
subobject_library = unreal.SubobjectDataBlueprintFunctionLibrary


def ensure_directory(path):
    if not asset_library.does_directory_exist(path):
        asset_library.make_directory(path)


def source_material_key(slot_name):
    for key in (
        "initialShadingGroup",
        "lambert2SG",
        "lambert3SG",
        "lambert4SG",
        "lambert5SG",
        "lambert7SG",
    ):
        if key.lower() in slot_name.lower():
            return key
    return None


def import_texture(filename, texture_sets, role):
    source_image = None
    for source_material, spec in texture_sets.items():
        texture_outputs = spec.get("textures", {})
        if role not in texture_outputs:
            continue
        if Path(texture_outputs[role]).name == filename.name:
            source_image = source_material
            break
    if source_image is None:
        raise RuntimeError(f"Texture role is unmapped: {filename}")

    suffix = {
        "baseColor": "BaseColor",
        "metallicRoughness": "ORM",
        "normal": "Normal",
        "emissive": "Emissive",
    }[role]
    asset_name = f"T_V01_Baird_{source_image}_{suffix}"
    task = unreal.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    textures = [
        item for item in task.get_objects()
        if isinstance(item, unreal.Texture2D)
    ]
    if len(textures) != 1:
        raise RuntimeError(
            f"Texture import produced {len(textures)} assets: {filename}"
        )
    texture = textures[0]
    if role in {"metallicRoughness", "normal"}:
        texture.set_editor_property("srgb", False)
    else:
        texture.set_editor_property("srgb", True)
    if role == "normal":
        compression = unreal.TextureCompressionSettings.TC_NORMALMAP
    elif role == "metallicRoughness":
        compression = unreal.TextureCompressionSettings.TC_MASKS
    else:
        compression = unreal.TextureCompressionSettings.TC_DEFAULT
    texture.set_editor_property("compression_settings", compression)
    asset_library.save_loaded_asset(texture, False)
    return texture


def create_material_instances(texture_sets):
    imported = {}
    rows = []
    for filename in sorted(TEXTURE_DIR.iterdir()):
        if filename.suffix.lower() != ".png":
            continue
        if "_BaseColor" in filename.stem:
            role = "baseColor"
        elif "_ORM" in filename.stem:
            role = "metallicRoughness"
        elif "_Normal" in filename.stem:
            role = "normal"
        elif "_Emissive" in filename.stem:
            role = "emissive"
        else:
            continue
        texture = import_texture(filename, texture_sets, role)
        imported[filename.name] = texture
        rows.append(
            {
                "source": str(filename),
                "asset": texture.get_path_name(),
                "role": role,
            }
        )

    instances = {}
    material_rows = []
    for source_material, spec in texture_sets.items():
        asset_name = spec["materialInstance"]
        asset_path = f"{MATERIAL_PATH}/{asset_name}"
        if asset_library.does_asset_exist(asset_path):
            asset_library.delete_asset(asset_path)
        instance = asset_tools.create_asset(
            asset_name,
            MATERIAL_PATH,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
        if not isinstance(instance, unreal.MaterialInstanceConstant):
            raise RuntimeError(f"Unable to create {asset_path}")
        parent_name = spec["parentMaterial"]
        parent_path = f"{MASTER_PATH}/{parent_name}.{parent_name}"
        parent = asset_library.load_asset(parent_path)
        if not isinstance(parent, unreal.Material):
            raise RuntimeError(f"Missing master material {parent_path}")
        material_library.set_material_instance_parent(instance, parent)
        overrides = instance.get_editor_property("base_property_overrides")
        overrides.set_editor_property(
            "two_sided",
            parent_name == "MM_VehicleGlass",
        )
        instance.set_editor_property("base_property_overrides", overrides)
        material_library.set_material_instance_vector_parameter_value(
            instance,
            "BaseColorTint",
            unreal.LinearColor(1.0, 1.0, 1.0, 1.0),
        )

        assignments = {}
        for role, parameter in (
            ("baseColor", "BaseColorTexture"),
            ("metallicRoughness", "ORMTexture"),
            ("normal", "NormalTexture"),
        ):
            path = spec.get("textures", {}).get(role)
            if not path:
                continue
            texture = imported[Path(path).name]
            material_library.set_material_instance_texture_parameter_value(
                instance,
                parameter,
                texture,
            )
            assignments[parameter] = texture.get_path_name()

        if parent_name == "MM_VehicleGlass":
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "Opacity",
                0.38,
            )
        elif parent_name in {"MM_VehiclePaint", "MM_VehicleMetal"}:
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "RoughnessScale",
                1.0,
            )
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "MetallicScale",
                1.0,
            )
        asset_library.save_loaded_asset(instance, False)
        instances[source_material] = instance
        material_rows.append(
            {
                "sourceMaterial": source_material,
                "asset": instance.get_path_name(),
                "parent": parent.get_path_name(),
                "textures": assignments,
            }
        )
    return instances, rows, material_rows


def import_static_mesh(filename, destination_path, asset_name):
    task = unreal.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = destination_path
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True

    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_as_skeletal = False
    options.import_rigid_mesh = True
    options.import_animations = False
    options.import_materials = False
    options.import_textures = False
    options.static_mesh_import_data.combine_meshes = True
    options.static_mesh_import_data.generate_lightmap_u_vs = True
    options.static_mesh_import_data.transform_vertex_to_absolute = False
    options.static_mesh_import_data.bake_pivot_in_vertex = False
    options.static_mesh_import_data.convert_scene = True
    options.static_mesh_import_data.convert_scene_unit = False
    options.static_mesh_import_data.import_uniform_scale = 1.0
    options.static_mesh_import_data.force_front_x_axis = False
    options.static_mesh_import_data.auto_generate_collision = False
    options.static_mesh_import_data.build_nanite = False
    options.static_mesh_import_data.remove_degenerates = True
    options.static_mesh_import_data.normal_import_method = (
        unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    )
    task.options = options
    asset_tools.import_asset_tasks([task])
    meshes = [
        item for item in task.get_objects()
        if isinstance(item, unreal.StaticMesh)
    ]
    if len(meshes) != 1:
        raise RuntimeError(
            f"Expected one StaticMesh from {filename}, found {len(meshes)}"
        )
    return meshes[0]


def import_parts():
    rows = {}
    for part, asset_name in PARTS.items():
        source_name = asset_name.replace("SM_V01_Baird_", "SM_V01_")
        mesh = import_static_mesh(
            FBX_DIR / f"{source_name}.fbx",
            MESH_PATH,
            asset_name,
        )
        for index, suffix in ((1, "LOD1"), (2, "LOD2")):
            static_mesh_subsystem.import_lod(
                mesh,
                index,
                str(FBX_DIR / f"{source_name}_{suffix}.fbx"),
            )
        static_mesh_subsystem.set_lod_screen_sizes(
            mesh,
            [1.0, 0.55, 0.20],
        )
        asset_library.save_loaded_asset(mesh, False)
        rows[part] = {
            "asset": mesh.get_path_name(),
            "vertices": mesh.get_num_vertices(0),
            "triangles": mesh.get_num_triangles(0),
            "lodCount": static_mesh_subsystem.get_lod_count(mesh),
        }
    return rows


def assign_materials(mapping, instances):
    rows = {}
    for part_name, asset_name in PARTS.items():
        mesh = asset_library.load_asset(f"{MESH_PATH}/{asset_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing {asset_name}")
        assignments = []
        for index, slot in enumerate(
            mesh.get_editor_property("static_materials")
        ):
            slot_name = str(
                slot.get_editor_property("material_slot_name")
            )
            key = source_material_key(slot_name)
            if key is None:
                raise RuntimeError(
                    f"Unmapped material slot {part_name}[{index}]={slot_name}"
                )
            instance = instances[key]
            mesh.set_material(index, instance)
            assignments.append(
                {
                    "slot": index,
                    "sourceSlot": slot_name,
                    "material": instance.get_path_name(),
                }
            )
        asset_library.save_loaded_asset(mesh, False)
        rows[part_name] = assignments
    return rows


def configure_collision(build_report):
    collision = import_static_mesh(
        FBX_DIR / "SM_V01_Collision.fbx",
        MESH_PATH,
        "SM_V01_Baird_Collision",
    )
    static_mesh_subsystem.remove_collisions(collision)
    basic_material = asset_library.load_asset(
        "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
    )
    if isinstance(basic_material, unreal.Material):
        for index in range(
            static_mesh_subsystem.get_number_materials(collision)
        ):
            collision.set_material(index, basic_material)

    source_boxes = build_report["collision"]["sizeMeters"]
    length = source_boxes[0] * 100.0
    width = source_boxes[1] * 100.0
    height = baseline_height = source_boxes[2] * 100.0
    half_length = length * 0.5
    half_width = width * 0.5
    half_height = height * 0.5
    box_specs = (
        (
            "V01_COL_Chassis",
            (0.0, 0.0, half_height),
            (length, width, height),
        ),
        (
            "V01_COL_Front",
            (half_length - 30.0, 0.0, 45.0),
            (60.0, width * 0.92, 90.0),
        ),
        (
            "V01_COL_Rear",
            (-half_length + 30.0, 0.0, 45.0),
            (60.0, width * 0.92, 90.0),
        ),
        (
            "V01_COL_Cabin",
            (-10.0, 0.0, 112.0),
            (length * 0.42, width * 0.82, 70.0),
        ),
    )
    body_setup = collision.get_editor_property("body_setup")
    body_setup.modify()
    aggregate = body_setup.get_editor_property("agg_geom")
    boxes = []
    box_rows = []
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
        box_rows.append(
            {
                "name": name,
                "center": list(center),
                "dimensions": list(dimensions),
            }
        )
    aggregate.set_editor_property("box_elems", boxes)
    aggregate.set_editor_property("convex_elems", [])
    body_setup.set_editor_property("agg_geom", aggregate)
    body_setup.set_editor_property(
        "collision_trace_flag",
        unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX,
    )
    asset_library.save_loaded_asset(collision, False)
    return collision, box_rows, {
        "mesh": collision.get_path_name(),
        "vertices": collision.get_num_vertices(0),
        "triangles": collision.get_num_triangles(0),
        "simpleBoxCount": len(box_rows),
        "chassisHeightCm": baseline_height,
    }


def component_map(blueprint):
    handles = subobject_subsystem.k2_gather_subobject_data_for_blueprint(
        blueprint
    )
    result = {}
    for handle in handles:
        data = subobject_subsystem.k2_find_subobject_data_from_handle(handle)
        if data is None:
            continue
        name = str(subobject_library.get_variable_name(data))
        result[name] = subobject_library.get_object_for_blueprint(
            data,
            blueprint,
        )
    return result


def set_component_transform(component, location=(0.0, 0.0, 0.0)):
    component.modify()
    component.set_relative_location(
        unreal.Vector(*location),
        False,
        False,
    )
    component.set_relative_rotation(unreal.Rotator(), False, False)
    component.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))


def build_profile_parts():
    def part(part_id, component, motion, axis, angle=0.0):
        value = unreal.VehiclePartDefinition()
        value.set_editor_property("part_id", part_id)
        value.set_editor_property(
            "component_name",
            unreal.Name(component),
        )
        value.set_editor_property("motion_type", motion)
        value.set_editor_property("motion_axis", axis)
        value.set_editor_property("default_target", 0.0)
        value.set_editor_property("max_angle_degrees", angle)
        value.set_editor_property("enabled", True)
        return value

    return [
        part(
            unreal.VehiclePartId.BODY,
            "Body",
            unreal.VehiclePartMotionType.STATIC,
            unreal.VehicleMotionAxis.Z,
        ),
        part(
            unreal.VehiclePartId.DOOR_FL,
            "Door_FL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            68.0,
        ),
        part(
            unreal.VehiclePartId.DOOR_FR,
            "Door_FR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -68.0,
        ),
        part(
            unreal.VehiclePartId.DOOR_RL,
            "Door_RL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            62.0,
        ),
        part(
            unreal.VehiclePartId.DOOR_RR,
            "Door_RR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -62.0,
        ),
        part(
            unreal.VehiclePartId.HOOD,
            "Hood",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            -52.0,
        ),
        part(
            unreal.VehiclePartId.TRUNK,
            "Trunk",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            58.0,
        ),
        part(
            unreal.VehiclePartId.WHEEL_FL,
            "Wheel_FL",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.WHEEL_FR,
            "Wheel_FR",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.WHEEL_RL,
            "Wheel_RL",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.WHEEL_RR,
            "Wheel_RR",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.STEERING_WHEEL,
            "SteeringWheel",
            unreal.VehiclePartMotionType.ROTATE,
            unreal.VehicleMotionAxis.X,
            180.0,
        ),
    ]


def main():
    for directory in (
        BASE_PATH,
        MESH_PATH,
        MATERIAL_PATH,
        TEXTURE_PATH,
    ):
        ensure_directory(directory)
    if not MAPPING_FILE.is_file() or not BUILD_FILE.is_file():
        raise RuntimeError("V01 Baird build files are missing")
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    build_report = json.loads(BUILD_FILE.read_text(encoding="utf-8"))
    if mapping.get("status") != "PASS" or build_report.get("status") != "PASS":
        raise RuntimeError("V01 Baird build is not PASS")

    meshes = import_parts()
    instances, texture_rows, material_rows = create_material_instances(
        mapping["textureSets"]
    )
    material_assignments = assign_materials(mapping, instances)
    collision, collision_boxes, collision_report = configure_collision(
        build_report
    )

    blueprint = asset_library.load_asset(BLUEPRINT_PATH)
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError(f"Missing blueprint {BLUEPRINT_PATH}")
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    components = component_map(blueprint)
    bindings = {}
    for component_name, asset_name in PARTS.items():
        component = components.get(component_name)
        mesh = asset_library.load_asset(f"{MESH_PATH}/{asset_name}")
        if not isinstance(component, unreal.StaticMeshComponent):
            raise RuntimeError(f"Missing component {component_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing mesh {asset_name}")
        component.modify()
        component.set_static_mesh(mesh)
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        component.set_editor_property("reverse_culling", False)
        component.set_cast_shadow(True)
        component.set_visibility(True, True)
        set_component_transform(component)
        bindings[component_name] = mesh.get_path_name()

    pivot_rows = {}
    pivot_map = {
        "Hinge_Door_FL": "SM_V01_Door_FL",
        "Hinge_Door_FR": "SM_V01_Door_FR",
        "Hinge_Door_RL": "SM_V01_Door_RL",
        "Hinge_Door_RR": "SM_V01_Door_RR",
        "Hinge_Hood": "SM_V01_Hood",
        "Hinge_Trunk": "SM_V01_Trunk",
        "SteeringWheelPivot": "SM_V01_SteeringWheel",
        "WheelFL_Steer": "SM_V01_Wheel_FL",
        "WheelFR_Steer": "SM_V01_Wheel_FR",
        "WheelRL_Spin": "SM_V01_Wheel_RL",
        "WheelRR_Spin": "SM_V01_Wheel_RR",
    }
    for component_name, source_name in pivot_map.items():
        component = components.get(component_name)
        if component is None:
            raise RuntimeError(f"Missing pivot component {component_name}")
        source = build_report["pivotsMeters"][source_name]
        location = tuple(value * 100.0 for value in source)
        set_component_transform(component, location)
        pivot_rows[component_name] = list(location)

    set_component_transform(components["Body"])
    for name in (
        "WheelFL_Spin",
        "WheelFR_Spin",
        "VisualRoot",
    ):
        if name in components:
            set_component_transform(components[name])
    for component_name in PARTS:
        if component_name != "Body":
            set_component_transform(components[component_name])

    root = components.get("VehicleRoot")
    if not isinstance(root, unreal.StaticMeshComponent):
        raise RuntimeError("VehicleRoot is not a StaticMeshComponent")
    root.modify()
    root.set_static_mesh(collision)
    root.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    root.set_collision_profile_name(unreal.Name("BlockAll"))
    root.set_visibility(False, True)
    root.set_hidden_in_game(True, True)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        raise RuntimeError("BP_Vehicle_V01 generated class is missing")
    cdo = unreal.get_default_object(generated_class)
    cdo.modify()
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    cdo.set_editor_property("wheel_radius_meters", 0.3627)
    cdo.set_editor_property("steering_wheel_rotation_multiplier", 10.0)
    cdo.set_editor_property("wheel_spin_direction", -1.0)

    physics = asset_library.load_asset(PHYSICS_PATH)
    if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        raise RuntimeError(f"Missing physics profile {PHYSICS_PATH}")
    physics.modify()
    physics_values = {
        "mass_kg": 1742.0,
        "center_of_mass": unreal.Vector(
            build_report["boundsMeters"]["size"][0] * 100.0 * 0.02,
            0.0,
            55.0,
        ),
        "chassis_width_cm": (
            build_report["boundsMeters"]["size"][1] * 100.0
        ),
        "chassis_height_cm": 150.0,
        "chassis_floor_clearance_cm": (
            build_report["boundsMeters"]["min"][2] * 100.0
        ),
        "center_chassis_collision_x": False,
        "chassis_collision_center_x_cm": 0.0,
        "drag_coefficient": 0.39,
        "downforce_coefficient": 0.03,
        "max_engine_torque_nm": 365.0,
        "max_engine_rpm": 5600.0,
        "engine_idle_rpm": 700.0,
        "max_brake_torque_nm": 2200.0,
        "max_handbrake_torque_nm": 3100.0,
        "front_tire_friction": 1.72,
        "rear_tire_friction": 1.68,
        "front_suspension_stiffness": 300.0,
        "rear_suspension_stiffness": 330.0,
        "front_suspension_damping": 0.62,
        "rear_suspension_damping": 0.65,
        "wheel_load_ratio": 0.5,
        "max_steering_angle_degrees": 35.0,
        "front_left_wheel_offset": unreal.Vector(
            build_report["pivotsMeters"]["SM_V01_Wheel_FL"][0] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_FL"][1] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_FL"][2] * 100.0,
        ),
        "front_right_wheel_offset": unreal.Vector(
            build_report["pivotsMeters"]["SM_V01_Wheel_FR"][0] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_FR"][1] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_FR"][2] * 100.0,
        ),
        "rear_left_wheel_offset": unreal.Vector(
            build_report["pivotsMeters"]["SM_V01_Wheel_RL"][0] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_RL"][1] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_RL"][2] * 100.0,
        ),
        "rear_right_wheel_offset": unreal.Vector(
            build_report["pivotsMeters"]["SM_V01_Wheel_RR"][0] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_RR"][1] * 100.0,
            build_report["pivotsMeters"]["SM_V01_Wheel_RR"][2] * 100.0,
        ),
        "wheel_radius_cm": (
            build_report["pivotsMeters"]["SM_V01_Wheel_FL"][2] * 100.0
        ),
        "wheel_width_cm": 24.0,
        "wheel_mass_kg": 23.0,
    }
    for property_name, value in physics_values.items():
        physics.set_editor_property(property_name, value)
    physics.set_editor_property("chassis_collision_mesh", collision)
    asset_library.save_loaded_asset(physics, False)

    profile = asset_library.load_asset(PROFILE_PATH)
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        raise RuntimeError(f"Missing vehicle profile {PROFILE_PATH}")
    profile.modify()
    profile.set_editor_property("asset_id", unreal.Name("V01"))
    profile.set_editor_property("display_name", unreal.Text("V01 Taxicab"))
    profile.set_editor_property("vehicle_class", unreal.Name("Sedan"))
    profile.set_editor_property("owner", unreal.Name("A"))
    profile.set_editor_property("vehicle_blueprint", generated_class)
    profile.set_editor_property(
        "body_mesh",
        asset_library.load_asset(f"{MESH_PATH}/SM_V01_Baird_Body"),
    )
    profile.set_editor_property("physics_profile", physics)
    profile.set_editor_property("parts", build_profile_parts())
    profile.set_editor_property("enabled", True)
    profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PENDING_REVIEW,
    )
    cdo.set_editor_property("vehicle_profile", profile)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    asset_library.save_loaded_asset(profile, False)
    asset_library.save_loaded_asset(blueprint, False)

    registry = asset_library.load_asset(REGISTRY_PATH)
    if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        raise RuntimeError(f"Missing registry {REGISTRY_PATH}")
    ids = []
    for entry in registry.get_editor_property("vehicle_profiles"):
        loaded = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        if isinstance(loaded, unreal.VehicleProfileDataAsset):
            ids.append(str(loaded.get_editor_property("asset_id")))

    components_bound = [
        component.get_name()
        for component in cdo.get_components_by_class(
            unreal.StaticMeshComponent
        )
        if component.get_name() != "VehicleRoot"
        and component.get_editor_property("static_mesh")
        and "/V01_Sedan/" in component.get_editor_property(
            "static_mesh"
        ).get_path_name()
    ]
    report = {
        "status": (
            "PASS"
            if len(meshes) == 12
            and len(bindings) == 12
            and len(components_bound) == 12
            and ids.count("V01") == 1
            and all(
                row["lodCount"] == 3 for row in meshes.values()
            )
            else "FAIL"
        ),
        "assetName": "2008 Baird Silver Coronet Taxicab",
        "source": str(BUILD_FILE),
        "blueprint": blueprint.get_path_name(),
        "profile": profile.get_path_name(),
        "physicsProfile": physics.get_path_name(),
        "registry": registry.get_path_name(),
        "meshes": meshes,
        "bindings": bindings,
        "componentBindings": sorted(components_bound),
        "textures": texture_rows,
        "materials": material_rows,
        "materialAssignments": material_assignments,
        "pivotsCm": pivot_rows,
        "physicsValues": {
            key: (
                [value.x, value.y, value.z]
                if isinstance(value, unreal.Vector)
                else value
            )
            for key, value in physics_values.items()
        },
        "collision": collision_report,
        "collisionBoxes": collision_boxes,
        "registryVehicleIds": sorted(ids),
    }
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V01_BAIRD_UE_INTEGRATION={report['status']} "
        f"report={REPORT_FILE}"
    )
    if report["status"] != "PASS":
        raise RuntimeError(f"V01 Baird integration failed: {report}")


unreal.SystemLibrary.execute_console_command(
    None,
    "Interchange.FeatureFlags.Import.FBX 0",
)
main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
