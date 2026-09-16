import bpy

# 获取当前选中的对象列表
selected_objects = bpy.context.selected_objects

modifier_type = 'SurfaceDeform'

# 遍历选中的对象，执行绑定操作
for obj in selected_objects:
    # 设置当前对象为活动对象
    bpy.context.view_layer.objects.active = obj

    # 获取该对象的SURFACE_DEFORM修改器
    modifier = obj.modifiers.get(modifier_type)

    if modifier:
        # 执行绑定操作
        bpy.ops.object.surfacedeform_bind(modifier=modifier.name)
    else:
        print(f"对象 {obj.name} 上没有 '{modifier_type}' 修改器。")
