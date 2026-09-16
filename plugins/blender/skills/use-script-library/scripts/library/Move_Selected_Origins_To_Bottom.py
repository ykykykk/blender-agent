import bpy
from mathutils import Vector

def move_selected_origins_to_world_bottom():
    context = bpy.context
    view_layer = context.view_layer
    selected = list(context.selected_objects)
    active = view_layer.objects.active
    cursor_matrix = context.scene.cursor.matrix.copy()
    moved = []
    skipped = []

    if context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

    depsgraph = context.evaluated_depsgraph_get()

    try:
        for obj in selected:
            if obj.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'}:
                skipped.append({'name': obj.name, 'reason': 'unsupported type'})
                continue

            eval_obj = obj.evaluated_get(depsgraph)
            corners = [eval_obj.matrix_world @ Vector(corner) for corner in eval_obj.bound_box]
            if not corners:
                skipped.append({'name': obj.name, 'reason': 'no bounding box'})
                continue

            bottom_z = min(point.z for point in corners)
            origin_world = obj.matrix_world.translation.copy()

            # origin_set may shift object data. Make shared data single-user so
            # linked duplicates outside this selection are not changed.
            if getattr(obj, 'data', None) is not None and obj.data.users > 1:
                obj.data = obj.data.copy()

            bpy.ops.object.select_all(action='DESELECT')
            obj.select_set(True)
            view_layer.objects.active = obj
            context.scene.cursor.location = (origin_world.x, origin_world.y, bottom_z)
            bpy.ops.object.origin_set(type='ORIGIN_CURSOR', center='MEDIAN')

            moved.append({
                'name': obj.name,
                'origin_z': float(obj.matrix_world.translation.z),
                'bottom_z': float(bottom_z),
            })
    finally:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in selected:
            if obj.name in view_layer.objects:
                obj.select_set(True)
        if active and active.name in view_layer.objects:
            view_layer.objects.active = active
        context.scene.cursor.matrix = cursor_matrix

    return {'moved': moved, 'skipped': skipped}

result = move_selected_origins_to_world_bottom()
