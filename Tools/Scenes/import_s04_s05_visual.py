import json
import os
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ASSET_LIBRARY = unreal.EditorAssetLibrary
STATIC_MESH_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if LEVEL_SUBSYSTEM is None or ACTOR_SUBSYSTEM is None:
    raise RuntimeError("Unreal level/editor actor subsystem is unavailable")

unreal.SystemLibrary.execute_console_command(
    None, "Interchange.FeatureFlags.Import.FBX 0"
)


SCENES = {
    "S04": {
        "task_dir": TASK_ROOT / "03_场景资产" / "S04_桥梁",
        "base_path": "/Game/VehicleSim/Art/Scenes/S04_Bridge",
        "level_name": "L_S04_Bridge",
        "source_report": "S04_写实Blender场景检查.json",
        "export_report": "S04_Unreal写实导出.json",
        "visual_assets": [
            ("SM_S04_Visual.fbx", "SM_S04_Visual"),
            ("SM_S04_Visual_2.fbx", "SM_S04_Visual_2"),
        ],
        "collision_assets": [
            ("SM_S04_COL_Ground.fbx", "SM_S04_COL_Ground"),
            ("SM_S04_COL_Bridge.fbx", "SM_S04_COL_Bridge"),
            ("SM_S04_COL_Buildings.fbx", "SM_S04_COL_Buildings"),
            ("SM_S04_COL_Props.fbx", "SM_S04_COL_Props"),
        ],
    },
    "S05": {
        "task_dir": TASK_ROOT / "03_场景资产" / "S05_测试场",
        "base_path": "/Game/VehicleSim/Art/Scenes/S05_TestTrack",
        "level_name": "L_S05_TestTrack",
        "source_report": "S05_写实Blender场景检查.json",
        "export_report": "S05_Unreal写实导出.json",
        "visual_assets": [
            ("SM_S05_Visual.fbx", "SM_S05_Visual"),
        ],
        "collision_assets": [
            ("SM_S05_COL_Ground.fbx", "SM_S05_COL_Ground"),
            (
                "SM_S05_COL_TrackAndStructures.fbx",
                "SM_S05_COL_TrackAndStructures",
            ),
        ],
    },
}


def ensure_directory(path):
    if not ASSET_LIBRARY.does_directory_exist(path):
        ASSET_LIBRARY.make_directory(path)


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
    # The Blender exporter bakes UE centimetres into the mesh data. Enabling
    # scene-unit conversion here applies the metre-to-centimetre scale twice.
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
    ASSET_TOOLS.import_asset_tasks([task])
    imported = list(task.get_objects())
    if not imported:
        raise RuntimeError(f"Import produced no object: {filename}")
    for imported_object in imported:
        if isinstance(
            imported_object,
            (
                unreal.MaterialInterface,
                unreal.Texture,
            ),
        ):
            ASSET_LIBRARY.save_loaded_asset(
                imported_object,
                only_if_is_dirty=True,
            )
    return imported


def find_static_mesh(imported, expected_name):
    candidates = [obj for obj in imported if isinstance(obj, unreal.StaticMesh)]
    if not candidates:
        raise RuntimeError(f"No StaticMesh in import result: {expected_name}")
    for candidate in candidates:
        if candidate.get_name() == expected_name:
            return candidate
    return candidates[0]


def blender_to_unreal_m(location):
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


def mesh_dimensions_m(mesh):
    bounds = mesh.get_bounding_box()
    return [
        round(float(bounds.max.x - bounds.min.x) / 100.0, 4),
        round(float(bounds.max.y - bounds.min.y) / 100.0, 4),
        round(float(bounds.max.z - bounds.min.z) / 100.0, 4),
    ]


