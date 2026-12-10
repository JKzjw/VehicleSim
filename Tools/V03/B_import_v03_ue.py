import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V03_DIR = TASK_ROOT / "02_车辆资产" / "V03_掀背车"
SOURCE_DIR = V03_DIR / "04_导出" / "UnrealParts"
REPORT = V03_DIR / "06_交接资料" / "V03_UE导入检查.json"
BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V03_Hatchback"
MESH_PATH = f"{BASE_PATH}/Meshes"
LOD_SOURCE_PATH = f"{BASE_PATH}/LODSources"
COLLISION_PATH = f"{BASE_PATH}/Collision"
VEHICLE_DATA_PATH = "/Game/VehicleSim/Data/Vehicles"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
V07_BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V07"
V07_PROFILE_PATH = f"{VEHICLE_DATA_PATH}/DA_VehicleProfile_V07"
V07_PHYSICS_PATH = f"{VEHICLE_DATA_PATH}/DA_VehiclePhysics_V07"
V03_PROFILE_PATH = f"{VEHICLE_DATA_PATH}/DA_VehicleProfile_V03"
V03_PHYSICS_PATH = f"{VEHICLE_DATA_PATH}/DA_VehiclePhysics_V03"

PARTS = {
    "Body": "SM_V03_Body",
    "Door_FL": "SM_V03_Door_FL",
    "Door_FR": "SM_V03_Door_FR",
    "Door_RL": "SM_V03_Door_RL",
    "Door_RR": "SM_V03_Door_RR",
    "Hood": "SM_V03_Hood",
    "Trunk": "SM_V03_Trunk",
    "SteeringWheel": "SM_V03_SteeringWheel",
    "Wheel_FL": "SM_V03_Wheel_FL",
    "Wheel_FR": "SM_V03_Wheel_FR",
    "Wheel_RL": "SM_V03_Wheel_RL",
    "Wheel_RR": "SM_V03_Wheel_RR",
}

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
subobject_subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
subobject_library = unreal.SubobjectDataBlueprintFunctionLibrary

unreal.SystemLibrary.execute_console_command(
    None,
    "Interchange.FeatureFlags.Import.FBX 0",
)


def ensure_directory(path):
    if not asset_library.does_directory_exist(path):
        asset_library.make_directory(path)


def import_fbx(filename, destination_path, asset_name):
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
    options.import_materials = True
    options.import_textures = True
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
    options.static_mesh_import_data.remove_degenerates = False
    options.static_mesh_import_data.normal_import_method = (
        unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    )
    task.options = options
    asset_tools.import_asset_tasks([task])
    imported = list(task.get_objects())
    if not imported:
        raise RuntimeError(f"Import produced no objects: {filename}")
    return imported


def find_static_mesh(imported):
    for obj in imported:
        if isinstance(obj, unreal.StaticMesh):
            return obj
    raise RuntimeError("No StaticMesh in import result")


def mesh_record(mesh):
    bounds = mesh.get_bounding_box()
    materials = []
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        material = mesh.get_material(index)
        materials.append(
            {
                "slot": index,
                "name": material.get_name() if material else None,
                "path": material.get_path_name() if material else None,
            }
        )
    return {
        "assetPath": mesh.get_path_name(),
        "triangles": mesh.get_num_triangles(0),
        "vertices": mesh.get_num_vertices(0),
        "boundsMin": [bounds.min.x, bounds.min.y, bounds.min.z],
        "boundsMax": [bounds.max.x, bounds.max.y, bounds.max.z],
        "materials": materials,
    }


ensure_directory(BASE_PATH)
ensure_directory(MESH_PATH)
ensure_directory(COLLISION_PATH)
if asset_library.does_directory_exist(LOD_SOURCE_PATH):
    for asset_path in list(
        asset_library.list_assets(LOD_SOURCE_PATH, recursive=True)
    ):
        asset_library.delete_asset(asset_path)
ensure_directory(LOD_SOURCE_PATH)

report = {
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "baseAssets": {},
    "lods": {},
    "collisionAssets": [],
    "blueprint": {},
    "profile": {},
    "warnings": [],
}

for part_name, asset_name in PARTS.items():
    imported = import_fbx(
        SOURCE_DIR / f"{asset_name}.fbx",
        MESH_PATH,
        asset_name,
    )
    report["baseAssets"][part_name] = mesh_record(
        find_static_mesh(imported)
    )

for part_name, asset_name in PARTS.items():
    mesh = asset_library.load_asset(f"{MESH_PATH}/{asset_name}")
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Unable to load {asset_name}")
    lod_rows = {}
    for lod_index, suffix in ((1, "LOD1"), (2, "LOD2")):
        filename = SOURCE_DIR / f"{asset_name}_{suffix}.fbx"
        assigned = static_mesh_subsystem.import_lod(
            mesh,
            lod_index,
            str(filename),
        )
        lod_rows[suffix] = {
            "file": str(filename),
            "assignedIndex": assigned,
        }
    lod_rows["lodCount"] = static_mesh_subsystem.get_lod_count(mesh)
    asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)
    report["lods"][part_name] = lod_rows

collision_file = SOURCE_DIR / "SM_V03_Collision.fbx"
for obj in import_fbx(
    collision_file,
    COLLISION_PATH,
    "SM_V03_Collision",
):
    if isinstance(obj, unreal.StaticMesh):
        report["collisionAssets"].append(mesh_record(obj))

