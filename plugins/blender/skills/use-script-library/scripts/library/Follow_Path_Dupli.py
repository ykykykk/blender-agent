import bpy

# 设置要复制的物体名称和循环次数
object_name = "pasted__pasted__mod_lvdai_l_010"  # 替换为你的物体名称
iterations = 37  # 设置循环次数

# 确保物体存在
if object_name in bpy.data.objects:
    original_obj = bpy.data.objects[object_name]
    bpy.context.view_layer.objects.active = original_obj
    original_obj.select_set(True)

    for i in range(iterations):
        # 创建数据相链接的副本
        new_obj = original_obj.copy()
        new_obj.data = original_obj.data.copy()
        bpy.context.collection.objects.link(new_obj)

        # 遍历复制后物体的所有约束
        for constraint in new_obj.constraints:
            # 检查是否是 "Follow Path" 约束
            if constraint.type == 'FOLLOW_PATH':
                # 在现有 offset 上增加 2.63
                constraint.offset += 2.63

        # 更新原始物体为新复制的物体
        original_obj = new_obj
        bpy.context.view_layer.objects.active = new_obj
        new_obj.select_set(True)
else:
    print("物体不存在")