def mesh_record(mesh, expected_group=None):
    bounds = mesh.get_bounding_box()
    dimensions_m = mesh_dimensions_m(mesh)
    expected_dimensions_m = None
    scale_ratio = None
    if expected_group:
        expected_dimensions_m = [
            round(float(value), 4)
            for value in expected_group["sourceBoundsM"]["dimensions"]
        ]
        actual_sorted = sorted(dimensions_m)
        expected_sorted = sorted(expected_dimensions_m)
        ratios = [
            actual / expected
            for actual, expected in zip(actual_sorted, expected_sorted)
            if expected > 0.0
        ]
        if ratios:
            scale_ratio = round(sum(ratios) / len(ratios), 4)
    material_slots = []
    slot_count = STATIC_MESH_SUBSYSTEM.get_number_materials(mesh)
    for index in range(slot_count):
        material = mesh.get_material(index)
        material_slots.append(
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
        "boundsMinCm": [
            round(float(bounds.min.x), 3),
            round(float(bounds.min.y), 3),
            round(float(bounds.min.z), 3),
        ],
        "boundsMaxCm": [
            round(float(bounds.max.x), 3),
            round(float(bounds.max.y), 3),
            round(float(bounds.max.z), 3),
        ],
        "dimensionsM": dimensions_m,
        "expectedDimensionsM": expected_dimensions_m,
        "scaleRatio": scale_ratio,
        "scalePassed": (
            scale_ratio is not None
            and abs(scale_ratio - 1.0) <= 0.015
        ),
        "materialSlots": material_slots,
    }


def destroy_scene_actors(scene_id):
    prefixes = (f"{scene_id}_", f"SM_{scene_id}_")
    for actor in ACTOR_SUBSYSTEM.get_all_level_actors():
        if actor.get_actor_label().startswith(prefixes):
            ACTOR_SUBSYSTEM.destroy_actor(actor)


