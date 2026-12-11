import json
import re
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S02_DIR = PROJECT / "03_场景资产" / "S02_城市道路"
SOURCE_DIR = S02_DIR / "04_导出"
TEXTURE_DIR = S02_DIR / "03_贴图" / "S02"
SOURCE_REPORT = S02_DIR / "07_交接资料" / "S02_Blender场景检查.json"
SLOT_REPORT = S02_DIR / "07_交接资料" / "S02_MaterialSlots.json"
PROPERTIES_REPORT = S02_DIR / "07_交接资料" / "S02_MaterialProperties.json"
IMPORT_REPORT = S02_DIR / "07_交接资料" / "S02_UE导入检查.json"
MATERIAL_REPORT = S02_DIR / "07_交接资料" / "S02_UE材质与槽位检查.json"
LEVEL_REPORT = S02_DIR / "07_交接资料" / "S02_UE关卡检查.json"

BASE_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = f"{BASE_PATH}/Collision"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
LEVEL_PATH = f"{BASE_PATH}/L_S02_CityRoad"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

unreal.SystemLibrary.execute_console_command(
    None,
    "Interchange.FeatureFlags.Import.FBX 0",
)


def ensure_directory(path):
    if not asset_library.does_directory_exist(path):
        asset_library.make_directory(path)


def safe_name(value, limit=88):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return (cleaned or "Asset")[:limit]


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
    options.import_textures = False
    options.static_mesh_import_data.combine_meshes = True
    options.static_mesh_import_data.generate_lightmap_u_vs = True
    options.static_mesh_import_data.transform_vertex_to_absolute = False
    options.static_mesh_import_data.bake_pivot_in_vertex = False
    options.static_mesh_import_data.convert_scene = True
    # Blender exports Unreal centimetres directly. Scene conversion would
    # incorrectly apply the metre-to-centimetre scale a second time.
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
    return imported


def find_static_mesh(imported):
    for obj in imported:
        if isinstance(obj, unreal.StaticMesh):
            return obj
    raise RuntimeError("No StaticMesh in import result")


def mesh_record(mesh, expected_dimensions):
    bounds = mesh.get_bounding_box()
    dimensions = [
        (bounds.max.x - bounds.min.x) / 100.0,
        (bounds.max.y - bounds.min.y) / 100.0,
        (bounds.max.z - bounds.min.z) / 100.0,
    ]
    actual_sorted = sorted(dimensions)
    expected_sorted = sorted(float(value) for value in expected_dimensions)
    ratios = [
        actual / expected
        for actual, expected in zip(actual_sorted, expected_sorted)
        if expected > 0.0
    ]
    scale_ratio = sum(ratios) / len(ratios) if ratios else 0.0
    slots = []
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        material = mesh.get_material(index)
        slots.append(
            {
                "slot": index,
                "material": material.get_path_name() if material else None,
            }
        )
    return {
        "assetPath": mesh.get_path_name(),
        "triangles": mesh.get_num_triangles(0),
        "vertices": mesh.get_num_vertices(0),
        "boundsMinCm": [
            bounds.min.x,
            bounds.min.y,
            bounds.min.z,
        ],
        "boundsMaxCm": [
            bounds.max.x,
            bounds.max.y,
            bounds.max.z,
        ],
        "dimensionsM": [round(value, 6) for value in dimensions],
        "expectedDimensionsM": [
            round(float(value), 6) for value in expected_dimensions
        ],
        "scaleRatio": round(scale_ratio, 6),
        "scalePassed": abs(scale_ratio - 1.0) <= 0.015,
        "materialSlots": slots,
    }


def parent_for(name):
    upper = name.upper()
    if any(token in upper for token in ("GLASS", "GLAS", "WINDOW")):
        return f"{MASTER_PATH}/MM_VehicleGlass.MM_VehicleGlass"
    if any(token in upper for token in ("LIGHT", "LAMP", "GLOW")):
        return f"{MASTER_PATH}/MM_VehicleLights.MM_VehicleLights"
    if any(token in upper for token in ("METAL", "RAIL", "STEEL")):
        return f"{MASTER_PATH}/MM_VehicleMetal.MM_VehicleMetal"
    return f"{MASTER_PATH}/MM_VehiclePaint.MM_VehiclePaint"


