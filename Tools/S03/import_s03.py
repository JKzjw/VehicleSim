import json
import os

import unreal


TASK_S03 = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\03_场景资产\S03_车辆展厅"
ROOM_FBX = os.path.join(TASK_S03, r"04_导出\UnrealScene\SM_S03_Showroom.fbx")
LEGACY_COLLISION_FBX = os.path.join(
    TASK_S03, r"04_导出\UnrealScene\SM_S03_Collision.fbx"
)
NO_FLOOR_COLLISION_FBX = os.path.join(
    unreal.Paths.project_dir(), r"Docs\S03\SM_S03_Collision_NoFloor.fbx"
)
COLLISION_FBX = (
    NO_FLOOR_COLLISION_FBX
    if os.path.isfile(NO_FLOOR_COLLISION_FBX)
    else LEGACY_COLLISION_FBX
)
SOURCE_REPORT = os.path.join(TASK_S03, r"07_交接资料\场景最终检查.json")
TASK_REPORT = os.path.join(TASK_S03, r"07_交接资料\UE场景导入.json")

BASE_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = f"{BASE_PATH}/Collision"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
LEVEL_PATH = f"{BASE_PATH}/L_S03_Showroom"

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if level_subsystem is None or actor_subsystem is None:
    raise RuntimeError("Unreal level/editor actor subsystem is unavailable")

unreal.SystemLibrary.execute_console_command(
    None, "Interchange.FeatureFlags.Import.FBX 0"
)


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def import_fbx(filename, destination_path, asset_name):
    task = unreal.AssetImportTask()
    task.filename = filename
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
    options.static_mesh_import_data.convert_scene_unit = True
    # The Blender exporter bakes the meter-to-centimeter scale into geometry.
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
    imported = list(task.get_objects())
    if not imported:
        raise RuntimeError(f"Import produced no object: {filename}")
    return imported


def find_static_mesh(imported, expected_name):
    candidates = [obj for obj in imported if isinstance(obj, unreal.StaticMesh)]
    if not candidates:
        raise RuntimeError(f"No StaticMesh in import result for {expected_name}")
    for candidate in candidates:
        if candidate.get_name() == expected_name:
            return candidate
    return candidates[0]


def blender_to_unreal_m(location):
    # The complete geometry is rotated -90 degrees around Blender Z before
    # legacy FBX export, which produces UE (x, y, z) = (by, bx, bz).
    return unreal.Vector(
        float(location[1]) * 100.0,
        float(location[0]) * 100.0,
        float(location[2]) * 100.0,
    )


def lookup_rotation(location, target):
    unreal_location = blender_to_unreal_m(location)
    unreal_target = blender_to_unreal_m(target)
    return unreal.MathLibrary.find_look_at_rotation(
        unreal_location, unreal_target
    )


def destroy_existing_s03_actors():
    for actor in actor_subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if label.startswith("S03_"):
            actor_subsystem.destroy_actor(actor)


