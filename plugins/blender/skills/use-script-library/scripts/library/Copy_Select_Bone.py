import bpy

# 配置参数
source_animation_name = "Walike_Positon"  # 源动画片段的名字
armature_name = "DeformationSystem"  # 指定的骨骼物体（armature）的名字
bone_collection_name = "Walkie"  # 要复制的骨骼集合的名字
excluded_animation_part = "Walkie"  # 不进行复制的动画片段的部分文件名

# 获取骨骼物体
armature = bpy.data.objects.get(armature_name)
if not armature or armature.type != 'ARMATURE':
    print(f"未找到名为 {armature_name} 的骨骼物体或不是 ARMATURE 类型")
    exit()

# 获取源动画片段
source_animation = bpy.data.actions.get(source_animation_name)
if not source_animation:
    print(f"未找到名为 {source_animation_name} 的动画片段")
    exit()

# 获取骨骼集合
collections = armature.data.collections.get(bone_collection_name)
if not collections:
    print(f"未找到名为 {bone_collection_name} 的骨骼集合")
    exit()

# 获取集合中的骨骼名字
bone_names = [bone.name for bone in collections.bones]

# 遍历所有动画片段并复制关键帧
for action in bpy.data.actions:
    if excluded_animation_part in action.name:
        continue

    for fcurve in source_animation.fcurves:
        bone_name = fcurve.data_path.split('"')[1] if fcurve.data_path.startswith('pose.bones["') else None
        if bone_name and bone_name in bone_names:
            target_fcurve = action.fcurves.find(fcurve.data_path, index=fcurve.array_index) or action.fcurves.new(fcurve.data_path, index=fcurve.array_index)
            for keyframe in fcurve.keyframe_points:
                target_fcurve.keyframe_points.insert(keyframe.co.x, keyframe.co.y, options={'FAST'})

print("关键帧复制完成")