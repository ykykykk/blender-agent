import bpy
import os

# 定义一个函数来获取3D视图的上下文
def get_3d_view_context():
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            for region in area.regions:
                if region.type == 'WINDOW':
                    return {'area': area, 'region': region}
    return None

# 使用上面的函数获取3D视图上下文
override = get_3d_view_context()
if not override:
    print("无法找到3D视图上下文!")
    exit()

# 获取所有已导入的骨架对象，并按名称排序
objs = sorted([obj for obj in bpy.data.objects if obj.type == "ARMATURE"], key=lambda o: o.name)

# 第一个动画的最后一帧
last_frame = max([frame.co[0] for fcurve in objs[0].animation_data.action.fcurves for frame in fcurve.keyframe_points])

# 存储每个动作的开始帧
starts = [1]  # 第一个动画总是从1开始

# 从第二个对象开始复制关键帧
for i in range(1, len(objs)):
    starts.append(last_frame + 1)
    
    for fcurve in objs[i].animation_data.action.fcurves:
        for keyframe_point in fcurve.keyframe_points:
            # 在目标对象中找到相应的fcurve并添加关键帧
            target_fcurve = objs[0].animation_data.action.fcurves.find(fcurve.data_path, index=fcurve.array_index)
            if not target_fcurve:
                target_fcurve = objs[0].animation_data.action.fcurves.new(fcurve.data_path, index=fcurve.array_index)
            target_fcurve.keyframe_points.insert(frame=keyframe_point.co[0] + last_frame, value=keyframe_point.co[1])

    last_frame += max([frame.co[0] for fcurve in objs[i].animation_data.action.fcurves for frame in fcurve.keyframe_points])

# 调整时间轴的结束帧
bpy.context.scene.frame_end = int(last_frame)

# 写出一个txt文档到模型1的原路径
txt_path = os.path.join(bpy.path.abspath("//"), "animations_info.txt")
with open(txt_path, 'w') as txt_file:
    for i, obj in enumerate(objs):
        anim_name = obj.animation_data.action.name
        txt_file.write(f"{i + 1}. {anim_name} 开始帧率: {starts[i]}\n")

print("完成!")
