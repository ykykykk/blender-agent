bl_info = {
    "name": "PostShot Export Suite",
    "author": "YourName",
    "version": (1, 2, 1),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > PostShot",
    "description": "Collection-based export: camera generation, PNG render, COLMAP text, and robust point cloud export (mesh surface/volume + lines + hair + particles) with safe to_mesh.",
    "category": "3D View",
}

import bpy
import os
import math
import random
from math import pi, sin, cos, acos
from mathutils import Vector, Quaternion, Euler
from mathutils.bvhtree import BVHTree

# ========= 常量 =========
POSTSHOT_CAM_COLLECTION = "PostShot_Cameras"
POSTSHOT_CAM_TAG = "PostShotTag"

# ========= 背景改黑/恢复 =========
def set_background_to_black():
    world = bpy.context.scene.world
    if not world or not world.node_tree:
        return None
    nt = world.node_tree
    bg = None
    for node in nt.nodes:
        if node.type == 'BACKGROUND':
            bg = node
            break
    if bg:
        original_color = bg.inputs[0].default_value[:]
        bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
        return original_color
    return None

def restore_background_color(original_color):
    if original_color is None:
        return
    world = bpy.context.scene.world
    if not world or not world.node_tree:
        return
    nt = world.node_tree
    for node in nt.nodes:
        if node.type == 'BACKGROUND':
            node.inputs[0].default_value = original_color
            break

# ========= 集合递归 =========
def iter_objects_in_collection(col):
    if not col:
        return
    for obj in col.objects:
        yield obj
    for child in col.children:
        yield from iter_objects_in_collection(child)

def supported_for_bounds(obj):
    # 用于计算集合包围盒：尽量广（Mesh/Curve/Curves/PointCloud）；其它类型忽略
    return obj.type in {'MESH', 'CURVE', 'CURVES', 'POINTCLOUD'}

# ========= 变换存取/应用（Mesh 专用） =========
def store_transforms(obj):
    return {
        'location': obj.location.copy(),
        'rotation_euler': obj.rotation_euler.copy(),
        'scale': obj.scale.copy()
    }

def apply_transforms(obj):
    # 使用 operator（会烘焙到数据，非可逆），与之前一致
    if obj.type != 'MESH':
        return
    bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.object.mode_set(mode='OBJECT')
    except:
        pass
    try:
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    except Exception as e:
        # 若上下文限制导致失败，则忽略（导出不强依赖）
        print(f"[PostShot] transform_apply failed on {obj.name_full}: {e}")

def restore_transforms(obj, transforms):
    obj.location = transforms['location']
    obj.rotation_euler = transforms['rotation_euler']
    obj.scale = transforms['scale']

# ========= 分辨率/内参 =========
def effective_resolution(settings):
    w = max(1, int(settings.render_width))
    h = max(1, int(settings.render_height))
    p = max(1, int(settings.render_percentage))
    w_eff = max(1, int(round(w * (p / 100.0))))
    h_eff = max(1, int(round(h * (p / 100.0))))
    return w_eff, h_eff

def get_camera_intrinsics_for_settings(cam, settings):
    width, height = effective_resolution(settings)
    focal_length = cam.data.lens
    sensor_width = cam.data.sensor_width
    fx = focal_length * width / sensor_width
    fy = fx
    cx = width / 2.0
    cy = height / 2.0
    return width, height, fx, fy, cx, cy

# ========= 位姿换算（COLMAP） =========
def convert_coordinates(cam):
    rotation_mode_bk = cam.rotation_mode
    cam.rotation_mode = "QUATERNION"
    cam_rot_orig = Quaternion(cam.rotation_quaternion)
    cam_rot = Quaternion((cam_rot_orig.x, cam_rot_orig.w, cam_rot_orig.z, -cam_rot_orig.y))
    T = Vector(cam.location)
    T1 = -(cam_rot.to_matrix() @ T)
    tx, ty, tz = T1[0], T1[1], T1[2]
    cam.rotation_mode = rotation_mode_bk
    return tx, ty, tz

def convert_rotation(rotation):
    if isinstance(rotation, Euler):
        rotation = rotation.to_quaternion()
    quat = rotation
    return [quat.x, quat.w, quat.z, -quat.y]

# ========= 相机集合 =========
def ensure_camera_collection():
    col = bpy.data.collections.get(POSTSHOT_CAM_COLLECTION)
    if not col:
        col = bpy.data.collections.new(POSTSHOT_CAM_COLLECTION)
        bpy.context.scene.collection.children.link(col)
    return col

def clear_postshot_cameras():
    col = bpy.data.collections.get(POSTSHOT_CAM_COLLECTION)
    if not col:
        return
    to_remove = [o for o in col.objects if o.type == 'CAMERA' and o.get(POSTSHOT_CAM_TAG)]
    for cam in to_remove:
        bpy.data.objects.remove(cam, do_unlink=True)

def list_postshot_cameras_sorted():
    col = bpy.data.collections.get(POSTSHOT_CAM_COLLECTION)
    if not col:
        return []
    cams = [o for o in col.objects if o.type == 'CAMERA' and o.get(POSTSHOT_CAM_TAG)]
    cams.sort(key=lambda c: int(c.get("postshot_index", 0)))
    return cams

