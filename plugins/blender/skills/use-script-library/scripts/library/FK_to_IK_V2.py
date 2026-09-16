bl_info = {
    "name": "Selected Bone Animation Tools",
    "author": "Your Name",
    "version": (1, 2),
    "blender": (2, 90, 0),
    "location": "3D View > N Panel > Animation",
    "description": "Manage constraints and animations for selected bones",
    "warning": "",
    "category": "Animation",
}

import bpy


def get_selected_bones(context):
    """获取选中的骨骼列表"""
    armature_obj = context.object
    if armature_obj is None or armature_obj.type != 'ARMATURE':
        print("请先选中包含骨骼的Armature对象。")
        return []
    return [bone.name for bone in armature_obj.data.bones if bone.select]


def disable_ik_and_copy_transforms():
    """关闭选中骨骼的IK和COPY_TRANSFORMS约束并删除关键帧(动作起始帧)"""
    armature_obj = bpy.context.object
    selected_bones = get_selected_bones(bpy.context)

    if not selected_bones:
        print("未选择任何骨骼！")
        return

    action = armature_obj.animation_data.action if armature_obj.animation_data else None
    if not action:
        print("未找到当前动作！")
        return

    frame_start = int(action.frame_range[0])

    for bone_name in selected_bones:
        bone = armature_obj.pose.bones.get(bone_name)
        if not bone:
            continue

        for cst in bone.constraints:
            if cst.type in {'COPY_TRANSFORMS', 'IK'}:
                # 删除关键帧
                data_path = f'pose.bones["{bone_name}"].constraints["{cst.name}"].influence'
                fcurve = action.fcurves.find(data_path)
                if fcurve:
                    while fcurve.keyframe_points:
                        fcurve.keyframe_points.remove(fcurve.keyframe_points[0])
                    action.fcurves.remove(fcurve)
                # influence=0并插入关键帧
                cst.influence = 0.0
                cst.keyframe_insert(data_path="influence", frame=frame_start)

    print("已在动作起始帧关闭选中骨骼的IK和COPY_TRANSFORMS约束并删除关键帧！")


def enable_ik_and_copy_transforms():
    """开启选中骨骼的IK和COPY_TRANSFORMS约束并插入关键帧(动作起始帧)"""
    armature_obj = bpy.context.object
    selected_bones = get_selected_bones(bpy.context)

    if not selected_bones:
        print("未选择任何骨骼！")
        return

    action = armature_obj.animation_data.action if armature_obj.animation_data else None
    if not action:
        print("未找到当前动作！")
        return

    frame_start = int(action.frame_range[0])

    for bone_name in selected_bones:
        bone = armature_obj.pose.bones.get(bone_name)
        if not bone:
            continue

        for cst in bone.constraints:
            if cst.type in {'COPY_TRANSFORMS', 'IK'}:
                cst.influence = 1.0
                cst.keyframe_insert(data_path="influence", frame=frame_start)

    print("已在动作起始帧开启选中骨骼的IK和COPY_TRANSFORMS约束并插入关键帧！")


def disable_ik_and_copy_transforms_current_frame():
    """关闭选中骨骼的IK和COPY_TRANSFORMS约束并在当前帧删除关键帧后插入影响为0的关键帧"""
    armature_obj = bpy.context.object
    selected_bones = get_selected_bones(bpy.context)
    current_frame = bpy.context.scene.frame_current

    if not selected_bones:
        print("未选择任何骨骼！")
        return

    action = armature_obj.animation_data.action if armature_obj.animation_data else None
    if not action:
        print("未找到当前动作！")
        return

    for bone_name in selected_bones:
        bone = armature_obj.pose.bones.get(bone_name)
        if not bone:
            continue

        for cst in bone.constraints:
            if cst.type in {'COPY_TRANSFORMS', 'IK'}:
                data_path = f'pose.bones["{bone_name}"].constraints["{cst.name}"].influence'
                fcurve = action.fcurves.find(data_path)
                if fcurve:
                    while fcurve.keyframe_points:
                        fcurve.keyframe_points.remove(fcurve.keyframe_points[0])
                    action.fcurves.remove(fcurve)

                cst.influence = 0.0
                cst.keyframe_insert(data_path="influence", frame=current_frame)

    print("已在当前帧关闭选中骨骼的IK和COPY_TRANSFORMS约束并删除并重新插入关键帧(0)！")


