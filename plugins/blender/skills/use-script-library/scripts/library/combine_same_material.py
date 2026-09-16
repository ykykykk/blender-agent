import bpy
import os
from math import isclose

# ================== 可调参数 ==================
TOL = 0.2            # 数值参数最大绝对分量差容忍度（0~1范围；IOR 会按线性映射到0~1后比较）
DELETE_OLD = True    # 合并后是否删除被替换的旧材质
MERGE_STRATEGY = "average"  # "first" 或 "average"；合并后参数采用首个，或采用均值
AFFECT_SLOTS_ONLY = True    # 仅替换对象槽位中出现过的材质（True），或全局替换（False 不推荐）
# =================================================

# ---- 工具函数 ----

def norm_path(img):
    """将图片数据块转成可比较的标识：优先绝对路径，其次名字与内存指针。"""
    if img is None:
        return None
    try:
        # 尝试拿文件路径（包含打包/未保存情况）
        p = bpy.path.abspath(img.filepath)
        if p:
            return os.path.normpath(os.path.abspath(p)).lower()
    except Exception:
        pass
    # 退化到 (name, id)
    return f"__IMGNAME__::{img.name_full.lower()}::{id(img)}"

def find_principled(mat):
    if not mat or not mat.use_nodes or not mat.node_tree:
        return None
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None

def linked_image_direct(socket):
    """若 socket 直接来自 Image Texture，返回该 Image；否则 None。"""
    if not socket or not socket.is_linked:
        return None
    from_node = socket.links[0].from_node
    if from_node.type == 'TEX_IMAGE':
        return from_node.image
    return None

def linked_normal_image(principled_node):
    """Normal 允许经过一层 Normal Map 节点，再取其 Color 的 Image Texture。"""
    s = principled_node.inputs.get("Normal")
    if not s or not s.is_linked:
        return None
    n1 = s.links[0].from_node
    if n1.type == 'NORMAL_MAP':
        c = n1.inputs.get("Color")
        return linked_image_direct(c)
    # 有人直接把 Image 接到了 Normal（不规范），也支持一下
    if n1.type == 'TEX_IMAGE':
        return n1.image
    return None

def extract_texture_signature(mat):
    """提取四路贴图签名（BaseColor/Roughness/Metallic/Normal）。未接贴图返回 None。"""
    p = find_principled(mat)
    if not p:
        return None  # 非目标材质，外层会跳过
    imgs = []

    # Base Color
    base_img = linked_image_direct(p.inputs.get("Base Color"))
    imgs.append(norm_path(base_img))

    # Roughness
    rough_img = linked_image_direct(p.inputs.get("Roughness"))
    imgs.append(norm_path(rough_img))

    # Metallic
    metal_img = linked_image_direct(p.inputs.get("Metallic"))
    imgs.append(norm_path(metal_img))

    # Normal（容许经过 Normal Map）
    normal_img = linked_normal_image(p)
    imgs.append(norm_path(normal_img))

    return tuple(imgs)

def socket_value_or_none(pnode, name):
    """若该输入未接贴图，返回其默认值（Float 或 RGBA），否则返回 None（因贴图已纳入签名）。"""
    s = pnode.inputs.get(name)
    if not s:
        return None
    # 若已接贴图（或任意链接），就不参与数值比较
    if s.is_linked:
        return None
    # 返回 float/vec
    try:
        v = s.default_value
        # default_value 可能是 float 或 (r,g,b,a)
        if isinstance(v, (int, float)):
            return float(v)
        else:
            # 转为 tuple，忽略 alpha
            return tuple(v[:3]) if len(v) >= 3 else tuple(v)
    except Exception:
        return None

def to_list(v):
    if v is None:
        return []
    if isinstance(v, (int, float)):
        return [float(v)]
    return list(v)

def flatten(*vals):
    out = []
    for v in vals:
        out.extend(to_list(v))
    return out

def ior_to_unit(x):
    """将 IOR 映射到 [0,1] 做近似比较。常见范围 1.0~2.5，这里线性映射，超界裁剪。"""
    if x is None:
        return None
    lo, hi = 1.0, 2.5
    u = (x - lo) / (hi - lo)
    return max(0.0, min(1.0, u))

def param_vector(mat):
    """提取用于数值近似判断的参数向量（仅未接贴图的输入）。"""
    p = find_principled(mat)
    if not p:
        return None
    base = socket_value_or_none(p, "Base Color")  # RGB 或 None
    rough = socket_value_or_none(p, "Roughness")
    metal = socket_value_or_none(p, "Metallic")
    spec = socket_value_or_none(p, "Specular")
    ior  = socket_value_or_none(p, "IOR")

    if ior is not None:
        ior = ior_to_unit(float(ior))

    vec = flatten(base, rough, metal, spec, ior)
    return vec  # 可能为空列表

def within_tol(vmin, vmax, tol):
    """逐分量检查范围是否 <= tol。"""
    for a, b in zip(vmin, vmax):
        if abs(b - a) > tol:
            return False
    return True

def vec_min(a, b):
    return [min(x, y) for x, y in zip(a, b)]

def vec_max(a, b):
    return [max(x, y) for x, y in zip(a, b)]

def vec_avg(vs):
    n = len(vs)
    if n == 0:
        return []
    m = [0.0]*len(vs[0])
    for v in vs:
        for i, x in enumerate(v):
            m[i] += float(x)
    return [x / n for x in m]