# ========= 安全 to_mesh =========
def to_mesh_safe(o_eval, deps, preserve_all_data_layers=False):
    """统一安全包装，失败返回 None，不抛异常。"""
    try:
        mesh = o_eval.to_mesh(preserve_all_data_layers=preserve_all_data_layers, depsgraph=deps)
        return mesh
    except RuntimeError as e:
        # 典型：Object does not have geometry data
        print(f"[PostShot] to_mesh skipped (no geometry): {o_eval.name} ({e})")
        return None
    except Exception as e:
        print(f"[PostShot] to_mesh skipped (unexpected): {o_eval.name} ({e})")
        return None

# ========= 集合包围盒 =========
def compute_collection_bounds_and_center(collection):
    deps = bpy.context.evaluated_depsgraph_get()
    mins = Vector((float('inf'),)*3)
    maxs = Vector((float('-inf'),)*3)
    any_hit = False

    for obj in iter_objects_in_collection(collection):
        if not supported_for_bounds(obj):
            continue
        try:
            o_eval = obj.evaluated_get(deps)
        except Exception as e:
            print(f"[PostShot] eval skip: {obj.name_full} ({e})")
            continue

        # 优先用 bound_box；如不可用再尝试 to_mesh
        bb = getattr(o_eval, "bound_box", None)
        if bb:
            try:
                for c in bb:
                    wp = o_eval.matrix_world @ Vector(c)
                    mins.x = min(mins.x, wp.x); mins.y = min(mins.y, wp.y); mins.z = min(mins.z, wp.z)
                    maxs.x = max(maxs.x, wp.x); maxs.y = max(maxs.y, wp.y); maxs.z = max(maxs.z, wp.z)
                any_hit = True
                continue
            except Exception:
                pass

        mesh = to_mesh_safe(o_eval, deps, preserve_all_data_layers=False)
        if mesh:
            mesh.transform(o_eval.matrix_world)
            try:
                for v in mesh.vertices:
                    mins.x = min(mins.x, v.co.x); mins.y = min(mins.y, v.co.y); mins.z = min(mins.z, v.co.z)
                    maxs.x = max(maxs.x, v.co.x); maxs.y = max(maxs.y, v.co.y); maxs.z = max(maxs.z, v.co.z)
                any_hit = True
            finally:
                o_eval.to_mesh_clear()

    if not any_hit:
        center = Vector((0.0, 0.0, 0.0))
        diag = 2.0
        mins = center - Vector((1,1,1))
        maxs = center + Vector((1,1,1))
    else:
        center = (mins + maxs) * 0.5
        diag = (maxs - mins).length

    return mins, maxs, center, diag

def compute_auto_distance_from_diag(diag, fov_deg, safety_margin, aspect_ratio):
    if aspect_ratio > 1.0:
        fov_rad = 2 * math.atan(math.tan(math.radians(fov_deg) / 2.0) * aspect_ratio)
    else:
        fov_rad = math.radians(fov_deg)
    distance = (diag / 2.0) / max(1e-9, math.tan(fov_rad / 2.0)) * safety_margin
    return distance, fov_rad

# ========= Step1：基于集合生成相机 =========
def create_cameras_on_sphere_for_collection(collection, num_cams, fov_deg, safety_margin,
                                            distance_override, settings):
    if collection is None:
        raise ValueError("请选择有效的集合。")

    width_eff, height_eff = effective_resolution(settings)
    aspect_ratio = width_eff / height_eff if height_eff > 0 else 1.0

    bb_min, bb_max, centroid, diag = compute_collection_bounds_and_center(collection)

    if distance_override is None:
        distance, fov_radians = compute_auto_distance_from_diag(diag, fov_deg, safety_margin, aspect_ratio)
    else:
        if aspect_ratio > 1.0:
            fov_radians = 2 * math.atan(math.tan(math.radians(fov_deg) / 2.0) * aspect_ratio)
        else:
            fov_radians = math.radians(fov_deg)
        distance = max(0.0001, float(distance_override))

    golden_angle = pi * (3.0 - math.sqrt(5.0))
    cams = []
    col = ensure_camera_collection()
    clear_postshot_cameras()

    for i in range(num_cams):
        theta = golden_angle * i
        phi = acos(1.0 - 2.0 * (i + 0.5) / num_cams)

        x = centroid.x + distance * sin(phi) * cos(theta)
        y = centroid.y + distance * sin(phi) * sin(theta)
        z = centroid.z + distance * cos(phi)

        bpy.ops.object.camera_add(location=(x, y, z))
        cam = bpy.context.object
        cam.name = f"PostShotCam_{i+1:05d}"
        cam.data.angle = fov_radians
        cam.rotation_mode = 'XYZ'

        direction = centroid - Vector((x, y, z))
        if settings.legacy_roll:
            rot_quat = direction.to_track_quat('Z', 'Y')
            eul = rot_quat.to_euler()
            eul.rotate_axis("X", math.pi)
        else:
            rot_quat = direction.to_track_quat('-Z', 'Y')
            eul = rot_quat.to_euler()

        cam.rotation_euler = eul

        cam[POSTSHOT_CAM_TAG] = True
        cam["postshot_index"] = i + 1

        if cam.name not in col.objects:
            col.objects.link(cam)
        for c in list(cam.users_collection):
            if c != col:
                c.objects.unlink(cam)

        cams.append(cam)

    return cams

