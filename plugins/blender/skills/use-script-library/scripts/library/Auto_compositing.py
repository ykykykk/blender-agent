import bpy
import re
from pathlib import Path

# =========================
# 上下文工具
# =========================
def get_compositor_override(scene):
    """返回一个可写的 NODE_EDITOR / Compositor 覆盖上下文；若找不到则返回 None。"""
    wm = bpy.context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == 'NODE_EDITOR':
                for region in area.regions:
                    if region.type == 'WINDOW':
                        space = None
                        for sp in area.spaces:
                            if sp.type == 'NODE_EDITOR':
                                space = sp
                                break
                        if space is None:
                            continue
                        # 切到合成器
                        space.tree_type = 'CompositorNodeTree'
                        # 让编辑树指向当前场景的合成器树
                        space.node_tree = scene.node_tree
                        return {"window": win, "area": area, "region": region, "scene": scene}
    return None

def try_enable_use_nodes(scene):
    # 先直接开
    try:
        if not scene.use_nodes:
            scene.use_nodes = True
        return True
    except Exception:
        pass
    # 再在可写 NODE_EDITOR 上下文里开
    ov = get_compositor_override(scene)
    if ov:
        try:
            with bpy.context.temp_override(**ov):
                if not scene.use_nodes:
                    scene.use_nodes = True
                return True
        except Exception:
            pass
    return bool(scene.use_nodes)

def ensure_compositor_tree():
    scene = bpy.context.scene
    if scene is None:
        raise RuntimeError("未找到 Scene。")
    if not try_enable_use_nodes(scene):
        raise RuntimeError("当前上下文禁止修改 Scene.use_nodes。请在合成器界面勾选一次 'Use Nodes' 后再运行。")
    nt = scene.node_tree
    if nt is None:
        raise RuntimeError("Scene.node_tree 为空。请确认已启用 Use Nodes。")
    return nt

# =========================
# 基础工具
# =========================
def get_image_node_label(n):
    parts = []
    if getattr(n, "label", ""):
        parts.append(n.label)
    if getattr(n, "image", None) and getattr(n.image, "name", ""):
        parts.append(n.image.name)
    if getattr(n, "image", None) and getattr(n.image, "filepath", ""):
        parts.append(Path(n.image.filepath).name)
    text = " ".join(parts).lower()
    text = re.sub(r"\s+", " ", text)
    return text

def safe_set_location(node, xy, override=None):
    """尽量设置节点位置；如果失败（只读），忽略即可。"""
    try:
        if override:
            with bpy.context.temp_override(**override):
                node.location = xy
        else:
            node.location = xy
    except Exception:
        pass

def find_or_create_node(ntree, bl_idname, name=None, location=None, override=None):
    node = None
    for n in ntree.nodes:
        if n.bl_idname == bl_idname and (name is None or n.name == name):
            node = n
            break
    if node is None:
        node = ntree.nodes.new(bl_idname)
        if name:
            node.name = name
    if location is not None:
        safe_set_location(node, location, override)
    return node

def clear_links_to(node):
    nt = node.id_data
    for link in list(nt.links):
        if link.to_node == node:
            nt.links.remove(link)

