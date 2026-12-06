"""Measure alternative decimation modes for the V01 steering wheel."""

import bpy


BLEND = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\04_加工模型\UnrealParts"
    r"\V01_Sedan_processed.blend"
)


def count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


bpy.ops.wm.open_mainfile(filepath=BLEND)
source = bpy.data.objects["SM_V01_SteeringWheel"]
print("SOURCE", count(source))

for angle in (0.05, 0.10, 0.20, 0.35):
    obj = source.copy()
    obj.data = source.data.copy()
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    modifier = obj.modifiers.new("Dissolve", "DECIMATE")
    modifier.decimate_type = "DISSOLVE"
    modifier.angle_limit = angle
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    print("DISSOLVE", angle, count(obj))
    bpy.data.objects.remove(obj, do_unlink=True)

for iterations in (1, 2, 3):
    obj = source.copy()
    obj.data = source.data.copy()
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    modifier = obj.modifiers.new("Unsubdivide", "DECIMATE")
    modifier.decimate_type = "UNSUBDIV"
    modifier.iterations = iterations
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    print("UNSUBDIV", iterations, count(obj))
    bpy.data.objects.remove(obj, do_unlink=True)
