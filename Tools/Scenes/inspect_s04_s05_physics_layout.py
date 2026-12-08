"""Inspect the C-owned physics layout for the S04/S05 B delivery."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_S04_S05_2026-12-08"
    / "scene_layout_audit.json"
)
LEVELS = {
    "S04": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
    "S05": "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
}
LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def vector(value):
    return [
        round(float(value.x), 3),
        round(float(value.y), 3),
        round(float(value.z), 3),
    ]


def rotator(value):
    return [
        round(float(value.pitch), 3),
        round(float(value.yaw), 3),
        round(float(value.roll), 3),
    ]


def bounds_record(origin, extent):
    return {
        "origin": vector(origin),
        "extent": vector(extent),
        "min": vector(
            unreal.Vector(
                origin.x - extent.x,
                origin.y - extent.y,
                origin.z - extent.z,
            )
        ),
        "max": vector(
            unreal.Vector(
                origin.x + extent.x,
                origin.y + extent.y,
                origin.z + extent.z,
            )
        ),
    }


def body_setup_record(mesh):
    body_setup = mesh.get_editor_property("body_setup")
    if body_setup is None:
        return {
            "exists": False,
        }
    agg_geom = body_setup.get_editor_property("agg_geom")
    boxes = []
    for box in agg_geom.get_editor_property("box_elems"):
        boxes.append(
            {
                "center": vector(box.get_editor_property("center")),
                "x": round(float(box.get_editor_property("x")), 3),
                "y": round(float(box.get_editor_property("y")), 3),
                "z": round(float(box.get_editor_property("z")), 3),
            }
        )
    convex = agg_geom.get_editor_property("convex_elems")
    return {
        "exists": True,
        "simpleElementCount": len(boxes) + len(convex),
        "boxCount": len(boxes),
        "boxes": boxes,
        "convexCount": len(convex),
        "collisionTraceFlag": str(
            body_setup.get_editor_property("collision_trace_flag")
        ),
    }


def actor_record(actor):
    bounds_origin, bounds_extent = actor.get_actor_bounds(False)
    row = {
        "label": actor.get_actor_label(),
        "class": actor.get_class().get_name(),
        "location": vector(actor.get_actor_location()),
        "rotation": rotator(actor.get_actor_rotation()),
        "scale": vector(actor.get_actor_scale3d()),
        "tags": [str(tag) for tag in actor.get_editor_property("tags")],
        "bounds": bounds_record(bounds_origin, bounds_extent),
    }
    if isinstance(actor, unreal.StaticMeshActor):
        component = actor.static_mesh_component
        mesh = component.get_editor_property("static_mesh")
        row.update(
            {
                "mesh": mesh.get_path_name() if mesh else None,
                "triangleCount": mesh.get_num_triangles(0) if mesh else 0,
                "collisionEnabled": str(component.get_collision_enabled()),
                "collisionProfile": str(
                    component.get_collision_profile_name()
                ),
            }
        )
        if mesh:
            try:
                row["bodySetup"] = body_setup_record(mesh)
            except Exception as error:
                row["bodySetupError"] = str(error)
    if isinstance(actor, unreal.PlayerStart):
        row["playerStartTag"] = str(
            actor.get_editor_property("player_start_tag")
        )
    return row


def main():
    reports = {}
    for scene_id, level in LEVELS.items():
        loaded = LEVEL_SUBSYSTEM.load_level(level)
        if not loaded:
            reports[scene_id] = {
                "status": "FAIL",
                "level": level,
                "error": "level could not be loaded",
            }
            continue
        actors = list(ACTOR_SUBSYSTEM.get_all_level_actors())
        rows = [actor_record(actor) for actor in actors]
        spawns = [
            row
            for row in rows
            if row["class"] == "PlayerStart"
            and row["label"].startswith(f"{scene_id}_Spawn_Vehicle_")
        ]
        cameras = [
            row
            for row in rows
            if row["class"] == "CameraActor"
        ]
        collision_proxies = [
            row
            for row in rows
            if "COL_" in row["label"] and row.get("mesh")
        ]
        checks = {
            "twoSpawnPoints": len(spawns) == 2,
            "atLeastThreeCameras": len(cameras) >= 3,
            "twoOrMoreCollisionProxies": len(collision_proxies) >= 2,
            "allSpawnPointTagged": all(
                scene_id in " ".join(row["tags"])
                for row in spawns
            ),
            "allProxyPhysicsEnabled": all(
                "QUERY_AND_PHYSICS" in row["collisionEnabled"].upper()
                for row in collision_proxies
            ),
            "allProxyCollisionGeometryAvailable": all(
                row.get("mesh")
                and row.get("triangleCount", 0) > 0
                and row.get("bodySetup", {}).get("exists", False)
                for row in collision_proxies
            ),
        }
        reports[scene_id] = {
            "status": "PASS" if all(checks.values()) else "FAIL",
            "level": level,
            "actorCount": len(rows),
            "checks": checks,
            "spawnPoints": spawns,
            "cameras": cameras,
            "collisionProxies": collision_proxies,
            "actors": rows,
        }

    report = {
        "status": (
            "PASS"
            if all(item["status"] == "PASS" for item in reports.values())
            else "FAIL"
        ),
        "testKind": "c_s04_s05_physics_layout_audit",
        "scenes": reports,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"C_S04_S05_LAYOUT_AUDIT={report['status']} report={REPORT_PATH}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