def create_scene_material(name, color, emissive=False):
    asset_path = f"{MATERIAL_PATH}/{name}"
    if editor_asset.does_asset_exist(asset_path):
        editor_asset.delete_asset(asset_path)
    material = asset_tools.create_asset(
        name,
        MATERIAL_PATH,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )
    if material is None:
        raise RuntimeError(f"Unable to create material {asset_path}")
    material.set_editor_property("material_domain", unreal.MaterialDomain.MD_SURFACE)
    material.set_editor_property("two_sided", True)
    if emissive:
        material.set_editor_property(
            "shading_model", unreal.MaterialShadingModel.MSM_UNLIT
        )
    color_node = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionVectorParameter, -380, 0
    )
    color_node.set_editor_property("parameter_name", "BaseColor")
    color_node.set_editor_property(
        "default_value", unreal.LinearColor(*color)
    )
    if emissive:
        unreal.MaterialEditingLibrary.connect_material_property(
            color_node, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR
        )
    else:
        unreal.MaterialEditingLibrary.connect_material_property(
            color_node, "RGB", unreal.MaterialProperty.MP_BASE_COLOR
        )
        roughness_node = unreal.MaterialEditingLibrary.create_material_expression(
            material, unreal.MaterialExpressionScalarParameter, -380, 150
        )
        roughness_node.set_editor_property("parameter_name", "Roughness")
        roughness_node.set_editor_property("default_value", 0.36)
        unreal.MaterialEditingLibrary.connect_material_property(
            roughness_node, "", unreal.MaterialProperty.MP_ROUGHNESS
        )
        metallic_node = unreal.MaterialEditingLibrary.create_material_expression(
            material, unreal.MaterialExpressionScalarParameter, -380, 250
        )
        metallic_node.set_editor_property("parameter_name", "Metallic")
        metallic_node.set_editor_property("default_value", 0.55)
        unreal.MaterialEditingLibrary.connect_material_property(
            metallic_node, "", unreal.MaterialProperty.MP_METALLIC
        )
    unreal.MaterialEditingLibrary.recompile_material(material)
    editor_asset.save_loaded_asset(material, only_if_is_dirty=True)
    return material


with open(SOURCE_REPORT, "r", encoding="utf-8") as handle:
    source = json.load(handle)

for path in (MESH_PATH, COLLISION_PATH, MATERIAL_PATH):
    ensure_directory(path)

# Re-importing an existing FBX asset can reuse its original import data and
# ignore changed unit settings. These two assets are generated solely from the
# checked-in FBX sources, so rebuild them explicitly when the pipeline runs.
for generated_asset_path in (
    f"{MESH_PATH}/SM_S03_Showroom",
    f"{COLLISION_PATH}/SM_S03_Collision",
):
    if editor_asset.does_asset_exist(generated_asset_path):
        if not editor_asset.delete_asset(generated_asset_path):
            raise RuntimeError(
                f"Unable to rebuild generated asset {generated_asset_path}"
            )

room_imported = import_fbx(ROOM_FBX, MESH_PATH, "SM_S03_Showroom")
room_mesh = find_static_mesh(room_imported, "SM_S03_Showroom")
collision_imported = import_fbx(
    COLLISION_FBX, COLLISION_PATH, "SM_S03_Collision"
)
collision_mesh = find_static_mesh(
    collision_imported, "SM_S03_Collision"
)

material_specs = (
    ("MI_S03_Floor", (0.018, 0.024, 0.030, 1.0), False),
    ("MI_S03_FloorInset", (0.010, 0.018, 0.025, 1.0), False),
    ("MI_S03_Wall", (0.050, 0.060, 0.072, 1.0), False),
    ("MI_S03_AccentWall", (0.008, 0.014, 0.022, 1.0), False),
    ("MI_S03_BrushedMetal", (0.11, 0.15, 0.19, 1.0), False),
    ("MI_S03_CyanGlow", (0.02, 0.48, 1.0, 1.0), True),
    ("MI_S03_SoftGlow", (0.62, 0.82, 1.0, 1.0), True),
    ("MI_S03_Podium", (0.004, 0.007, 0.012, 1.0), False),
    ("MI_S03_Sign", (0.78, 0.92, 1.0, 1.0), True),
    ("MI_S03_DarkMetal", (0.020, 0.026, 0.035, 1.0), False),
)
scene_materials = [
    create_scene_material(name, color, emissive)
    for name, color, emissive in material_specs
]
for index, material in enumerate(scene_materials):
    room_mesh.set_material(index, material)
editor_asset.save_loaded_asset(room_mesh, only_if_is_dirty=True)

if editor_asset.does_asset_exist(LEVEL_PATH):
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")
else:
    if not level_subsystem.new_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to create {LEVEL_PATH}")

destroy_existing_s03_actors()

