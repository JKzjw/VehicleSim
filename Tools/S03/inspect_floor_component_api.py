import json
import os

import unreal


REPORT_PATH = os.path.join(
    unreal.Paths.project_dir(), "Saved", "S03", "FloorComponentAPI.json"
)


def public_names(value):
    return sorted(
        name for name in dir(value) if not name.startswith("_")
    )


report = {
    "actorMethods": public_names(unreal.Actor),
    "staticMeshComponentMethods": public_names(unreal.StaticMeshComponent),
    "bodySetupMethods": public_names(getattr(unreal, "BodySetup")),
    "boxElemMethods": (
        public_names(unreal.BoxElem) if hasattr(unreal, "BoxElem") else []
    ),
    "collisionShapeTypes": (
        [name for name in dir(unreal.CollisionShapeType) if not name.startswith("_")]
        if hasattr(unreal, "CollisionShapeType")
        else []
    ),
    "docs": {
        "new_object": getattr(unreal.new_object, "__doc__", None),
        "register_component": getattr(
            unreal.StaticMeshComponent.register_component, "__doc__", None
        ),
        "attach_to_component": getattr(
            unreal.StaticMeshComponent.attach_to_component, "__doc__", None
        ),
        "set_relative_location": getattr(
            unreal.StaticMeshComponent.set_relative_location, "__doc__", None
        ),
    },
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log(f"S03_FLOOR_COMPONENT_API_OK={REPORT_PATH}")