# ========= Step2：渲染 PNG =========
def render_png_sequence(settings):
    export_dir = bpy.path.abspath(settings.export_path)
    os.makedirs(export_dir, exist_ok=True)

    cams = list_postshot_cameras_sorted()
    if not cams:
        raise ValueError("未找到生成的 PostShot 相机，请先执行 Step1。")

    scene = bpy.context.scene
    w_eff, h_eff = effective_resolution(settings)

    w0, h0, p0 = scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage
    scene.render.resolution_x = w_eff
    scene.render.resolution_y = h_eff
    scene.render.resolution_percentage = 100

    original_bg = None
    try:
        if settings.black_background:
            original_bg = set_background_to_black()

        for i, cam in enumerate(cams, start=1):
            scene.camera = cam
            scene.render.filepath = os.path.join(export_dir, f"frame_{i:05d}.png")
            bpy.ops.render.render(write_still=True)

    finally:
        scene.render.resolution_x = w0
        scene.render.resolution_y = h0
        scene.render.resolution_percentage = p0
        restore_background_color(original_bg)

# ========= Step3：导出 COLMAP 文本 =========
def export_colmap_texts(settings):
    export_dir = bpy.path.abspath(settings.export_path)
    os.makedirs(export_dir, exist_ok=True)

    cams = list_postshot_cameras_sorted()
    if not cams:
        raise ValueError("未找到生成的 PostShot 相机，请先执行 Step1。")

    cameras_txt = os.path.join(export_dir, "cameras.txt")
    images_txt = os.path.join(export_dir, "images.txt")

    with open(cameras_txt, 'w', encoding='utf-8') as f:
        f.write("# Camera list with one line of data per camera:\n")
        f.write("#   CAMERA_ID, MODEL, WIDTH, HEIGHT, PARAMS[]\n")
        f.write(f"# Number of cameras: {len(cams)}\n")
        for i, cam in enumerate(cams):
            width, height, fx, fy, cx, cy = get_camera_intrinsics_for_settings(cam, settings)
            f.write(f"{i} OPENCV {width} {height} {fx} {fy} {cx} {cy} 0 0 0 0\n")

    with open(images_txt, 'w', encoding='utf-8') as f:
        f.write("# Image list with two lines of data per image:\n")
        f.write("# IMAGE_ID, QVEC (w, x, y, z), TVEC (x, y, z), CAMERA_ID, NAME\n")
        f.write("# POINTS2D[] as (x, y, POINT3D_ID)\n")
        for i, cam in enumerate(cams, start=1):
            loc, rot, sca = cam.matrix_world.decompose()
            qvec = convert_rotation(rot)
            tx, ty, tz = convert_coordinates(cam)
            img_name = f"frame_{i:05d}.png"
            f.write(f"{i} {qvec[0]} {qvec[1]} {qvec[2]} {qvec[3]} {tx} {ty} {tz} 0 {img_name}\n")
            f.write("\n")

# ========= 颜色/属性（Mesh） =========
def pick_active_color_attribute(mesh):
    ca = mesh.color_attributes
    if not ca:
        return None
    name = ca.active_color
    if name and name in ca:
        return ca[name]
    for attr in ca:
        if attr.domain in {'CORNER', 'POINT'} and attr.data_type in {'BYTE_COLOR', 'FLOAT_COLOR'}:
            return attr
    return None

def fetch_color_from_tri(mesh, tri, bary, attr):
    if attr is None:
        return (random.randint(0,255), random.randint(0,255), random.randint(0,255))
    u, v, w = bary
    if attr.domain == 'CORNER':
        loops = tri.loops
        c0 = attr.data[loops[0]].color
        c1 = attr.data[loops[1]].color
        c2 = attr.data[loops[2]].color
    else:
        v_idx = tri.vertices
        c0 = attr.data[v_idx[0]].color
        c1 = attr.data[v_idx[1]].color
        c2 = attr.data[v_idx[2]].color
    rgb = (
        c0[0]*u + c1[0]*v + c2[0]*w,
        c0[1]*u + c1[1]*v + c2[1]*w,
        c0[2]*u + c1[2]*v + c2[2]*w,
    )
    return (
        int(max(0, min(255, round(rgb[0]*255)))),
        int(max(0, min(255, round(rgb[1]*255)))),
        int(max(0, min(255, round(rgb[2]*255))))
    )

def barycentric_coords(p, a, b, c):
    v0 = b - a
    v1 = c - a
    v2 = p - a
    d00 = v0.dot(v0)
    d01 = v0.dot(v1)
    d11 = v1.dot(v1)
    d20 = v2.dot(v0)
    d21 = v2.dot(v1)
    denom = d00 * d11 - d01 * d01
    if abs(denom) < 1e-20:
        return (1.0/3, 1.0/3, 1.0/3)
    v = (d11 * d20 - d01 * d21) / denom
    w = (d00 * d21 - d01 * d20) / denom
    u = 1.0 - v - w
    return (u, v, w)

# ========= Mesh（三角聚合） =========
class MeshTriRecord:
    __slots__ = ("mesh", "tri_index", "attr")
    def __init__(self, mesh, tri_index, attr):
        self.mesh = mesh
        self.tri_index = tri_index
        self.attr = attr

