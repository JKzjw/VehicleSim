"""Final B scene visual/LOD/lighting verification and UE screenshots."""

import json
import os
import time
from collections import defaultdict
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
OUTPUT = (
    TASK_ROOT
    / "04_跨组资产验收"
    / "B_S04_S05_FinalVisualAcceptance_2026-12-09.json"
)
SCENES = {
    "S04": {
        "level": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
        "visual_meshes": [
            "/Game/VehicleSim/Art/Scenes/S04_Bridge/Meshes/SM_S04_Visual",
            (
                "/Game/VehicleSim/Art/Scenes/S04_Bridge/Meshes"
                "/SM_S04_Visual_2"
            ),
        ],
        "spawns": ["S04_Spawn_Vehicle_A", "S04_Spawn_Vehicle_B"],
        "cameras": [
            "S04_Camera_Preview",
            "S04_Camera_RoadLevel",
            "S04_Camera_CollisionTest",
        ],
        "render_dir": (
            TASK_ROOT
            / "03_场景资产"
            / "S04_桥梁"
            / "05_渲染"
            / "UE最终检查"
        ),
        "asset_render_dir": "/Game/VehicleSim/Art/Scenes/S04_Bridge/Render",
        "blender_renders": [
            "S04_Preview.png",
            "S04_Reverse.png",
            "S04_RoadLevel.png",
            "S04_Overview.png",
            "S04_CollisionTest.png",
        ],
    },
    "S05": {
        "level": "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
        "visual_meshes": [
            "/Game/VehicleSim/Art/Scenes/S05_TestTrack/Meshes/SM_S05_Visual",
        ],
        "spawns": ["S05_Spawn_Vehicle_A", "S05_Spawn_Vehicle_B"],
        "cameras": [
            "S05_Camera_RaceWide",
            "S05_Camera_MainStraight",
            "S05_Camera_CollisionTest",
        ],
        "render_dir": (
            TASK_ROOT
            / "03_场景资产"
            / "S05_测试场"
            / "05_渲染"
            / "UE最终检查"
        ),
        "asset_render_dir": (
            "/Game/VehicleSim/Art/Scenes/S05_TestTrack/Render"
        ),
        "blender_renders": [
            "S05_Preview.png",
            "S05_RaceWide.png",
            "S05_MainStraight.png",
            "S05_Overview.png",
            "S05_CollisionTest.png",
        ],
    },
}
ENABLE_UE_CAPTURE = False

LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
STATIC_MESH_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
ASSET_LIBRARY = unreal.EditorAssetLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()


def vector_record(value):
    return [
        round(float(value.x), 3),
        round(float(value.y), 3),
        round(float(value.z), 3),
    ]


def mesh_check(path):
    mesh = ASSET_LIBRARY.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        return {"path": path, "exists": False}
    lod_count = STATIC_MESH_SUBSYSTEM.get_lod_count(mesh)
    triangles = [
        int(mesh.get_num_triangles(index))
        for index in range(lod_count)
    ]
    slots = STATIC_MESH_SUBSYSTEM.get_number_materials(mesh)
    missing = [
        index
        for index in range(slots)
        if mesh.get_material(index) is None
    ]
    return {
        "path": mesh.get_path_name(),
        "exists": True,
        "lodCount": lod_count,
        "lodTriangles": triangles,
        "materialSlots": slots,
        "missingMaterialSlots": missing,
        "lodPassed": (
            lod_count >= 3
            and triangles[0] > triangles[1] > triangles[2]
        ),
        "materialsPassed": slots > 0 and not missing,
    }


def actor_record(actor):
    return {
        "label": actor.get_actor_label(),
        "class": actor.get_class().get_name(),
        "location": vector_record(actor.get_actor_location()),
    }


