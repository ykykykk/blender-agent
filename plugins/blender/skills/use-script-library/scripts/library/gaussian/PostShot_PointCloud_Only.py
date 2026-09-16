bl_info = {
    "name": "PostShot3Mat4 (Material Colors, Area/Volume Weights, sRGB Output)",
    "author": "YourName",
    "version": (1, 4, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > PostShot3Mat4",
    "description": "Collection -> Mesh with UV preserved. Sample Points/Tri/Volume with counts allocated by verts/area/true volume. Colors from materials (DFS to Image Texture) and encoded to chosen output colorspace (sRGB/Linear). UV for sampling is forced from chosen UV map (Active or Named).",
    "category": "3D View",
}

import bpy
import os
import math
import random
import bisect
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SUPPORTED_TYPES = {'MESH','CURVE','CURVES','FONT','SURFACE','META'}
DFS_MAX_DEPTH = 8
IMAGE_INPUT_NAME = "Base Color"

# -------------------- 小工具 --------------------
def iter_objects_in_collection(col):
    if not col: return
    for obj in col.objects: yield obj
    for child in col.children: yield from iter_objects_in_collection(child)

def to_mesh_safe(o_eval, deps, preserve_all_data_layers=True):
    try:
        return o_eval.to_mesh(depsgraph=deps, preserve_all_data_layers=preserve_all_data_layers)
    except Exception as e:
        print(f"[PostShot3Mat4] to_mesh skipped: {o_eval.name} ({e})")
        return None

def bbox_from_mesh_vertices(mesh):
    bb_min = Vector((float('inf'),)*3); bb_max = Vector((float('-inf'),)*3); anyv=False
    for v in mesh.vertices:
        c=v.co; anyv=True
        if c.x<bb_min.x: bb_min.x=c.x
        if c.y<bb_min.y: bb_min.y=c.y
        if c.z<bb_min.z: bb_min.z=c.z
        if c.x>bb_max.x: bb_max.x=c.x
        if c.y>bb_max.y: bb_max.y=c.y
        if c.z>bb_max.z: bb_max.z=c.z
    if not anyv: bb_min=Vector((-1,-1,-1)); bb_max=Vector((1,1,1))
    return bb_min, bb_max

def bbox_volume(bb_min, bb_max):
    d=bb_max-bb_min
    return max(0.0,d.x)*max(0.0,d.y)*max(0.0,d.z)

def allocate_counts(weights, total):
    n=len(weights)
    if total<=0 or n==0: return [0]*n
    s=sum(max(0.0,w) for w in weights)
    if s<=0:
        base=[total//n]*n
        for i in range(total % n): base[i]+=1
        return base
    raw=[total*(w/s) for w in weights]
    base=[math.floor(x) for x in raw]
    rem=total-sum(base)
    if rem>0:
        frac=[(raw[i]-base[i], i) for i in range(n)]
        frac.sort(reverse=True)
        for k in range(rem): base[frac[k][1]]+=1
    return base

# ---- 颜色空间转换 ----
def clamp01(x): return 0.0 if x<0.0 else (1.0 if x>1.0 else x)

def linear_to_srgb(c):
    c = clamp01(c)
    if c <= 0.0031308:
        return 12.92 * c
    else:
        return 1.055 * (c ** (1.0/2.4)) - 0.055

def srgb_pack_255(rgb_lin):
    r = int(round(clamp01(linear_to_srgb(rgb_lin[0])) * 255.0))
    g = int(round(clamp01(linear_to_srgb(rgb_lin[1])) * 255.0))
    b = int(round(clamp01(linear_to_srgb(rgb_lin[2])) * 255.0))
    return (r,g,b)

def linear_pack_255(rgb_lin):
    r = int(round(clamp01(rgb_lin[0]) * 255.0))
    g = int(round(clamp01(rgb_lin[1]) * 255.0))
    b = int(round(clamp01(rgb_lin[2]) * 255.0))
    return (r,g,b)

# -------------------- DFS 找贴图（仅用于找到 Image Texture 与其 colorspace；不再沿用其 Vector） --------------------
def _dfs_find_image_socket(sock, depth=0, visited=None):
    if visited is None: visited=set()
    if sock is None or depth>DFS_MAX_DEPTH or not getattr(sock, "is_linked", False): 
        return (None)
    for link in sock.links:
        node = link.from_node
        key=(node.name, node.bl_idname)
        if key in visited: continue
        visited.add(key)
        if node.type == 'TEX_IMAGE':
            return node
        # 继续回溯所有输入
        for inp in getattr(node, "inputs", []):
            if getattr(inp, "is_linked", False):
                hit = _dfs_find_image_socket(inp, depth+1, visited)
                if hit is not None:
                    return hit
    return None

# -------------------- 材质采样器（返回线性 RGB） --------------------
class MaterialSampler:
    """
    返回**线性空间**RGB；是否转 sRGB 在打包时进行。
    不再使用 Image Texture 的 Vector/UVMap 节点，坐标一律来自上层传入的 UV。
    """
    __slots__=("mode","color_lin","image","w","h","pixels","is_color_tex")

    def __init__(self, mat: bpy.types.Material):
        self.mode = 'color'
        self.color_lin = (1.0,1.0,1.0)
        self.image = None; self.w=0; self.h=0; self.pixels=None
        self.is_color_tex = True

        if mat and mat.use_nodes and mat.node_tree:
            principled=None
            for n in mat.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    principled=n; break
            if principled:
                sock = principled.inputs.get(IMAGE_INPUT_NAME)
                if sock and getattr(sock, "is_linked", False):
                    img_node = _dfs_find_image_socket(sock)
                    if img_node and getattr(img_node, "image", None):
                        img = img_node.image
                        try:
                            self.w, self.h = img.size[0], img.size[1]
                            self.pixels = img.pixels[:]
                            self.image  = img
                            self.mode   = 'image'
                            cs = img.colorspace_settings
                            self.is_color_tex = (not cs.is_data)
                            return
                        except Exception as e:
                            print(f"[PostShot3Mat4] image data not ready: {mat.name} ({e})")
                # 无贴图 → 用 Base Color 默认
                try:
                    col = sock.default_value  # RGBA（线性）
                    self.color_lin = (float(col[0]), float(col[1]), float(col[2]))
                    self.mode = 'color'
                    return
                except: pass

        # 退化到 diffuse_color
        if mat:
            try:
                dc = mat.diffuse_color
                self.color_lin = (float(dc[0]), float(dc[1]), float(dc[2]))
                self.mode = 'color'
                return
            except: pass

        self.color_lin = (1.0,1.0,1.0)

    def sample_linear_rgb(self, uv):
        if self.mode=='image' and self.image and self.w>0 and self.h>0 and self.pixels:
            # 统一按 UV（0..1）采图；忽略节点里的 Vector/Mapping/Generated/Object
            u = (uv.x % 1.0 + 1.0) % 1.0
            v = (uv.y % 1.0 + 1.0) % 1.0
            x = int(u * (self.w - 1) + 0.5)
            y = int( v * (self.h - 1) + 0.5)
            x = max(0, min(self.w-1, x)); y = max(0, min(self.h-1, y))
            idx = (y * self.w + x) * 4
            try:
                r = float(self.pixels[idx+0]); g = float(self.pixels[idx+1]); b = float(self.pixels[idx+2])
                return (r,g,b)
            except:
                return self.color_lin
        else:
            return self.color_lin

# -------------------- MeshData 预计算 --------------------
class MeshData:
    __slots__=("name","mesh","o_eval",
               "materials","samplers",
               "uv_layers_by_name","uv_active_data",
               "n_verts","n_tris",
               "tri_areas_cumsum","surface_area_total",
               "tri_poly_index","tri_mat_index","tri_loops",
               "v_adjacency",
               "bb_min","bb_max","bb_vol","mesh_volume","bvh")

    def __init__(self, name, mesh, o_eval):
        self.name=name; self.mesh=mesh; self.o_eval=o_eval
        self.materials=list(mesh.materials) if mesh.materials else []
        self.samplers=[MaterialSampler(m) if m else MaterialSampler(None) for m in self.materials]

        self.uv_layers_by_name={}
        if mesh.uv_layers:
            for uv in mesh.uv_layers:
                self.uv_layers_by_name[uv.name]=uv.data
            self.uv_active_data = mesh.uv_layers.active.data if mesh.uv_layers.active else None
        else:
            self.uv_active_data = None

        mesh.calc_loop_triangles()
        self.n_verts=len(mesh.vertices); self.n_tris=len(mesh.loop_triangles)

        areas=[]; acc=0.0
        self.tri_poly_index=[]; self.tri_mat_index=[]; self.tri_loops=[]
        vol_acc=0.0
        for tri in mesh.loop_triangles:
            v0=mesh.vertices[tri.vertices[0]].co
            v1=mesh.vertices[tri.vertices[1]].co
            v2=mesh.vertices[tri.vertices[2]].co
            area=(v1-v0).cross(v2-v0).length*0.5
            if area<0.0: area=0.0
            acc+=area; areas.append(acc)
            poly_idx=tri.polygon_index
            self.tri_poly_index.append(poly_idx)
            mi = mesh.polygons[poly_idx].material_index if 0<=poly_idx<len(mesh.polygons) else 0
            self.tri_mat_index.append(mi)
            self.tri_loops.append((tri.loops[0], tri.loops[1], tri.loops[2]))
            vol_acc += v0.dot((v1.cross(v2)))
        self.tri_areas_cumsum=areas
        self.surface_area_total = (areas[-1] if areas else 0.0)
        self.mesh_volume = abs(vol_acc)/6.0

        self.v_adjacency=[[] for _ in range(self.n_verts)]
        for ti, tri in enumerate(mesh.loop_triangles):
            ls=(tri.loops[0], tri.loops[1], tri.loops[2])
            vs=(tri.vertices[0], tri.vertices[1], tri.vertices[2])
            for c in range(3):
                self.v_adjacency[vs[c]].append((ti, ls[c]))

        self.bb_min, self.bb_max = bbox_from_mesh_vertices(mesh)
        self.bb_vol = bbox_volume(self.bb_min, self.bb_max)
        try:
            verts=[v.co.copy() for v in mesh.vertices]
            faces=[tuple(tri.vertices) for tri in mesh.loop_triangles]
            self.bvh = BVHTree.FromPolygons(verts, faces) if faces else None
        except Exception as e:
            print(f"[PostShot3Mat4] BVH build failed: {self.name} ({e})")
            self.bvh=None

    # ---- UV 读取（带强制覆盖） ----
    def _uv_from_loop(self, loop_idx, uv_name_override=None):
        data = self.uv_layers_by_name.get(uv_name_override) if uv_name_override else self.uv_active_data
        if not data: return None
        try:
            uv = data[loop_idx].uv
            return Vector((float(uv.x), float(uv.y)))
        except: return None

    def _uv_bary_on_tri(self, tri_index, bary, uv_name_override=None):
        data = self.uv_layers_by_name.get(uv_name_override) if uv_name_override else self.uv_active_data
        if not data: return None
        try:
            l0,l1,l2 = self.tri_loops[tri_index]
            uv0=data[l0].uv; uv1=data[l1].uv; uv2=data[l2].uv
            u,v,w=bary
            return Vector((uv0.x*u+uv1.x*v+uv2.x*w, uv0.y*u+uv1.y*v+uv2.y*w))
        except: return None

    def _tri_area(self, ti:int)->float:
        tri=self.mesh.loop_triangles[ti]
        a=self.mesh.vertices[tri.vertices[0]].co
        b=self.mesh.vertices[tri.vertices[1]].co
        c=self.mesh.vertices[tri.vertices[2]].co
        return (b-a).cross(c-a).length*0.5

# -------------------- 采样（线性RGB返回；强制使用指定 UV 图层） --------------------
def sample_vertices(md: MeshData, count: int, uv_layer_override: str, vertex_uv_strategy: str):
    """
    vertex_uv_strategy: 'MAX_AREA' | 'AVERAGE' | 'RANDOM'
    """
    pts=[]
    n=md.n_verts
    if n<=0 or count<=0: return pts
    for _ in range(count):
        vi=random.randrange(n)
        co=md.mesh.vertices[vi].co
        adjs=md.v_adjacency[vi] if vi < len(md.v_adjacency) else []

        if not adjs:
            # 没有相邻三角（极少数情况）
            sampler = md.samplers[0] if md.samplers else MaterialSampler(None)
            rgb_lin = sampler.sample_linear_rgb(Vector((0.0,0.0)))
            pts.append((co.x,co.y,co.z, rgb_lin, sampler))
            continue

        # 选择代表三角（用于取材质 & 可能的 UV 参考）
        if vertex_uv_strategy == 'RANDOM':
            ti, loop_idx = random.choice(adjs)
            rep_ti, rep_loop = ti, loop_idx

        else:
            # 按相邻三角面积选择“最大面积面”
            best=(None, -1.0, None)
            for ti, loop_idx in adjs:
                a=md._tri_area(ti)
                if a>best[1]:
                    best=(ti, a, loop_idx)
            rep_ti, rep_loop = best[0], best[2]

        # UV 计算
        if vertex_uv_strategy == 'AVERAGE':
            u=0.0; v=0.0; cnt=0
            for ti, loop_idx in adjs:
                uv = md._uv_from_loop(loop_idx, uv_layer_override)
                if uv:
                    u += uv.x; v += uv.y; cnt += 1
            if cnt>0:
                uv_avg = Vector((u/cnt, v/cnt))
            else:
                uv_avg = Vector((0.0,0.0))
            tri_index = rep_ti
            mi = md.tri_mat_index[tri_index] if 0 <= tri_index < len(md.tri_mat_index) else 0
            sampler = md.samplers[mi] if md.samplers and 0<=mi<len(md.samplers) else MaterialSampler(None)
            rgb_lin = sampler.sample_linear_rgb(uv_avg)

        else:
            # MAX_AREA 或 RANDOM：用代表三角上的该顶点 loop 的 UV
            uv = md._uv_from_loop(rep_loop, uv_layer_override)
            if not uv: uv = Vector((0.0,0.0))
            tri_index = rep_ti
            mi = md.tri_mat_index[tri_index] if 0 <= tri_index < len(md.tri_mat_index) else 0
            sampler = md.samplers[mi] if md.samplers and 0<=mi<len(md.samplers) else MaterialSampler(None)
            rgb_lin = sampler.sample_linear_rgb(uv)

        pts.append((co.x,co.y,co.z, rgb_lin, sampler))
    return pts

def sample_surface(md: MeshData, count: int, uv_layer_override: str):
    pts=[]
    if md.n_tris<=0 or count<=0: return pts
    areas=md.tri_areas_cumsum; total_area = areas[-1] if areas else 0.0
    if total_area<=0.0: 
        return sample_vertices(md, count, uv_layer_override, 'MAX_AREA')
    for _ in range(count):
        r=random.random()*total_area
        ti=bisect.bisect_left(areas, r); 
        if ti>=md.n_tris: ti=md.n_tris-1
        tri=md.mesh.loop_triangles[ti]
        v0=md.mesh.vertices[tri.vertices[0]].co
        v1=md.mesh.vertices[tri.vertices[1]].co
        v2=md.mesh.vertices[tri.vertices[2]].co
        r1=random.random(); r2=random.random()
        su=1.0-math.sqrt(r1); sv=math.sqrt(r1)*(1.0-r2); sw=math.sqrt(r1)*r2
        p=v0*su+v1*sv+v2*sw
        mi = md.tri_mat_index[ti] if ti < len(md.tri_mat_index) else 0
        sampler = md.samplers[mi] if md.samplers and 0<=mi<len(md.samplers) else MaterialSampler(None)
        uv = md._uv_bary_on_tri(ti, (su,sv,sw), uv_layer_override)
        rgb_lin = sampler.sample_linear_rgb(uv if uv else Vector((0.0,0.0)))
        pts.append((p.x,p.y,p.z, rgb_lin, sampler))
    return pts

def point_inside_bvh(tree, p, bb_diag):
    if tree is None: return False
    origin=p.copy(); direction=Vector((1.0,0.0,0.0))
    max_dist=max(1e-6, bb_diag*2.0); eps=max(1e-9, bb_diag*1e-7); hits=0
    for _ in range(4096):
        loc,normal,index,dist=tree.ray_cast(origin, direction, max_dist)
        if loc is None: break
        hits+=1; origin=loc+direction*eps
    return (hits%2)==1

def barycentric_coords(p,a,b,c):
    v0=b-a; v1=c-a; v2=p-a
    d00=v0.dot(v0); d01=v0.dot(v1); d11=v1.dot(v1); d20=v2.dot(v0); d21=v2.dot(v1)
    denom=d00*d11-d01*d01
    if abs(denom)<1e-20: return (1/3,1/3,1/3)
    v=(d11*d20-d01*d21)/denom; w=(d00*d21-d01*d20)/denom; u=1.0-v-w
    return (u,v,w)

def sample_volume(md: MeshData, count: int, uv_layer_override: str):
    pts=[]
    if count<=0: return pts
    bb_min, bb_max = md.bb_min, md.bb_max
    bb_diag=(bb_max-bb_min).length
    attempts=0; max_attempts=max(1000, count*300)
    while len(pts)<count and attempts<max_attempts:
        attempts+=1
        rnd=Vector((random.uniform(bb_min.x,bb_max.x),
                    random.uniform(bb_min.y,bb_max.y),
                    random.uniform(bb_min.z,bb_max.z)))
        if md.bvh and point_inside_bvh(md.bvh, rnd, bb_diag):
            loc,normal,idx,dist=md.bvh.find_nearest(rnd)
            if idx is None:
                sampler = md.samplers[0] if md.samplers else MaterialSampler(None)
                rgb_lin = sampler.sample_linear_rgb(Vector((0.0,0.0)))
            else:
                ti=int(idx)
                tri=md.mesh.loop_triangles[ti]
                a=md.mesh.vertices[tri.vertices[0]].co
                b=md.mesh.vertices[tri.vertices[1]].co
                c=md.mesh.vertices[tri.vertices[2]].co
                u,v,w=barycentric_coords(loc,a,b,c)
                mi = md.tri_mat_index[ti] if ti < len(md.tri_mat_index) else 0
                sampler = md.samplers[mi] if md.samplers and 0<=mi<len(md.samplers) else MaterialSampler(None)
                uv = md._uv_bary_on_tri(ti, (u,v,w), uv_layer_override)
                rgb_lin = sampler.sample_linear_rgb(uv if uv else Vector((0.0,0.0)))
            pts.append((rnd.x,rnd.y,rnd.z, rgb_lin, sampler))
    remain = count - len(pts)
    if remain>0:
        pts.extend(sample_surface(md, remain, uv_layer_override))
    return pts

# -------------------- 导出（按色彩空间编码） --------------------
def write_points3D_file(path, points_lin_and_sampler, colorspace: str):
    """
    输出为标准 ASCII PLY 点云文件
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    outpath = os.path.splitext(path)[0] + ".ply"
    with open(outpath, 'w', encoding='utf-8') as f:
        n = len(points_lin_and_sampler)
        f.write("ply\n")
        f.write("format ascii 1.0\n")
        f.write(f"element vertex {n}\n")
        f.write("property float x\n")
        f.write("property float y\n")
        f.write("property float z\n")
        f.write("property uchar red\n")
        f.write("property uchar green\n")
        f.write("property uchar blue\n")
        f.write("end_header\n")
        for (x, y, z, rgb_lin, sampler) in points_lin_and_sampler:
            if colorspace == 'SRGB' and (sampler.mode == 'color' or sampler.is_color_tex):
                r, g, b = srgb_pack_255(rgb_lin)
            else:
                r, g, b = linear_pack_255(rgb_lin)
            f.write(f"{x:.6f} {y:.6f} {z:.6f} {r} {g} {b}\n")


def export_points_multi(points_pts, points_tris, points_vol, export_dir, colorspace):
    if points_pts:  write_points3D_file(os.path.join(export_dir,"points3D_points.txt"),  points_pts, colorspace)
    if points_tris: write_points3D_file(os.path.join(export_dir,"points3D_tris.txt"),   points_tris, colorspace)
    if points_vol:  write_points3D_file(os.path.join(export_dir,"points3D_volume.txt"), points_vol, colorspace)
    merged=[]; merged+=points_pts; merged+=points_tris; merged+=points_vol
    if merged:      write_points3D_file(os.path.join(export_dir,"points3D.txt"),        merged, colorspace)

def collect_meshes_from_collection(col):
    deps=bpy.context.evaluated_depsgraph_get()
    results=[]
    for obj in iter_objects_in_collection(col):
        if obj.type not in SUPPORTED_TYPES: continue
        try: o_eval=obj.evaluated_get(deps)
        except Exception as e:
            print(f"[PostShot3Mat4] eval skip: {obj.name_full} ({e})"); continue
        mesh=to_mesh_safe(o_eval,deps, preserve_all_data_layers=True)
        if not mesh: continue
        mesh.transform(o_eval.matrix_world)
        try: mesh.calc_loop_triangles()
        except Exception as e: print(f"[PostShot3Mat4] calc_loop_triangles failed: {obj.name_full} ({e})")
        md=MeshData(obj.name_full, mesh, o_eval); results.append(md)
    return results

# -------------------- 属性 & UI --------------------
class POSTSHOT3MAT4_Settings(bpy.types.PropertyGroup):
    collection: bpy.props.PointerProperty(
        name="Collection", type=bpy.types.Collection,
        description="选择要导出的集合（递归包含子集合）"
    )
    export_path: bpy.props.StringProperty(
        name="导出目录", default="//export_data", subtype='DIR_PATH',
        description="输出 points3D_*.txt 的文件夹"
    )
    count_points: bpy.props.IntProperty(
        name="点采样总数（按顶点数占比分配）", default=1000, min=0, soft_max=2_000_000
    )
    count_tris: bpy.props.IntProperty(
        name="面采样总数（按表面积占比分配）", default=1000, min=0, soft_max=2_000_000
    )
    count_volume: bpy.props.IntProperty(
        name="体积采样总数（按真实体积分配）", default=0, min=0, soft_max=2_000_000
    )
    rng_seed: bpy.props.IntProperty(
        name="随机种子", default=0, min=0, description="设为相同值可复现采样"
    )
    output_colorspace: bpy.props.EnumProperty(
        name="输出色彩空间",
        description="SRGB: 应用标准sRGB编码（推荐，用于大多数查看器）; LINEAR: 不做Gamma编码，直接导出线性",
        items=[('SRGB',"sRGB（推荐）","线性→sRGB编码后写出"),
               ('LINEAR',"Linear","不做Gamma编码，直接写线性")],
        default='SRGB'
    )
    # ---- 新增：UV 强制设置 ----
    uv_source: bpy.props.EnumProperty(
        name="UV 来源",
        description="强制指定一个 UV 图层来采样贴图，而不使用节点里的 Generated/Object/Mapping",
        items=[('ACTIVE',"使用活动UV","使用每个网格的活动UV图层"),
               ('NAMED',"强制指定名称","对所有网格强制使用同名 UV 图层（如 'UVMap'）")],
        default='ACTIVE'
    )
    uv_layer_name: bpy.props.StringProperty(
        name="UV 名称（当选择“强制指定名称”时生效）",
        default="UVMap",
        description="所有网格都将按该 UV 图层名采样；不存在时退回到活动UV"
    )
    vertex_uv_strategy: bpy.props.EnumProperty(
        name="顶点UV策略",
        description="在 UV 缝处如何确定顶点的 UV：最大面积面的 UV 更稳健；平均可平滑、随机可能产生跳变",
        items=[('MAX_AREA',"最大面积面","使用围绕该顶点的最大面积三角的 UV"),
               ('AVERAGE',"平均","平均所有相邻loop的UV"),
               ('RANDOM',"随机","随机选择一个相邻三角的UV（可能造成跳变）")],
        default='MAX_AREA'
    )

class POSTSHOT3MAT4_OT_export(bpy.types.Operator):
    bl_idname="postshot3mat4.export"
    bl_label="导出点云（材质取色/强制UV/正确色彩空间）"
    bl_description="集合转网格，点/面/体积分配：顶点/面积/真实体积；材质取色，强制使用所选 UV 图层进行贴图采样；按所选输出色彩空间编码写出"

    def execute(self, context):
        s=context.scene.postshot3mat4
        col=s.collection
        if col is None:
            self.report({'ERROR'}, "请选择有效集合。"); return {'CANCELLED'}
        random.seed(int(s.rng_seed))
        export_dir=bpy.path.abspath(s.export_path)
        os.makedirs(export_dir, exist_ok=True)

        md_list=collect_meshes_from_collection(col)
        if not md_list:
            self.report({'ERROR'}, "集合内没有可转换为网格的对象。"); return {'CANCELLED'}

        # 统一计算本次导出的 UV 覆盖名
        uv_override = None
        if s.uv_source == 'NAMED':
            uv_override = s.uv_layer_name.strip() or None  # 找不到则在各 mesh 上回退到活动UV

        vert_w=[md.n_verts for md in md_list]
        area_w=[md.surface_area_total for md in md_list]
        vol_w =[md.mesh_volume if md.mesh_volume>0.0 else md.bb_vol for md in md_list]

        alloc_pts=allocate_counts(vert_w, int(s.count_points))
        alloc_tri=allocate_counts(area_w, int(s.count_tris))
        alloc_vol=allocate_counts(vol_w, int(s.count_volume))

        out_pts=[]; out_tri=[]; out_vol=[]
        try:
            for md, np, nt, nv in zip(md_list, alloc_pts, alloc_tri, alloc_vol):
                if np>0: out_pts.extend(sample_vertices(md, np, uv_override, s.vertex_uv_strategy))
                if nt>0: out_tri.extend(sample_surface(md, nt, uv_override))
                if nv>0: out_vol.extend(sample_volume(md, nv, uv_override))
            export_points_multi(out_pts, out_tri, out_vol, export_dir, s.output_colorspace)
        except Exception as e:
            self.report({'ERROR'}, f"导出失败: {e}"); return {'CANCELLED'}
        finally:
            for md in md_list:
                try: md.o_eval.to_mesh_clear()
                except: pass

        self.report({'INFO'}, f"完成：Points {len(out_pts)} / Tris {len(out_tri)} / Volume {len(out_vol)} | UV={('Active' if s.uv_source=='ACTIVE' else s.uv_layer_name)} | 输出色彩空间: {s.output_colorspace}")
        return {'FINISHED'}

class POSTSHOT3MAT4_PT_panel(bpy.types.Panel):
    bl_label="PostShot3Mat4"
    bl_idname="POSTSHOT3MAT4_PT_panel"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='PostShot3Mat4'
    def draw(self, context):
        layout=self.layout
        layout.use_property_split=True; layout.use_property_decorate=False
        s=context.scene.postshot3mat4
        b0=layout.box(); b0.label(text="基础")
        b0.prop(s,"collection"); b0.prop(s,"export_path"); b0.prop(s,"rng_seed")
        b1=layout.box(); b1.label(text="采样数量（按占比分配到各物体）")
        b1.prop(s,"count_points"); b1.prop(s,"count_tris"); b1.prop(s,"count_volume")
        b2=layout.box(); b2.label(text="UV 设置（强制按选定UV采样贴图）")
        b2.prop(s,"uv_source", expand=True)
        if s.uv_source=='NAMED':
            b2.prop(s,"uv_layer_name")
        b2.prop(s,"vertex_uv_strategy", expand=True)
        b3=layout.box(); b3.label(text="颜色编码")
        b3.prop(s,"output_colorspace", expand=True)
        layout.operator("postshot3mat4.export", icon='POINTCLOUD_DATA')

classes=(POSTSHOT3MAT4_Settings, POSTSHOT3MAT4_OT_export, POSTSHOT3MAT4_PT_panel)

def register():
    for c in classes: bpy.utils.register_class(c)
    bpy.types.Scene.postshot3mat4 = bpy.props.PointerProperty(type=POSTSHOT3MAT4_Settings)

def unregister():
    if hasattr(bpy.types.Scene,"postshot3mat4"):
        try: del bpy.types.Scene.postshot3mat4
        except: pass
    for c in reversed(classes):
        try: bpy.utils.unregister_class(c)
        except: pass

if __name__ == "__main__":
    register()