def collect_mesh_triangles_from_collection(collection, use_vcol=True):
    deps = bpy.context.evaluated_depsgraph_get()
    tri_records = []
    areas = []
    acc = 0.0
    cleanup = []
    bb_min = Vector((float('inf'),)*3)
    bb_max = Vector((float('-inf'),)*3)

    for obj in iter_objects_in_collection(collection):
        if obj.type != 'MESH':
            continue
        try:
            o_eval = obj.evaluated_get(deps)
        except Exception as e:
            print(f"[PostShot] eval skip(mesh): {obj.name_full} ({e})")
            continue

        mesh = to_mesh_safe(o_eval, deps, preserve_all_data_layers=True)
        if mesh is None:
            continue

        mesh.transform(o_eval.matrix_world)
        try:
            mesh.calc_loop_triangles()
            attr = pick_active_color_attribute(mesh) if use_vcol else None

            for c in mesh.vertices:
                bb_min.x = min(bb_min.x, c.co.x); bb_min.y = min(bb_min.y, c.co.y); bb_min.z = min(bb_min.z, c.co.z)
                bb_max.x = max(bb_max.x, c.co.x); bb_max.y = max(bb_max.y, c.co.y); bb_max.z = max(bb_max.z, c.co.z)

            tris = mesh.loop_triangles
            for idx, tri in enumerate(tris):
                v0 = mesh.vertices[tri.vertices[0]].co
                v1 = mesh.vertices[tri.vertices[1]].co
                v2 = mesh.vertices[tri.vertices[2]].co
                area = (v1 - v0).cross(v2 - v0).length / 2.0
                if area <= 0:
                    continue
                acc += area
                areas.append(acc)
                tri_records.append(MeshTriRecord(mesh, idx, attr))
        except Exception as e:
            print(f"[PostShot] mesh tri collect failed on {obj.name_full}: {e}")

        cleanup.append((o_eval, mesh))

    if acc == 0.0:
        bb_min = Vector((-1,-1,-1))
        bb_max = Vector(( 1, 1, 1))
    return tri_records, areas, cleanup, bb_min, bb_max

def build_global_bvh_from_tri_records(tri_records):
    verts_all = []
    faces_all = []
    face_map = []
    vert_offset = 0
    for rec in tri_records:
        mesh = rec.mesh
        tri = mesh.loop_triangles[rec.tri_index]
        v = [mesh.vertices[i].co.copy() for i in tri.vertices]
        verts_all.extend(v)
        faces_all.append((vert_offset, vert_offset+1, vert_offset+2))
        face_map.append((mesh, rec.tri_index, rec.attr))
        vert_offset += 3
    if not faces_all:
        return None, None
    tree = BVHTree.FromPolygons(verts_all, faces_all)
    return tree, face_map

def point_inside_bvh(tree, p, bb_diag):
    dirx = Vector((1.0, 0.0, 0.0))
    origin = p.copy()
    max_dist = max(1e-6, bb_diag * 2.0)
    eps = max(1e-9, bb_diag * 1e-7)
    hits = 0
    for _ in range(4096):
        loc, normal, index, dist = tree.ray_cast(origin, dirx, max_dist)
        if loc is None:
            break
        hits += 1
        origin = loc + dirx * eps
    return (hits % 2) == 1

# ========= Line（网格边 + 曲线） =========
class Segment:
    __slots__ = ("a","b")
    def __init__(self, a:Vector, b:Vector):
        self.a = a; self.b = b

def collect_line_segments_from_collection(collection):
    deps = bpy.context.evaluated_depsgraph_get()
    segs = []
    lens = []
    acc = 0.0
    cleanup = []

    def add_edges_from_mesh(mesh):
        nonlocal acc
        try:
            for e in mesh.edges:
                v0 = mesh.vertices[e.vertices[0]].co
                v1 = mesh.vertices[e.vertices[1]].co
                L = (v1 - v0).length
                if L <= 0:
                    continue
                segs.append(Segment(v0.copy(), v1.copy()))
                acc += L
                lens.append(acc)
        except Exception as e:
            print(f"[PostShot] add_edges failed: {e}")

    for obj in iter_objects_in_collection(collection):
        try:
            o_eval = obj.evaluated_get(deps)
        except Exception as e:
            print(f"[PostShot] eval skip(line): {obj.name_full} ({e})")
            continue

        if obj.type == 'MESH':
            mesh = to_mesh_safe(o_eval, deps, preserve_all_data_layers=False)
            if mesh is None:
                continue
            mesh.transform(o_eval.matrix_world)
            add_edges_from_mesh(mesh)
            cleanup.append((o_eval, mesh))
        elif obj.type in {'CURVE', 'CURVES'}:
            mesh = to_mesh_safe(o_eval, deps, preserve_all_data_layers=False)
            if mesh is None:
                continue
            mesh.transform(o_eval.matrix_world)
            add_edges_from_mesh(mesh)
            cleanup.append((o_eval, mesh))
        else:
            continue

    return segs, lens, cleanup

