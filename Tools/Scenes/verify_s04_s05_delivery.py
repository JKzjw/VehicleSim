"""Verify the final B visual delivery for S04 and S05.

This verifies visual assets, proxy presence, level layout, spawns and cameras.
It deliberately does not claim C-owned collision channels, physics tuning,
scene Data Assets or UI completion.
"""

import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
PROJECT_DOCS = Path(unreal.Paths.project_dir()) / "Docs" / "S04_S05"
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
STATIC_MESH_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
ASSET_LIBRARY = unreal.EditorAssetLibrary

SCENES = {
    "S04": {
        "task_dir": TASK_ROOT / "03_场景资产" / "S04_桥梁",
        "level": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
        "visual_meshes": ["SM_S04_Visual", "SM_S04_Visual_2"],
        "collision_meshes": [
            "SM_S04_COL_Ground",
            "SM_S04_COL_Bridge",
            "SM_S04_COL_Buildings",
            "SM_S04_COL_Props",
        ],
        "spawns": [
            "S04_Spawn_Vehicle_A",
            "S04_Spawn_Vehicle_B",
        ],
    },
    "S05": {
        "task_dir": TASK_ROOT / "03_场景资产" / "S05_测试场",
        "level": "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
        "visual_meshes": ["SM_S05_Visual"],
        "collision_meshes": [
            "SM_S05_COL_Ground",
            "SM_S05_COL_TrackAndStructures",
        ],
        "spawns": [
            "S05_Spawn_Vehicle_A",
            "S05_Spawn_Vehicle_B",
        ],
    },
}


def vec(value):
    return [round(float(value.x), 3), round(float(value.y), 3), round(float(value.z), 3)]


def mesh_dimensions_m(mesh):
    bounds = mesh.get_bounding_box()
    return [
        float(bounds.max.x - bounds.min.x) / 100.0,
        float(bounds.max.y - bounds.min.y) / 100.0,
        float(bounds.max.z - bounds.min.z) / 100.0,
    ]


def scale_ratio(actual, expected):
    ratios = [
        actual_value / expected_value
        for actual_value, expected_value in zip(
            sorted(actual), sorted(expected)
        )
        if expected_value > 0.0
    ]
    return sum(ratios) / len(ratios) if ratios else None


def resolve_mesh(base_path, folder, mesh_name):
    path = f"{base_path}/{folder}/{mesh_name}.{mesh_name}"
    mesh = ASSET_LIBRARY.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Missing StaticMesh {path}")
    return mesh


def mesh_check(mesh, expected_group):
    slot_count = STATIC_MESH_SUBSYSTEM.get_number_materials(mesh)
    missing = [
        index
        for index in range(slot_count)
        if mesh.get_material(index) is None
    ]
    actual = mesh_dimensions_m(mesh)
    expected = [
        float(value) for value in expected_group["sourceBoundsM"]["dimensions"]
    ]
    ratio = scale_ratio(actual, expected)
    return {
        "path": mesh.get_path_name(),
        "triangles": mesh.get_num_triangles(0),
        "vertices": mesh.get_num_vertices(0),
        "dimensionsM": [round(value, 4) for value in actual],
        "expectedDimensionsM": [round(value, 4) for value in expected],
        "scaleRatio": round(ratio, 4) if ratio is not None else None,
        "scalePassed": bool(ratio is not None and abs(ratio - 1.0) <= 0.015),
        "slotCount": slot_count,
        "missingMaterialSlots": missing,
    }


def actor_component_record(actor):
    component = actor.static_mesh_component
    return {
        "label": actor.get_actor_label(),
        "class": actor.get_class().get_name(),
        "mesh": component.get_editor_property("static_mesh").get_path_name(),
        "collisionEnabled": str(component.get_collision_enabled()),
        "collisionProfile": str(component.get_collision_profile_name()),
        "scale": vec(actor.get_actor_scale3d()),
    }


