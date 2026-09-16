import bpy

def copy_pose_and_apply_offset_to_all_animations():
    """
    将选中骨骼的当前帧姿势复制到所有动画的第一帧，并对后续帧应用偏移。
    """
    # 确保处于Pose模式
    obj = bpy.context.object
    if obj.type != 'ARMATURE' or bpy.context.mode != 'POSE':
        print("请在Pose模式下选择骨骼运行脚本")
        return

    # 当前帧
    current_frame = bpy.context.scene.frame_current

    # 获取选中骨骼的当前旋转值（以四元数为例）
    pose_data = {}
    for bone in bpy.context.selected_pose_bones:
        pose_data[bone.name] = bone.rotation_quaternion.copy()

    # 遍历场景中所有动作（动画数据）
    for action in bpy.data.actions:
        # 暂时切换当前动作到骨骼对象
        obj.animation_data.action = action

        # 遍历选中骨骼
        for bone_name, current_pose in pose_data.items():
            # 获取骨骼对应的旋转曲线
            fcurves = [
                fcurve
                for fcurve in action.fcurves
                if fcurve.data_path.startswith(f'pose.bones["{bone_name}"].rotation_')
            ]

            offsets = {}

            # 将选中骨骼当前帧姿势复制到第一帧，并计算偏移
            for fcurve in fcurves:
                first_keyframe = None
                current_value = None

                # 找到第一帧和当前帧关键帧
                for keyframe in fcurve.keyframe_points:
                    if keyframe.co[0] == 1:  # 第一帧
                        first_keyframe = keyframe
                    if keyframe.co[0] == current_frame:  # 当前帧
                        current_value = current_pose[fcurve.array_index]

                # 如果找到第一帧关键帧，更新其值
                if first_keyframe is not None:
                    if current_value is not None:
                        # 计算偏移量
                        offsets[fcurve.array_index] = current_value - first_keyframe.co[1]
                    first_keyframe.co[1] = current_value

                # 如果未找到第一帧关键帧，则创建一个
                else:
                    fcurve.keyframe_points.insert(1, current_pose[fcurve.array_index])
                    if current_value is not None:
                        offsets[fcurve.array_index] = current_value - current_pose[fcurve.array_index]

            # 应用偏移量到所有后续帧
            for fcurve in fcurves:
                if fcurve.array_index in offsets:
                    offset = offsets[fcurve.array_index]
                    for keyframe in fcurve.keyframe_points:
                        if keyframe.co[0] > 1:  # 跳过第一帧
                            keyframe.co[1] += offset

            # 更新曲线
            for fcurve in fcurves:
                fcurve.update()

    print("选中骨骼的第一帧姿势已复制到所有动画的第一帧，并对后续帧应用了偏移")

# 执行脚本
copy_pose_and_apply_offset_to_all_animations()
