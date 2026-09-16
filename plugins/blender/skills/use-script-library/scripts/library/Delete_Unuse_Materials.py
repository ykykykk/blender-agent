import bpy

# 遍历所有选中的物体
for obj in bpy.context.selected_objects:
    if obj.type == 'MESH':  # 确保是网格对象
        # 获取物体的材质槽
        materials_to_remove = []

        # 检查每个材质槽是否被使用
        for idx, material_slot in enumerate(obj.material_slots):
            # 如果材质槽没有材质，或者材质槽没有被任何面使用
            if material_slot.material is None or not any([face.material_index == idx for face in obj.data.polygons]):
                materials_to_remove.append(idx)

        # 将物体切换为“对象模式”，以便执行删除操作
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # 移除无效的材质槽
        for idx in reversed(materials_to_remove):  # 反向移除，以防索引变化
            obj.active_material_index = idx  # 确保选择了正确的材质槽
            bpy.ops.object.material_slot_remove()