# =========================
# 4.5 接口方式创建节点组
# =========================
def create_recombine_group():
    gname = "Recombine_PBR_Passes"
    if gname in bpy.data.node_groups and bpy.data.node_groups[gname].bl_idname == 'CompositorNodeTree':
        return bpy.data.node_groups[gname]
    ng = bpy.data.node_groups.new(gname, 'CompositorNodeTree')

    iface = ng.interface
    def add_in_color(name): iface.new_socket(name=name, in_out='INPUT', socket_type='NodeSocketColor')
    def add_in_float(name, default=1.0, lo=0.0, hi=2.0):
        s = iface.new_socket(name=name, in_out='INPUT', socket_type='NodeSocketFloat')
        try:
            s.default_value = default; s.min_value = lo; s.max_value = hi
        except Exception:
            pass
    def add_out_color(name): iface.new_socket(name=name, in_out='OUTPUT', socket_type='NodeSocketColor')

    # Inputs
    add_in_color("Diffuse Direct"); add_in_color("Diffuse Indirect"); add_in_color("Diffuse Color")
    add_in_color("Glossy Direct");  add_in_color("Glossy Indirect");  add_in_color("Glossy Color")
    add_in_color("Transmission Direct"); add_in_color("Transmission Indirect"); add_in_color("Transmission Color")
    add_in_color("Volume Direct"); add_in_color("Volume Indirect")
    add_in_color("Emission"); add_in_color("Environment"); add_in_color("AO")
    add_in_float("AO Strength", 1.0, 0.0, 2.0)
    # Output
    add_out_color("Combined")

    nodes = ng.nodes; links = ng.links
    nodes.clear()

    n_in  = nodes.new('NodeGroupInput')
    n_out = nodes.new('NodeGroupOutput')

    def mix(op):
        m = nodes.new('CompositorNodeMixRGB')
        m.blend_type = op
        m.inputs[0].default_value = 1.0
        return m

    # Diffuse: (dir+indir) * color
    d_add = mix('ADD')
    links.new(n_in.outputs["Diffuse Direct"],   d_add.inputs[1])
    links.new(n_in.outputs["Diffuse Indirect"], d_add.inputs[2])

    d_mul = mix('MULTIPLY')
    links.new(d_add.outputs[0],              d_mul.inputs[1])
    links.new(n_in.outputs["Diffuse Color"], d_mul.inputs[2])

    # Glossy
    g_add = mix('ADD')
    links.new(n_in.outputs["Glossy Direct"],  g_add.inputs[1])
    links.new(n_in.outputs["Glossy Indirect"],g_add.inputs[2])

    g_mul = mix('MULTIPLY')
    links.new(g_add.outputs[0],             g_mul.inputs[1])
    links.new(n_in.outputs["Glossy Color"], g_mul.inputs[2])

    # Transmission
    t_add = mix('ADD')
    links.new(n_in.outputs["Transmission Direct"],   t_add.inputs[1])
    links.new(n_in.outputs["Transmission Indirect"], t_add.inputs[2])

    t_mul = mix('MULTIPLY')
    links.new(t_add.outputs[0],                  t_mul.inputs[1])
    links.new(n_in.outputs["Transmission Color"],t_mul.inputs[2])

    # Volume
    v_add = mix('ADD')
    links.new(n_in.outputs["Volume Direct"],   v_add.inputs[1])
    links.new(n_in.outputs["Volume Indirect"], v_add.inputs[2])

    # Surface sum
    s_add1 = mix('ADD'); links.new(d_mul.outputs[0], s_add1.inputs[1]); links.new(g_mul.outputs[0], s_add1.inputs[2])
    s_add2 = mix('ADD'); links.new(s_add1.outputs[0], s_add2.inputs[1]); links.new(t_mul.outputs[0],  s_add2.inputs[2])
    s_add3 = mix('ADD'); links.new(s_add2.outputs[0], s_add3.inputs[1]); links.new(v_add.outputs[0],  s_add3.inputs[2])

    # + Emission + Environment
    add_em  = mix('ADD'); links.new(s_add3.outputs[0], add_em.inputs[1]);  links.new(n_in.outputs["Emission"],    add_em.inputs[2])
    add_env = mix('ADD'); links.new(add_em.outputs[0], add_env.inputs[1]); links.new(n_in.outputs["Environment"], add_env.inputs[2])

    # AO mask: mix(White, AO, fac=AO Strength)  -> multiply final
    white = nodes.new('CompositorNodeRGB'); white.outputs[0].default_value = (1,1,1,1)
    ao_lerp = nodes.new('CompositorNodeMixRGB'); ao_lerp.blend_type = 'MIX'
    links.new(n_in.outputs["AO Strength"], ao_lerp.inputs[0])
    links.new(white.outputs[0],            ao_lerp.inputs[1])
    links.new(n_in.outputs["AO"],          ao_lerp.inputs[2])

    final_mul_ao = mix('MULTIPLY')
    links.new(add_env.outputs[0], final_mul_ao.inputs[1])
    links.new(ao_lerp.outputs[0], final_mul_ao.inputs[2])

    links.new(final_mul_ao.outputs[0], n_out.inputs["Combined"])
    return ng

