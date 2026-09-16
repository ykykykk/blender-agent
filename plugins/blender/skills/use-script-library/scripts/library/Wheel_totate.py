# -*- coding: utf-8 -*-
"""
根据骨骼在帧段内的运动路径长度与给定半径，计算并写入目标骨骼的滚动旋转关键帧。
公式：theta(frame) = 累积位移长度(frame) / 半径  （单位：弧度）

作者：你现在正在聊天的那位
兼容：Blender 3.x/4.x
"""

import bpy
import math
from math import pi

# ========== 参数区（请按需修改） ==========
ARMATURE_OBJ_NAME = "Armature"   # None 表示使用当前激活对象；也可填 "Armature"
DRIVER_BONE_NAME   = "rotate"   # 轨迹参考骨骼（行进骨骼，通常是根骨骼）
TARGET_BONE_NAME   = "rotate"  # 写入旋转关键帧的目标骨骼（车轮骨骼）

RADIUS             = 0.574     # 半径（米/场景单位），务必>0
ROT_AXIS           = 'Y'      # 目标骨骼旋转轴：'X' / 'Y' / 'Z'
SIGN               = 1.0      # 方向因子：正向=1.0；如果方向反了，改为 -1.0

FRAME_START        = 1     # None 表示用场景起始帧；或填入整数，如 1
FRAME_END          = 120     # None 表示用场景结束帧；或填入整数，如 250

CLEAR_EXISTING_KEYS = True    # 是否清除目标轴上已有关键帧
ROTATION_MODE       = 'XYZ'   # 目标骨骼旋转模式（推荐 'XYZ'）
USE_BASE_OFFSET     = True    # 是否在计算时叠加当前初始帧的基础角度
# ========================================


def get_active_armature():
    obj = bpy.context.active_object
    if obj and obj.type == 'ARMATURE':
        return obj
    return None

def get_armature(name):
    if name is None:
        return get_active_armature()
    obj = bpy.data.objects.get(name)
    if obj and obj.type == 'ARMATURE':
        return obj
    return None

def axis_index(axis_char: str) -> int:
    axis_char = axis_char.upper()
    if axis_char == 'X': return 0
    if axis_char == 'Y': return 1
    if axis_char == 'Z': return 2
    raise ValueError("ROT_AXIS 必须是 'X'/'Y'/'Z' 之一")

def pose_bone_world_matrix(arm_obj_eval, bone_name: str):
    """
    获取评估态 pose.bone 的世界矩阵：obj_eval.matrix_world @ pb.matrix
    """
    pb = arm_obj_eval.pose.bones.get(bone_name)
    if pb is None:
        raise ValueError(f"找不到骨骼：{bone_name}")
    return arm_obj_eval.matrix_world @ pb.matrix

def sample_world_positions(arm_obj, bone_name: str, f_start: int, f_end: int):
    """
    在 [f_start, f_end] 内逐帧采样骨骼的世界空间位置（使用骨骼“头部”位置）。
    返回：[(frame, Vector(x,y,z)), ...]
    """
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    positions = []

    current_frame = scene.frame_current
    try:
        for f in range(f_start, f_end + 1):
            scene.frame_set(f)
            arm_eval = arm_obj.evaluated_get(depsgraph)
            m = pose_bone_world_matrix(arm_eval, bone_name)
            positions.append((f, m.to_translation().copy()))
    finally:
        # 还原帧
        scene.frame_set(current_frame)

    return positions

def cumulative_lengths(positions):
    """
    计算每一帧相对于起始帧的累积路径长度（逐帧距离总和）
    输入：[(frame, Vector), ...]
    返回：dict{ frame: length }
    """
    if not positions:
        return {}

    cum = {}
    total = 0.0
    (_, prev) = positions[0]
    cum[positions[0][0]] = 0.0

    for i in range(1, len(positions)):
        frame, pos = positions[i]
        step = (pos - prev).length
        total += step
        cum[frame] = total
        prev = pos

    return cum

def clear_rotation_fcurves(arm_obj, bone_name: str, axis_idx: int):
    """
    清除目标骨骼在指定旋转轴上的所有关键帧。
    """
    ad = arm_obj.animation_data
    if not ad or not ad.action: 
        return

    action = ad.action
    data_path = f'pose.bones["{bone_name}"].rotation_euler'
    to_remove = []
    for fc in action.fcurves:
        if fc.data_path == data_path and fc.array_index == axis_idx:
            to_remove.append(fc)
    for fc in to_remove:
        action.fcurves.remove(fc)

def ensure_anim_data(arm_obj):
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()

def main():
    # 取对象
    arm_obj = get_armature(ARMATURE_OBJ_NAME)
    if arm_obj is None:
        raise RuntimeError("请先选中一个 Armature，或在参数区指定 ARMATURE_OBJ_NAME")

    if DRIVER_BONE_NAME not in arm_obj.pose.bones:
        raise RuntimeError(f"轨迹参考骨骼不存在：{DRIVER_BONE_NAME}")

    if TARGET_BONE_NAME not in arm_obj.pose.bones:
        raise RuntimeError(f"目标骨骼不存在：{TARGET_BONE_NAME}")

    if RADIUS <= 0.0:
        raise RuntimeError("RADIUS 必须 > 0")

    scene = bpy.context.scene
    f_start = int(scene.frame_start if FRAME_START is None else FRAME_START)
    f_end   = int(scene.frame_end   if FRAME_END   is None else FRAME_END)
    if f_end < f_start:
        raise RuntimeError("FRAME_END 不能小于 FRAME_START")

    # 采样驱动骨骼的世界位置
    positions = sample_world_positions(arm_obj, DRIVER_BONE_NAME, f_start, f_end)
    if len(positions) < 2:
        raise RuntimeError("帧段内采样不足，无法计算路径长度")

    # 计算累积长度
    cum_len = cumulative_lengths(positions)

    # 目标骨骼与轴
    axis_idx = axis_index(ROT_AXIS)
    tb = arm_obj.pose.bones[TARGET_BONE_NAME]

    # 记录初始角度作为基准（可选）
    scene.frame_set(f_start)
    base_rot = list(tb.rotation_euler)
    base_on_axis = base_rot[axis_idx] if USE_BASE_OFFSET else 0.0

    # 准备动画数据，清理现有关键帧（可选）
    ensure_anim_data(arm_obj)
    tb.rotation_mode = ROTATION_MODE
    if CLEAR_EXISTING_KEYS:
        clear_rotation_fcurves(arm_obj, TARGET_BONE_NAME, axis_idx)

    # 写关键帧
    current_frame = scene.frame_current
    try:
        for f in range(f_start, f_end + 1):
            scene.frame_set(f)

            # theta = 累积位移 / 半径
            s = cum_len.get(f, 0.0)
            theta = (s / RADIUS) * SIGN

            # 设置欧拉旋转（只改指定轴，其它轴保持原值）
            eul = list(tb.rotation_euler)
            eul[axis_idx] = base_on_axis + theta
            tb.rotation_euler = eul

            # 插入关键帧
            tb.keyframe_insert(data_path="rotation_euler", index=axis_idx)
    finally:
        scene.frame_set(current_frame)

    print(f"[完成] 目标骨骼: {TARGET_BONE_NAME}  轴: {ROT_AXIS}  帧段: {f_start}~{f_end}")
    print(f"半径: {RADIUS}，总路径长度（估算）: {cum_len.get(f_end, 0.0):.6f}，总旋转角（弧度）≈ {(cum_len.get(f_end,0.0)/RADIUS)*SIGN:.6f}")

if __name__ == "__main__":
    main()