def import_textures():
    textures = {}
    for filename in sorted(TEXTURE_DIR.glob("*.png")):
        asset_name = f"T_S02_{safe_name(filename.stem, 80)}"
        task = unreal.AssetImportTask()
        task.filename = str(filename)
        task.destination_path = TEXTURE_PATH
        task.destination_name = asset_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        asset_tools.import_asset_tasks([task])
        texture = asset_library.load_asset(
            f"{TEXTURE_PATH}/{asset_name}"
        )
        if not isinstance(texture, unreal.Texture2D):
            raise RuntimeError(f"Texture import failed: {filename}")
        kind = filename.stem.lower()
        texture.set_editor_property(
            "srgb",
            not any(token in kind for token in ("normal", "_nor", "orm")),
        )
        texture.set_editor_property(
            "compression_settings",
            (
                unreal.TextureCompressionSettings.TC_NORMALMAP
                if any(
                    token in kind for token in ("normal", "_nor")
                )
                else (
                    unreal.TextureCompressionSettings.TC_MASKS
                    if "orm" in kind
                    else unreal.TextureCompressionSettings.TC_DEFAULT
                )
            ),
        )
        asset_library.save_loaded_asset(texture, only_if_is_dirty=True)
        textures[filename.name] = texture
    return textures


def create_material_instances(textures):
    slots = json.loads(SLOT_REPORT.read_text(encoding="utf-8"))
    properties = json.loads(
        PROPERTIES_REPORT.read_text(encoding="utf-8")
    )["materials"]
    instances = {}
    rows = []
    for material_name in slots["usedMaterialNames"]:
        asset_name = f"MI_S02_{safe_name(material_name, 78)}"
        asset_path = f"{MATERIAL_PATH}/{asset_name}"
        if asset_library.does_asset_exist(asset_path):
            asset_library.delete_asset(asset_path)
        instance = asset_tools.create_asset(
            asset_name,
            MATERIAL_PATH,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
        parent_path = parent_for(material_name)
        material_library.set_material_instance_parent(
            instance,
            asset_library.load_asset(parent_path),
        )
        props = properties[material_name]
        base = props.get("baseColor", [1.0, 1.0, 1.0, 1.0])
        color = unreal.LinearColor(
            max(0.008, float(base[0])),
            max(0.008, float(base[1])),
            max(0.008, float(base[2])),
            float(base[3]) if len(base) > 3 else 1.0,
        )
        material_library.set_material_instance_vector_parameter_value(
            instance,
            "BaseColorTint",
            color,
        )
        assignments = {}
        for role, parameter in (
            ("baseColor", "BaseColorTexture"),
            ("normal", "NormalTexture"),
            ("orm", "ORMTexture"),
        ):
            filename = props.get("textures", {}).get(role)
            if filename in textures:
                material_library.set_material_instance_texture_parameter_value(
                    instance,
                    parameter,
                    textures[filename],
                )
                assignments[parameter] = textures[filename].get_path_name()
        if parent_path.endswith("MM_VehicleLights"):
            material_library.set_material_instance_vector_parameter_value(
                instance,
                "EmissiveColor",
                color,
            )
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "EmissiveStrength",
                1.8,
            )
        asset_library.save_loaded_asset(instance, only_if_is_dirty=True)
        instances[material_name] = instance
        rows.append(
            {
                "sourceMaterial": material_name,
                "instance": instance.get_path_name(),
                "parent": parent_path,
                "assignments": assignments,
            }
        )
    return instances, rows, slots