# ========= Hair（CURVES 专用） =========
def collect_hair_segments_from_collection(collection):
    deps = bpy.context.evaluated_depsgraph_get()
    segs = []
    lens = []
    acc = 0.0
    cleanup = []

    def add_edges_from_mesh(mesh):
        nonlocal acc
        for e in mesh.edges:
            v0 = mesh.vertices[e.vertices[0]].co
            v1 = mesh.vertices[e.vertices[1]].co
            L = (v1 - v0).length
            if L <= 0:
                continue
            segs.append(Segment(v0.copy(), v1.copy()))
            acc += L
            lens.append(acc)

    for obj in iter_objects_in_collection(collection):
        if obj.type != 'CURVES':
            continue
        try:
            o_eval = obj.evaluated_get(deps)
        except Exception as e:
            print(f"[PostShot] eval skip(hair): {obj.name_full} ({e})")
            continue

        mesh = to_mesh_safe(o_eval, deps, preserve_all_data_layers=False)
        if mesh is None:
            continue
        mesh.transform(o_eval.matrix_world)
        add_edges_from_mesh(mesh)
        cleanup.append((o_eval, mesh))

    return segs, lens, cleanup

# ========= Particles（Emitter） =========
def collect_particle_positions_from_collection(collection):
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for obj in iter_objects_in_collection(collection):
        if not getattr(obj, "particle_systems", None):
            continue
        try:
            o_eval = obj.evaluated_get(deps)
        except Exception as e:
            print(f"[PostShot] eval skip(particles): {obj.name_full} ({e})")
            continue
        mw = o_eval.matrix_world
        for psys in getattr(o_eval, "particle_systems", []):
            try:
                if psys.settings and psys.settings.type == 'EMITTER':
                    for p in psys.particles:
                        co = mw @ p.location
                        pts.append((co.x, co.y, co.z))
            except Exception as e:
                print(f"[PostShot] particles read fail on {obj.name_full}: {e}")
                pass
    return pts

# ========= 采样 =========
def sample_surface_from_tri_records(tri_records, areas_cumsum, count):
    points = []
    if not tri_records or not areas_cumsum or areas_cumsum[-1] <= 0:
        return points
    import bisect
    for _ in range(count):
        r = random.random() * areas_cumsum[-1]
        idx = bisect.bisect_left(areas_cumsum, r)
        idx = min(idx, len(tri_records)-1)
        rec = tri_records[idx]
        mesh = rec.mesh
        tri = mesh.loop_triangles[rec.tri_index]

        r1 = random.random()
        r2 = random.random()
        su = 1.0 - math.sqrt(r1)
        sv = math.sqrt(r1) * (1.0 - r2)
        sw = math.sqrt(r1) * r2
        u,v,w = su,sv,sw

        v0 = mesh.vertices[tri.vertices[0]].co
        v1 = mesh.vertices[tri.vertices[1]].co
        v2 = mesh.vertices[tri.vertices[2]].co
        p = v0 * u + v1 * v + v2 * w

        r_col, g_col, b_col = fetch_color_from_tri(mesh, tri, (u,v,w), rec.attr)
        points.append((p.x, p.y, p.z, r_col, g_col, b_col))
    return points

def build_global_bvh_from_tri_records(tri_records):
    verts_all = []
    faces_all = []
    face_map = []
    vo = 0
    for rec in tri_records:
        mesh = rec.mesh
        tri = mesh.loop_triangles[rec.tri_index]
        v = [mesh.vertices[i].co.copy() for i in tri.vertices]
        verts_all.extend(v)
        faces_all.append((vo, vo+1, vo+2))
        face_map.append((mesh, rec.tri_index, rec.attr))
        vo += 3
    if not faces_all:
        return None, None
    tree = BVHTree.FromPolygons(verts_all, faces_all)
    return tree, face_map

def sample_volume_with_bvh(tri_records, bb_min, bb_max, count):
    points = []
    if not tri_records:
        return points
    tree, face_map = build_global_bvh_from_tri_records(tri_records)
    if tree is None:
        return points
    bb_diag = (bb_max - bb_min).length
    attempts = 0
    max_attempts = max(2000, count * 300)

    while len(points) < count and attempts < max_attempts:
        attempts += 1
        rnd = Vector((
            random.uniform(bb_min.x, bb_max.x),
            random.uniform(bb_min.y, bb_max.y),
            random.uniform(bb_min.z, bb_max.z),
        ))
        if not point_inside_bvh(tree, rnd, bb_diag):
            continue

        nearest = tree.find_nearest(rnd)
        # nearest = (hit_loc:Vector, hit_normal:Vector, face_index:int, dist:float)
        if not nearest or nearest[2] is None:
            r_col = random.randint(0,255); g_col = random.randint(0,255); b_col = random.randint(0,255)
        else:
            face_idx = nearest[2]   # ✅ 正确索引
            hit_loc  = nearest[0]
            mesh, tri_index, attr = face_map[face_idx]
            tri = mesh.loop_triangles[tri_index]
            a = mesh.vertices[tri.vertices[0]].co
            b = mesh.vertices[tri.vertices[1]].co
            c = mesh.vertices[tri.vertices[2]].co
            u, v, w = barycentric_coords(hit_loc, a, b, c)
            r_col, g_col, b_col = fetch_color_from_tri(mesh, tri, (u, v, w), attr)

        points.append((rnd.x, rnd.y, rnd.z, r_col, g_col, b_col))
    return points

