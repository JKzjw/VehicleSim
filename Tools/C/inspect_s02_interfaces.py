"""Inspect the S02 collision interface before C acceptance testing."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_S02_CityRoad_2026-12-11"
    / "baseline_s02_interfaces.json"
)
LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad"
COLLISION_MESH_PATH = (
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/"
    "Collision/SM_S02_Collision"
)

ENVIRONMENT_CHANNEL = getattr(
    unreal.CollisionChannel,
    "ECC_GAME_TRACE_CHANNEL_1",
    getattr(
        unreal.CollisionChannel,
        "ECC_GameTraceChannel1",
        unreal.CollisionChannel.ECC_VISIBILITY,
    ),
)
ENVIRONMENT_TRACE = getattr(
    unreal.TraceTypeQuery,
    "ECC_GameTraceChannel1",
    getattr(
        unreal.TraceTypeQuery,
        "ECC_GAME_TRACE_CHANNEL_1",
        unreal.TraceTypeQuery.ECC_VISIBILITY,
    ),
)


def trace(world, x, y, query):
    hit = unreal.SystemLibrary.line_trace_single(
        world,
        unreal.Vector(x, y, 15000.0),
        unreal.Vector(x, y, -2000.0),
        query,
        True,
        unreal.Array(unreal.Actor),
        unreal.DrawDebugTrace.NONE,
        True,
    )
    if not hit:
        return None
    location = hit.location
    actor = hit.actor
    component = hit.component
    return {
        "x": float(location.x),
        "y": float(location.y),
        "z": float(location.z),
        "actor": actor.get_actor_label() if actor else None,
        "component": component.get_name() if component else None,
        "profile": (
            str(component.get_collision_profile_name())
            if component and hasattr(component, "get_collision_profile_name")
            else None
        ),
    }


level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
asset_library = unreal.EditorAssetLibrary

if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

world = level_subsystem.get_current_level().get_world()
actors = list(actor_subsystem.get_all_level_actors())
collision_actor = next(
    (
        actor
        for actor in actors
        if actor.get_actor_label() == "SM_S02_Collision"
    ),
    None,
)
if not collision_actor:
    raise RuntimeError("SM_S02_Collision actor is missing")
collision_component = collision_actor.static_mesh_component
collision_mesh = asset_library.load_asset(COLLISION_MESH_PATH)
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError(f"Missing {COLLISION_MESH_PATH}")
if collision_component.get_static_mesh() != collision_mesh:
    collision_component.set_static_mesh(collision_mesh)
collision_component.set_mobility(unreal.ComponentMobility.STATIC)
collision_component.set_collision_enabled(
    unreal.CollisionEnabled.QUERY_AND_PHYSICS
)
collision_component.set_collision_profile_name("BlockAll")
collision_component.recreate_physics_state()

actor_records = []
for actor in actors:
    components = []
    for component in actor.get_components_by_class(unreal.PrimitiveComponent):
        components.append(
            {
                "name": component.get_name(),
                "class": component.get_class().get_name(),
                "collisionEnabled": str(component.get_collision_enabled()),
                "profile": str(component.get_collision_profile_name()),
                "visibilityResponse": str(
                    component.get_collision_response_to_channel(
                        unreal.CollisionChannel.ECC_VISIBILITY
                    )
                ),
                "environmentStaticResponse": str(
                    component.get_collision_response_to_channel(
                        ENVIRONMENT_CHANNEL
                    )
                ),
            }
        )
    actor_records.append(
        {
            "label": actor.get_actor_label(),
            "class": actor.get_class().get_name(),
            "tags": [str(tag) for tag in actor.tags],
            "locationCm": [
                float(actor.get_actor_location().x),
                float(actor.get_actor_location().y),
                float(actor.get_actor_location().z),
            ],
            "components": components,
        }
    )

spawns = sorted(
    (
        actor
        for actor in actors
        if isinstance(actor, unreal.PlayerStart)
        and actor.get_actor_label().startswith("S02_Spawn_Vehicle_")
    ),
    key=lambda actor: actor.get_actor_label(),
)
spawn_records = []
for spawn in spawns:
    location = spawn.get_actor_location()
    probes = [(-200.0, 0.0), (0.0, 0.0), (200.0, 0.0)]
    spawn_records.append(
        {
            "label": spawn.get_actor_label(),
            "locationCm": [location.x, location.y, location.z],
            "traces": {
                "visibility": [
                    trace(
                        world,
                        location.x + offset_x,
                        location.y + offset_y,
                        unreal.TraceTypeQuery.ECC_VISIBILITY,
                    )
                    for offset_x, offset_y in probes
                ],
                "environmentStatic": [
                    trace(
                        world,
                        location.x + offset_x,
                        location.y + offset_y,
                        ENVIRONMENT_TRACE,
                    )
                    for offset_x, offset_y in probes
                ],
            },
        }
    )

body_setup = collision_mesh.get_editor_property("body_setup")
collision_materials = []
for index in range(
    static_mesh_subsystem.get_number_materials(collision_mesh)
):
    material = collision_mesh.get_material(index)
    collision_materials.append(
        material.get_path_name() if material else None
    )

report = {
    "status": "BASELINE",
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "levelPath": LEVEL_PATH,
    "actorCount": len(actors),
    "actors": actor_records,
    "spawns": spawn_records,
    "traceNote": (
        "Editor-side traces are recorded for baseline inspection only. "
        "Grounding acceptance must use the runtime PhysicsBridge runner "
        "after S02 SceneProfile/Registry integration."
    ),
    "collisionMesh": {
        "path": collision_mesh.get_path_name(),
        "triangles": collision_mesh.get_num_triangles(0),
        "materialCount": len(collision_materials),
        "materials": collision_materials,
        "traceFlag": (
            str(body_setup.get_editor_property("collision_trace_flag"))
            if body_setup
            else None
        ),
    },
    "configuredChannels": {
        "EnvironmentStatic": "ECC_GameTraceChannel1",
        "Ground": "not present in Config/DefaultEngine.ini",
        "EnvironmentDynamic": "not present in Config/DefaultEngine.ini",
    },
}
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"C_S02_BASELINE_REPORT={REPORT_PATH}")
unreal.SystemLibrary.quit_editor()
