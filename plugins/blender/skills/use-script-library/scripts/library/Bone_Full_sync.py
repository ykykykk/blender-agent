import bpy

def fully_align_bones():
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
    
    # 获取激活骨架的所有骨骼
    reference_bones = active_armature.data.edit_bones
    
    # 遍历其他选中的骨架
    for obj in selected_objects:
        if obj == active_armature:
            continue  # 跳过参考骨架本身
        
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        
        for bone_name, ref_bone in reference_bones.items():
            target_bone = obj.data.edit_bones.get(bone_name)
            
            if ref_bone and target_bone:
                # 对齐位置、方向、长度
                target_bone.head = ref_bone.head
                target_bone.tail = ref_bone.tail
                target_bone.length = ref_bone.length
                
                # 对齐连接状态
                target_bone.use_connect = ref_bone.use_connect
                
                # 对齐父子关系
                target_bone.parent = obj.data.edit_bones.get(ref_bone.parent.name) if ref_bone.parent else None
    
    # 返回激活骨架到编辑模式
    bpy.context.view_layer.objects.active = active_armature
    bpy.ops.object.mode_set(mode='EDIT')
    print("所有同名骨骼已完全对齐")

# 运行脚本时调用此函数
fully_align_bones()