def bind_materials(visual_mesh, collision_mesh, instances, slots):
    part = slots["parts"]["S02_CityRoad"]
    used_slots = part["usedSlots"]
    ue_slot_count = static_mesh_subsystem.get_number_materials(visual_mesh)
    assigned = []
    if ue_slot_count == part["slotCount"]:
        by_index = {row["index"]: row for row in used_slots}
        for index in range(ue_slot_count):
            row = by_index.get(index)
            if row is None:
                continue
            instance = instances[row["material"]]
            visual_mesh.set_material(index, instance)
            assigned.append(
                {
                    "slot": index,
                    "material": row["material"],
                    "instance": instance.get_path_name(),
                }
            )
    elif ue_slot_count == len(used_slots):
        for index, row in enumerate(used_slots):
            instance = instances[row["material"]]
            visual_mesh.set_material(index, instance)
            assigned.append(
                {
                    "slot": index,
                    "material": row["material"],
                    "instance": instance.get_path_name(),
                }
            )
    else:
        raise RuntimeError(
            f"S02 slot mismatch: UE={ue_slot_count}, "
            f"used={len(used_slots)}, Blender={part['slotCount']}"
        )
    asset_library.save_loaded_asset(visual_mesh, only_if_is_dirty=True)

    collision_asset_path = f"{COLLISION_PATH}/MI_S02_CollisionPreview"
    if asset_library.does_asset_exist(collision_asset_path):
        asset_library.delete_asset(collision_asset_path)
    collision_instance = asset_tools.create_asset(
        "MI_S02_CollisionPreview",
        COLLISION_PATH,
        unreal.MaterialInstanceConstant,
        unreal.MaterialInstanceConstantFactoryNew(),
    )
    material_library.set_material_instance_parent(
        collision_instance,
        asset_library.load_asset(
            f"{MASTER_PATH}/MM_VehicleInterior.MM_VehicleInterior"
        ),
    )
    material_library.set_material_instance_vector_parameter_value(
        collision_instance,
        "BaseColorTint",
        unreal.LinearColor(0.02, 0.32, 0.07, 1.0),
    )
    asset_library.save_loaded_asset(
        collision_instance,
        only_if_is_dirty=True,
    )
    for index in range(
        static_mesh_subsystem.get_number_materials(collision_mesh)
    ):
        collision_mesh.set_material(index, collision_instance)
    asset_library.save_loaded_asset(
        collision_mesh,
        only_if_is_dirty=True,
    )
    return assigned, collision_instance


def spawn_static_mesh(mesh, label, collision_enabled):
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


def blender_to_unreal_m(location):
    return unreal.Vector(
        float(location[1]) * 100.0,
        float(location[0]) * 100.0,
        float(location[2]) * 100.0,
    )


