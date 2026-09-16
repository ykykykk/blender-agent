import bpy

def decimate_to_face_count(obj, target_faces):
    face_count = len(obj.data.polygons)
    if face_count > target_faces:
        ratio = target_faces / face_count
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_add(type='DECIMATE')
        obj.modifiers['Decimate'].ratio = ratio
        bpy.ops.object.modifier_apply(modifier='Decimate')
        obj.select_set(False)

def process_object(obj):
    original_face_count = len(obj.data.polygons)
    lod_level = 1

    # 如果面数超过5000，减少到5000
    if original_face_count > 5000:
        new_obj = obj.copy()
        new_obj.data = obj.data.copy()
        new_obj.animation_data_clear()
        bpy.context.collection.objects.link(new_obj)
        decimate_to_face_count(new_obj, 5000)
        new_obj.name = obj.name.replace("LOD0", "LOD" + str(lod_level))
        lod_level += 1

    # 如果面数超过1000，减少到1000
    if original_face_count > 1000:
        new_obj = obj.copy()
        new_obj.data = obj.data.copy()
        new_obj.animation_data_clear()
        bpy.context.collection.objects.link(new_obj)
        decimate_to_face_count(new_obj, 1000)
        new_obj.name = obj.name.replace("LOD0", "LOD" + str(lod_level))
        lod_level += 1

    # 如果面数超过100，减少到100
    if original_face_count > 100:
        new_obj = obj.copy()
        new_obj.data = obj.data.copy()
        new_obj.animation_data_clear()
        bpy.context.collection.objects.link(new_obj)
        decimate_to_face_count(new_obj, 100)
        new_obj.name = obj.name.replace("LOD0", "LOD" + str(lod_level))

# 循环选中的物体
selected_objects = bpy.context.selected_objects.copy()
for obj in selected_objects:
    process_object(obj)
