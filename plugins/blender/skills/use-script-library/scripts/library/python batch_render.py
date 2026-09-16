#!/usr/bin/env python
import subprocess

# 定义待渲染的工程列表（请替换为实际的 .blend 文件完整路径）
projects = [
    r"C:\Resources\Project\3D\LScreen_XiaoGuan\ProjectFiles\XiaoGuanAnimation0309.blend",
    r"C:\Resources\Project\3D\LScreen_XiaoGuan\ProjectFiles\XiaoGuanAnimation0310.blend",
    r"C:\Resources\Project\3D\LScreen_XiaoGuan\ProjectFiles\Compositing_shot1.blend",
    r"C:\Resources\Project\3D\LScreen_XiaoGuan\ProjectFiles\Compositing_shot2.blend",
    r"D:\Resources\Projects\3D\LScreen_XiaoGuan\ProjectFiles\Screen1.blend",
    r"D:\Resources\Projects\3D\LScreen_XiaoGuan\ProjectFiles\screen_final_preview.blend"
]

# 按顺序渲染每个工程，工程中将使用它们自己设置好的参数和输出路径
for project in projects:
    # -b 表示后台模式，不打开 GUI；-a 表示渲染动画，使用文件内置的渲染参数和输出路径
    cmd = ["blender", "-b", project, "-a"]
    print(f"开始渲染工程：{project}")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"工程 {project} 渲染失败！")
    else:
        print(f"工程 {project} 渲染成功！")