def process_scene(scene_id, spec):
    if not LEVEL_SUBSYSTEM.load_level(spec["level"]):
        raise RuntimeError(f"Unable to load {spec['level']}")

    actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
    actor_by_label = {
        actor.get_actor_label(): actor for actor in actors
    }
    expected_spawn_labels = spec["spawns"]
    spawn_actors = [
        actor_by_label.get(label) for label in expected_spawn_labels
    ]
    spawns_passed = all(
        actor is not None and actor.get_class().get_name() == "PlayerStart"
        for actor in spawn_actors
    )
    camera_count = sum(
        actor.get_class().get_name() == "CameraActor" for actor in actors
    )

    base_path = spec["level"].rsplit("/", 1)[0]
    export_path = (
        spec["task_dir"] / "07_交接资料" / f"{scene_id}_Unreal写实导出.json"
    )
    export_report = json.loads(export_path.read_text(encoding="utf-8"))
    expected_groups = {
        group["objectName"]: group
        for group in export_report["exports"].values()
    }

    visual_checks = {
        mesh_name: mesh_check(
            resolve_mesh(base_path, "Meshes", mesh_name),
            expected_groups[mesh_name],
        )
        for mesh_name in spec["visual_meshes"]
    }
    collision_checks = {
        mesh_name: mesh_check(
            resolve_mesh(base_path, "Collision", mesh_name),
            expected_groups[mesh_name],
        )
        for mesh_name in spec["collision_meshes"]
    }

    visual_actor_records = []
    visual_collision_disabled = True
    for mesh_name in spec["visual_meshes"]:
        matching = [
            actor
            for actor in actors
            if isinstance(actor, unreal.StaticMeshActor)
            and actor.static_mesh_component.get_editor_property(
                "static_mesh"
            ).get_name() == mesh_name
        ]
        if not matching:
            visual_collision_disabled = False
            continue
        for actor in matching:
            record = actor_component_record(actor)
            visual_actor_records.append(record)
            if "NO_COLLISION" not in record["collisionEnabled"].upper():
                visual_collision_disabled = False

    collision_actor_records = []
    collision_proxy_enabled = True
    for mesh_name in spec["collision_meshes"]:
        actor = next(
            (
                item
                for item in actors
                if item.get_actor_label() == mesh_name
            ),
            None,
        )
        if actor is None:
            collision_proxy_enabled = False
            continue
        record = actor_component_record(actor)
        collision_actor_records.append(record)
        if "QUERY_AND_PHYSICS" not in record["collisionEnabled"].upper():
            collision_proxy_enabled = False

    scene_prefix = f"{scene_id}_"
    level_local_actor_count = sum(
        actor.get_actor_label().startswith(scene_prefix)
        or actor.get_actor_label().startswith("SM_" + scene_prefix)
        or actor.get_class().get_name() in {"CameraActor", "PlayerStart"}
        for actor in actors
    )
    visual_scale_passed = all(
        record["scalePassed"] for record in visual_checks.values()
    )
    visual_materials_passed = all(
        not record["missingMaterialSlots"]
        for record in list(visual_checks.values())
        + list(collision_checks.values())
    )
    checks = {
        "levelLoaded": True,
        "visualScalePassed": visual_scale_passed,
        "visualMaterialSlotsPassed": visual_materials_passed,
        "visualCollisionDisabled": visual_collision_disabled,
        "collisionProxyActorsPresent": len(collision_actor_records)
        == len(spec["collision_meshes"]),
        "collisionPreviewEnabled": collision_proxy_enabled,
        "spawnPointClassAndLabelsPassed": spawns_passed,
        "cameraCountAtLeastThree": camera_count >= 3,
        "actorScaleNormalized": all(
            record["scale"] == [1.0, 1.0, 1.0]
            for record in visual_actor_records + collision_actor_records
        ),
    }
    report = {
        "status": "PASS" if all(checks.values()) else "FAIL",
        "assetId": scene_id,
        "levelPath": spec["level"],
        "levelActorCount": len(actors),
        "levelLocalActorCount": level_local_actor_count,
        "checks": checks,
        "visualMeshes": visual_checks,
        "collisionMeshes": collision_checks,
        "visualActors": visual_actor_records,
        "collisionActors": collision_actor_records,
        "spawnActors": [
            {
                "label": actor.get_actor_label(),
                "class": actor.get_class().get_name(),
                "location": vec(actor.get_actor_location()),
                "tags": [str(tag) for tag in actor.get_editor_property("tags")],
            }
            for actor in spawn_actors
            if actor is not None
        ],
        "cameraCount": camera_count,
        "boundary": (
            "B visual/proxy/layout verification only. C owns dedicated "
            "collision channels, physics validation and scene Data Assets."
        ),
    }

    task_report = (
        spec["task_dir"] / "07_交接资料" / f"{scene_id}_UE最终交付检查.json"
    )
    repo_report = PROJECT_DOCS / f"{scene_id}_UE最终交付检查.json"
    task_report.parent.mkdir(parents=True, exist_ok=True)
    repo_report.parent.mkdir(parents=True, exist_ok=True)
    for output in (task_report, repo_report):
        output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
    unreal.log(f"{scene_id}_FINAL_DELIVERY_CHECK_STATUS={report['status']}")
    return report


results = {
    scene_id: process_scene(scene_id, spec)
    for scene_id, spec in SCENES.items()
}
if any(result["status"] != "PASS" for result in results.values()):
    raise RuntimeError("S04/S05 final delivery verification failed")

unreal.log("B_S04_S05_FINAL_DELIVERY_CHECK_ALL_OK")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
