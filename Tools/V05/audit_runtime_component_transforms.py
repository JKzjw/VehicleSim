import json
from pathlib import Path

import unreal


BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
OUTPUT_PATH = (
    Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    / "Saved"
    / "V05"
    / "runtime_component_transforms.json"
)


def vector_value(value):
    return [value.x, value.y, value.z]


def rotator_value(value):
    return [value.pitch, value.yaw, value.roll]


blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError(f"Unable to load {BLUEPRINT_PATH}")

generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
default_object = unreal.get_default_object(generated_class)
components = []
for component in default_object.get_components_by_class(unreal.SceneComponent):
    mesh = None
    bounds = None
    if isinstance(component, unreal.StaticMeshComponent):
        mesh = component.get_editor_property("static_mesh")
        if mesh:
            box = mesh.get_bounding_box()
            bounds = {
                "min": vector_value(box.min),
                "max": vector_value(box.max),
                "center": vector_value((box.min + box.max) * 0.5),
                "extent": vector_value((box.max - box.min) * 0.5),
            }
    parent = component.get_attach_parent()
    components.append(
        {
            "name": component.get_name(),
            "mesh": mesh.get_path_name() if mesh else None,
            "meshBounds": bounds,
            "parent": parent.get_name() if parent else None,
            "relativeLocation": vector_value(
                component.get_editor_property("relative_location")
            ),
            "relativeRotation": rotator_value(
                component.get_editor_property("relative_rotation")
            ),
            "relativeScale": vector_value(
                component.get_editor_property("relative_scale3d")
            ),
            "visible": component.is_visible(),
        }
    )

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.write_text(
    json.dumps(
        {
            "blueprint": BLUEPRINT_PATH,
            "components": components,
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
unreal.log(f"V05_COMPONENT_TRANSFORMS={OUTPUT_PATH}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
