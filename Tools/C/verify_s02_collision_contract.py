"""Verify the formal S02 Ground and EnvironmentStatic collision interface."""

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
    / "s02_collision_contract.json"
)
LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad"
VISUAL_ACTOR = "S02_Visual"
LEGACY_COLLISION_ACTOR = "SM_S02_Collision"
EXPECTED_COLLISION_ACTORS = {
    "SM_S02_COL_Ground": {
        "role": "Ground",
        "category": "RoadTerrainDecks",
    },
    "SM_S02_COL_Buildings": {
        "role": "EnvironmentStatic",
        "category": "Buildings",
    },
    "SM_S02_COL_Walls": {
        "role": "EnvironmentStatic",
        "category": "Walls",
    },
    "SM_S02_COL_Bridge": {
        "role": "EnvironmentStatic",
        "category": "BridgeBody",
    },
    "SM_S02_COL_Rails": {
        "role": "EnvironmentStatic",
        "category": "Guardrails",
    },
}
EXPECTED_SPAWNS = {
    "S02_Spawn_Vehicle_A",
    "S02_Spawn_Vehicle_B",
}
EXPECTED_CAMERAS = {
    "S02_Camera_Overview",
    "S02_Camera_Front",
    "S02_Camera_Side",
    "S02_Camera_Reverse",
    "S02_Camera_CollisionTest",
}


def collision_trace_flag(component):
    mesh = component.get_static_mesh()
    if not mesh:
        return None
    body_setup = mesh.get_editor_property("body_setup")
    if not body_setup:
        return None
    return str(body_setup.get_editor_property("collision_trace_flag"))


level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
asset_library = unreal.EditorAssetLibrary

if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors = list(actor_subsystem.get_all_level_actors())
by_label = {actor.get_actor_label(): actor for actor in actors}
checks = {}

visual_actor = by_label.get(VISUAL_ACTOR)
visual_component = (
    visual_actor.static_mesh_component
    if isinstance(visual_actor, unreal.StaticMeshActor)
    else None
)
checks["visualActorPresent"] = visual_component is not None
checks["visualNoCollision"] = (
    visual_component is not None
    and visual_component.get_collision_enabled()
    == unreal.CollisionEnabled.NO_COLLISION
    and visual_component.get_collision_profile_name() == "NoCollision"
)

legacy_present = LEGACY_COLLISION_ACTOR in by_label
checks["legacyCombinedCollisionRemoved"] = not legacy_present

collision_records = []
for label, expected in EXPECTED_COLLISION_ACTORS.items():
    actor = by_label.get(label)
    component = (
        actor.static_mesh_component
        if isinstance(actor, unreal.StaticMeshActor)
        else None
    )
    mesh = component.get_static_mesh() if component else None
    tags = {str(tag) for tag in actor.tags} if actor else set()
    role_tag = f"S02_CollisionRole={expected['role']}"
    category_tag = (
        f"S02_CollisionCategory={expected['category']}"
    )
    collision_records.append(
        {
            "label": label,
            "present": component is not None,
            "mesh": mesh.get_path_name() if mesh else None,
            "triangles": mesh.get_num_triangles(0) if mesh else 0,
            "profile": (
                str(component.get_collision_profile_name())
                if component
                else None
            ),
            "collisionEnabled": (
                str(component.get_collision_enabled())
                if component
                else None
            ),
            "traceFlag": collision_trace_flag(component)
            if component
            else None,
            "roleTagPresent": role_tag in tags,
            "categoryTagPresent": category_tag in tags,
            "expectedRole": expected["role"],
            "expectedCategory": expected["category"],
        }
    )

for record in collision_records:
    checks[f"{record['label']}Present"] = record["present"]
    checks[f"{record['label']}Triangles"] = record["triangles"] > 0
    checks[f"{record['label']}Profile"] = (
        record["profile"] == f"<CollisionProfileName.{record['expectedRole']}:"
        or record["profile"] == record["expectedRole"]
    )
    checks[f"{record['label']}Enabled"] = (
        record["collisionEnabled"]
        == str(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    )
    checks[f"{record['label']}ComplexAsSimple"] = (
        "CTF_USE_COMPLEX_AS_SIMPLE" in (record["traceFlag"] or "")
    )
    checks[f"{record['label']}RoleTag"] = record["roleTagPresent"]
    checks[f"{record['label']}CategoryTag"] = (
        record["categoryTagPresent"]
    )

spawn_labels = {
    label
    for label in by_label
    if label.startswith("S02_Spawn_Vehicle_")
}
camera_labels = {
    label
    for label in by_label
    if label.startswith("S02_Camera_")
}
checks["spawnCount"] = spawn_labels == EXPECTED_SPAWNS
checks["cameraCount"] = camera_labels == EXPECTED_CAMERAS
checks["onlyFiveCollisionActors"] = (
    sum(
        1
        for actor in actors
        if isinstance(actor, unreal.StaticMeshActor)
        and (
            actor.get_actor_label().startswith("SM_S02_COL_")
            or actor.get_actor_label() == LEGACY_COLLISION_ACTOR
        )
    )
    == len(EXPECTED_COLLISION_ACTORS)
)

report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "testKind": "S02_collision_interface_contract",
    "levelPath": LEVEL_PATH,
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "requiredGroundProfile": "Ground",
    "requiredEnvironmentProfile": "EnvironmentStatic",
    "requiredProfiles": {
        "Ground": {
            "collisionEnabled": "QueryAndPhysics",
            "objectType": "WorldStatic",
            "responses": "block",
        },
        "EnvironmentStatic": {
            "collisionEnabled": "QueryAndPhysics",
            "objectType": "WorldStatic",
            "responses": "block",
        },
    },
    "requiredActors": EXPECTED_COLLISION_ACTORS,
    "legacyCollisionActorPresent": legacy_present,
    "visualActor": VISUAL_ACTOR,
    "collisionActors": collision_records,
    "spawns": sorted(spawn_labels),
    "cameras": sorted(camera_labels),
    "checks": checks,
}
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(
    f"S02_COLLISION_CONTRACT={report['status']} report={REPORT_PATH}"
)
unreal.SystemLibrary.quit_editor()
if report["status"] != "PASS":
    raise RuntimeError("S02 collision contract failed")
