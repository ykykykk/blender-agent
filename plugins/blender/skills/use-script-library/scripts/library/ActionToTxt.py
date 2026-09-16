import bpy

# 文件保存路径，根据需要修改
output_file_path = 'D:\\Resources\\Projects\\3D\\矿场人物动画\\ProjectFiles\\animation.txt'

# 获取所有动画片段
actions = bpy.data.actions

# 打开文件以写入
with open(output_file_path, 'w') as file:
    # 遍历所有动画片段
    for index, action in enumerate(actions):
        # 写入序号和动画片段的名称
        file.write(f'{index + 1}: {action.name}\n')

print(f'所有动画片段名称已导出到 {output_file_path}')
