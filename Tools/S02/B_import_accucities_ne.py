import json
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S02_DIR = PROJECT / "03_场景资产" / "S02_城市道路"
SOURCE_DIR = S02_DIR / "04_导出" / "S02_AccuCities_NE"
REPORT = S02_DIR / "07_交接资料" / "S02_AccuCities_NE_UE检查.json"

BASE_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = f"{BASE_PATH}/Collision"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
LEVEL_PATH = f"{BASE_PATH}/L_S02_CityRoad"

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

unreal.SystemLibrary.execute_console_command(
    None,
    "Interchange.FeatureFlags.Import.FBX 0",
)


def ensure_directory(path):
    if not asset_library.does_directory_exist(path):
        asset_library.make_directory(path)


def import_fbx(filename, destination, name, import_textures):
    task = unreal.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = destination
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_as_skeletal = False
    options.import_rigid_mesh = True
    options.import_animations = False
    options.import_materials = True
    options.import_textures = import_textures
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
    imported = list(task.get_objects())
    if not imported:
        raise RuntimeError(f"Import produced no objects: {filename}")
    for obj in imported:
        if isinstance(
            obj,
            (unreal.MaterialInterface, unreal.Texture),
        ):
            asset_library.save_loaded_asset(obj, only_if_is_dirty=True)
    for obj in imported:
        if isinstance(obj, unreal.StaticMesh):
            return obj
    raise RuntimeError(f"No StaticMesh in import: {filename}")


def mesh_record(mesh):
    bounds = mesh.get_bounding_box()
    dimensions = [
        (bounds.max.x - bounds.min.x) / 100.0,
        (bounds.max.y - bounds.min.y) / 100.0,
        (bounds.max.z - bounds.min.z) / 100.0,
    ]
    materials = []
    for index in range(
        static_mesh_subsystem.get_number_materials(mesh)
    ):
        material = mesh.get_material(index)
        materials.append(
            {
                "slot": index,
                "material": material.get_path_name() if material else None,
            }
        )
    return {
        "path": mesh.get_path_name(),
        "triangles": mesh.get_num_triangles(0),
        "vertices": mesh.get_num_vertices(0),
        "dimensionsM": [round(value, 4) for value in dimensions],
        "boundsMinCm": [
            round(bounds.min.x, 3),
            round(bounds.min.y, 3),
            round(bounds.min.z, 3),
        ],
        "boundsMaxCm": [
            round(bounds.max.x, 3),
            round(bounds.max.y, 3),
            round(bounds.max.z, 3),
        ],
        "materialSlots": materials,
        "missingMaterials": [
            row["slot"] for row in materials if row["material"] is None
        ],
    }


