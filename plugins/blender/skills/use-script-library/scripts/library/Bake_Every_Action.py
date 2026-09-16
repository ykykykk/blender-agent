import bpy

def bake_action(armature, action, frame_start, frame_end):
    print(f"Baking action: {action.name}")
    # 应用动作到骨骼
    armature.animation_data.action = action

    # 烘焙动画
    bpy.ops.nla.bake(frame_start=frame_start, frame_end=frame_end, only_selected=False, visual_keying=True, clear_constraints=False, clear_parents=False, use_current_action=True, bake_types={'POSE'})

# 动画名称的关键词列表，不区分大小写
keywords = ["stand","sit","crouch"]

# 确保在对象模式下运行此脚本
if bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

# 找到场景中已启用的骨骼对象
enabled_armature_obj = None
for obj in bpy.data.objects:
    if obj.type == 'ARMATURE' and not obj.hide_viewport:
        enabled_armature_obj = obj
        break

if enabled_armature_obj:
    print(f"Found armature: {enabled_armature_obj.name}")
    # 遍历所有动作并烘焙符合关键词的动作
    for action in bpy.data.actions:
        if any(keyword.lower() in action.name.lower() for keyword in keywords):
            frame_start = int(action.frame_range[0])
            frame_end = int(action.frame_range[1])
            print(f"Preparing to bake action: {action.name}")

            # 烘焙动作
            bake_action(enabled_armature_obj, action, frame_start, frame_end)

    print("符合关键词的动作已烘焙")
else:
    print("未找到启用的骨骼对象")