room_actor = actor_subsystem.spawn_actor_from_object(
    room_mesh,
    unreal.Vector(0.0, 0.0, 0.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
room_actor.set_actor_label("S03_Showroom_Visual")
room_component = room_actor.static_mesh_component
room_component.set_mobility(unreal.ComponentMobility.STATIC)
room_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
room_component.set_editor_property("cast_shadow", True)

collision_actor = actor_subsystem.spawn_actor_from_object(
    collision_mesh,
    unreal.Vector(0.0, 0.0, 0.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
collision_actor.set_actor_label("S03_COL_Proxy")
collision_component = collision_actor.static_mesh_component
collision_component.set_mobility(unreal.ComponentMobility.STATIC)
collision_component.set_collision_enabled(
    unreal.CollisionEnabled.QUERY_AND_PHYSICS
)
collision_component.set_collision_profile_name("BlockAll")
if hasattr(collision_component, "set_collision_complexity"):
    collision_component.set_collision_complexity(
        unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    )
collision_component.set_visibility(False, True)
collision_component.set_hidden_in_game(True, True)
collision_actor.set_actor_hidden_in_game(True)

cube_mesh = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
simple_floor_actor = actor_subsystem.spawn_actor_from_object(
    cube_mesh,
    unreal.Vector(0.0, 0.0, -100.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
simple_floor_actor.set_actor_label("S03_COL_SimpleFloorActor")
simple_floor_actor.set_actor_scale3d(
    unreal.Vector(19.0, 23.15, 2.0)
)
simple_floor_component = simple_floor_actor.static_mesh_component
simple_floor_component.set_mobility(unreal.ComponentMobility.MOVABLE)
simple_floor_component.set_collision_profile_name("BlockAll")
simple_floor_component.set_collision_enabled(
    unreal.CollisionEnabled.QUERY_AND_PHYSICS
)
simple_floor_component.set_visibility(False, True)
simple_floor_component.set_hidden_in_game(True, True)
simple_floor_actor.set_actor_hidden_in_game(True)

spawn_actors = {}
spawn_overrides = {
    "S03_Spawn_Vehicle_A": (-650.0, -850.0, 10.0, 90.0),
    "S03_Spawn_Vehicle_B": (650.0, 850.0, 10.0, 270.0),
}
for spawn_name in ("S03_Spawn_Vehicle_A", "S03_Spawn_Vehicle_B"):
    override = spawn_overrides.get(spawn_name)
    if override:
        location = unreal.Vector(override[0], override[1], override[2])
        yaw = override[3]
    else:
        spawn_data = source["spawnPoints"][spawn_name]
        location = blender_to_unreal_m(spawn_data["blenderLocation"])
        yaw = float(spawn_data["yawDegrees"])
    actor = actor_subsystem.spawn_actor_from_class(
        unreal.TargetPoint,
        location,
        unreal.Rotator(0.0, 0.0, yaw),
    )
    actor.set_actor_label(spawn_name)
    try:
        actor.set_editor_property("tags", [unreal.Name(spawn_name)])
    except Exception:
        pass
    spawn_actors[spawn_name] = actor

camera_actors = {}
for camera_name in (
    "S03_Camera_Preview",
    "S03_Camera_Front",
    "S03_Camera_Side",
    "S03_Camera_Overview",
    "S03_Camera_CollisionTest",
):
    camera_data = source["cameraMarkers"][camera_name]
    location = blender_to_unreal_m(camera_data["blenderLocation"])
    rotation = lookup_rotation(
        camera_data["blenderLocation"],
        camera_data["lookTargetBlender"],
    )
    actor = actor_subsystem.spawn_actor_from_class(
        unreal.CameraActor, location, rotation
    )
    actor.set_actor_label(camera_name)
    actor.camera_component.set_editor_property("field_of_view", 58.0)
    camera_actors[camera_name] = actor

orbit_location = blender_to_unreal_m(source["orbitCenter"])
orbit_actor = actor_subsystem.spawn_actor_from_class(
    unreal.TargetPoint,
    orbit_location,
    unreal.Rotator(0.0, 0.0, 0.0),
)
orbit_actor.set_actor_label("S03_Camera_OrbitCenter")

rect_lights = []
for label, blender_location, width, height, intensity in (
    ("S03_Light_Key", (-5.0, -3.5, 4.18), 520.0, 180.0, 4200.0),
    ("S03_Light_Fill", (5.5, 3.5, 4.05), 460.0, 160.0, 3100.0),
    ("S03_Light_Rim", (0.0, -7.0, 3.75), 400.0, 140.0, 2500.0),
    ("S03_Light_Front", (0.0, 7.2, 3.9), 340.0, 120.0, 1900.0),
):
    location = blender_to_unreal_m(blender_location)
    rotation = unreal.MathLibrary.find_look_at_rotation(
        location, unreal.Vector(0.0, 0.0, 100.0)
    )
    light = actor_subsystem.spawn_actor_from_class(
        unreal.RectLight, location, rotation
    )
    light.set_actor_label(label)
    component = light.rect_light_component
    component.set_editor_property("source_width", width)
    component.set_editor_property("source_height", height)
    component.set_editor_property("intensity", intensity)
    component.set_editor_property(
        "light_color", unreal.Color(180, 220, 255, 255)
    )
    component.set_editor_property("attenuation_radius", 3000.0)
    rect_lights.append(light)

post_volume = actor_subsystem.spawn_actor_from_class(
    unreal.PostProcessVolume,
    unreal.Vector(0.0, 0.0, 200.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
post_volume.set_actor_label("S03_PostProcess")
post_volume.set_editor_property("unbound", True)
settings = post_volume.get_editor_property("settings")
settings.set_editor_property("override_auto_exposure_min_brightness", True)
settings.set_editor_property("auto_exposure_min_brightness", 0.8)
settings.set_editor_property("override_auto_exposure_max_brightness", True)
settings.set_editor_property("auto_exposure_max_brightness", 1.2)
settings.set_editor_property("override_auto_exposure_bias", True)
settings.set_editor_property("auto_exposure_bias", 2.0)
settings.set_editor_property("override_bloom_intensity", True)
settings.set_editor_property("bloom_intensity", 0.7)
settings.set_editor_property("override_vignette_intensity", True)
settings.set_editor_property("vignette_intensity", 0.28)
post_volume.set_editor_property("settings", settings)

editor_asset.save_loaded_asset(room_mesh, only_if_is_dirty=True)
editor_asset.save_loaded_asset(collision_mesh, only_if_is_dirty=True)
level_subsystem.save_current_level()

actor_report = []
for actor in actor_subsystem.get_all_level_actors():
    label = actor.get_actor_label()
    if not label.startswith("S03_"):
        continue
    location = actor.get_actor_location()
    rotation = actor.get_actor_rotation()
    actor_report.append(
        {
            "label": label,
            "class": actor.get_class().get_name(),
            "locationCm": [
                round(float(location.x), 3),
                round(float(location.y), 3),
                round(float(location.z), 3),
            ],
            "rotationDegrees": [
                round(float(rotation.roll), 3),
                round(float(rotation.pitch), 3),
                round(float(rotation.yaw), 3),
            ],
        }
    )

report = {
    "status": "PASS",
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "levelPath": LEVEL_PATH,
    "roomMesh": room_mesh.get_path_name(),
    "collisionMesh": collision_mesh.get_path_name(),
    "simpleFloorActor": simple_floor_actor.get_actor_label(),
    "sceneMaterials": [
        material.get_path_name() for material in scene_materials
    ],
    "spawnActors": {
        name: actor.get_actor_label()
        for name, actor in spawn_actors.items()
    },
    "cameraActors": {
        name: actor.get_actor_label()
        for name, actor in camera_actors.items()
    },
    "rectLightCount": len(rect_lights),
    "actorCount": len(actor_report),
    "actors": sorted(actor_report, key=lambda item: item["label"]),
    "contentAssets": [
        str(asset_path)
        for asset_path in editor_asset.list_assets(BASE_PATH, recursive=True)
    ],
}
os.makedirs(os.path.dirname(TASK_REPORT), exist_ok=True)
with open(TASK_REPORT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("S03_UNREAL_IMPORT_OK=" + TASK_REPORT)
