"""Spawn the native vehicle actor and validate its fixed component hierarchy."""

import unreal


def main() -> None:
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    vehicle_class = getattr(unreal, "VehicleActor", None)
    if not vehicle_class:
        unreal.log_error(
            "VEHICLE_HIERARCHY_VALIDATION: Python bindings are stale. "
            "Restart Unreal Editor after the first Live Coding reload."
        )
        return

    actor = actor_subsystem.spawn_actor_from_class(
        vehicle_class,
        unreal.Vector(0.0, 0.0, -10000.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )

    if not actor:
        unreal.log_error("VEHICLE_HIERARCHY_VALIDATION: failed to spawn VehicleActor")
        return

    try:
        result = actor.validate_fixed_hierarchy()
        unreal.log(f"VEHICLE_HIERARCHY_VALIDATION: {result!r}")
    finally:
        actor_subsystem.destroy_actor(actor)


main()
