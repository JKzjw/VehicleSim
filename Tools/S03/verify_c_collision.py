import json
import math
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
V04_ROOT = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
COLLISION_PREVIEW_MATERIAL = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Collision/"
    "MI_S03_CollisionPreview"
)
PROJECT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)
)
REPORT_PATH = os.path.join(
    PROJECT_DIR, "Saved", "S03", "C_CollisionAcceptance.json"
)
DUAL_VEHICLE_REPORT_PATH = os.path.join(
    PROJECT_DIR, "Saved", "S03", "DualVehicleCollision.json"
)
EXPECTED_SPAWNS = {
    "S03_Spawn_Vehicle_A": (680.0, 0.0, 10.0),
    "S03_Spawn_Vehicle_B": (700.0, 480.0, 10.0),
}


def vector_tuple(vector):
    return (float(vector.x), float(vector.y), float(vector.z))


def rotator_yaw(rotator):
    try:
        return float(rotator.yaw)
    except Exception:
        return float(rotator.z)


def close_tuple(actual, expected, tolerance=0.1):
    return all(
        abs(actual[index] - expected[index]) <= tolerance
        for index in range(3)
    )


def load_json_if_present(path):
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def get_editor_world():
    try:
        subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = subsystem.get_editor_world()
        if world:
            return world
    except Exception:
        pass
    return unreal.EditorLevelLibrary.get_editor_world()


def find_actors_by_label():
    actors = {}
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actor_subsystem.get_all_level_actors():
        actors[actor.get_actor_label()] = actor
    return actors


def resolve_environment_trace_channel():
    for name in (
        "ECC_GameTraceChannel1",
        "ECC_GAME_TRACE_CHANNEL1",
        "TRACE_TYPE_QUERY1",
    ):
        value = getattr(unreal.TraceTypeQuery, name, None)
        if value is not None:
            return name, value
    return None, unreal.TraceTypeQuery.ECC_VISIBILITY


def run_line_trace(world, start, end, trace_channel):
    ignored_actors = unreal.Array(unreal.Actor)
    hit = unreal.SystemLibrary.line_trace_single(
        world,
        unreal.Vector(*start),
        unreal.Vector(*end),
        trace_channel,
        True,
        ignored_actors,
        unreal.DrawDebugTrace.NONE,
        True,
    )
    if not hit:
        return {"hit": False, "start": start, "end": end}

    data = hit.to_dict()
    hit_actor = data.get("actor")
    hit_label = None
    if hit_actor:
        try:
            hit_label = hit_actor.get_actor_label()
        except Exception:
            hit_label = str(hit_actor)
    location = data.get("location")
    return {
        "hit": True,
        "start": start,
        "end": end,
        "location": vector_tuple(location) if location else None,
        "actor": hit_label,
        "distance": data.get("distance"),
    }


def inspect_collision_actor(actor):
    component = actor.static_mesh_component
    mesh = component.static_mesh
    bounds_origin, bounds_extent = actor.get_actor_bounds(False)
    item = {
        "actor": actor.get_actor_label(),
        "class": actor.get_class().get_name(),
        "mesh": mesh.get_path_name() if mesh else None,
        "triangles": mesh.get_num_triangles(0) if mesh else 0,
        "vertices": mesh.get_num_vertices(0) if mesh else 0,
        "hiddenInGame": bool(component.get_editor_property("hidden_in_game")),
        "boundsOrigin": vector_tuple(bounds_origin),
        "boundsExtent": vector_tuple(bounds_extent),
    }
    for method_name, field in (
        ("get_collision_profile_name", "profile"),
        ("get_collision_enabled", "collisionEnabled"),
    ):
        method = getattr(component, method_name, None)
        if method:
            try:
                value = method()
                item[field] = value.name if hasattr(value, "name") else str(value)
            except Exception as error:
                item[field + "Error"] = str(error)
    response_method = getattr(component, "get_collision_response_to_channel", None)
    collision_channel = getattr(
        unreal.CollisionChannel, "ECC_GameTraceChannel1", None
    )
    if response_method and collision_channel is not None:
        try:
            response = response_method(collision_channel)
            item["environmentStaticResponse"] = (
                response.name if hasattr(response, "name") else str(response)
            )
        except Exception as error:
            item["environmentStaticResponseError"] = str(error)
    if mesh:
        try:
            mesh_bounds = mesh.get_bounding_box()
            item["meshBounds"] = {
                "min": vector_tuple(mesh_bounds.min),
                "max": vector_tuple(mesh_bounds.max),
            }
        except Exception as error:
            item["meshBoundsError"] = str(error)
        for property_name in (
            "collision_complexity",
            "complex_collision_trace_flag",
            "collision_trace_flag",
        ):
            try:
                value = mesh.get_editor_property(property_name)
                item[property_name] = (
                    value.name if hasattr(value, "name") else str(value)
                )
            except Exception:
                pass
        try:
            property_names = mesh.get_class().get_editor_property_names()
            item["collisionProperties"] = [
                name for name in property_names if "collision" in name.lower()
            ]
        except Exception as error:
            item["collisionPropertiesError"] = str(error)
    return item