# =========================
# 关键词映射
# =========================
PASS_KEYWORDS = {
    # Diffuse
    "diffuse_direct": "Diffuse Direct", "diff_dir": "Diffuse Direct", "diff_d": "Diffuse Direct",
    "diffuse_indirect": "Diffuse Indirect", "diff_indirect": "Diffuse Indirect", "diff_i": "Diffuse Indirect",
    "diffuse_color": "Diffuse Color", "albedo": "Diffuse Color", "basecolor": "Diffuse Color",
    "base_color": "Diffuse Color", "_col": "Diffuse Color", "color": "Diffuse Color",
    # Glossy
    "glossy_direct": "Glossy Direct", "specular_direct": "Glossy Direct", "spec_direct": "Glossy Direct", "spec_d": "Glossy Direct",
    "glossy_indirect": "Glossy Indirect", "specular_indirect": "Glossy Indirect", "spec_indirect": "Glossy Indirect", "spec_i": "Glossy Indirect",
    "glossy_color": "Glossy Color", "specular_color": "Glossy Color", "spec_color": "Glossy Color",
    # Transmission
    "transmission_direct": "Transmission Direct", "trans_direct": "Transmission Direct", "trans_d": "Transmission Direct",
    "transmission_indirect": "Transmission Indirect", "trans_indirect": "Transmission Indirect", "trans_i": "Transmission Indirect",
    "transmission_color": "Transmission Color", "trans_color": "Transmission Color",
    # Volume
    "volume_direct": "Volume Direct", "vol_direct": "Volume Direct",
    "volume_indirect": "Volume Indirect", "vol_indirect": "Volume Indirect",
    # Others
    "emission": "Emission", "emit": "Emission",
    "environment": "Environment", "env": "Environment", "background": "Environment", "bg": "Environment",
    "ao": "AO", "ambientocclusion": "AO",
}

def resolve_socket_for_label(text: str):
    for kw, socket in PASS_KEYWORDS.items():
        if kw in text:
            return socket
    return None

# =========================
# 主流程
# =========================
def build_graph(override_ctx=None):
    nt = ensure_compositor_tree()
    ng = create_recombine_group()

    # 输出节点
    comp_node   = find_or_create_node(nt, 'CompositorNodeComposite', "Composite", location=(900, 40),  override=override_ctx)
    viewer_node = find_or_create_node(nt, 'CompositorNodeViewer',   "Viewer",   location=(900, -180), override=override_ctx)

    # 组实例
    group_node = nt.nodes.new('CompositorNodeGroup')
    group_node.node_tree = ng
    group_node.label = ng.name
    safe_set_location(group_node, (560, 40), override_ctx)

    # 清理旧输出链接，并连接
    clear_links_to(comp_node)
    clear_links_to(viewer_node)
    nt.links.new(group_node.outputs["Combined"], comp_node.inputs["Image"])
    nt.links.new(group_node.outputs["Combined"], viewer_node.inputs["Image"])

    # 连接选中的 Image
    selected_images = [n for n in nt.nodes if n.select and n.bl_idname == 'CompositorNodeImage']
    connected = set()
    for n in selected_images:
        label = get_image_node_label(n)
        if not label:
            continue
        sock = resolve_socket_for_label(label)
        if sock and sock in [i.name for i in group_node.inputs] and sock not in connected:
            try:
                nt.links.new(n.outputs.get("Image"), group_node.inputs[sock])
                connected.add(sock)
                print(f"[OK] {n.name} → {sock}")
            except Exception as e:
                print(f"[WARN] 连接失败: {n.name} → {sock}: {e}")

    # AO 强度默认
    try:
        group_node.inputs["AO Strength"].default_value = 1.0
    except Exception:
        pass

    print("[DONE] Recombine_PBR_Passes 搭建完成。")

def main():
    nt = ensure_compositor_tree()
    # 优先在可写 override 下执行（包含设置 node.location 等）
    ov = get_compositor_override(bpy.context.scene)
    if ov:
        try:
            with bpy.context.temp_override(**ov):
                build_graph(override_ctx=ov)
                return
        except Exception as e:
            print(f"[WARN] 覆盖上下文执行失败：{e}，启用安全模式。")
    # 安全模式：不依赖 override，也尽量不写位置
    build_graph(override_ctx=None)

# 执行
main()