def create_level(visual_mesh, collision_mesh, source_report):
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

    visual_actor = spawn_static_mesh(
        visual_mesh,
        "S02_Visual",
        collision_enabled=False,
    )
    collision_actor = spawn_static_mesh(
        collision_mesh,
        "SM_S02_Collision",
        collision_enabled=True,
    )

    spawn_records = []
    for label, blender_location in (
        ("S02_Spawn_Vehicle_A", (0.0, 0.0, 0.30)),
        ("S02_Spawn_Vehicle_B", (12.0, 0.0, 0.30)),
    ):
        location = blender_to_unreal_m(blender_location)
        spawn = actor_subsystem.spawn_actor_from_class(
            unreal.PlayerStart,
            location,
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        spawn.set_actor_label(label)
        try:
            spawn.set_editor_property("tags", [unreal.Name(label)])
        except Exception:
            pass
        spawn_records.append(
            {
                "label": label,
                "locationCm": [
                    location.x,
                    location.y,
                    location.z,
                ],
            }
        )

    camera_records = []
    for name, values in source_report["cameraViews"].items():
        location_data, target_data, fov = values
        location = blender_to_unreal_m(location_data)
        target = blender_to_unreal_m(target_data)
        rotation = unreal.MathLibrary.find_look_at_rotation(
            location,
            target,
        )
        label = f"S02_Camera_{name}"
        camera = actor_subsystem.spawn_actor_from_class(
            unreal.CameraActor,
            location,
            rotation,
        )
        camera.set_actor_label(label)
        camera.camera_component.set_field_of_view(float(fov))
        camera_records.append(
            {
                "label": label,
                "locationCm": [
                    location.x,
                    location.y,
                    location.z,
                ],
                "targetCm": [
                    target.x,
                    target.y,
                    target.z,
                ],
                "fieldOfViewDegrees": float(fov),
            }
        )

    sun = actor_subsystem.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0.0, 0.0, 3000.0),
        unreal.Rotator(-38.0, -28.0, 0.0),
    )
    sun.set_actor_label("S02_Light_Sun")
    sun.light_component.set_editor_property("intensity", 6.5)
    sun.light_component.set_editor_property(
        "light_color",
        unreal.Color(255, 238, 214, 255),
    )
    sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

    sky = actor_subsystem.spawn_actor_from_class(
        unreal.SkyLight,
        unreal.Vector(0.0, 0.0, 1000.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    sky.set_actor_label("S02_Light_Sky")
    sky.light_component.set_editor_property("intensity", 0.9)
    sky.light_component.set_editor_property("real_time_capture", True)
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)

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
    for name, value in (
        ("override_auto_exposure_min_brightness", True),
        ("auto_exposure_min_brightness", 1.0),
        ("override_auto_exposure_max_brightness", True),
        ("auto_exposure_max_brightness", 1.0),
        ("override_auto_exposure_bias", True),
        ("auto_exposure_bias", 0.7),
        ("override_bloom_intensity", True),
        ("bloom_intensity", 0.25),
    ):
        try:
            settings.set_editor_property(name, value)
        except Exception:
            pass
    post.set_editor_property("settings", settings)

    orbit = actor_subsystem.spawn_actor_from_class(
        unreal.TargetPoint,
        blender_to_unreal_m((4.0, 0.0, 5.0)),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    orbit.set_actor_label("S02_Camera_OrbitCenter")

    if not level_subsystem.save_current_level():
        raise RuntimeError(f"Unable to save {LEVEL_PATH}")

    return {
        "status": (
            "PASS"
            if len(spawn_records) == 2 and len(camera_records) == 5
            else "FAIL"
        ),
        "levelPath": LEVEL_PATH,
        "visualActor": visual_actor.get_actor_label(),
        "collisionActor": collision_actor.get_actor_label(),
        "collisionEnabled": (
            collision_actor.static_mesh_component
            .get_collision_enabled()
            == unreal.CollisionEnabled.QUERY_AND_PHYSICS
        ),
        "visualCollisionDisabled": (
            visual_actor.static_mesh_component.get_collision_enabled()
            == unreal.CollisionEnabled.NO_COLLISION
        ),
        "spawns": spawn_records,
        "cameras": camera_records,
        "lighting": [
            "S02_Light_Sun",
            "S02_Light_Sky",
            "S02_SkyAtmosphere",
            "S02_HeightFog",
            "S02_PostProcess",
        ],
        "orbitCenter": "S02_Camera_OrbitCenter",
    }


for folder in (
    BASE_PATH,
    MESH_PATH,
    COLLISION_PATH,
    MATERIAL_PATH,
    TEXTURE_PATH,
):
    ensure_directory(folder)

visual = find_static_mesh(
    import_fbx(
        SOURCE_DIR / "SM_S02_CityRoad.fbx",
        MESH_PATH,
        "SM_S02_CityRoad",
    )
)
collision = find_static_mesh(
    import_fbx(
        SOURCE_DIR / "SM_S02_Collision.fbx",
        COLLISION_PATH,
        "SM_S02_Collision",
    )
)
source_report = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
textures = import_textures()
instances, material_rows, slots = create_material_instances(textures)
assignments, collision_instance = bind_materials(
    visual,
    collision,
    instances,
    slots,
)

import_result = {
    "status": "PASS",
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "visual": mesh_record(visual, source_report["dimensionsM"]),
    "collision": mesh_record(collision, source_report["dimensionsM"]),
}
IMPORT_REPORT.write_text(
    json.dumps(import_result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

material_result = {
    "status": (
        "PASS"
        if assignments
        and len(assignments) == len(slots["parts"]["S02_CityRoad"]["usedSlots"])
        else "FAIL"
    ),
    "textureCount": len(textures),
    "materialInstanceCount": len(material_rows) + 1,
    "materials": material_rows,
    "bindings": assignments,
    "collisionMaterial": collision_instance.get_path_name(),
}
MATERIAL_REPORT.write_text(
    json.dumps(material_result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

level_result = create_level(visual, collision, source_report)
LEVEL_REPORT.write_text(
    json.dumps(level_result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

if "FAIL" in {
    import_result["status"],
    material_result["status"],
    level_result["status"],
}:
    raise RuntimeError("S02 Unreal import validation failed")
unreal.log(f"S02_UNREAL_IMPORT_OK={IMPORT_REPORT}")
unreal.log(f"S02_UNREAL_MATERIALS_OK={MATERIAL_REPORT}")
unreal.log(f"S02_UNREAL_LEVEL_OK={LEVEL_REPORT}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
