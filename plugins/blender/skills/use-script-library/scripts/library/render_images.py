import bpy

# 指定需要渲染的帧数列表
frame_list = [90, 150, 259, 290, 337,362,458,505,611,677,738,762]

# 保存当前帧数，以便渲染结束后还原
original_frame = bpy.context.scene.frame_current

# 遍历每个帧数进行渲染
for frame in frame_list:
    # 设置当前帧
    bpy.context.scene.frame_set(frame)
    
    # 设置保存路径，"//"代表当前 .blend 文件所在的目录
    bpy.context.scene.render.filepath = f"//render_{frame}.png"
    
    # 渲染并保存图片（write_still=True 表示直接保存图片）
    bpy.ops.render.render(write_still=True)
    print(f"已渲染并保存帧 {frame} 的图片到 {bpy.context.scene.render.filepath}")

# 渲染完成后，恢复原始帧数
bpy.context.scene.frame_set(original_frame)
print("所有帧的渲染完成！")
