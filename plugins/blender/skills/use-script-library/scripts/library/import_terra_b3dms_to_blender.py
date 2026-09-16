"""在 Blender 中选择 tileset.json，提取最高精度 GLB 并按地理位置导入。

运行方式：
1. Blender → 脚本工作区 → 打开本文件。
2. 点击“运行脚本”。
3. 在弹出的窗口中选择 B3DM 数据集的 tileset.json。

脚本行为：
- 在所选 tileset.json 同目录创建 glb 文件夹。
- 只提取 tileset 实际引用的最高精度叶子 B3DM。
- GLB仍保留内嵌WebP；导入Blender时另存JPG并让材质引用JPG。
- 导入后使用 X=东、Y=北、Z=上，模型围绕 Blender 世界原点。
- 在 glb 文件夹保存 georeference.json 和 manifest.json。
- JPG保存到 glb/textures_jpg；材质使用 Image Texture → Principled BSDF / Base Color。
- 不保存或另存任何 .blend 文件。
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import time
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import unquote

import bpy
from bpy.props import StringProperty
from bpy_extras.io_utils import ImportHelper
from mathutils import Matrix, Vector


IMPORT_COLLECTION_NAME = "B3DM_最高精度"
GEOREFERENCE_OBJECT_NAME = "B3DM_Georeference"
JPEG_QUALITY = 95

IDENTITY_COLUMN_MAJOR = (
    1.0, 0.0, 0.0, 0.0,
    0.0, 1.0, 0.0, 0.0,
    0.0, 0.0, 1.0, 0.0,
    0.0, 0.0, 0.0, 1.0,
)

WGS84_A = 6378137.0
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)

# Blender glTF 导入器执行：x=x、y=-z、z=y。
GLTF_TO_BLENDER = Matrix(
    (
        (1.0, 0.0, 0.0, 0.0),
        (0.0, 0.0, -1.0, 0.0),
        (0.0, 1.0, 0.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )
)


# ---------------------------------------------------------------------------
# 3D Tiles 层级
# ---------------------------------------------------------------------------


def multiply_column_major(
    left: tuple[float, ...],
    right: tuple[float, ...],
) -> tuple[float, ...]:
    result = [0.0] * 16
    for column in range(4):
        for row in range(4):
            result[column * 4 + row] = sum(
                left[k * 4 + row] * right[column * 4 + k]
                for k in range(4)
            )
    return tuple(result)


def normalize_transform(value: Any) -> tuple[float, ...]:
    if value is None:
        return IDENTITY_COLUMN_MAJOR
    if not isinstance(value, list) or len(value) != 16:
        raise ValueError("tile.transform 必须包含16个数字")
    return tuple(float(item) for item in value)


def column_major_to_matrix(values: Iterable[float]) -> Matrix:
    values = tuple(float(value) for value in values)
    return Matrix(
        (
            (values[0], values[4], values[8], values[12]),
            (values[1], values[5], values[9], values[13]),
            (values[2], values[6], values[10], values[14]),
            (values[3], values[7], values[11], values[15]),
        )
    )


def matrix_to_column_major(matrix: Matrix) -> list[float]:
    return [
        float(matrix[row][column])
        for column in range(4)
        for row in range(4)
    ]


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def resolve_uri(base_dir: Path, uri: str) -> Path:
    if "://" in uri or uri.startswith("data:"):
        raise ValueError(f"只支持本地文件 URI：{uri}")
    return (base_dir / unquote(uri.replace("\\", "/"))).resolve()


def tile_content_uris(tile: dict[str, Any]) -> Iterable[str]:
    content = tile.get("content")
    if isinstance(content, dict):
        uri = content.get("uri", content.get("url"))
        if isinstance(uri, str):
            yield uri
    contents = tile.get("contents")
    if isinstance(contents, list):
        for item in contents:
            if isinstance(item, dict):
                uri = item.get("uri", item.get("url"))
                if isinstance(uri, str):
                    yield uri


def collect_leaf_b3dm(tileset_path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    dataset_root = tileset_path.parent.resolve()
    leaves: list[dict[str, Any]] = []
    warnings: list[str] = []
    external_stack: set[Path] = set()

    def visit_tileset(
        json_path: Path,
        parent_transform: tuple[float, ...],
        depth: int,
        inherited_refine: str,
    ) -> None:
        json_path = json_path.resolve()
        if json_path in external_stack:
            raise ValueError(f"检测到外部 tileset 循环引用：{json_path}")
        external_stack.add(json_path)
        document = read_json(json_path)
        root = document.get("root")
        if not isinstance(root, dict):
            raise ValueError(f"tileset 缺少 root：{json_path}")
        visit_tile(
            root,
            json_path.parent,
            parent_transform,
            depth,
            inherited_refine,
        )
        external_stack.remove(json_path)

    def visit_tile(
        tile: dict[str, Any],
        base_dir: Path,
        parent_transform: tuple[float, ...],
        depth: int,
        inherited_refine: str,
    ) -> None:
        world_transform = multiply_column_major(
            parent_transform,
            normalize_transform(tile.get("transform")),
        )
        refine = str(tile.get("refine", inherited_refine)).upper()
        children = [
            child
            for child in tile.get("children", [])
            if isinstance(child, dict)
        ]
        b3dm_paths: list[Path] = []
        external_json: list[Path] = []

        for uri in tile_content_uris(tile):
            content_path = resolve_uri(base_dir, uri)
            suffix = content_path.suffix.lower()
            if suffix == ".b3dm":
                b3dm_paths.append(content_path)
            elif suffix == ".json":
                external_json.append(content_path)
            else:
                warnings.append(f"跳过不支持的瓦片内容：{content_path}")

        has_finer_tiles = bool(children or external_json)
        if not has_finer_tiles:
            for b3dm_path in b3dm_paths:
                if not b3dm_path.is_file():
                    raise FileNotFoundError(b3dm_path)
                try:
                    relative = b3dm_path.relative_to(dataset_root)
                except ValueError:
                    relative = Path("_external") / b3dm_path.name
                leaves.append(
                    {
                        "source_b3dm": b3dm_path,
                        "relative_b3dm": relative,
                        "depth": depth,
                        "refine": refine,
                        "geometric_error": tile.get("geometricError"),
                        "transform_column_major": world_transform,
                    }
                )
        elif b3dm_paths and refine == "ADD":
            warnings.append(f"叶子模式忽略 ADD 父瓦片：{b3dm_paths[0]}")

        for external_path in external_json:
            visit_tileset(
                external_path,
                world_transform,
                depth + 1,
                refine,
            )
        for child in children:
            visit_tile(
                child,
                base_dir,
                world_transform,
                depth + 1,
                refine,
            )

    visit_tileset(
        tileset_path,
        IDENTITY_COLUMN_MAJOR,
        0,
        "REPLACE",
    )
    leaves.sort(key=lambda item: item["relative_b3dm"].as_posix().lower())
    return leaves, warnings


# ---------------------------------------------------------------------------
# B3DM → GLB（不处理图片，GLB字节原样复制）
# ---------------------------------------------------------------------------


def extract_glb_bytes(b3dm_path: Path) -> bytes:
    data = b3dm_path.read_bytes()
    if len(data) < 28 or data[:4] != b"b3dm":
        raise ValueError(f"不是有效的现代 B3DM：{b3dm_path}")

    version, declared_length, ft_json, ft_bin, bt_json, bt_bin = (
        struct.unpack_from("<6I", data, 4)
    )
    if version != 1:
        raise ValueError(f"不支持 B3DM version={version}：{b3dm_path}")
    if declared_length > len(data):
        raise ValueError(f"B3DM 声明长度超过文件长度：{b3dm_path}")

    glb_offset = 28 + ft_json + ft_bin + bt_json + bt_bin
    if glb_offset + 12 > declared_length:
        raise ValueError(f"B3DM 内 GLB 偏移无效：{b3dm_path}")
    if data[glb_offset : glb_offset + 4] != b"glTF":
        raise ValueError(f"B3DM 内没有找到 GLB：{b3dm_path}")

    glb_length = struct.unpack_from("<I", data, glb_offset + 8)[0]
    if glb_offset + glb_length > declared_length:
        raise ValueError(f"GLB 超出 B3DM 边界：{b3dm_path}")
    return data[glb_offset : glb_offset + glb_length]


def count_glb_images(glb: bytes) -> int:
    if len(glb) < 20 or glb[:4] != b"glTF":
        return 0
    total_length = struct.unpack_from("<I", glb, 8)[0]
    offset = 12
    while offset + 8 <= min(total_length, len(glb)):
        chunk_length, chunk_type = struct.unpack_from("<II", glb, offset)
        offset += 8
        chunk = glb[offset : offset + chunk_length]
        offset += chunk_length
        if chunk_type == 0x4E4F534A:
            document = json.loads(
                chunk.rstrip(b" \t\r\n\0").decode("utf-8")
            )
            images = document.get("images", [])
            return len(images) if isinstance(images, list) else 0
    return 0


# ---------------------------------------------------------------------------
# WGS84 / ECEF / Blender局部ENU
# ---------------------------------------------------------------------------


def geodetic_to_ecef(
    longitude_deg: float,
    latitude_deg: float,
    height_m: float,
) -> Vector:
    longitude = math.radians(longitude_deg)
    latitude = math.radians(latitude_deg)
    sin_latitude = math.sin(latitude)
    cos_latitude = math.cos(latitude)
    radius = WGS84_A / math.sqrt(
        1.0 - WGS84_E2 * sin_latitude * sin_latitude
    )
    return Vector(
        (
            (radius + height_m) * cos_latitude * math.cos(longitude),
            (radius + height_m) * cos_latitude * math.sin(longitude),
            (
                radius * (1.0 - WGS84_E2) + height_m
            ) * sin_latitude,
        )
    )


def ecef_to_geodetic(ecef: Vector) -> tuple[float, float, float]:
    x, y, z = map(float, ecef)
    longitude = math.atan2(y, x)
    horizontal = math.hypot(x, y)
    latitude = math.atan2(z, horizontal * (1.0 - WGS84_E2))

    height = 0.0
    for _ in range(12):
        sin_latitude = math.sin(latitude)
        radius = WGS84_A / math.sqrt(
            1.0 - WGS84_E2 * sin_latitude * sin_latitude
        )
        height = horizontal / math.cos(latitude) - radius
        next_latitude = math.atan2(
            z,
            horizontal
            * (1.0 - WGS84_E2 * radius / (radius + height)),
        )
        if abs(next_latitude - latitude) < 1e-14:
            latitude = next_latitude
            break
        latitude = next_latitude

    sin_latitude = math.sin(latitude)
    radius = WGS84_A / math.sqrt(
        1.0 - WGS84_E2 * sin_latitude * sin_latitude
    )
    height = horizontal / math.cos(latitude) - radius
    return (
        math.degrees(longitude),
        math.degrees(latitude),
        height,
    )


def root_center_ecef(tileset_path: Path) -> Vector:
    root = read_json(tileset_path)["root"]
    bounding_volume = root.get("boundingVolume", {})

    if "box" in bounding_volume:
        local_center = Vector(
            (*map(float, bounding_volume["box"][:3]), 1.0)
        )
    elif "sphere" in bounding_volume:
        local_center = Vector(
            (*map(float, bounding_volume["sphere"][:3]), 1.0)
        )
    elif "region" in bounding_volume:
        west, south, east, north, min_height, max_height = map(
            float,
            bounding_volume["region"],
        )
        ecef = geodetic_to_ecef(
            math.degrees((west + east) * 0.5),
            math.degrees((south + north) * 0.5),
            (min_height + max_height) * 0.5,
        )
        local_center = Vector((ecef.x, ecef.y, ecef.z, 1.0))
    else:
        raise ValueError(
            "根 boundingVolume 必须是 box、sphere 或 region"
        )

    root_transform = column_major_to_matrix(
        normalize_transform(root.get("transform"))
    )
    world_center = root_transform @ local_center
    return Vector(world_center[:3])


def make_ecef_to_enu(
    origin_ecef: Vector,
) -> tuple[Matrix, dict[str, float]]:
    longitude_deg, latitude_deg, height_m = ecef_to_geodetic(origin_ecef)
    longitude = math.radians(longitude_deg)
    latitude = math.radians(latitude_deg)

    east = Vector(
        (-math.sin(longitude), math.cos(longitude), 0.0)
    )
    north = Vector(
        (
            -math.sin(latitude) * math.cos(longitude),
            -math.sin(latitude) * math.sin(longitude),
            math.cos(latitude),
        )
    )
    up = Vector(
        (
            math.cos(latitude) * math.cos(longitude),
            math.cos(latitude) * math.sin(longitude),
            math.sin(latitude),
        )
    )

    matrix = Matrix(
        (
            (east.x, east.y, east.z, -east.dot(origin_ecef)),
            (
                north.x,
                north.y,
                north.z,
                -north.dot(origin_ecef),
            ),
            (up.x, up.y, up.z, -up.dot(origin_ecef)),
            (0.0, 0.0, 0.0, 1.0),
        )
    )
    return matrix, {
        "longitude_deg": longitude_deg,
        "latitude_deg": latitude_deg,
        "height_m": height_m,
    }


# ---------------------------------------------------------------------------
# Blender材质与导入
# ---------------------------------------------------------------------------


def jpeg_sample_precision(jpg_path: Path) -> int:
    """读取JPEG SOF段的采样精度；标准8-bit JPEG应返回8。"""
    data = jpg_path.read_bytes()
    if not data.startswith(b"\xff\xd8"):
        raise ValueError(f"输出不是JPEG编码：{jpg_path}")

    sof_markers = {
        0xC0, 0xC1, 0xC2, 0xC3,
        0xC5, 0xC6, 0xC7,
        0xC9, 0xCA, 0xCB,
        0xCD, 0xCE, 0xCF,
    }
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            offset += 1
            continue
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset >= len(data):
            break
        marker = data[offset]
        offset += 1
        if marker in {0xD8, 0xD9} or 0xD0 <= marker <= 0xD7:
            continue
        if marker == 0xDA or offset + 2 > len(data):
            break
        segment_length = int.from_bytes(
            data[offset:offset + 2],
            "big",
        )
        if marker in sof_markers:
            return data[offset + 2]
        if segment_length < 2:
            break
        offset += segment_length
    raise ValueError(f"JPEG缺少有效SOF段：{jpg_path}")


def convert_imported_images_to_jpg(
    images: list[bpy.types.Image],
    output_dir: Path,
    relative_b3dm: Path,
) -> list[str]:
    """将内嵌图片强制解码并重新编码为8-bit RGB JPEG。"""
    texture_dir = (
        output_dir
        / "textures_jpg"
        / relative_b3dm.parent
        / relative_b3dm.stem
    )
    texture_dir.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    image_settings = scene.render.image_settings
    previous_format = image_settings.file_format
    previous_color_mode = image_settings.color_mode
    previous_color_depth = image_settings.color_depth
    previous_quality = image_settings.quality

    image_settings.file_format = "JPEG"
    image_settings.color_mode = "RGB"
    image_settings.color_depth = "8"
    image_settings.quality = JPEG_QUALITY

    # OBJ的Copy模式会把贴图扁平复制到同一目录，所以文件名必须全局唯一。
    tile_key = "__".join(relative_b3dm.with_suffix("").parts)
    safe_tile_key = "".join(
        character
        if character.isalnum() or character in {"_", "-"}
        else "_"
        for character in tile_key
    )

    jpg_paths: list[str] = []
    try:
        for index, image in enumerate(images):
            jpg_path = texture_dir / (
                f"{safe_tile_key}_image_{index:03d}.jpg"
            )

            # save_render会先读取像素，再按场景的JPEG/RGB/8-bit设置重新编码。
            # 不能使用Image.save()，它可能直接复制GLB里的WebP压缩字节。
            image.save_render(filepath=str(jpg_path), scene=scene)
            precision = jpeg_sample_precision(jpg_path)
            if precision != 8:
                raise ValueError(
                    f"JPEG不是8-bit编码（precision={precision}）：{jpg_path}"
                )

            # 转码验证成功后，解除内嵌数据并改为引用外部JPG。
            if image.packed_file is not None:
                image.unpack(method="REMOVE")
            image.filepath_raw = str(jpg_path)
            image.file_format = "JPEG"
            image.source = "FILE"
            image.reload()
            image.colorspace_settings.name = "sRGB"
            image.name = f"{safe_tile_key}_image_{index:03d}"
            image["b3dm_jpg_path"] = str(jpg_path)
            image["b3dm_jpg_bit_depth"] = 8
            image["b3dm_jpg_quality"] = JPEG_QUALITY
            jpg_paths.append(str(jpg_path))
    finally:
        image_settings.file_format = previous_format
        image_settings.color_mode = previous_color_mode
        image_settings.color_depth = previous_color_depth
        image_settings.quality = previous_quality

    return jpg_paths

def rebuild_as_principled(material: bpy.types.Material) -> bool:
    """保留内嵌图片，仅把Unlit/Emission重建为标准Base Color材质。"""
    if not material.use_nodes or material.node_tree is None:
        return False

    image_nodes = [
        node
        for node in material.node_tree.nodes
        if node.bl_idname == "ShaderNodeTexImage"
        and node.image is not None
    ]
    image = image_nodes[0].image if image_nodes else None

    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.name = "Material Output"
    output.location = (420.0, 0.0)

    principled = nodes.new("ShaderNodeBsdfPrincipled")
    principled.name = "Principled BSDF"
    principled.location = (100.0, 0.0)
    principled.inputs["Metallic"].default_value = 0.0
    principled.inputs["Roughness"].default_value = 1.0
    specular = principled.inputs.get("Specular IOR Level")
    if specular is not None:
        specular.default_value = 0.0

    if image is not None:
        image.colorspace_settings.name = "sRGB"
        texture = nodes.new("ShaderNodeTexImage")
        texture.name = "Base Color Texture"
        texture.label = "GLB embedded image → Base Color"
        texture.location = (-280.0, 0.0)
        texture.image = image
        links.new(
            texture.outputs["Color"],
            principled.inputs["Base Color"],
        )
        if (
            texture.outputs.get("Alpha") is not None
            and principled.inputs.get("Alpha") is not None
        ):
            links.new(
                texture.outputs["Alpha"],
                principled.inputs["Alpha"],
            )

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    material.diffuse_color = (1.0, 1.0, 1.0, 1.0)
    if hasattr(material, "surface_render_method"):
        material.surface_render_method = "DITHERED"
    material["b3dm_principled_base_color"] = True
    return image is not None


def remove_previous_collection() -> None:
    collection = bpy.data.collections.get(IMPORT_COLLECTION_NAME)
    if collection is None:
        return
    objects = list(collection.all_objects)
    children = list(collection.children_recursive)
    for obj in objects:
        bpy.data.objects.remove(obj, do_unlink=True)
    for child in reversed(children):
        if bpy.data.collections.get(child.name) is not None:
            bpy.data.collections.remove(child)
    if bpy.data.collections.get(collection.name) is not None:
        bpy.data.collections.remove(collection)


def move_to_collection(
    objects: set[bpy.types.Object],
    destination: bpy.types.Collection,
) -> None:
    for obj in objects:
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        destination.objects.link(obj)


def import_one_glb(
    glb_path: Path,
    tile: dict[str, Any],
    ecef_to_enu: Matrix,
    parent_collection: bpy.types.Collection,
    output_dir: Path,
) -> dict[str, Any]:
    before_objects = set(bpy.data.objects)
    before_collections = set(bpy.data.collections)
    before_image_pointers = {
        image.as_pointer() for image in bpy.data.images
    }

    status = bpy.ops.import_scene.gltf(
        filepath=str(glb_path),
        import_pack_images=True,
        import_webp_texture=True,
        import_scene_extras=True,
        import_unused_materials=False,
        import_select_created_objects=True,
    )
    if "FINISHED" not in status:
        raise RuntimeError(f"导入GLB失败：{glb_path}")

    new_objects = set(bpy.data.objects) - before_objects
    new_collections = set(bpy.data.collections) - before_collections
    new_images = [
        image
        for image in bpy.data.images
        if image.as_pointer() not in before_image_pointers
    ]
    if not new_objects:
        raise RuntimeError(f"GLB未生成物体：{glb_path}")

    tile_name = glb_path.stem
    tile_collection = bpy.data.collections.new(f"Tile_{tile_name}")
    parent_collection.children.link(tile_collection)
    move_to_collection(new_objects, tile_collection)

    roots = [
        obj
        for obj in new_objects
        if obj.parent not in new_objects
    ]
    tile_transform = column_major_to_matrix(
        tile["transform_column_major"]
    )
    imported_to_local = (
        ecef_to_enu
        @ tile_transform
        @ GLTF_TO_BLENDER.inverted()
    )
    for root in roots:
        root.matrix_world = imported_to_local @ root.matrix_world

    tile_empty = bpy.data.objects.new(
        f"TileAnchor_{tile_name}",
        None,
    )
    tile_collection.objects.link(tile_empty)
    tile_empty.empty_display_type = "PLAIN_AXES"
    tile_empty.empty_display_size = 2.0
    tile_empty["source_b3dm"] = str(tile["source_b3dm"])
    tile_empty["source_glb"] = str(glb_path)
    tile_empty["tile_transform_column_major"] = json.dumps(
        list(tile["transform_column_major"])
    )
    for root in roots:
        root.parent = tile_empty

    jpg_paths = convert_imported_images_to_jpg(
        new_images,
        output_dir,
        tile["relative_b3dm"],
    )

    materials: set[bpy.types.Material] = set()
    for obj in new_objects:
        if obj.type == "MESH":
            for slot in obj.material_slots:
                if slot.material is not None:
                    materials.add(slot.material)

    textured_materials = sum(
        rebuild_as_principled(material)
        for material in materials
    )

    prefix = f"{tile_name}__"
    for obj in new_objects:
        if not obj.name.startswith(prefix):
            obj.name = prefix + obj.name

    for collection in list(new_collections):
        if (
            collection != tile_collection
            and not collection.objects
            and not collection.children
        ):
            bpy.data.collections.remove(collection)

    return {
        "objects": len(new_objects),
        "meshes": sum(
            1 for obj in new_objects if obj.type == "MESH"
        ),
        "materials": len(materials),
        "textured_materials": textured_materials,
        "jpg_textures": jpg_paths,
    }


def create_georeference_empty(
    collection: bpy.types.Collection,
    georeference_path: Path,
    origin_ecef: Vector,
    origin_geodetic: dict[str, float],
) -> bpy.types.Object:
    root = bpy.data.objects.new(GEOREFERENCE_OBJECT_NAME, None)
    collection.objects.link(root)
    root.location = (0.0, 0.0, 0.0)
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 50.0
    root["crs"] = "EPSG:4978 / WGS84"
    root["axis_convention"] = "X=East, Y=North, Z=Up"
    root["longitude_deg"] = origin_geodetic["longitude_deg"]
    root["latitude_deg"] = origin_geodetic["latitude_deg"]
    root["height_m"] = origin_geodetic["height_m"]
    root["ecef_x_m"] = float(origin_ecef.x)
    root["ecef_y_m"] = float(origin_ecef.y)
    root["ecef_z_m"] = float(origin_ecef.z)
    root["georeference_json"] = str(georeference_path)

    scene = bpy.context.scene
    scene["b3dm_georeference_json"] = str(georeference_path)
    scene["b3dm_origin_longitude_deg"] = (
        origin_geodetic["longitude_deg"]
    )
    scene["b3dm_origin_latitude_deg"] = (
        origin_geodetic["latitude_deg"]
    )
    scene["b3dm_origin_height_m"] = origin_geodetic["height_m"]
    return root


# ---------------------------------------------------------------------------
# 主操作
# ---------------------------------------------------------------------------


def run_tileset_import(
    tileset_path: Path,
    window_manager: bpy.types.WindowManager | None = None,
) -> dict[str, Any]:
    started = time.time()
    tileset_path = tileset_path.resolve()
    if not tileset_path.is_file():
        raise FileNotFoundError(tileset_path)

    document = read_json(tileset_path)
    if not isinstance(document.get("root"), dict):
        raise ValueError("选择的JSON不是有效的3D Tiles tileset")

    output_dir = tileset_path.parent / "glb"
    output_dir.mkdir(parents=True, exist_ok=True)

    leaves, warnings = collect_leaf_b3dm(tileset_path)
    if not leaves:
        raise RuntimeError("tileset中没有找到叶子B3DM")

    origin_ecef = root_center_ecef(tileset_path)
    ecef_to_enu, origin_geodetic = make_ecef_to_enu(origin_ecef)
    enu_to_ecef = ecef_to_enu.inverted()

    if window_manager is not None:
        window_manager.progress_begin(0, len(leaves) * 2)

    manifest_tiles: list[dict[str, Any]] = []
    for index, tile in enumerate(leaves):
        glb = extract_glb_bytes(tile["source_b3dm"])
        relative_glb = tile["relative_b3dm"].with_suffix(".glb")
        glb_path = output_dir / relative_glb
        glb_path.parent.mkdir(parents=True, exist_ok=True)
        glb_path.write_bytes(glb)
        tile["output_glb"] = glb_path
        image_count = count_glb_images(glb)
        manifest_tiles.append(
            {
                "source_b3dm": str(tile["source_b3dm"]),
                "relative_b3dm": tile["relative_b3dm"].as_posix(),
                "output_glb": str(glb_path),
                "depth": tile["depth"],
                "refine": tile["refine"],
                "geometric_error": tile["geometric_error"],
                "transform_column_major": list(
                    tile["transform_column_major"]
                ),
                "glb_bytes": len(glb),
                "glb_sha256": hashlib.sha256(glb).hexdigest(),
                "embedded_image_count": image_count,
            }
        )
        if window_manager is not None:
            window_manager.progress_update(index + 1)

    georeference_path = output_dir / "georeference.json"
    georeference = {
        "schema": "b3dm-blender-local-enu-1.0",
        "source_tileset": str(tileset_path),
        "origin": {
            **origin_geodetic,
            "ecef_m": [float(value) for value in origin_ecef],
            "selection": "root boundingVolume center",
        },
        "axes": {
            "blender_x": "East",
            "blender_y": "North",
            "blender_z": "Up",
            "unit": "meter",
        },
        "ecef_to_blender_column_major": matrix_to_column_major(
            ecef_to_enu
        ),
        "blender_to_ecef_column_major": matrix_to_column_major(
            enu_to_ecef
        ),
    }
    georeference_path.write_text(
        json.dumps(georeference, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "manifest.json").write_text(
        json.dumps(
            {
                "source_tileset": str(tileset_path),
                "leaf_tile_count": len(manifest_tiles),
                "warnings": warnings,
                "tiles": manifest_tiles,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    remove_previous_collection()
    import_collection = bpy.data.collections.new(
        IMPORT_COLLECTION_NAME
    )
    bpy.context.scene.collection.children.link(import_collection)

    totals = {
        "objects": 0,
        "meshes": 0,
        "materials": 0,
        "textured_materials": 0,
    }
    for index, tile in enumerate(leaves):
        tile_stats = import_one_glb(
            tile["output_glb"],
            tile,
            ecef_to_enu,
            import_collection,
            output_dir,
        )
        manifest_tiles[index]["jpg_textures"] = tile_stats.pop(
            "jpg_textures"
        )
        for key in totals:
            totals[key] += tile_stats[key]
        if window_manager is not None:
            window_manager.progress_update(len(leaves) + index + 1)

    # 导入完成后，把每块瓦片生成的JPG路径补写进manifest。
    (output_dir / "manifest.json").write_text(
        json.dumps(
            {
                "source_tileset": str(tileset_path),
                "leaf_tile_count": len(manifest_tiles),
                "warnings": warnings,
                "tiles": manifest_tiles,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    root = create_georeference_empty(
        import_collection,
        georeference_path,
        origin_ecef,
        origin_geodetic,
    )

    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    scene["b3dm_source_tileset"] = str(tileset_path)
    scene["b3dm_glb_folder"] = str(output_dir)

    bpy.context.view_layer.update()
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root

    if window_manager is not None:
        window_manager.progress_end()

    result = {
        "tiles": len(leaves),
        **totals,
        "warnings": len(warnings),
        "jpg_textures": sum(
            len(tile.get("jpg_textures", []))
            for tile in manifest_tiles
        ),
        "glb_folder": str(output_dir),
        "georeference": str(georeference_path),
        "origin": origin_geodetic,
        "elapsed_seconds": time.time() - started,
    }
    print("=" * 72)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("提示：脚本没有保存或另存 .blend 文件。")
    return result


class B3DM_OT_import_tileset(
    bpy.types.Operator,
    ImportHelper,
):
    bl_idname = "import_scene.b3dm_highest_lod"
    bl_label = "选择 B3DM tileset.json"
    bl_description = (
        "提取最高精度GLB并按WGS84地理位置导入Blender"
    )

    filename_ext = ".json"
    filter_glob: StringProperty(
        default="*.json",
        options={"HIDDEN"},
    )
    filepath: StringProperty(
        name="tileset.json",
        subtype="FILE_PATH",
    )

    def execute(self, context):
        try:
            result = run_tileset_import(
                Path(self.filepath),
                context.window_manager,
            )
        except Exception as error:
            context.window_manager.progress_end()
            self.report({"ERROR"}, str(error))
            raise
        self.report(
            {"INFO"},
            (
                f"完成：{result['tiles']}个瓦片，"
                f"{result['meshes']}个网格，"
                f"{result['textured_materials']}个Base Color材质"
            ),
        )
        return {"FINISHED"}


CLASSES = (B3DM_OT_import_tileset,)


def register() -> None:
    for cls in CLASSES:
        try:
            bpy.utils.unregister_class(cls)
        except (RuntimeError, ValueError):
            pass
        bpy.utils.register_class(cls)


def unregister() -> None:
    for cls in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except (RuntimeError, ValueError):
            pass


def open_tileset_picker() -> None:
    register()
    bpy.ops.import_scene.b3dm_highest_lod("INVOKE_DEFAULT")


if __name__ == "__main__":
    open_tileset_picker()