def config_declares_environment_static():
    config_path = os.path.join(PROJECT_DIR, "Config", "DefaultEngine.ini")
    with open(config_path, "r", encoding="utf-8") as handle:
        config = handle.read()
    return (
        "[/Script/Engine.CollisionProfile]" in config
        and 'Name="EnvironmentStatic"' in config
        and "Channel=ECC_GameTraceChannel1" in config
    )


def main():
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError("Unable to load " + LEVEL_PATH)

    world = get_editor_world()
    actors = find_actors_by_label()
    collision_actor = actors.get("S03_COL_Proxy")
    if not collision_actor:
        raise RuntimeError("S03_COL_Proxy is missing")
    collision_details = inspect_collision_actor(collision_actor)

    channel_name, trace_channel = resolve_environment_trace_channel()
    visibility_channel = unreal.TraceTypeQuery.ECC_VISIBILITY
    spawn_results = {}
    for label, expected in EXPECTED_SPAWNS.items():
        actor = actors.get(label)
        if not actor:
            spawn_results[label] = {"pass": False, "error": "missing"}
            continue
        actual = vector_tuple(actor.get_actor_location())
        yaw = rotator_yaw(actor.get_actor_rotation())
        spawn_results[label] = {
            "pass": close_tuple(actual, expected)
            and abs(yaw - 180.0) <= 0.1,
            "location": actual,
            "expected": expected,
            "yaw": yaw,
        }

    trace_cases = {
        "floor": ((650.0, 0.0, 200.0), (650.0, 0.0, -50.0)),
        "right_wall": ((200.0, 0.0, 250.0), (1500.0, 0.0, 250.0)),
        "left_wall": ((-200.0, 0.0, 250.0), (-1500.0, 0.0, 250.0)),
        "back_wall": ((0.0, 500.0, 250.0), (0.0, 1600.0, 250.0)),
        "front_wall": ((0.0, -500.0, 250.0), (0.0, -1600.0, 250.0)),
    }
    traces = {}
    for name, (start, end) in trace_cases.items():
        traces[name] = {
            "environmentStatic": run_line_trace(
                world, start, end, trace_channel
            ),
            "visibility": run_line_trace(
                world, start, end, visibility_channel
            ),
        }

    raised_samples = []
    for x in range(-800, 801, 100):
        for y in range(-1000, 1001, 100):
            result = run_line_trace(
                world,
                (float(x), float(y), 250.0),
                (float(x), float(y), -25.0),
                trace_channel,
            )
            location = result.get("location")
            visibility_result = run_line_trace(
                world,
                (float(x), float(y), 250.0),
                (float(x), float(y), -25.0),
                visibility_channel,
            )
            visibility_location = visibility_result.get("location")
            if location and 15.0 < location[2] < 150.0:
                raised_samples.append(
                    {
                        "x": float(x),
                        "y": float(y),
                        "z": location[2],
                        "trace": "EnvironmentStatic",
                    }
                )
            elif visibility_location and 15.0 < visibility_location[2] < 150.0:
                raised_samples.append(
                    {
                        "x": float(x),
                        "y": float(y),
                        "z": visibility_location[2],
                        "trace": "Visibility",
                    }
                )

    editor_asset = unreal.EditorAssetLibrary
    v04_present = editor_asset.does_directory_exist(V04_ROOT)
    collision_preview_present = editor_asset.does_asset_exist(
        COLLISION_PREVIEW_MATERIAL
    )
    spawn_a = EXPECTED_SPAWNS["S03_Spawn_Vehicle_A"]
    spawn_b = EXPECTED_SPAWNS["S03_Spawn_Vehicle_B"]
    spawn_distance_cm = math.dist(spawn_a, spawn_b)
    vehicle_actors = [
        label
        for label, actor in actors.items()
        if "V04" in label or "Vehicle" in actor.get_class().get_name()
    ]
    dual_vehicle_report = load_json_if_present(DUAL_VEHICLE_REPORT_PATH)
    collision_pass = bool(
        dual_vehicle_report
        and dual_vehicle_report.get("status") == "PASS"
        and dual_vehicle_report.get("collisionObserved")
        and dual_vehicle_report.get("collisionEvents", 0) > 0
        and dual_vehicle_report.get("headToHeadContact")
        and dual_vehicle_report.get("frontPlaneSeparationCm", 999.0) <= 10.0
        and dual_vehicle_report.get("verticalMotionContained")
    )
    scene_reset_pass = bool(
        dual_vehicle_report
        and dual_vehicle_report.get("status") == "PASS"
        and dual_vehicle_report.get("resetPositionsValid")
        and dual_vehicle_report.get("resetVelocitiesValid")
    )

    wall_names = ("left_wall", "right_wall", "back_wall")
    wall_hit_count = sum(
        1
        for name in wall_names
        if traces[name]["environmentStatic"]["hit"]
    )
    environment_channel_pass = (
        config_declares_environment_static() and channel_name is not None
    )
    report = {
        "levelPath": LEVEL_PATH,
        "traceChannel": {
            "configuredName": "EnvironmentStatic",
            "resolvedEnum": channel_name,
            "sameEnumAsVisibility": trace_channel == visibility_channel,
            "configPass": config_declares_environment_static(),
            "visibilityProxySampleHit": run_line_trace(
                world,
                (650.0, 0.0, 200.0),
                (650.0, 0.0, -50.0),
                visibility_channel,
            )["hit"],
        },
        "collisionActor": collision_details,
        "contentDependencies": {
            "collisionPreviewMaterial": COLLISION_PREVIEW_MATERIAL,
            "collisionPreviewMaterialPresent": collision_preview_present,
        },
        "spawnPoints": spawn_results,
        "geometryTraces": traces,
        "raisedSurfaceSampleCount": len(raised_samples),
        "raisedSurfaceSamples": raised_samples[:20],
        "dualVehicleCollision": {
            "scope": "isolated_vehicle_envelope_collision_proxy",
            "status": "pass" if collision_pass else (
                "blocked" if not v04_present else "fail"
            ),
            "v04ContentPresent": v04_present,
            "levelVehicleActors": vehicle_actors,
            "acceptanceReport": DUAL_VEHICLE_REPORT_PATH,
            "testPawns": (
                dual_vehicle_report.get("testPawns", [])
                if dual_vehicle_report
                else []
            ),
            "collisionObserved": (
                dual_vehicle_report.get("collisionObserved")
                if dual_vehicle_report
                else False
            ),
            "collisionEvents": (
                dual_vehicle_report.get("collisionEvents", 0)
                if dual_vehicle_report
                else 0
            ),
            "gravityDisabled": (
                dual_vehicle_report.get("gravityDisabled")
                if dual_vehicle_report
                else None
            ),
            "collisionMode": (
                dual_vehicle_report.get("collisionMode")
                if dual_vehicle_report
                else None
            ),
            "headToHeadContact": (
                dual_vehicle_report.get("headToHeadContact")
                if dual_vehicle_report
                else None
            ),
            "frontPlaneSeparationCm": (
                dual_vehicle_report.get("frontPlaneSeparationCm")
                if dual_vehicle_report
                else None
            ),
            "initialClosingSpeedKmh": (
                dual_vehicle_report.get("initialClosingSpeedKmh")
                if dual_vehicle_report
                else None
            ),
            "cosmeticDeformationAppliedA": (
                dual_vehicle_report.get("cosmeticDeformationAppliedA")
                if dual_vehicle_report
                else None
            ),
            "cosmeticDeformationAppliedB": (
                dual_vehicle_report.get("cosmeticDeformationAppliedB")
                if dual_vehicle_report
                else None
            ),
            "spawnDistanceCm": spawn_distance_cm,
            "reason": (
                None
                if collision_pass
                else "Run the S03 dual-vehicle acceptance command with V04 installed"
            ),
        },
        "sceneReset": {
            "scope": "collision_test_pawns",
            "aGameplayAcceptance": False,
            "status": "pass" if scene_reset_pass else (
                "blocked" if dual_vehicle_report is None else "fail"
            ),
            "acceptanceReport": DUAL_VEHICLE_REPORT_PATH,
            "resetPositionsValid": (
                dual_vehicle_report.get("resetPositionsValid")
                if dual_vehicle_report
                else None
            ),
            "resetVelocitiesValid": (
                dual_vehicle_report.get("resetVelocitiesValid")
                if dual_vehicle_report
                else None
            ),
        },
        "checks": {
            "environmentStaticChannel": (
                environment_channel_pass
                and collision_details.get("profile") == "BlockAll"
                and collision_details.get("environmentStaticResponse")
                in (None, "BLOCK")
            ),
            "collisionProxyBlockAll": collision_details.get("profile")
            == "BlockAll",
            "collisionProxyPhysics": collision_details.get("collisionEnabled")
            == "QUERY_AND_PHYSICS",
            "collisionPreviewMaterial": collision_preview_present,
            "floorBlocks": traces["floor"]["environmentStatic"]["hit"],
            "wallsBlock": wall_hit_count >= 2,
            "raisedPodiumOrColumnsBlock": len(raised_samples) > 0,
            "spawnA": spawn_results.get("S03_Spawn_Vehicle_A", {}).get(
                "pass", False
            ),
            "spawnB": spawn_results.get("S03_Spawn_Vehicle_B", {}).get(
                "pass", False
            ),
            "dualVehicleCollision": collision_pass,
            "sceneReset": scene_reset_pass if dual_vehicle_report else None,
        },
    }

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log("S03_C_ACCEPTANCE_OK=" + REPORT_PATH)


main()
