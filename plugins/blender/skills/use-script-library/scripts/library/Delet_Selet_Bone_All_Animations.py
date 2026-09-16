import bpy

# 获取当前选中的骨骼名称列表
armature_obj = bpy.context.object
if armature_obj is None or armature_obj.type != 'ARMATURE':
    print("请先选中包含骨骼的Armature对象。")
    raise Exception("未选择Armature对象或对象类型错误")

selected_bones = [bone.name for bone in armature_obj.data.bones if bone.select]

if not selected_bones:
    print("未选择任何骨骼。")
    raise Exception("未选择骨骼")

# 遍历场景中所有的动作(Action)
for action in bpy.data.actions:
    fcurves_to_remove = []
    # 遍历该动作的所有FCurve曲线
    for fcurve in action.fcurves:
        data_path = fcurve.data_path
        # 骨骼的动画通常在data_path中包含 pose.bones["骨骼名"]
        # 我们检查该曲线是否针对选中骨骼
        for bone_name in selected_bones:
            if f'pose.bones["{bone_name}"]' in data_path:
                fcurves_to_remove.append(fcurve)
                break

    # 批量移除收集到的fcurve
    for fc in fcurves_to_remove:
        action.fcurves.remove(fc)

print("已移除所选骨骼在所有动作上的动画曲线。")
