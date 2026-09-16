"""Build the RGM UV-cell ground material in the active Blender scene.

Run inside the connected Blender process with ``runpy.run_path`` and provide
``SOURCE_ROOT`` through ``init_globals``. The script never saves the .blend.
"""

from __future__ import annotations

import colorsys
import os
import re
from pathlib import Path


IMAGE_EXTENSIONS = {".bmp", ".exr", ".hdr", ".jpeg", ".jpg", ".png", ".tga", ".tif", ".tiff"}
CHANNELS = ("Base", "Normal", "Roughness", "Height")
PREVIEW_COLORS = (
    (1.0, 0.0, 0.0, 1.0),
    (0.0, 1.0, 0.0, 1.0),
    (0.0, 0.0, 1.0, 1.0),
    (1.0, 1.0, 0.0, 1.0),
)
MATERIAL_LAYOUT_OVERRIDES = {
    "Material Output": (1746.470, 175.253),
    "Principled BSDF": (1466.470, 175.253),
    "Model UV": (-2698.173, 92.450),
    "RGM UV Cell Selector": (-2292.207, 441.031),
    "RGM Mask Preview": (-844.865, 723.114),
    "Tiling A": (-1506.416, 208.643),
    "UV Tiling A": (-1252.063, 223.583),
}


def _natural_key(value: str) -> list[object]:
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", value)]


def _classify_channel(filename: str) -> str | None:
    name = Path(filename).stem.casefold().replace("-", "_").replace(" ", "_")
    if any(token in name for token in ("basecolor", "base_color", "albedo", "diffuse")):
        return "Base"
    if "normal" in name:
        return "Normal"
    if "roughness" in name:
        return "Roughness"
    if "displacement" in name or "height" in name:
        return "Height"
    return None


def discover_texture_sets(source_root: str | os.PathLike[str]) -> list[dict[str, object]]:
    root = Path(source_root).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Texture root does not exist: {root}")
    folders = sorted((path for path in root.iterdir() if path.is_dir()), key=lambda path: _natural_key(path.name))
    candidates = folders or [root]
    sets: list[dict[str, object]] = []
    incomplete: list[str] = []
    for folder in candidates:
        found: dict[str, str] = {}
        for path in sorted(folder.iterdir(), key=lambda item: _natural_key(item.name)):
            if not path.is_file() or path.suffix.casefold() not in IMAGE_EXTENSIONS:
                continue
            channel = _classify_channel(path.name)
            if not channel:
                continue
            if channel in found:
                raise RuntimeError(f"Duplicate {channel} maps in {folder}")
            found[channel] = str(path.resolve())
        if not found:
            continue
        missing = [channel for channel in CHANNELS if channel not in found]
        if missing:
            incomplete.append(f"{folder.name}: {', '.join(missing)}")
        else:
            sets.append({"name": folder.name, "files": found})
    if incomplete:
        raise RuntimeError("Incomplete texture sets: " + "; ".join(incomplete))
    if not sets:
        raise RuntimeError(f"No complete Base/Normal/Roughness/Height sets found in {root}")
    if len(sets) > 26:
        raise RuntimeError("At most 26 texture sets are supported")
    return sets


def _validate_mask_math(set_count: int) -> dict[str, float]:
    samples = (0.0, 0.1, 0.5, 0.9, 1.0)
    max_sum_error = 0.0
    minimum_mask = 1.0
    corner_cases = [
        corners
        for index in range(set_count)
        for corners in (
            (index, index, index, index),
            tuple((index + offset) % set_count for offset in range(4)),
        )
    ]
    for corners in corner_cases:
        for wx in samples:
            for wy in samples:
                masks = []
                for index in range(set_count):
                    values = [1.0 if corner == index else 0.0 for corner in corners]
                    bottom = values[0] + (values[1] - values[0]) * wx
                    top = values[2] + (values[3] - values[2]) * wx
                    masks.append(bottom + (top - bottom) * wy)
                max_sum_error = max(max_sum_error, abs(sum(masks) - 1.0))
                minimum_mask = min(minimum_mask, min(masks))
    if max_sum_error > 1e-6 or minimum_mask < -1e-7:
        raise RuntimeError("Mask interpolation is not normalized")
    return {"max_sum_error": max_sum_error, "minimum_mask": minimum_mask}