def enable_ik_and_copy_transforms_current_frame():
    """开启选中骨骼的IK和COPY_TRANSFORMS约束并在当前帧插入影响为1的关键帧"""
    armature_obj = bpy.context.object
    selected_bones = get_selected_bones(bpy.context)
    current_frame = bpy.context.scene.frame_current

    if not selected_bones:
        print("未选择任何骨骼！")
        return

    action = armature_obj.animation_data.action if armature_obj.animation_data else None
    if not action:
        print("未找到当前动作！")
        return

    for bone_name in selected_bones:
        bone = armature_obj.pose.bones.get(bone_name)
        if not bone:
            continue

        for cst in bone.constraints:
            if cst.type in {'COPY_TRANSFORMS', 'IK'}:
                cst.influence = 1.0
                cst.keyframe_insert(data_path="influence", frame=current_frame)

    print("已在当前帧开启选中骨骼的IK和COPYTRANSFORMS约束并插入关键帧(1)！")


def bake_selected_ctrl_bones_current_action():
    """烘焙选中CTRL骨骼(当前动作)前后修改所有选中骨骼约束influence"""
    armature_obj = bpy.context.object
    selected_bones = get_selected_bones(bpy.context)

    if not selected_bones:
        print("未选择任何骨骼！")
        return

    action = armature_obj.animation_data.action if armature_obj.animation_data else None
    if not action:
        print("未找到当前动作！")
        return

    frame_start = int(action.frame_range[0])
    frame_end = int(action.frame_range[1])

    # 烘焙前，将所有选中骨骼的IK/COPY influence=0并在frame_start插入关键帧
    for bone_name in selected_bones:
        bone = armature_obj.pose.bones.get(bone_name)
        if bone:
            for cst in bone.constraints:
                if cst.type in {'COPY_TRANSFORMS', 'IK'}:
                    # 删除fcurve
                    data_path = f'pose.bones["{bone_name}"].constraints["{cst.name}"].influence'
                    fcurve = action.fcurves.find(data_path)
                    if fcurve:
                        while fcurve.keyframe_points:
                            fcurve.keyframe_points.remove(fcurve.keyframe_points[0])
                        action.fcurves.remove(fcurve)
                    cst.influence = 0.0
                    cst.keyframe_insert(data_path="influence", frame=frame_start)

    # 开始烘焙CTRL骨骼
    for ctrl_bone_name in selected_bones:
        # 仅对CTRL_前缀的骨骼进行处理
        if not ctrl_bone_name.startswith("CTRL_"):
            continue
        target_bone_name = ctrl_bone_name.replace("CTRL_", "")
        if target_bone_name not in armature_obj.pose.bones:
            print(f"未找到目标骨骼: {target_bone_name}")
            continue

        ctrl_bone = armature_obj.pose.bones[ctrl_bone_name]

        # 添加临时Copy Transforms约束进行烘焙
        copy_transforms = ctrl_bone.constraints.new(type='COPY_TRANSFORMS')
        copy_transforms.target = armature_obj
        copy_transforms.subtarget = target_bone_name

        bpy.ops.nla.bake(
            frame_start=frame_start,
            frame_end=frame_end,
            step=1,
            only_selected=False,
            visual_keying=True,
            clear_constraints=False,
            use_current_action=True,
            bake_types={'POSE'}
        )

        # 移除临时约束
        ctrl_bone.constraints.remove(copy_transforms)

    # 烘焙结束后，将所有选中骨骼的IK/COPY influence=1并在frame_start插入关键帧
    for bone_name in selected_bones:
        bone = armature_obj.pose.bones.get(bone_name)
        if bone:
            for cst in bone.constraints:
                if cst.type in {'COPY_TRANSFORMS', 'IK'}:
                    cst.influence = 1.0
                    cst.keyframe_insert(data_path="influence", frame=frame_start)

    print("选中CTRL骨骼的当前动作动画烘焙完成！")


def bake_animation_to_ctrl_bones():
    """烘焙选中CTRL骨骼(所有动作)前后修改所有选中骨骼约束influence"""
    armature_obj = bpy.context.object
    selected_bones = get_selected_bones(bpy.context)

    if not selected_bones:
        print("未选择任何骨骼！")
        return

    actions = bpy.data.actions
    if not actions:
        print("未找到任何动作！")
        return

    for action in actions:
        armature_obj.animation_data.action = action
        bake_selected_ctrl_bones_current_action()

    print("选中CTRL骨骼的所有动作动画烘焙完成！")


