import bpy

def bake_animation_to_ctrl_bones():
    # 获取选中的骨骼
    selected_bones = bpy.context.selected_pose_bones
    if not selected_bones:
        print("请选择带有 'CTRL_' 前缀的骨骼！")
        return

    # 骨骼对照表：CTRL骨骼 -> 目标骨骼
    bone_map = {bone.name: bone.name.replace("CTRL_", "") for bone in selected_bones}

    # 确保骨架对象被选中
    armature_obj = bpy.context.object
    if armature_obj.type != 'ARMATURE':
        print("请选择骨骼对象！")
        return

    # 获取所有动作
    actions = bpy.data.actions
    if not actions:
        print("未找到任何动作！")
        return

    # 遍历每个动作
    for action in actions:
        try:
            armature_obj.animation_data.action = action
            print(f"处理动作: {action.name}")

            # 禁用所有 IK 和 Copy Transforms 控制器
            for bone in armature_obj.pose.bones:
                for constraint in bone.constraints:
                    if constraint.type in {'COPY_TRANSFORMS', 'IK'}:
                        constraint.mute = True  # 暂时关闭控制器
                        first_frame = int(action.frame_range[0])
                        # 在 "Enabled" 通道插入关闭的关键帧
                        constraint.keyframe_insert(data_path="enabled", frame=first_frame)

            # 遍历所有骨骼对
            for ctrl_bone_name, target_bone_name in bone_map.items():
                if target_bone_name not in armature_obj.pose.bones:
                    print(f"未找到目标骨骼: {target_bone_name}")
                    continue

                # 获取目标骨骼和CTRL骨骼
                ctrl_bone = armature_obj.pose.bones[ctrl_bone_name]
                target_bone = armature_obj.pose.bones[target_bone_name]

                # 添加Copy Transforms约束
                copy_transforms = ctrl_bone.constraints.new(type='COPY_TRANSFORMS')
                copy_transforms.target = armature_obj
                copy_transforms.subtarget = target_bone_name

                # 烘焙动画
                bpy.ops.nla.bake(
                    frame_start=int(action.frame_range[0]),
                    frame_end=int(action.frame_range[1]),
                    step=1,
                    only_selected=False,
                    visual_keying=True,
                    clear_constraints=False,  # 保留原有约束
                    use_current_action=True,
                    bake_types={'POSE'}
                )

                # 移除临时约束
                ctrl_bone.constraints.remove(copy_transforms)

            # 启用所有 IK 和 Copy Transforms 控制器，并在 "Enabled" 通道插入开启的关键帧
            for bone in armature_obj.pose.bones:
                for constraint in bone.constraints:
                    if constraint.type in {'COPY_TRANSFORMS', 'IK'}:
                        constraint.mute = False  # 启用控制器
                        first_frame = int(action.frame_range[0])
                        # 插入 "Enabled" 通道的关键帧
                        constraint.keyframe_insert(data_path="enabled", frame=first_frame)

        except RuntimeError as e:
            print(f"处理动作 {action.name} 时出错：{e}")
        except Exception as e:
            print(f"未知错误：{e}")

    print("动画烘焙完成！")

# 执行脚本
try:
    bake_animation_to_ctrl_bones()
except Exception as e:
    print(f"脚本运行时发生错误：{e}")