def build_random_ground_material(
    source_root: str,
    *,
    material_name: str = "RGM_Ground_Material",
    uv_map_name: str | None = None,
    cell_size: float = 0.25,
    edge_blend: float = 0.12,
    edge_noise: float = 0.4,
    default_tiling: float = 4.0,
) -> dict[str, object]:
    import bpy

    texture_sets = discover_texture_sets(source_root)
    set_count = len(texture_sets)
    letters = [chr(ord("A") + index) for index in range(set_count)]
    obj = bpy.context.view_layer.objects.active
    if not obj or obj.type != "MESH":
        raise RuntimeError("The active Blender object must be a mesh")
    uv_layer = obj.data.uv_layers.get(uv_map_name) if uv_map_name else obj.data.uv_layers.active
    if not uv_layer:
        raise RuntimeError("The active mesh has no usable UV map")

    def reset_tree(tree):
        tree.nodes.clear()
        try:
            tree.interface.clear()
        except Exception:
            for item in reversed(list(tree.interface.items_tree)):
                try:
                    tree.interface.remove(item)
                except Exception:
                    pass

    def group(name):
        tree = bpy.data.node_groups.get(name)
        if tree and tree.bl_idname != "ShaderNodeTree":
            raise RuntimeError(f"{name} exists but is not a shader node tree")
        tree = tree or bpy.data.node_groups.new(name, "ShaderNodeTree")
        reset_tree(tree)
        return tree

    def input_socket(tree, name, socket_type, default=None, minimum=None, maximum=None):
        socket = tree.interface.new_socket(name=name, in_out="INPUT", socket_type=socket_type)
        if default is not None:
            socket.default_value = default
        if minimum is not None:
            socket.min_value = minimum
        if maximum is not None:
            socket.max_value = maximum
        return socket

    def output_socket(tree, name, socket_type):
        return tree.interface.new_socket(name=name, in_out="OUTPUT", socket_type=socket_type)

    def new_node(tree, node_type, name, x, y):
        item = tree.nodes.new(node_type)
        item.name = name
        item.label = name
        item.location = (x, y)
        return item

    def math_node(tree, operation, name, x, y, first=None, second=None):
        item = new_node(tree, "ShaderNodeMath", name, x, y)
        item.operation = operation
        if first is not None:
            item.inputs[0].default_value = first
        if second is not None:
            item.inputs[1].default_value = second
        return item

    def link(tree, out_node, out_socket_name, in_node, in_socket_name):
        tree.links.new(out_node.outputs[out_socket_name], in_node.inputs[in_socket_name])

    def lerp(tree, first, second, factor, name, x, y):
        delta = math_node(tree, "SUBTRACT", name + " Delta", x, y)
        weighted = math_node(tree, "MULTIPLY", name + " Weighted", x + 160, y)
        total = math_node(tree, "ADD", name, x + 320, y)
        tree.links.new(second, delta.inputs[0])
        tree.links.new(first, delta.inputs[1])
        tree.links.new(delta.outputs[0], weighted.inputs[0])
        tree.links.new(factor, weighted.inputs[1])
        tree.links.new(first, total.inputs[0])
        tree.links.new(weighted.outputs[0], total.inputs[1])
        return total.outputs[0]

    selector = group("RGM_UVCellSelector")
    input_socket(selector, "UV", "NodeSocketVector")
    input_socket(selector, "Cell Size", "NodeSocketFloat", cell_size, 0.001, 10.0)
    input_socket(selector, "Set Count", "NodeSocketFloat", float(set_count), 1.0, float(set_count))
    input_socket(selector, "Edge Blend", "NodeSocketFloat", edge_blend, 0.001, 0.49)
    input_socket(selector, "Edge Noise", "NodeSocketFloat", edge_noise, 0.0, 0.49)
    for letter in letters:
        output_socket(selector, f"Mask {letter}", "NodeSocketFloat")

    group_in = new_node(selector, "NodeGroupInput", "Inputs", -1700, 100)
    group_out = new_node(selector, "NodeGroupOutput", "Masks", 1500, 100)
    q = new_node(selector, "ShaderNodeVectorMath", "UV / Cell Size", -1450, 300)
    q.operation = "DIVIDE"
    link(selector, group_in, "UV", q, 0)
    link(selector, group_in, "Cell Size", q, 1)
    cell = new_node(selector, "ShaderNodeVectorMath", "Cell ID", -1250, 420)
    cell.operation = "FLOOR"
    link(selector, q, "Vector", cell, 0)
    local = new_node(selector, "ShaderNodeVectorMath", "Local UV", -1250, 160)
    local.operation = "FRACTION"
    link(selector, q, "Vector", local, 0)
    local_xy = new_node(selector, "ShaderNodeSeparateXYZ", "Local XY", -1040, 120)
    link(selector, local, "Vector", local_xy, "Vector")
    noise = new_node(selector, "ShaderNodeTexNoise", "Continuous Edge Noise", -1040, -160)
    noise.noise_dimensions = "2D"
    noise.inputs["Scale"].default_value = 2.0
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.5
    link(selector, q, "Vector", noise, "Vector")
    noise_xy = new_node(selector, "ShaderNodeSeparateXYZ", "Noise XY", -830, -160)
    link(selector, noise, "Color", noise_xy, "Vector")
    lower = math_node(selector, "SUBTRACT", "Blend Lower", -820, 460, first=0.5)
    upper = math_node(selector, "ADD", "Blend Upper", -820, 380, first=0.5)
    link(selector, group_in, "Edge Blend", lower, 1)
    link(selector, group_in, "Edge Blend", upper, 1)

    def disturbed_axis(axis, y):
        centered = math_node(selector, "SUBTRACT", f"Noise {axis} Center", -620, y - 120, second=0.5)
        amount = math_node(selector, "MULTIPLY", f"Noise {axis} Amount", -440, y - 120)
        disturbed = math_node(selector, "ADD", f"Disturbed {axis}", -260, y)
        selector.links.new(noise_xy.outputs[axis], centered.inputs[0])
        selector.links.new(centered.outputs[0], amount.inputs[0])
        selector.links.new(group_in.outputs["Edge Noise"], amount.inputs[1])
        selector.links.new(local_xy.outputs[axis], disturbed.inputs[0])
        selector.links.new(amount.outputs[0], disturbed.inputs[1])
        smooth = new_node(selector, "ShaderNodeMapRange", f"Smooth {axis}", -40, y)
        smooth.interpolation_type = "SMOOTHSTEP"
        smooth.clamp = True
        selector.links.new(disturbed.outputs[0], smooth.inputs["Value"])
        selector.links.new(lower.outputs[0], smooth.inputs["From Min"])
        selector.links.new(upper.outputs[0], smooth.inputs["From Max"])
        smooth.inputs["To Min"].default_value = 0.0
        smooth.inputs["To Max"].default_value = 1.0
        return smooth.outputs["Result"]

    weight_x = disturbed_axis("X", 200)
    weight_y = disturbed_axis("Y", -40)
    count_minus_one = math_node(selector, "SUBTRACT", "Set Count - 1", -1040, 680, second=1.0)
    link(selector, group_in, "Set Count", count_minus_one, 0)
    indices = {}
    corners = {"00": (0.0, 0.0, 700), "10": (1.0, 0.0, 520), "01": (0.0, 1.0, 340), "11": (1.0, 1.0, 160)}
    for corner_name, (offset_x, offset_y, y) in corners.items():
        corner = new_node(selector, "ShaderNodeVectorMath", f"Corner {corner_name}", -1020, y)
        corner.operation = "ADD"
        corner.inputs[1].default_value = (offset_x, offset_y, 0.0)
        link(selector, cell, "Vector", corner, 0)
        white = new_node(selector, "ShaderNodeTexWhiteNoise", f"Random {corner_name}", -820, y)
        white.noise_dimensions = "2D"
        link(selector, corner, "Vector", white, "Vector")
        scaled = math_node(selector, "MULTIPLY", f"Index Scaled {corner_name}", -620, y)
        selector.links.new(white.outputs["Value"], scaled.inputs[0])
        selector.links.new(group_in.outputs["Set Count"], scaled.inputs[1])
        floored = math_node(selector, "FLOOR", f"Index Floor {corner_name}", -440, y)
        selector.links.new(scaled.outputs[0], floored.inputs[0])
        limited = math_node(selector, "MINIMUM", f"Index {corner_name}", -260, y)
        selector.links.new(floored.outputs[0], limited.inputs[0])
        selector.links.new(count_minus_one.outputs[0], limited.inputs[1])
        indices[corner_name] = limited.outputs[0]

    for material_index, letter in enumerate(letters):
        comparisons = {}
        y = 720 - material_index * 360
        for offset, corner_name in enumerate(("00", "10", "01", "11")):
            compare = math_node(selector, "COMPARE", f"{letter} Is {corner_name}", 0, y - offset * 70)
            compare.inputs[1].default_value = float(material_index)
            compare.inputs[2].default_value = 0.1
            selector.links.new(indices[corner_name], compare.inputs[0])
            comparisons[corner_name] = compare.outputs[0]
        bottom = lerp(selector, comparisons["00"], comparisons["10"], weight_x, f"{letter} Bottom", 220, y)
        top = lerp(selector, comparisons["01"], comparisons["11"], weight_x, f"{letter} Top", 220, y - 110)
        mask = lerp(selector, bottom, top, weight_y, f"Mask {letter}", 760, y - 50)
        selector.links.new(mask, group_out.inputs[f"Mask {letter}"])

    preview = group("RGM_MaskPreview")
    preview_colors = []
    for index, letter in enumerate(letters):
        color = PREVIEW_COLORS[index] if index < len(PREVIEW_COLORS) else (*colorsys.hsv_to_rgb(index / set_count, 0.9, 1.0), 1.0)
        input_socket(preview, f"Mask {letter}", "NodeSocketFloat", 0.0, 0.0, 1.0)
        input_socket(preview, f"Color {letter}", "NodeSocketColor", color)
        preview_colors.append(color)
    output_socket(preview, "Color", "NodeSocketColor")
    preview_in = new_node(preview, "NodeGroupInput", "Mask Inputs", -700, 0)
    preview_out = new_node(preview, "NodeGroupOutput", "RGB Preview", 520, 0)
    weighted_colors = []
    for index, letter in enumerate(letters):
        multiply = new_node(preview, "ShaderNodeMixRGB", f"{letter} Color x Mask", -260, 260 - index * 150)
        multiply.blend_type = "MULTIPLY"
        multiply.inputs[0].default_value = 1.0
        preview.links.new(preview_in.outputs[f"Color {letter}"], multiply.inputs[1])
        preview.links.new(preview_in.outputs[f"Mask {letter}"], multiply.inputs[2])
        weighted_colors.append(multiply.outputs[0])
    preview_color = weighted_colors[0]
    for index, color in enumerate(weighted_colors[1:], 1):
        addition = new_node(preview, "ShaderNodeMixRGB", f"Preview Color Sum {index + 1}", 0 + index * 160, 0)
        addition.blend_type = "ADD"
        addition.inputs[0].default_value = 1.0
        preview.links.new(preview_color, addition.inputs[1])
        preview.links.new(color, addition.inputs[2])
        preview_color = addition.outputs[0]
    preview.links.new(preview_color, preview_out.inputs["Color"])

    pbr = group("RGM_SelectPBR")
    for letter in letters:
        input_socket(pbr, f"Mask {letter}", "NodeSocketFloat", 0.0, 0.0, 1.0)
    for channel in ("Base", "Normal"):
        for letter in letters:
            input_socket(pbr, f"{channel} {letter}", "NodeSocketColor")
    for channel in ("Roughness", "Height"):
        for letter in letters:
            input_socket(pbr, f"{channel} {letter}", "NodeSocketFloat", 0.5, 0.0, 1.0)
    output_socket(pbr, "Base Color", "NodeSocketColor")
    output_socket(pbr, "Normal Color", "NodeSocketColor")
    output_socket(pbr, "Roughness", "NodeSocketFloat")
    output_socket(pbr, "Height", "NodeSocketFloat")
    pbr_in = new_node(pbr, "NodeGroupInput", "PBR Inputs", -1200, 100)
    pbr_out = new_node(pbr, "NodeGroupOutput", "PBR Outputs", 900, 100)

    def weighted_color(channel, output_name, y):
        weighted = []
        for index, letter in enumerate(letters):
            multiply = new_node(pbr, "ShaderNodeMixRGB", f"{channel} {letter} x Mask", -900, y - index * 130)
            multiply.blend_type = "MULTIPLY"
            multiply.inputs[0].default_value = 1.0
            pbr.links.new(pbr_in.outputs[f"{channel} {letter}"], multiply.inputs[1])
            pbr.links.new(pbr_in.outputs[f"Mask {letter}"], multiply.inputs[2])
            weighted.append(multiply.outputs[0])
        total = weighted[0]
        for index, value in enumerate(weighted[1:], 1):
            addition = new_node(pbr, "ShaderNodeMixRGB", f"{channel} Sum {index + 1}", -420 + index * 180, y - 100)
            addition.blend_type = "ADD"
            addition.inputs[0].default_value = 1.0
            pbr.links.new(total, addition.inputs[1])
            pbr.links.new(value, addition.inputs[2])
            total = addition.outputs[0]
        pbr.links.new(total, pbr_out.inputs[output_name])

    def weighted_float(channel, output_name, y):
        weighted = []
        for index, letter in enumerate(letters):
            multiply = math_node(pbr, "MULTIPLY", f"{channel} {letter} x Mask", -900, y - index * 100)
            pbr.links.new(pbr_in.outputs[f"{channel} {letter}"], multiply.inputs[0])
            pbr.links.new(pbr_in.outputs[f"Mask {letter}"], multiply.inputs[1])
            weighted.append(multiply.outputs[0])
        total = weighted[0]
        for index, value in enumerate(weighted[1:], 1):
            addition = math_node(pbr, "ADD", f"{channel} Sum {index + 1}", -420 + index * 180, y - 80)
            pbr.links.new(total, addition.inputs[0])
            pbr.links.new(value, addition.inputs[1])
            total = addition.outputs[0]
        pbr.links.new(total, pbr_out.inputs[output_name])

    weighted_color("Base", "Base Color", 620)
    weighted_color("Normal", "Normal Color", 40)
    weighted_float("Roughness", "Roughness", -520)
    weighted_float("Height", "Height", -980)

    def canonical(path):
        return os.path.normcase(os.path.normpath(path))

    def load_image(path, colorspace):
        target = canonical(path)
        image = next((candidate for candidate in bpy.data.images if candidate.source == "FILE" and candidate.filepath and canonical(bpy.path.abspath(candidate.filepath)) == target), None)
        image = image or bpy.data.images.load(path, check_existing=True)
        image.filepath = path
        image.colorspace_settings.name = colorspace
        return image

    material = bpy.data.materials.get(material_name) or bpy.data.materials.new(material_name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()

    def material_node(node_type, name, x, y):
        x, y = MATERIAL_LAYOUT_OVERRIDES.get(name, (x, y))
        return new_node(tree, node_type, name, x, y)

    output = material_node("ShaderNodeOutputMaterial", "Material Output", 1500, 120)
    bsdf = material_node("ShaderNodeBsdfPrincipled", "Principled BSDF", 1220, 120)
    normal_map = material_node("ShaderNodeNormalMap", "Mixed Normal Map", 980, -120)
    normal_map.space = "TANGENT"
    bump = material_node("ShaderNodeBump", "Height Bump", 1190, -210)
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.1
    uv = material_node("ShaderNodeUVMap", "Model UV", -1500, 300)
    uv.uv_map = uv_layer.name
    selector_node = material_node("ShaderNodeGroup", "RGM UV Cell Selector", -1220, 520)
    selector_node.node_tree = selector
    selector_node.inputs["Cell Size"].default_value = cell_size
    selector_node.inputs["Set Count"].default_value = float(set_count)
    selector_node.inputs["Edge Blend"].default_value = edge_blend
    selector_node.inputs["Edge Noise"].default_value = edge_noise
    link(tree, uv, "UV", selector_node, "UV")
    preview_node = material_node("ShaderNodeGroup", "RGM Mask Preview", -760, 720)
    preview_node.node_tree = preview
    preview_node.width = 260.0
    for letter in letters:
        tree.links.new(selector_node.outputs[f"Mask {letter}"], preview_node.inputs[f"Mask {letter}"])
    pbr_node = material_node("ShaderNodeGroup", "RGM PBR Mixer", 700, 160)
    pbr_node.node_tree = pbr
    for letter in letters:
        tree.links.new(selector_node.outputs[f"Mask {letter}"], pbr_node.inputs[f"Mask {letter}"])

    resolutions = {}
    for set_index, (letter, texture_set) in enumerate(zip(letters, texture_sets)):
        y = 360 - set_index * 520
        tiling = material_node("ShaderNodeValue", f"Tiling {letter}", -1500, y)
        tiling.outputs[0].default_value = default_tiling
        scale = material_node("ShaderNodeVectorMath", f"UV Tiling {letter}", -1300, y)
        scale.operation = "SCALE"
        tree.links.new(uv.outputs["UV"], scale.inputs["Vector"])
        tree.links.new(tiling.outputs[0], scale.inputs["Scale"])
        for channel_index, channel in enumerate(CHANNELS):
            path = texture_set["files"][channel]
            image = load_image(path, "sRGB" if channel == "Base" else "Non-Color")
            resolutions[f"{letter}:{channel}"] = list(image.size)
            texture = material_node("ShaderNodeTexImage", f"{letter} {channel}", -1050 + channel_index * 260, y)
            texture.image = image
            texture.extension = "REPEAT"
            texture.interpolation = "Linear"
            tree.links.new(scale.outputs["Vector"], texture.inputs["Vector"])
            tree.links.new(texture.outputs["Color"], pbr_node.inputs[f"{channel} {letter}"])

    tree.links.new(pbr_node.outputs["Base Color"], bsdf.inputs["Base Color"])
    tree.links.new(pbr_node.outputs["Roughness"], bsdf.inputs["Roughness"])
    tree.links.new(pbr_node.outputs["Normal Color"], normal_map.inputs["Color"])
    tree.links.new(normal_map.outputs["Normal"], bump.inputs["Normal"])
    tree.links.new(pbr_node.outputs["Height"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.material_index = 0
    material["RGM_source_root"] = str(Path(source_root).resolve())
    material["RGM_uv_map"] = uv_layer.name
    material["RGM_set_count"] = set_count
    material["RGM_note"] = "Built by build_random_ground_material.py; .blend not saved."
    bpy.context.view_layer.update()

    bad_vectors = [item.name for item in tree.nodes if item.bl_idname == "ShaderNodeTexImage" and (not item.inputs["Vector"].is_linked or not item.inputs["Vector"].links[0].from_node.name.startswith("UV Tiling "))]
    forbidden = [item.name for item in selector.nodes if item.bl_idname in {"ShaderNodeNewGeometry", "ShaderNodeTexCoord"}]
    bad_preview_inputs = [letter for letter in letters if not preview_node.inputs[f"Mask {letter}"].is_linked or preview_node.inputs[f"Mask {letter}"].links[0].from_node != selector_node]
    linked_preview_outputs = [socket.name for socket in preview_node.outputs if socket.is_linked]
    if bad_vectors or forbidden or bad_preview_inputs or linked_preview_outputs or not output.inputs["Surface"].is_linked:
        raise RuntimeError(f"Structural validation failed: bad_vectors={bad_vectors}, forbidden={forbidden}, bad_preview_inputs={bad_preview_inputs}, linked_preview_outputs={linked_preview_outputs}")
    return {
        "status": "built", "object": obj.name, "material": material.name,
        "source_root": str(Path(source_root).resolve()), "uv_map": uv_layer.name,
        "set_names": [texture_set["name"] for texture_set in texture_sets], "set_count": set_count,
        "cell_size": cell_size, "edge_blend": edge_blend, "edge_noise": edge_noise,
        "tiling": {letter: default_tiling for letter in letters}, "resolutions": resolutions,
        "mask_preview": {"node": preview_node.name, "mask_inputs": letters, "color_inputs": preview_colors, "output": "Color", "output_unlinked": not linked_preview_outputs},
        "mask_invariant": _validate_mask_math(set_count), "missing_channels": [], "blend_saved": False,
    }


if __name__ in {"__main__", "<run_path>"}:
    RESULT = build_random_ground_material(
        SOURCE_ROOT,
        material_name=globals().get("MATERIAL_NAME", "RGM_Ground_Material"),
        uv_map_name=globals().get("UV_MAP_NAME"),
        cell_size=globals().get("CELL_SIZE", 0.25),
        edge_blend=globals().get("EDGE_BLEND", 0.12),
        edge_noise=globals().get("EDGE_NOISE", 0.4),
        default_tiling=globals().get("DEFAULT_TILING", 4.0),
    )