def sample_points_on_segments(segments, lens_cumsum, count):
    pts = []
    if not segments or not lens_cumsum or lens_cumsum[-1] <= 0:
        return pts
    import bisect
    for _ in range(count):
        r = random.random() * lens_cumsum[-1]
        idx = bisect.bisect_left(lens_cumsum, r)
        idx = min(idx, len(segments)-1)
        seg = segments[idx]
        t = random.random()
        p = seg.a * (1.0 - t) + seg.b * t
        pts.append((p.x, p.y, p.z, random.randint(0,255), random.randint(0,255), random.randint(0,255)))
    return pts

def colorize_particles(positions):
    pts = []
    for x,y,z in positions:
        pts.append((x,y,z, random.randint(0,255), random.randint(0,255), random.randint(0,255)))
    return pts

# ========= 写出 =========
def write_points3D_file(path, points):
    with open(path, 'w', encoding='utf-8') as f:
        f.write("# 3D point list with one line of data per point:\n")
        f.write("# POINT3D_ID, X, Y, Z, R, G, B, ERROR, TRACK[] as (IMAGE_ID, POINT2D_IDX)\n")
        for idx, (x, y, z, r, g, b) in enumerate(points):
            error = 1.0
            f.write(f"{idx} {x} {y} {z} {r} {g} {b} {error}\n")

def export_points_multi(surface_pts, volume_pts, line_pts, hair_pts, particle_pts, export_dir):
    os.makedirs(export_dir, exist_ok=True)
    if surface_pts:
        write_points3D_file(os.path.join(export_dir, "points3D_surface.txt"), surface_pts)
    if volume_pts:
        write_points3D_file(os.path.join(export_dir, "points3D_volume.txt"), volume_pts)
    if line_pts:
        write_points3D_file(os.path.join(export_dir, "points3D_lines.txt"), line_pts)
    if hair_pts:
        write_points3D_file(os.path.join(export_dir, "points3D_hair.txt"), hair_pts)
    if particle_pts:
        write_points3D_file(os.path.join(export_dir, "points3D_particles.txt"), particle_pts)
    merged = []
    merged.extend(surface_pts)
    merged.extend(volume_pts)
    merged.extend(line_pts)
    merged.extend(hair_pts)
    merged.extend(particle_pts)
    if merged:
        write_points3D_file(os.path.join(export_dir, "points3D.txt"), merged)

# ========= 属性 =========
class POSTSHOT_ExportSettings(bpy.types.PropertyGroup):
    collection_to_export: bpy.props.PointerProperty(
        name="Collection to Export",
        type=bpy.types.Collection,
        description="选择要导出的集合（递归包含子集合）"
    )
    export_path: bpy.props.StringProperty(
        name="Export Path",
        default="//export_data",
        subtype='DIR_PATH',
        description="导出目录"
    )

    # Step1
    num_cameras: bpy.props.IntProperty(name="Cameras", default=10, min=1, max=20000)
    fov_degrees: bpy.props.FloatProperty(name="FOV (deg)", default=60.0, min=1.0, max=179.0)
    safety_margin: bpy.props.FloatProperty(name="Safety", default=2.0, min=0.1, max=10.0)
    distance_mode: bpy.props.EnumProperty(
        name="Distance",
        items=[('AUTO', "Auto", "集合包围盒+FOV自动"), ('MANUAL', "Manual", "手动距离")],
        default='AUTO'
    )
    manual_distance: bpy.props.FloatProperty(name="Manual Distance", default=5.0, min=0.0001)
    preview_index: bpy.props.IntProperty(name="Preview Index", default=1, min=1)
    legacy_roll: bpy.props.BoolProperty(
        name="Legacy 180° Roll",
        default=False,
        description="旧姿态：to_track_quat('Z','Y') 后绕 X 轴旋转 π（画面上方会朝下）"
    )

    # Step2
    render_width: bpy.props.IntProperty(name="Width", default=512, min=1)
    render_height: bpy.props.IntProperty(name="Height", default=512, min=1)
    render_percentage: bpy.props.IntProperty(name="Percentage", default=100, min=1, max=200)
    black_background: bpy.props.BoolProperty(name="Black Background", default=False)

    # Step4 – 各类型数量
    points_count_surface: bpy.props.IntProperty(name="Surface (Mesh)", default=1000, min=0, soft_max=2_000_000)
    points_count_volume: bpy.props.IntProperty(name="Volume (Mesh)", default=0, min=0, soft_max=2_000_000)
    color_mode: bpy.props.EnumProperty(
        name="Color for Mesh",
        items=[
            ('AUTO_VCOL', "Vertex Color (if any)", "存在顶点色则使用，否则随机"),
            ('RANDOM', "Random", "全部随机色")
        ],
        default='AUTO_VCOL'
    )
    apply_transforms_step4: bpy.props.BoolProperty(
        name="Apply Transforms (Meshes)",
        default=False,
        description="导出前临时 Apply（位置/旋转/缩放），结束后恢复（仅 Mesh 有效）"
    )
    points_count_lines: bpy.props.IntProperty(name="Lines (Edges/Curves)", default=0, min=0, soft_max=2_000_000)
    points_count_hair: bpy.props.IntProperty(name="Hair (Curves)", default=0, min=0, soft_max=2_000_000)
    points_count_particles: bpy.props.IntProperty(
        name="Particles (Emitter max)",
        default=0, min=0, soft_max=10_000_000,
        description="如大于真实粒子数，则按真实粒子数输出"
    )