for asset_path in list(
    asset_library.list_assets(LOD_SOURCE_PATH, recursive=True)
):
    asset_library.delete_asset(asset_path)
if asset_library.does_directory_exist(LOD_SOURCE_PATH):
    asset_library.delete_directory(LOD_SOURCE_PATH)

physics_profile = asset_library.load_asset(V03_PHYSICS_PATH)
if physics_profile is None:
    physics_profile = asset_library.duplicate_asset(
        V07_PHYSICS_PATH,
        V03_PHYSICS_PATH,
    )
if not isinstance(physics_profile, unreal.VehiclePhysicsProfileDataAsset):
    raise RuntimeError("Unable to create DA_VehiclePhysics_V03")
physics_profile.modify()
physics_profile.set_editor_property("mass_kg", 1450.0)
physics_profile.set_editor_property("chassis_width_cm", 209.556)
physics_profile.set_editor_property("chassis_height_cm", 148.858)
physics_profile.set_editor_property("chassis_floor_clearance_cm", 14.0)
collision_mesh = asset_library.load_asset(
    f"{COLLISION_PATH}/SM_V03_Collision"
)
physics_profile.set_editor_property(
    "chassis_collision_mesh",
    collision_mesh,
)
physics_profile.set_editor_property(
    "front_left_wheel_offset",
    unreal.Vector(131.542, -76.483, 32.811),
)
physics_profile.set_editor_property(
    "front_right_wheel_offset",
    unreal.Vector(131.589, 76.483, 32.811),
)
physics_profile.set_editor_property(
    "rear_left_wheel_offset",
    unreal.Vector(-131.559, -74.798, 32.811),
)
physics_profile.set_editor_property(
    "rear_right_wheel_offset",
    unreal.Vector(-131.513, 74.798, 32.811),
)
physics_profile.set_editor_property("wheel_radius_cm", 32.811)
physics_profile.set_editor_property("wheel_width_cm", 22.5)
asset_library.save_loaded_asset(physics_profile, False)

profile = asset_library.load_asset(V03_PROFILE_PATH)
if profile is None:
    profile = asset_library.duplicate_asset(
        V07_PROFILE_PATH,
        V03_PROFILE_PATH,
    )
if not isinstance(profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError("Unable to create DA_VehicleProfile_V03")
profile.modify()
profile.set_editor_property("asset_id", unreal.Name("V03"))
profile.set_editor_property(
    "display_name",
    unreal.Text("Volkswagen Golf GTI 2025"),
)
profile.set_editor_property("vehicle_class", unreal.Name("Hatchback"))
profile.set_editor_property("owner", unreal.Name("A"))
profile.set_editor_property(
    "body_mesh",
    asset_library.load_asset(f"{MESH_PATH}/SM_V03_Body"),
)
profile.set_editor_property("physics_profile", physics_profile)
asset_library.save_loaded_asset(profile, False)

blueprint = asset_library.load_asset(BLUEPRINT_PATH)
if blueprint is None:
    blueprint = asset_library.duplicate_asset(
        V07_BLUEPRINT_PATH,
        BLUEPRINT_PATH,
    )
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError("Unable to duplicate V07 Blueprint")

blueprint.modify()
handles = subobject_subsystem.k2_gather_subobject_data_for_blueprint(
    blueprint
)
data_by_name = {}
for handle in handles:
    data = subobject_subsystem.k2_find_subobject_data_from_handle(handle)
    if data is None:
        continue
    name = str(subobject_library.get_variable_name(data))
    data_by_name[name] = data

bindings = {}
for component_name, asset_name in PARTS.items():
    data = data_by_name.get(component_name)
    if data is None:
        raise RuntimeError(f"Missing SCS component {component_name}")
    component = subobject_library.get_object_for_blueprint(
        data,
        blueprint,
    )
    if not isinstance(component, unreal.StaticMeshComponent):
        raise RuntimeError(
            f"{component_name} is not StaticMeshComponent"
        )
    mesh = asset_library.load_asset(f"{MESH_PATH}/{asset_name}")
    component.modify()
    component.set_static_mesh(mesh)
    component.set_editor_property("reverse_culling", False)
    bindings[component_name] = mesh.get_path_name()

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
generated_class = unreal.BlueprintEditorLibrary.generated_class(
    blueprint
)
cdo = unreal.get_default_object(generated_class)
cdo.modify()
cdo.set_editor_property("vehicle_profile", profile)
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
asset_library.save_loaded_asset(blueprint, False)

report["blueprint"] = {
    "path": blueprint.get_path_name(),
    "bindings": bindings,
    "vehicleProfile": profile.get_path_name(),
}
report["profile"] = {
    "asset": profile.get_path_name(),
    "physics": physics_profile.get_path_name(),
    "assetId": "V03",
    "displayName": "Volkswagen Golf GTI 2025",
    "vehicleClass": "Hatchback",
    "owner": "A",
    "physicsStatus": "PROVISIONAL_PENDING_C_TUNING",
}
report["status"] = (
    "PASS"
    if len(report["baseAssets"]) == len(PARTS)
    and len(report["lods"]) == len(PARTS)
    and len(report["collisionAssets"]) == 1
    and len(bindings) == len(PARTS)
    else "FAIL"
)
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V03_UNREAL_IMPORT_OK={REPORT}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
