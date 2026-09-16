import bpy

# 获取当前选中的物体
selected_objects = bpy.context.selected_objects

# 遍历选中的物体
for obj in selected_objects:
    # 检查物体是否是 mesh
    if obj.type == 'MESH':
        # 遍历物体的材质
        for slot in obj.material_slots:
            # 获取材质节点树
            material = slot.material
            node_tree = material.node_tree

            # 查找 base color 节点
            base_color_node = None
            for node in node_tree.nodes:
                if node.type == 'BSDF_PRINCIPLED':
                    if len(node.inputs['Base Color'].links) > 0:
                        base_color_node = node.inputs['Base Color'].links[0].from_node
                    break

            # 检查 base color 节点是否为图片纹理节点
            if base_color_node and base_color_node.type == 'TEX_IMAGE':
                # 将纹理节点的色彩空间设置为 sRGB
                base_color_node.image.colorspace_settings.name = 'sRGB'
