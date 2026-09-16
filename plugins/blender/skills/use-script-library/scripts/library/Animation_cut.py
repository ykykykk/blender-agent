import bpy

# 定义函数以读取txt文件
def read_animation_data(file_path):
    with open(file_path, 'r') as file:
        lines = file.readlines()
    animations = []
    for line in lines:
        line = line.strip()
        if line:
            parts = line.split()
            name = parts[0]
            ranges = [tuple(map(int, r.split('-'))) for r in parts[1:]]
            animations.append((name, ranges))
    return animations

# 处理动画的主函数
def process_animations(file_path):
    animations = read_animation_data(file_path)
    generated_actions = set()  # 用于记录生成的动作名称
    
    for anim_name, ranges in animations:
        original_action_name = f"{anim_name}_remap"
        
        # 检查原始动作是否存在
        if original_action_name not in bpy.data.actions:
            print(f"Action '{original_action_name}' not found, skipping...")
            continue
        
        original_action = bpy.data.actions[original_action_name]
        
        for frame_range in ranges:
            start_frame, end_frame = frame_range
            new_action_name = f"{original_action_name}_{start_frame}-{end_frame}"
            
            # 如果动作已经存在，跳过
            if new_action_name in bpy.data.actions:
                print(f"Action '{new_action_name}' already exists, skipping...")
                generated_actions.add(new_action_name)  # 标记为已生成
                continue
            
            # 创建新的动作
            new_action = bpy.data.actions.new(name=new_action_name)
            new_action.use_fake_user = True  # 设置为Fake User
            
            for fcurve in original_action.fcurves:
                new_fcurve = new_action.fcurves.new(
                    data_path=fcurve.data_path,
                    index=fcurve.array_index
                )
                for keyframe in fcurve.keyframe_points:
                    if start_frame <= keyframe.co.x <= end_frame:
                        # 将帧值偏移到从1开始
                        new_frame = keyframe.co.x - start_frame + 1
                        new_fcurve.keyframe_points.insert(
                            new_frame,
                            keyframe.co.y
                        )
            
            generated_actions.add(new_action_name)  # 标记为已生成
            print(f"Created new action with Fake User: {new_action_name}")
    
    # 删除非插件生成的动作
    delete_non_generated_actions(generated_actions)


# 删除非插件生成的动作
def delete_non_generated_actions(generated_actions):
    for action in bpy.data.actions:
        if action.name not in generated_actions:
            print(f"Deleting non-generated action: {action.name}")
            bpy.data.actions.remove(action)


# 修改为您的txt文件路径
txt_file_path = r"C:\Resources\Project\3D\kuang_shan_new_capture\ProjectFiles\time_cut.txt"

# 运行处理函数
process_animations(txt_file_path)