# ========= Operators =========
class POSTSHOT_OT_generate_cameras(bpy.types.Operator):
    bl_idname = "postshot.generate_cameras"
    bl_label = "Generate Cameras (Step 1)"
    bl_description = "黄金角分布相机（基于集合的整体包围盒）"
    def execute(self, context):
        s = context.scene.postshot_settings
        col = s.collection_to_export
        try:
            distance_override = None if s.distance_mode == 'AUTO' else s.manual_distance
            cams = create_cameras_on_sphere_for_collection(col, s.num_cameras, s.fov_degrees, s.safety_margin, distance_override, s)
            if cams:
                context.scene.camera = cams[0]
                s.preview_index = 1
        except Exception as e:
            self.report({'ERROR'}, f"生成失败: {e}")
            return {'CANCELLED'}
        self.report({'INFO'}, f"生成 {len(cams)} 台相机")
        return {'FINISHED'}

class POSTSHOT_OT_preview_apply(bpy.types.Operator):
    bl_idname = "postshot.preview_apply"
    bl_label = "Apply Preview"
    def execute(self, context):
        s = context.scene.postshot_settings
        cams = list_postshot_cameras_sorted()
        if not cams:
            self.report({'WARNING'}, "没有可预览的 PostShot 相机。")
            return {'CANCELLED'}
        idx = max(1, min(s.preview_index, len(cams))) - 1
        context.scene.camera = cams[idx]
        self.report({'INFO'}, f"切换到相机 #{idx+1}")
        return {'FINISHED'}

class POSTSHOT_OT_preview_prev(bpy.types.Operator):
    bl_idname = "postshot.preview_prev"
    bl_label = "Previous"
    def execute(self, context):
        s = context.scene.postshot_settings
        cams = list_postshot_cameras_sorted()
        if not cams:
            self.report({'WARNING'}, "没有可预览的 PostShot 相机。")
            return {'CANCELLED'}
        s.preview_index = ((s.preview_index - 2) % len(cams)) + 1
        context.scene.camera = cams[s.preview_index - 1]
        self.report({'INFO'}, f"切换到相机 #{s.preview_index}")
        return {'FINISHED'}

class POSTSHOT_OT_preview_next(bpy.types.Operator):
    bl_idname = "postshot.preview_next"
    bl_label = "Next"
    def execute(self, context):
        s = context.scene.postshot_settings
        cams = list_postshot_cameras_sorted()
        if not cams:
            self.report({'WARNING'}, "没有可预览的 PostShot 相机。")
            return {'CANCELLED'}
        s.preview_index = (s.preview_index % len(cams)) + 1
        context.scene.camera = cams[s.preview_index - 1]
        self.report({'INFO'}, f"切换到相机 #{s.preview_index}")
        return {'FINISHED'}

class POSTSHOT_OT_render_png(bpy.types.Operator):
    bl_idname = "postshot.render_png"
    bl_label = "Render PNGs (Step 2)"
    def execute(self, context):
        s = context.scene.postshot_settings
        try:
            render_png_sequence(s)
        except Exception as e:
            self.report({'ERROR'}, f"渲染失败: {e}")
            return {'CANCELLED'}
        self.report({'INFO'}, "PNG 渲染完成")
        return {'FINISHED'}

class POSTSHOT_OT_export_colmap(bpy.types.Operator):
    bl_idname = "postshot.export_colmap"
    bl_label = "Export COLMAP Texts (Step 3)"
    def execute(self, context):
        s = context.scene.postshot_settings
        try:
            export_colmap_texts(s)
        except Exception as e:
            self.report({'ERROR'}, f"导出失败: {e}")
            return {'CANCELLED'}
        self.report({'INFO'}, "COLMAP 文本导出完成")
        return {'FINISHED'}