def spawn_mesh(mesh, label, collision_enabled):
    actor = actor_subsystem.spawn_actor_from_object(
        mesh,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    actor.set_actor_label(label)
    component = actor.static_mesh_component
    component.set_mobility(unreal.ComponentMobility.STATIC)
    actor.modify()
    component.modify()
    if collision_enabled:
        component.set_collision_enabled(
            unreal.CollisionEnabled.QUERY_AND_PHYSICS
        )
        component.set_collision_profile_name("BlockAll")
        if hasattr(component, "set_collision_complexity"):
            component.set_collision_complexity(
                unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            )
        component.set_visibility(False, True)
        component.set_hidden_in_game(True, True)
        actor.set_actor_hidden_in_game(True)
    else:
        component.set_collision_enabled(
            unreal.CollisionEnabled.NO_COLLISION
        )
        component.set_collision_profile_name("NoCollision")
    return actor


def add_lighting():
    sun = actor_subsystem.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0.0, 0.0, 10000.0),
        unreal.Rotator(-38.0, -28.0, 0.0),
    )
    sun.set_actor_label("S02_Light_Sun")
    sun.light_component.set_editor_property("intensity", 7.0)
    sun.light_component.set_mobility(
        unreal.ComponentMobility.MOVABLE
    )
    sky = actor_subsystem.spawn_actor_from_class(
        unreal.SkyLight,
        unreal.Vector(0.0, 0.0, 3000.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    sky.set_actor_label("S02_Light_Sky")
    sky.light_component.set_editor_property("intensity", 1.0)
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_mobility(
        unreal.ComponentMobility.MOVABLE
    )
    try:
        atmosphere = actor_subsystem.spawn_actor_from_class(
            unreal.SkyAtmosphere,
            unreal.Vector(0.0, 0.0, 0.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        atmosphere.set_actor_label("S02_SkyAtmosphere")
    except Exception as error:
        unreal.log_warning(f"S02 SkyAtmosphere unavailable: {error}")
    fog = actor_subsystem.spawn_actor_from_class(
        unreal.ExponentialHeightFog,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    fog.set_actor_label("S02_HeightFog")
    post = actor_subsystem.spawn_actor_from_class(
        unreal.PostProcessVolume,
        unreal.Vector(0.0, 0.0, 500.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    post.set_actor_label("S02_PostProcess")
    post.set_editor_property("unbound", True)
    settings = post.get_editor_property("settings")
    for property_name, value in (
        ("override_auto_exposure_min_brightness", True),
        ("auto_exposure_min_brightness", 1.0),
        ("override_auto_exposure_max_brightness", True),
        ("auto_exposure_max_brightness", 1.0),
        ("override_bloom_intensity", True),
        ("bloom_intensity", 0.30),
    ):
        try:
            settings.set_editor_property(property_name, value)
        except Exception:
            pass
    post.set_editor_property("settings", settings)


def find_drivable_spots():
    world = level_subsystem.get_current_level().get_world()
    query = getattr(
        unreal.TraceTypeQuery,
        "ECC_GameTraceChannel1",
        unreal.TraceTypeQuery.ECC_VISIBILITY,
    )
    candidates = []
    for x in range(-20000, 20001, 2000):
        for y in range(-20000, 20001, 2000):
            start = unreal.Vector(x, y, 15000.0)
            end = unreal.Vector(x, y, -1000.0)
            hit = unreal.SystemLibrary.line_trace_single(
                world,
                start,
                end,
                query,
                True,
                unreal.Array(unreal.Actor),
                unreal.DrawDebugTrace.NONE,
                True,
            )
            if not hit:
                continue
            data = hit.to_dict()
            location = data["location"]
            if -100.0 <= location.z <= 500.0:
                candidates.append(
                    {
                        "x": location.x,
                        "y": location.y,
                        "z": location.z,
                        "actor": (
                            data["actor"].get_actor_label()
                            if data.get("actor")
                            else None
                        ),
                    }
                )
    if not candidates:
        raise RuntimeError("No drivable road surface found")
    first = candidates[0]
    second = next(
        (
            row
            for row in candidates
            if (
                (row["x"] - first["x"]) ** 2
                + (row["y"] - first["y"]) ** 2
            )
            ** 0.5
            > 1500.0
        ),
        None,
    )
    if second is None:
        second = candidates[min(1, len(candidates) - 1)]
    return [first, second]


if asset_library.does_directory_exist(BASE_PATH):
    if not asset_library.delete_directory(BASE_PATH):
        raise RuntimeError(f"Unable to clear old {BASE_PATH}")
for folder in (
    BASE_PATH,
    MESH_PATH,
    COLLISION_PATH,
    MATERIAL_PATH,
):
    ensure_directory(folder)

visual = import_fbx(
    SOURCE_DIR / "SM_S02_Visual.fbx",
    MESH_PATH,
    "SM_S02_Visual",
    True,
)
collision = import_fbx(
    SOURCE_DIR / "SM_S02_Collision.fbx",
    COLLISION_PATH,
    "SM_S02_Collision",
    False,
)

instance_name = "MI_S02_CollisionPreview"
instance_path = f"{COLLISION_PATH}/{instance_name}"
if asset_library.does_asset_exist(instance_path):
    asset_library.delete_asset(instance_path)
instance = asset_tools.create_asset(
    instance_name,
    COLLISION_PATH,
    unreal.MaterialInstanceConstant,
    unreal.MaterialInstanceConstantFactoryNew(),
)
unreal.MaterialEditingLibrary.set_material_instance_parent(
    instance,
    asset_library.load_asset(
        "/Game/VehicleSim/Art/Materials/MM_VehicleInterior"
        ".MM_VehicleInterior"
    ),
)
unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
    instance,
    "BaseColorTint",
    unreal.LinearColor(0.03, 0.55, 0.10, 1.0),
)
asset_library.save_loaded_asset(instance, only_if_is_dirty=True)
for index in range(
    static_mesh_subsystem.get_number_materials(collision)
):
    collision.set_material(index, instance)
asset_library.save_loaded_asset(collision, only_if_is_dirty=True)

if asset_library.does_asset_exist(LEVEL_PATH):
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")
else:
    if not level_subsystem.new_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to create {LEVEL_PATH}")

for actor in list(actor_subsystem.get_all_level_actors()):
    label = actor.get_actor_label()
    if label.startswith(("S02_", "SM_S02_")):
        actor_subsystem.destroy_actor(actor)

visual_actor = spawn_mesh(visual, "S02_Visual", False)
collision_actor = spawn_mesh(
    collision,
    "SM_S02_Collision",
    True,
)
add_lighting()
spots = find_drivable_spots()

spawn_records = []
for index, prefix in enumerate(("A", "B")):
    spot = spots[index]
    location = unreal.Vector(spot["x"], spot["y"], spot["z"] + 35.0)
    spawn = actor_subsystem.spawn_actor_from_class(
        unreal.PlayerStart,
        location,
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    label = f"S02_Spawn_Vehicle_{prefix}"
    spawn.set_actor_label(label)
    spawn_records.append(
        {
            "label": label,
            "locationCm": [
                location.x,
                location.y,
                location.z,
            ],
            "surfaceActor": spot["actor"],
        }
    )

camera_specs = (
    (
        "S02_Camera_Overview",
        (-37500.0, -36000.0, 26000.0),
        (0.0, 0.0, -1500.0),
        44.0,
    ),
    (
        "S02_Camera_Front",
        (-35000.0, -17500.0, 1800.0),
        (17000.0, 5000.0, 1800.0),
        34.0,
    ),
    (
        "S02_Camera_Side",
        (25000.0, -35000.0, 2200.0),
        (-5000.0, 0.0, 1500.0),
        40.0,
    ),
    (
        "S02_Camera_Reverse",
        (36000.0, 27500.0, 19000.0),
        (0.0, 0.0, -1500.0),
        44.0,
    ),
    (
        "S02_Camera_CollisionTest",
        (spots[0]["x"] - 1500.0, spots[0]["y"] - 1500.0, 600.0),
        (spots[0]["x"], spots[0]["y"], spots[0]["z"] + 50.0),
        55.0,
    ),
)
camera_records = []
for label, location_tuple, target_tuple, fov in camera_specs:
    location = unreal.Vector(*location_tuple)
    target = unreal.Vector(*target_tuple)
    rotation = unreal.MathLibrary.find_look_at_rotation(location, target)
    camera = actor_subsystem.spawn_actor_from_class(
        unreal.CameraActor,
        location,
        rotation,
    )
    camera.set_actor_label(label)
    camera.camera_component.set_field_of_view(fov)
    camera_records.append(
        {
            "label": label,
            "locationCm": list(location_tuple),
            "targetCm": list(target_tuple),
            "fov": fov,
        }
    )

if not level_subsystem.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")

visual_record = mesh_record(visual)
collision_record = mesh_record(collision)
result = {
    "status": (
        "PASS"
        if not visual_record["missingMaterials"]
        and not collision_record["missingMaterials"]
        and len(spawn_records) == 2
        and len(camera_records) == 5
        else "FAIL"
    ),
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "levelPath": LEVEL_PATH,
    "visual": visual_record,
    "collision": collision_record,
    "collisionActor": collision_actor.get_actor_label(),
    "visualActor": visual_actor.get_actor_label(),
    "spawns": spawn_records,
    "cameras": camera_records,
    "lighting": [
        "S02_Light_Sun",
        "S02_Light_Sky",
        "S02_SkyAtmosphere",
        "S02_HeightFog",
        "S02_PostProcess",
    ],
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"S02_ACCUCITIES_UE={REPORT}")
if result["status"] != "PASS":
    raise RuntimeError("S02 Unreal import validation failed")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
