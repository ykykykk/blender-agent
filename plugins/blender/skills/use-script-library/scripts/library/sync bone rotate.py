import bpy

def synchronize_bone_direction_only():
    # 获取选中的骨架
    selected_objects = [obj for obj in bpy.context.selected_objects if obj.type == 'ARMATURE']
    if not selected_objects:
        print("没有选中任何骨架对象")
        return
    
    # 获取激活的骨架
    active_armature = bpy.context.view_layer.objects.active
    if not active_armature or active_armature.type != 'ARMATURE':
        print("未激活任何骨架对象")
        return
    
    if active_armature not in selected_objects:
        print("激活的骨架未包含在选中的骨架中")
        return
    
    # 切换到激活骨架的编辑模式
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active = active_armature
    bpy.ops.object.mode_set(mode='EDIT')
    
    # 获取激活骨架中选中的骨骼
    selected_bones = [bone for bone in active_armature.data.edit_bones if bone.select]
    if not selected_bones:
        print("激活骨架中没有选中的骨骼")
        return
    
    # 提取选中的骨骼名称
    selected_bone_names = [bone.name for bone in selected_bones]
    
    # 遍历其他选中的骨架
    for obj in selected_objects:
        if obj == active_armature:
            continue  # 跳过参考骨架本身
        
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        
        for bone_name in selected_bone_names:
            ref_bone = active_armature.data.edit_bones.get(bone_name)
            target_bone = obj.data.edit_bones.get(bone_name)
            
            if ref_bone and target_bone:
                # 计算参考骨骼的方向向量（单位化）
                direction = (ref_bone.tail - ref_bone.head).normalized()
                # 保持目标骨骼的长度和起点位置，更新方向
                target_bone.tail = target_bone.head + direction * target_bone.length
    
    # 返回激活骨架到编辑模式
    bpy.context.view_layer.objects.active = active_armature
    bpy.ops.object.mode_set(mode='EDIT')
    print("选中的骨骼方向已同步（保持长度和位置）")

# 运行脚本时调用此函数
synchronize_bone_direction_only()