def render_camera(
    scene_id,
    spec,
    camera,
    render_dir,
    asset_dir,
):
    render_dir.mkdir(parents=True, exist_ok=True)
    camera_suffix = camera.get_actor_label().replace(
        f"{scene_id}_Camera_",
        "",
    )
    asset_name = f"RT_{scene_id}_{camera_suffix}"
    if not ASSET_LIBRARY.does_directory_exist(asset_dir):
        ASSET_LIBRARY.make_directory(asset_dir)
    target_path = f"{asset_dir}/{asset_name}"
    render_target = ASSET_LIBRARY.load_asset(target_path)
    if render_target is None:
        render_target = ASSET_TOOLS.create_asset(
            asset_name,
            asset_dir,
            unreal.TextureRenderTarget2D,
            unreal.TextureRenderTargetFactoryNew(),
        )
    if render_target is None:
        raise RuntimeError(f"Unable to create {target_path}")
    render_target.set_editor_property("size_x", 1600)
    render_target.set_editor_property("size_y", 900)
    render_target.set_editor_property(
        "render_target_format",
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    render_target.set_editor_property(
        "clear_color",
        unreal.LinearColor(0.01, 0.015, 0.02, 1.0),
    )
    ASSET_LIBRARY.save_loaded_asset(
        render_target,
        only_if_is_dirty=True,
    )

    capture = ACTOR_SUBSYSTEM.spawn_actor_from_class(
        unreal.SceneCapture2D,
        camera.get_actor_location(),
        camera.get_actor_rotation(),
    )
    capture.set_actor_label(f"B_Render_{camera.get_actor_label()}")
    component = capture.capture_component2d
    component.set_editor_property("texture_target", render_target)
    component.set_editor_property(
        "fov_angle",
        float(
            camera.camera_component.get_editor_property(
                "field_of_view"
            )
        ),
    )
    component.set_editor_property("capture_every_frame", True)
    component.set_editor_property("capture_on_movement", False)
    component.set_editor_property(
        "capture_source",
        unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
    )
    post_process = component.get_editor_property("post_process_settings")
    post_process.set_editor_property(
        "override_auto_exposure_min_brightness", True
    )
    post_process.set_editor_property(
        "auto_exposure_min_brightness", 1.0
    )
    post_process.set_editor_property(
        "override_auto_exposure_max_brightness", True
    )
    post_process.set_editor_property(
        "auto_exposure_max_brightness", 1.0
    )
    post_process.set_editor_property(
        "override_auto_exposure_bias", True
    )
    post_process.set_editor_property("auto_exposure_bias", 0.0)
    component.set_editor_property(
        "post_process_blend_weight", 1.0
    )
    component.set_editor_property(
        "post_process_settings", post_process
    )
    for _ in range(12):
        component.capture_scene()
        time.sleep(1.5)
    filename = (
        camera.get_actor_label().replace(
            f"{scene_id}_Camera_",
            f"{scene_id}_UE_",
        )
        + "_2026-12-09.png"
    )
    output_path = render_dir / filename
    if output_path.exists():
        output_path.unlink()
    exported = unreal.RenderingLibrary.export_render_target(
        LEVEL_SUBSYSTEM.get_current_level().get_world(),
        render_target,
        str(render_dir),
        filename,
    )
    ASSET_LIBRARY.save_loaded_asset(
        render_target,
        only_if_is_dirty=True,
    )
    ACTOR_SUBSYSTEM.destroy_actor(capture)
    return {
        "camera": camera.get_actor_label(),
        "file": str(output_path),
        "exported": output_path.is_file(),
        "exists": output_path.is_file(),
        "bytes": output_path.stat().st_size if output_path.exists() else 0,
    }


results = {}
failures = []
for scene_id, spec in SCENES.items():
    runs = []
    render_results = []
    for run_index in range(2):
        if not LEVEL_SUBSYSTEM.load_level(spec["level"]):
            raise RuntimeError(f"Unable to load {spec['level']}")
        if run_index == 0 and ENABLE_UE_CAPTURE:
            unreal.SystemLibrary.execute_console_command(
                None,
                "r.SceneCapture.CullByDetailMode 0",
            )
            unreal.SystemLibrary.execute_console_command(
                None,
                "r.EyeAdaptationQuality 0",
            )
        actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
        by_label = {
            actor.get_actor_label(): actor for actor in actors
        }
        collision_groups = defaultdict(list)
        for actor in actors:
            if (
                isinstance(actor, unreal.StaticMeshActor)
                and "_COL_" in actor.get_actor_label()
            ):
                mesh = actor.static_mesh_component.get_editor_property(
                    "static_mesh"
                )
                collision_groups[
                    mesh.get_path_name() if mesh else "missing"
                ].append(actor)
        spawn_records = []
        for label in spec["spawns"]:
            actor = by_label.get(label)
            spawn_records.append(
                {
                    "label": label,
                    "found": actor is not None,
                    "class": (
                        actor.get_class().get_name() if actor else None
                    ),
                    "location": (
                        vector_record(actor.get_actor_location())
                        if actor
                        else None
                    ),
                }
            )
        classes = [actor.get_class().get_name() for actor in actors]
        runs.append(
            {
                "actorCount": len(actors),
                "cameraCount": classes.count("CameraActor"),
                "spawnPoints": spawn_records,
                "collisionProxyCount": sum(
                    len(group) for group in collision_groups.values()
                ),
                "uniqueCollisionMeshes": len(collision_groups),
                "allCollisionProxiesUnique": all(
                    len(group) == 1
                    for group in collision_groups.values()
                ),
                "lighting": {
                    "directionalLight": classes.count(
                        "DirectionalLight"
                    ),
                    "skyLight": classes.count("SkyLight"),
                    "skyAtmosphere": classes.count("SkyAtmosphere"),
                    "heightFog": classes.count(
                        "ExponentialHeightFog"
                    ),
                    "postProcessVolume": classes.count(
                        "PostProcessVolume"
                    ),
                },
            }
        )
        if run_index == 0 and ENABLE_UE_CAPTURE:
            for camera_name in spec["cameras"]:
                camera = by_label.get(camera_name)
                if camera is None:
                    failures.append(
                        f"Missing camera {camera_name} in {scene_id}"
                    )
                    continue
                render_results.append(
                    render_camera(
                        scene_id,
                        spec,
                        camera,
                        spec["render_dir"],
                        spec["asset_render_dir"],
                    )
                )
    scene_meshes = [
        mesh_check(path) for path in spec["visual_meshes"]
    ]
    blender_render_dir = spec["render_dir"].parent / "写实最终检查"
    blender_renders = [
        {
            "file": str(blender_render_dir / filename),
            "exists": (blender_render_dir / filename).is_file(),
            "bytes": (
                (blender_render_dir / filename).stat().st_size
                if (blender_render_dir / filename).is_file()
                else 0
            ),
        }
        for filename in spec["blender_renders"]
    ]
    level_checks = {
        "repeatLoadStable": (
            runs[0]["actorCount"] == runs[1]["actorCount"]
            and runs[0]["cameraCount"] == runs[1]["cameraCount"]
        ),
        "actorCountExpected": runs[0]["actorCount"]
        == (19 if scene_id == "S04" else 16),
        "cameraCountFive": runs[0]["cameraCount"] == 5,
        "spawnsPassed": all(
            item["found"] and item["class"] == "PlayerStart"
            for item in runs[0]["spawnPoints"]
        ),
        "collisionProxiesUnique": runs[0][
            "allCollisionProxiesUnique"
        ],
        "collisionProxyCountExpected": runs[0][
            "collisionProxyCount"
        ]
        == (4 if scene_id == "S04" else 2),
        "lightingComplete": (
            runs[0]["lighting"]["directionalLight"] >= 1
            and runs[0]["lighting"]["skyLight"] >= 1
            and runs[0]["lighting"]["skyAtmosphere"] >= 1
            and runs[0]["lighting"]["heightFog"] >= 1
            and runs[0]["lighting"]["postProcessVolume"] >= 1
        ),
        "meshLodsPassed": all(
            item.get("lodPassed") for item in scene_meshes
        ),
        "materialsPassed": all(
            item.get("materialsPassed") for item in scene_meshes
        ),
        "blenderScreenshotsPassed": (
            len(blender_renders) == len(spec["blender_renders"])
            and all(
                item["exists"] and item["bytes"] > 100000
                for item in blender_renders
            )
        ),
    }
    if not all(level_checks.values()):
        failures.append(
            f"{scene_id} checks failed: {level_checks}"
        )
    results[scene_id] = {
        "runs": runs,
        "meshes": scene_meshes,
        "checks": level_checks,
        "renders": render_results,
        "blenderRenders": blender_renders,
    }

report = {
    "status": "PASS" if not failures else "FAIL",
    "failures": failures,
    "scenes": results,
    "boundary": (
        "B visual/LOD/material/lighting/source-level cleanliness only. "
        "Blender 1600x900 renders are the visual evidence. UE command-line "
        "SceneCapture output was not used because exposure was not reliable. "
        "C physics PASS remains a separate provider result."
    ),
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2, default=str),
    encoding="utf-8",
)
unreal.log(f"B_S04_S05_FINAL_VISUAL_STATUS={report['status']}")
unreal.log(f"B_S04_S05_FINAL_VISUAL_REPORT={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
