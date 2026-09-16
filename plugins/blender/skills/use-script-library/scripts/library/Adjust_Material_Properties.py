import bpy

# 遍历选中物体
for obj in bpy.context.selected_objects:
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        # 遍历节点树，定位 Principled BSDF 节点
        for node in mat.node_tree.nodes:
            if isinstance(node, bpy.types.ShaderNodeBsdfPrincipled):
                # 修改金属度：0.5 → 0.0
                metal = node.inputs.get("Metallic")
                if metal and metal.default_value == 0.5:
                    metal.default_value = 0.0

                # 修改粗糙度：0.0 → 1.0
                rough = node.inputs.get("Roughness")
                if rough and rough.default_value == 0.0:
                    rough.default_value = 1.0

                # 修改 Specular IOR Level：1.0 → 0.5
                spec_ior = node.inputs.get("IOR Level")
                if spec_ior and spec_ior.default_value == 1.0:
                    spec_ior.default_value = 0.5