class POSTSHOT_OT_export_points(bpy.types.Operator):
    bl_idname = "postshot.export_points"
    bl_label = "Export Points (Step 4)"
    bl_description = "集合内统一导出点云：Mesh(表面/体积) + Lines(边/曲线) + Hair(CURVES) + Particles(Emitter)"
    def execute(self, context):
        s = context.scene.postshot_settings
        col = s.collection_to_export
        if col is None:
            self.report({'ERROR'}, "请选择有效的集合。")
            return {'CANCELLED'}

        mesh_targets = [o for o in iter_objects_in_collection(col) if o.type == 'MESH']
        transforms_map = {}

        try:
            if s.apply_transforms_step4:
                for o in mesh_targets:
                    transforms_map[o.name_full] = store_transforms(o)
                    apply_transforms(o)

            export_dir = bpy.path.abspath(s.export_path)
            use_vcol = (s.color_mode == 'AUTO_VCOL')

            # Mesh：面 & 体积
            surface_pts = []
            volume_pts = []
            tri_records, areas_cumsum, cleanup_mesh, bb_min, bb_max = collect_mesh_triangles_from_collection(col, use_vcol=use_vcol)
            if s.points_count_surface > 0:
                surface_pts = sample_surface_from_tri_records(tri_records, areas_cumsum, s.points_count_surface)
            if s.points_count_volume > 0:
                volume_pts = sample_volume_with_bvh(tri_records, bb_min, bb_max, s.points_count_volume)
            for o_eval, mesh in cleanup_mesh:
                try:
                    o_eval.to_mesh_clear()
                except:
                    pass

            # Lines：Mesh 边 + CURVE 边
            line_pts = []
            if s.points_count_lines > 0:
                segments, lens_cumsum, cleanup_line = collect_line_segments_from_collection(col)
                line_pts = sample_points_on_segments(segments, lens_cumsum, s.points_count_lines)
                for o_eval, mesh in cleanup_line:
                    try:
                        o_eval.to_mesh_clear()
                    except:
                        pass

            # Hair：CURVES（几何节点毛发在评估态可 to_mesh 时也会被抓到）
            hair_pts = []
            if s.points_count_hair > 0:
                hair_segs, hair_lens, cleanup_hair = collect_hair_segments_from_collection(col)
                hair_pts = sample_points_on_segments(hair_segs, hair_lens, s.points_count_hair)
                for o_eval, mesh in cleanup_hair:
                    try:
                        o_eval.to_mesh_clear()
                    except:
                        pass

            # Particles：Emitter
            particle_pts = []
            if s.points_count_particles > 0:
                positions = collect_particle_positions_from_collection(col)
                if positions:
                    if s.points_count_particles < len(positions):
                        random.shuffle(positions)
                        positions = positions[:s.points_count_particles]
                    particle_pts = colorize_particles(positions)

            # 写出
            export_points_multi(surface_pts, volume_pts, line_pts, hair_pts, particle_pts, export_dir)

        except Exception as e:
            self.report({'ERROR'}, f"导出失败: {e}")
            return {'CANCELLED'}
        finally:
            if s.apply_transforms_step4:
                for o in mesh_targets:
                    tf = transforms_map.get(o.name_full)
                    if tf:
                        restore_transforms(o, tf)

        self.report({'INFO'}, f"点云导出完成：Surface {len(surface_pts)} / Volume {len(volume_pts)} / Lines {len(line_pts)} / Hair {len(hair_pts)} / Particles {len(particle_pts)}")
        return {'FINISHED'}

# ========= UI =========
class POSTSHOT_PT_panel(bpy.types.Panel):
    bl_label = "PostShot Export"
    bl_idname = "POSTSHOT_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'PostShot'

    def draw(self, context):
        layout = self.layout
        s = context.scene.postshot_settings

        box0 = layout.box()
        box0.label(text="Common")
        box0.prop(s, "collection_to_export")
        box0.prop(s, "export_path")

        box1 = layout.box()
        box1.label(text="Step 1 – 生成相机（基于集合）")
        row = box1.row(align=True)
        row.prop(s, "num_cameras"); row.prop(s, "fov_degrees")
        row = box1.row(align=True)
        row.prop(s, "distance_mode", expand=True)
        if s.distance_mode == 'AUTO':
            box1.prop(s, "safety_margin")
        else:
            box1.prop(s, "manual_distance")
        box1.prop(s, "legacy_roll")
        box1.operator("postshot.generate_cameras", icon='OUTLINER_OB_CAMERA')

        boxp = box1.box()
        boxp.label(text="预览 / Preview")
        boxp.prop(s, "preview_index")
        row = boxp.row(align=True)
        row.operator("postshot.preview_prev", text="上一")
        row.operator("postshot.preview_apply", text="应用")
        row.operator("postshot.preview_next", text="下一")

        box2 = layout.box()
        box2.label(text="Step 2 – 只渲染 PNG")
        row = box2.row(align=True)
        row.prop(s, "render_width"); row.prop(s, "render_height")
        box2.prop(s, "render_percentage")
        box2.prop(s, "black_background")
        box2.operator("postshot.render_png", icon='RENDER_STILL')

        box3 = layout.box()
        box3.label(text="Step 3 – 只导出 COLMAP 文本")
        box3.label(text="(使用 Step2 的分辨率/百分比计算内参)")
        box3.operator("postshot.export_colmap", icon='TEXT')

        box4 = layout.box()
        box4.label(text="Step 4 – 点云导出（集合内统一处理）")

        box4.label(text="Mesh")
        row = box4.row(align=True)
        row.prop(s, "points_count_surface")
        row.prop(s, "points_count_volume")
        box4.prop(s, "color_mode", expand=True)
        box4.prop(s, "apply_transforms_step4")

        box4.separator(); box4.label(text="Lines（Mesh Edges + Curve）")
        box4.prop(s, "points_count_lines")

        box4.separator(); box4.label(text="Hair（CURVES 对象）")
        box4.prop(s, "points_count_hair")

        box4.separator(); box4.label(text="Particles（Emitter）")
        box4.prop(s, "points_count_particles")

        box4.operator("postshot.export_points", icon='POINTCLOUD_DATA')

# ========= 注册 =========
classes = (
    POSTSHOT_ExportSettings,
    POSTSHOT_OT_generate_cameras,
    POSTSHOT_OT_preview_apply,
    POSTSHOT_OT_preview_prev,
    POSTSHOT_OT_preview_next,
    POSTSHOT_OT_render_png,
    POSTSHOT_OT_export_colmap,
    POSTSHOT_OT_export_points,
    POSTSHOT_PT_panel,
)

def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.postshot_settings = bpy.props.PointerProperty(type=POSTSHOT_ExportSettings)

def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
    if hasattr(bpy.types.Scene, "postshot_settings"):
        del bpy.types.Scene.postshot_settings

if __name__ == "__main__":
    register()
