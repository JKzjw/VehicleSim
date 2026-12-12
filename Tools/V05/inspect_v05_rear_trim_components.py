import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
)
REPORT_PATH = PROJECT_ROOT / "Saved" / "V05" / "rear_trim_components.json"
BODY_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/"
    "Meshes/SM_V05_Body.SM_V05_Body"
)
PLATE_GROUPS = range(15, 19)

body = unreal.EditorAssetLibrary.load_asset(BODY_PATH)
if not isinstance(body, unreal.StaticMesh):
    raise RuntimeError(f"Unable to load {BODY_PATH}")
description = body.get_static_mesh_description(0)


def polygon_bounds(polygon_id):
    minimum = None
    maximum = None
    for vertex_id in description.get_polygon_vertices(polygon_id):
        position = description.get_vertex_position(vertex_id)
        values = [float(position.x), float(position.y), float(position.z)]
        if minimum is None:
            minimum = list(values)
            maximum = list(values)
        else:
            for axis in range(3):
                minimum[axis] = min(minimum[axis], values[axis])
                maximum[axis] = max(maximum[axis], values[axis])
    return minimum, maximum


groups = []
for group_index in PLATE_GROUPS:
    group_id = unreal.PolygonGroupID(group_index)
    polygons = set(description.get_polygon_group_polygons(group_id))
    polygon_bounds_cache = {}
    components = []
    while polygons:
        seed = next(iter(polygons))
        stack = [seed]
        polygons.remove(seed)
        component_polygons = []
        while stack:
            polygon_id = stack.pop()
            component_polygons.append(polygon_id)
            for adjacent in description.get_polygon_adjacent_polygons(polygon_id):
                if adjacent in polygons:
                    polygons.remove(adjacent)
                    stack.append(adjacent)

        minimum = None
        maximum = None
        for polygon_id in component_polygons:
            if polygon_id not in polygon_bounds_cache:
                polygon_bounds_cache[polygon_id] = polygon_bounds(polygon_id)
            polygon_min, polygon_max = polygon_bounds_cache[polygon_id]
            if minimum is None:
                minimum = list(polygon_min)
                maximum = list(polygon_max)
            else:
                for axis in range(3):
                    minimum[axis] = min(minimum[axis], polygon_min[axis])
                    maximum[axis] = max(maximum[axis], polygon_max[axis])

        components.append(
            {
                "polygonCount": len(component_polygons),
                "minimum": minimum,
                "maximum": maximum,
                "center": [
                    (minimum[0] + maximum[0]) * 0.5,
                    (minimum[1] + maximum[1]) * 0.5,
                    (minimum[2] + maximum[2]) * 0.5,
                ],
            }
        )

    components.sort(key=lambda row: row["polygonCount"], reverse=True)
    groups.append(
        {
            "groupIndex": group_index,
            "materialSlotName": str(
                body.static_materials[group_index].material_slot_name
            ),
            "componentCount": len(components),
            "components": components,
        }
    )

REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps({"body": BODY_PATH, "groups": groups}, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V05_REAR_TRIM_COMPONENTS={REPORT_PATH}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