def spawn_static_mesh(mesh, label, collision_enabled):
    actor = ACTOR_SUBSYSTEM.spawn_actor_from_object(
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
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        component.set_collision_profile_name("NoCollision")
        component.set_editor_property("cast_shadow", True)
    return actor


def first_component(actor, component_class):
    for component in actor.get_components_by_class(component_class):
        if isinstance(component, component_class):
            return component
    raise RuntimeError(
        f"{actor.get_actor_label()} has no {component_class.__name__}"
    )


def create_outdoor_lighting(scene_id):
    sun = ACTOR_SUBSYSTEM.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0.0, 0.0, 3000.0),
        unreal.Rotator(-42.0, -28.0, 0.0),
    )
    sun.set_actor_label(f"{scene_id}_Light_Sun")
    sun_component = first_component(sun, unreal.DirectionalLightComponent)
    sun_component.set_editor_property("intensity", 6.0)
    sun_component.set_editor_property("light_color", unreal.Color(255, 238, 215, 255))
    sun_component.set_mobility(unreal.ComponentMobility.MOVABLE)

    sky = ACTOR_SUBSYSTEM.spawn_actor_from_class(
        unreal.SkyLight,
        unreal.Vector(0.0, 0.0, 1000.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    sky.set_actor_label(f"{scene_id}_Light_Sky")
    sky_component = first_component(sky, unreal.SkyLightComponent)
    sky_component.set_editor_property("intensity", 1.0)
    sky_component.set_editor_property("real_time_capture", True)
    sky_component.set_mobility(unreal.ComponentMobility.MOVABLE)

    try:
        atmosphere = ACTOR_SUBSYSTEM.spawn_actor_from_class(
            unreal.SkyAtmosphere,
            unreal.Vector(0.0, 0.0, 0.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        atmosphere.set_actor_label(f"{scene_id}_SkyAtmosphere")
    except Exception as error:
        unreal.log_warning(f"SkyAtmosphere unavailable: {error}")

    fog = ACTOR_SUBSYSTEM.spawn_actor_from_class(
        unreal.ExponentialHeightFog,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    fog.set_actor_label(f"{scene_id}_HeightFog")

    post_volume = ACTOR_SUBSYSTEM.spawn_actor_from_class(
        unreal.PostProcessVolume,
        unreal.Vector(0.0, 0.0, 500.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    post_volume.set_actor_label(f"{scene_id}_PostProcess")
    post_volume.set_editor_property("unbound", True)
    settings = post_volume.get_editor_property("settings")
    settings.set_editor_property("override_auto_exposure_min_brightness", True)
    settings.set_editor_property("auto_exposure_min_brightness", 1.0)
    settings.set_editor_property("override_auto_exposure_max_brightness", True)
    settings.set_editor_property("auto_exposure_max_brightness", 1.0)
    settings.set_editor_property("override_auto_exposure_bias", True)
    settings.set_editor_property("auto_exposure_bias", 1.0)
    settings.set_editor_property("override_bloom_intensity", True)
    settings.set_editor_property("bloom_intensity", 0.35)
    post_volume.set_editor_property("settings", settings)


def spawn_markers_and_cameras(scene_id, source):
    marker_records = {}
    for spawn_name, spawn_data in source["spawnPoints"].items():
        location = blender_to_unreal_m(spawn_data["blenderLocation"])
        yaw = float(spawn_data.get("yawDegrees", 0.0))
        # The shared scene interface requires PlayerStart (or the future
        # BP_SceneSpawnPoint). TargetPoint alone is not a valid scene spawn.
        actor = ACTOR_SUBSYSTEM.spawn_actor_from_class(
            unreal.PlayerStart,
            location,
            unreal.Rotator(0.0, 0.0, yaw),
        )
        actor.set_actor_label(spawn_name)
        try:
            actor.set_editor_property("tags", [unreal.Name(spawn_name)])
        except Exception:
            pass
        marker_records[spawn_name] = {
            "locationCm": [location.x, location.y, location.z],
            "yawDegrees": yaw,
        }

    for camera_name, camera_data in source["cameras"].items():
        location = blender_to_unreal_m(camera_data["blenderLocation"])
        rotation = lookup_rotation(
            camera_data["blenderLocation"],
            camera_data["lookTargetBlender"],
        )
        actor = ACTOR_SUBSYSTEM.spawn_actor_from_class(
            unreal.CameraActor, location, rotation
        )
        actor.set_actor_label(camera_name)
        actor.camera_component.set_editor_property(
            "field_of_view",
            float(camera_data["fieldOfViewDegrees"]),
        )

    orbit = ACTOR_SUBSYSTEM.spawn_actor_from_class(
        unreal.TargetPoint,
        blender_to_unreal_m(source["orbitCenter"]),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    orbit.set_actor_label(f"{scene_id}_Camera_OrbitCenter")
    return marker_records


def process_scene(scene_id, spec):
    task_dir = spec["task_dir"]
    export_dir = task_dir / "04_导出" / "UnrealScene"
    source_report_path = task_dir / "07_交接资料" / spec["source_report"]
    export_report_path = task_dir / "07_交接资料" / spec["export_report"]
    task_report_path = task_dir / "07_交接资料" / f"{scene_id}_UE视觉资产接入.json"
    repo_report_path = (
        Path(unreal.Paths.project_dir())
        / "Docs"
        / "S04_S05"
        / f"{scene_id}_UE视觉资产接入.json"
    )

    with source_report_path.open("r", encoding="utf-8") as handle:
        source_report = json.load(handle)
    with export_report_path.open("r", encoding="utf-8") as handle:
        export_report = json.load(handle)
    expected_groups = {
        group["objectName"]: group
        for group in export_report["exports"].values()
    }

    base_path = spec["base_path"]
    mesh_path = f"{base_path}/Meshes"
    collision_path = f"{base_path}/Collision"
    level_path = f"{base_path}/{spec['level_name']}"
    for folder in (base_path, mesh_path, collision_path):
        ensure_directory(folder)

    visual_meshes = []
    for filename, asset_name in spec["visual_assets"]:
        imported = import_fbx(
            export_dir / filename,
            mesh_path,
            asset_name,
        )
        visual_meshes.append(find_static_mesh(imported, asset_name))

    collision_meshes = []
    for filename, asset_name in spec["collision_assets"]:
        imported = import_fbx(
            export_dir / filename,
            collision_path,
            asset_name,
        )
        collision_meshes.append(find_static_mesh(imported, asset_name))

    if ASSET_LIBRARY.does_asset_exist(level_path):
        if not LEVEL_SUBSYSTEM.load_level(level_path):
            raise RuntimeError(f"Unable to load {level_path}")
    else:
        if not LEVEL_SUBSYSTEM.new_level(level_path):
            raise RuntimeError(f"Unable to create {level_path}")

    destroy_scene_actors(scene_id)
    create_outdoor_lighting(scene_id)

    visual_actors = []
    for index, mesh in enumerate(visual_meshes, start=1):
        suffix = "" if index == 1 else f"_{index}"
        actor = spawn_static_mesh(
            mesh,
            f"{scene_id}_Visual{suffix}",
            collision_enabled=False,
        )
        visual_actors.append(actor.get_actor_label())

    collision_actors = []
    for mesh in collision_meshes:
        actor = spawn_static_mesh(
            mesh,
            mesh.get_name(),
            collision_enabled=True,
        )
        collision_actors.append(actor.get_actor_label())

    spawn_records = spawn_markers_and_cameras(scene_id, source_report)
    for mesh in visual_meshes + collision_meshes:
        ASSET_LIBRARY.save_loaded_asset(mesh, only_if_is_dirty=True)
    LEVEL_SUBSYSTEM.save_current_level()

    assets = sorted(
        ASSET_LIBRARY.list_assets(base_path, recursive=True)
    )
    material_assets = [
        path
        for path in assets
        if isinstance(ASSET_LIBRARY.load_asset(path), unreal.MaterialInterface)
    ]
    texture_assets = [
        path
        for path in assets
        if isinstance(ASSET_LIBRARY.load_asset(path), unreal.Texture)
    ]

    report = {
        "status": (
            "PASS"
            if all(
                mesh_record(mesh, expected_groups.get(mesh.get_name()))[
                    "scalePassed"
                ]
                for mesh in visual_meshes + collision_meshes
            )
            else "FAIL"
        ),
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "assetId": scene_id,
        "levelPath": level_path,
        "visualActors": visual_actors,
        "collisionActors": collision_actors,
        "visualMeshes": [
            mesh_record(mesh, expected_groups.get(mesh.get_name()))
            for mesh in visual_meshes
        ],
        "collisionMeshes": [
            mesh_record(mesh, expected_groups.get(mesh.get_name()))
            for mesh in collision_meshes
        ],
        "spawnPoints": spawn_records,
        "materialAssetCount": len(material_assets),
        "materialAssets": material_assets,
        "textureAssetCount": len(texture_assets),
        "textureAssets": texture_assets,
        "assetCount": len(assets),
        "assets": assets,
        "sourceExportStatus": export_report.get("status"),
        "boundary": (
            "B visual asset import and preview only; C owns collision "
            "channels, physics validation, UI and scene Data Asset."
        ),
    }
    task_report_path.parent.mkdir(parents=True, exist_ok=True)
    repo_report_path.parent.mkdir(parents=True, exist_ok=True)
    for output in (task_report_path, repo_report_path):
        output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    unreal.log(f"{scene_id}_UNREAL_VISUAL_IMPORT_OK={task_report_path}")
    return report


results = {}
for current_scene_id, current_spec in SCENES.items():
    results[current_scene_id] = process_scene(
        current_scene_id, current_spec
    )

unreal.log("B_S04_S05_UNREAL_VISUAL_IMPORT_ALL_OK")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
