import bpy
import re


# Matches both "Part_Baked" and Blender-numbered names such as
# "Part_Baked.001". The source is resolved as "Part".
BAKED_SUFFIX_RE = re.compile(r"(?i)_baked(?:\.\d{3})?$")
MODIFIER_NAME = "Transfer Custom Normals"
APPLY_MODIFIERS = True


def find_pairs(scene):
    """Return (source, baked_target) pairs from the current scene."""
    scene_objects = {obj.name: obj for obj in scene.objects}
    pairs = []
    skipped = []

    for target in scene.objects:
        if target.type != "MESH" or not BAKED_SUFFIX_RE.search(target.name):
            continue

        source_name = BAKED_SUFFIX_RE.sub("", target.name)
        source = scene_objects.get(source_name)

        if source is None:
            skipped.append((target.name, f'source "{source_name}" not found'))
        elif source.type != "MESH":
            skipped.append((target.name, f'source "{source_name}" is not a mesh'))
        elif source == target:
            skipped.append((target.name, "source and target are the same object"))
        else:
            pairs.append((source, target))

    return pairs, skipped


def add_transfer_modifier(source, target):
    """Add a Data Transfer modifier configured for custom split normals."""
    # Remove only a previous modifier created by this script.
    old_modifier = target.modifiers.get(MODIFIER_NAME)
    if old_modifier is not None:
        target.modifiers.remove(old_modifier)

    modifier = target.modifiers.new(MODIFIER_NAME, "DATA_TRANSFER")
    modifier.object = source
    modifier.use_loop_data = True
    modifier.data_types_loops = {"CUSTOM_NORMAL"}
    modifier.mix_mode = "REPLACE"
    modifier.mix_factor = 1.0

    # Identical loop/vertex counts strongly indicate the baked object is a
    # topology-preserving copy. Otherwise use projected loop-normal mapping.
    same_topology = (
        len(source.data.vertices) == len(target.data.vertices)
        and len(source.data.loops) == len(target.data.loops)
        and len(source.data.polygons) == len(target.data.polygons)
    )
    modifier.loop_mapping = "TOPOLOGY" if same_topology else "POLYINTERP_LNORPROJ"
    modifier.use_object_transform = True
    return modifier, same_topology


def apply_modifier(context, target, modifier):
    """Apply one modifier while giving the operator an explicit context."""
    view_layer = context.view_layer
    if target.name not in view_layer.objects:
        raise RuntimeError("target is not available in the active view layer")

    target.hide_set(False)
    target.hide_viewport = False
    target.select_set(True)
    view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def transfer_all_custom_normals(context, apply_modifiers=APPLY_MODIFIERS):
    if context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    old_active = context.view_layer.objects.active
    old_selected = list(context.selected_objects)
    old_hidden = {}

    pairs, skipped = find_pairs(context.scene)
    completed = []
    failed = []

    try:
        bpy.ops.object.select_all(action="DESELECT")

        for source, target in pairs:
            try:
                old_hidden[target.name] = (target.hide_get(), target.hide_viewport)
                modifier, same_topology = add_transfer_modifier(source, target)

                if apply_modifiers:
                    apply_modifier(context, target, modifier)
                    target.data.update()

                completed.append(
                    {
                        "source": source.name,
                        "target": target.name,
                        "mapping": "TOPOLOGY" if same_topology else "POLYINTERP_LNORPROJ",
                        "applied": apply_modifiers,
                    }
                )
            except Exception as exc:
                failed.append((target.name, str(exc)))
            finally:
                target.select_set(False)

    finally:
        for object_name, (hidden, hide_viewport) in old_hidden.items():
            obj = context.scene.objects.get(object_name)
            if obj is not None:
                obj.hide_viewport = hide_viewport
                obj.hide_set(hidden)

        for obj in old_selected:
            if obj.name in context.view_layer.objects:
                obj.select_set(True)
        if old_active and old_active.name in context.view_layer.objects:
            context.view_layer.objects.active = old_active

    print(f"Custom-normal transfer complete: {len(completed)} succeeded")
    for item in completed:
        state = "applied" if item["applied"] else "modifier added"
        print(
            f'  {item["source"]} -> {item["target"]} '
            f'[{item["mapping"]}, {state}]'
        )
    for target_name, reason in skipped:
        print(f"  SKIPPED {target_name}: {reason}")
    for target_name, reason in failed:
        print(f"  FAILED {target_name}: {reason}")

    return {"completed": completed, "skipped": skipped, "failed": failed}


if __name__ == "__main__":
    TRANSFER_RESULT = transfer_all_custom_normals(bpy.context)