def remove_selected_bones_all_actions_curves():
    """移除选中骨骼在所有动作上的动画曲线"""
    armature_obj = bpy.context.object
    selected_bones = get_selected_bones(bpy.context)

    if not selected_bones:
        print("未选择任何骨骼！")
        return

    for action in bpy.data.actions:
        fcurves_to_remove = []
        for fcurve in action.fcurves:
            data_path = fcurve.data_path
            for bone_name in selected_bones:
                if f'pose.bones["{bone_name}"]' in data_path:
                    fcurves_to_remove.append(fcurve)
                    break

        for fc in fcurves_to_remove:
            action.fcurves.remove(fc)

    print("已移除选中骨骼在所有动作上的动画曲线。")


# ===========================
# 定义 Operators
# ===========================

class OBJECT_OT_disable_ik_and_copy_transforms(bpy.types.Operator):
    bl_idname = "object.disable_ik_and_copy_transforms"
    bl_label = "关闭IK和COPY(动作起始帧)"

    def execute(self, context):
        disable_ik_and_copy_transforms()
        return {'FINISHED'}


class OBJECT_OT_enable_ik_and_copy_transforms(bpy.types.Operator):
    bl_idname = "object.enable_ik_and_copy_transforms"
    bl_label = "开启IK和COPY(动作起始帧)"

    def execute(self, context):
        enable_ik_and_copy_transforms()
        return {'FINISHED'}


class OBJECT_OT_disable_ik_and_copy_transforms_current_frame(bpy.types.Operator):
    bl_idname = "object.disable_ik_and_copy_transforms_current_frame"
    bl_label = "关闭IK和COPY(当前帧)"

    def execute(self, context):
        disable_ik_and_copy_transforms_current_frame()
        return {'FINISHED'}


class OBJECT_OT_enable_ik_and_copy_transforms_current_frame(bpy.types.Operator):
    bl_idname = "object.enable_ik_and_copy_transforms_current_frame"
    bl_label = "开启IK和COPY(当前帧)"

    def execute(self, context):
        enable_ik_and_copy_transforms_current_frame()
        return {'FINISHED'}


class OBJECT_OT_bake_selected_ctrl_bones_current_action(bpy.types.Operator):
    bl_idname = "object.bake_selected_ctrl_bones_current_action"
    bl_label = "烘焙CTRL骨骼(当前动作)"

    def execute(self, context):
        bake_selected_ctrl_bones_current_action()
        return {'FINISHED'}


class OBJECT_OT_bake_animation_to_ctrl_bones(bpy.types.Operator):
    bl_idname = "object.bake_animation_to_ctrl_bones"
    bl_label = "烘焙CTRL骨骼(所有动作)"

    def execute(self, context):
        bake_animation_to_ctrl_bones()
        return {'FINISHED'}


class OBJECT_OT_remove_selected_bones_all_actions_curves(bpy.types.Operator):
    bl_idname = "object.remove_selected_bones_all_actions_curves"
    bl_label = "移除选中骨骼动画曲线(所有动作)"

    def execute(self, context):
        remove_selected_bones_all_actions_curves()
        return {'FINISHED'}


# ===========================
# 定义 Panel
# ===========================

class VIEW3D_PT_my_tools_panel(bpy.types.Panel):
    bl_label = "骨骼动画管理工具"
    bl_idname = "VIEW3D_PT_my_tools_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Animation"

    def draw(self, context):
        layout = self.layout
        # 原始起始帧操作
        layout.operator("object.disable_ik_and_copy_transforms")
        layout.operator("object.enable_ik_and_copy_transforms")
        layout.separator()
        # 当前帧操作
        layout.operator("object.disable_ik_and_copy_transforms_current_frame")
        layout.operator("object.enable_ik_and_copy_transforms_current_frame")
        layout.separator()
        # 烘焙操作(修改后,烘焙前后使用influence=0/1策略)
        layout.operator("object.bake_selected_ctrl_bones_current_action")
        layout.operator("object.bake_animation_to_ctrl_bones")
        layout.separator()
        # 删除动画曲线
        layout.operator("object.remove_selected_bones_all_actions_curves")


# 注册
classes = (
    OBJECT_OT_disable_ik_and_copy_transforms,
    OBJECT_OT_enable_ik_and_copy_transforms,
    OBJECT_OT_disable_ik_and_copy_transforms_current_frame,
    OBJECT_OT_enable_ik_and_copy_transforms_current_frame,
    OBJECT_OT_bake_selected_ctrl_bones_current_action,
    OBJECT_OT_bake_animation_to_ctrl_bones,
    OBJECT_OT_remove_selected_bones_all_actions_curves,
    VIEW3D_PT_my_tools_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
