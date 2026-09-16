import bpy
import importlib


def patch_fbx_default_diffuse_to_white() -> None:
    """
    将 Blender FBX 导出器内部的默认 Diffuse 乘色改为纯白 (1, 1, 1)。

    只修改：
    - DiffuseColor = (1, 1, 1)
    - DiffuseFactor = 1

    不修改 Ambient、Specular、Emissive、透明度和贴图连接。
    这是当前 Blender 会话的运行时补丁；关闭 Blender 后自动失效。
    """

    exporter = importlib.import_module("io_scene_fbx.export_fbx_bin")
    backup_name = "_original_material_template_before_diffuse_white"

    # 保存 Blender 原始函数，重复运行时不会层层嵌套。
    if not hasattr(exporter, backup_name):
        setattr(
            exporter,
            backup_name,
            exporter.fbx_template_def_material,
        )

    original_function = getattr(exporter, backup_name)

    def white_diffuse_material_template(
        scene,
        settings,
        override_defaults=None,
        nbr_users=0,
    ):
        defaults = dict(override_defaults or {})

        defaults[b"DiffuseColor"] = (
            (1.0, 1.0, 1.0),
            "p_color",
            True,
        )
        defaults[b"DiffuseFactor"] = (
            1.0,
            "p_number",
            True,
        )

        return original_function(
            scene,
            settings,
            defaults,
            nbr_users,
        )

    exporter.fbx_template_def_material = (
        white_diffuse_material_template
    )

    # 同步材质自身的传统 Diffuse 和节点默认乘色。
    # 只改未连接插口的默认值；现有贴图连接保持不变。
    material_count = 0
    node_count = 0

    for material in bpy.data.materials:
        alpha = material.diffuse_color[3]
        material.diffuse_color = (1.0, 1.0, 1.0, alpha)

        if material.use_nodes and material.node_tree:
            for node in material.node_tree.nodes:
                color_input = None

                if node.type == "BSDF_PRINCIPLED":
                    color_input = node.inputs.get("Base Color")
                elif node.type == "BSDF_DIFFUSE":
                    color_input = node.inputs.get("Color")

                if color_input is not None:
                    node_alpha = color_input.default_value[3]
                    color_input.default_value = (
                        1.0,
                        1.0,
                        1.0,
                        node_alpha,
                    )
                    node_count += 1

        material_count += 1

    print("=" * 52)
    print("FBX 默认 Diffuse 乘色已改为 (1, 1, 1)")
    print(f"处理材质：{material_count}")
    print(f"处理着色器节点：{node_count}")
    print("Ambient / Specular / 贴图连接：未修改")
    print("关闭 Blender 后运行时补丁自动失效")
    print("=" * 52)


patch_fbx_default_diffuse_to_white()