def assign_material_everywhere(old_mats, new_mat):
    """将所有对象中引用 old_mats 的槽位替换为 new_mat。"""
    old_set = set(old_mats)
    for obj in bpy.data.objects:
        if not getattr(obj, "material_slots", None):
            continue
        for i, slot in enumerate(obj.material_slots):
            if slot.material in old_set:
                obj.material_slots[i].material = new_mat

def delete_materials(mats):
    for m in mats:
        try:
            # 仅当未被使用时才能移除；此处尝试强移除未链接材质
            if m.users == 0:
                bpy.data.materials.remove(m)
        except Exception:
            pass

# ---- 主流程 ----

def main():
    # 收集候选材质：必须是本地的、启用节点且含 Principled
    candidates = []
    for mat in bpy.data.materials:
        if not mat:
            continue
        if getattr(mat, "library", None):  # 跳过链接库材质
            continue
        if not mat.use_nodes:
            continue
        if not find_principled(mat):
            continue
        candidates.append(mat)

    if not candidates:
        print("[Merge] 没有符合条件的材质。")
        return

    # 第1层：按贴图签名分组
    tex_groups = {}
    for mat in candidates:
        sig = extract_texture_signature(mat)
        if sig is None:
            continue
        tex_groups.setdefault(sig, []).append(mat)

    total_clusters = 0
    merged_clusters = 0
    replaced_count = 0

    for sig, mats in tex_groups.items():
        if len(mats) <= 1:
            continue  # 无需合并

        # 第2层：在同一贴图签名内，按参数近似聚类
        clusters = []  # 每个元素：dict(keys: mats, vmin, vmax, vecs)
        for mat in mats:
            vec = param_vector(mat)
            # 统一维度：若为空，仍允许合并；用空向量比较
            if vec is None:
                vec = []
            # 保证不同材质的 vec 维度一致（缺失补零）
            # 先确定最大维度
            #（简化：以当前为准，不同维度视为不可合并）
            placed = False
            for c in clusters:
                if len(c["vmin"]) != len(vec):
                    continue
                # 试探加入
                if len(vec) == 0:
                    # 无参数：直接合入
                    c["mats"].append(mat)
                    placed = True
                    break
                vmin_try = vec_min(c["vmin"], vec)
                vmax_try = vec_max(c["vmax"], vec)
                if within_tol(vmin_try, vmax_try, TOL):
                    # 接受
                    c["mats"].append(mat)
                    c["vmin"] = vmin_try
                    c["vmax"] = vmax_try
                    c["vecs"].append(vec)
                    placed = True
                    break
            if not placed:
                # 新建簇
                clusters.append({
                    "mats": [mat],
                    "vmin": vec[:] if vec else [],
                    "vmax": vec[:] if vec else [],
                    "vecs": [vec] if vec else []
                })

        total_clusters += len(clusters)

        # 对每个簇执行合并（仅当簇内成员数 >= 2）
        for c in clusters:
            if len(c["mats"]) < 2:
                continue
            mats_in_cluster = c["mats"]
            template = mats_in_cluster[0]

            # 准备新的参数值（平均 or 取首个）
            avg_vec = c["vecs"]
            if MERGE_STRATEGY == "average" and avg_vec and len(avg_vec) >= 1:
                avg = vec_avg(avg_vec)
            else:
                avg = None  # 使用模板原值

            # 创建/选用目标材质：这里直接使用模板材质作为目标
            new_mat = template

            # 写回平均参数
            p = find_principled(new_mat)
            if p and avg is not None and len(avg) > 0:
                # avg 的顺序：BaseColor.RGB(3) / Roughness / Metallic / Specular / IOR_unit
                idx = 0
                # Base Color
                bc = p.inputs.get("Base Color")
                if bc and not bc.is_linked and idx + 2 < len(avg):
                    r, g, b = avg[idx], avg[idx+1], avg[idx+2]
                    try:
                        cur = list(bc.default_value)
                        if len(cur) >= 4:
                            bc.default_value = (r, g, b, cur[3])
                        else:
                            bc.default_value = (r, g, b, 1.0)
                    except Exception:
                        pass
                    idx += 3
                # Roughness
                ro = p.inputs.get("Roughness")
                if ro and not ro.is_linked and idx < len(avg):
                    try:
                        ro.default_value = float(avg[idx])
                    except Exception:
                        pass
                    idx += 1
                # Metallic
                me = p.inputs.get("Metallic")
                if me and not me.is_linked and idx < len(avg):
                    try:
                        me.default_value = float(avg[idx])
                    except Exception:
                        pass
                    idx += 1
                # Specular
                sp = p.inputs.get("Specular")
                if sp and not sp.is_linked and idx < len(avg):
                    try:
                        sp.default_value = float(avg[idx])
                    except Exception:
                        pass
                    idx += 1
                # IOR（把 unit 区间映回 1.0~2.5）
                io = p.inputs.get("IOR")
                if io and not io.is_linked and idx < len(avg):
                    try:
                        lo, hi = 1.0, 2.5
                        io.default_value = float(avg[idx]) * (hi - lo) + lo
                    except Exception:
                        pass
                    idx += 1

            # 统一替换对象中的材质槽
            others = mats_in_cluster[1:]
            assign_material_everywhere(others, new_mat)
            replaced_count += len(others)
            merged_clusters += 1

            # 清理未使用材质
            if DELETE_OLD:
                delete_materials(others)

    print(f"[Merge] 完成。贴图组簇总数: {total_clusters}，实际合并簇: {merged_clusters}，被替换材质数: {replaced_count}。")

# 只在主上下文运行
if __name__ == "__main__":
    main()
