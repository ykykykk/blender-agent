---
name: manage-blender-scene
description: Inspect and edit the connected Blender scene, including modeling, nodes, materials, animation and export.
---

# Blender

Work in the intended live Blender instance. Use structured tools or Blender Python,
whichever fits the task. Inspect enough state to identify the target and preserve
unrelated datablocks. Keep editable in-app code in an unsaved Text datablock;
save a `.blend` or external helper when requested as part of the deliverable.

With the multi-instance MCP, list instances and select an unambiguous target before
commands. Respect manual reservations and other clients' claims. Release a claim
when finished, including read-only tasks. Refresh targets if the file/session changes.
Use current node/socket schemas where names or types are uncertain. Do not bypass
read-only library restrictions. Transactional patches, when used, require valid
revisions and validation before apply.

Make node graphs readable with meaningful grouping and spacing. Choose layout to
suit the graph; fixed frame counts and geometric rules are unnecessary. Check live
or visual results when needed to establish the requested outcome (`get_viewport_screenshot`
for 3D views; `get_node_editor_screenshot` in v1.20.0+ for framed node trees/nodes).

## Thin MCP profile (v1.20.0)

`blender` runs with `BLENDER_MCP_TOOL_PROFILE=thin` (**18 curated tools**):
- **Instances**: `list_blender_instances`, `claim_blender_instance`, `get_active_blender_instance`, `release_blender_instance` (abandoned registrations expire after 6h in v1.20.0)
- **Inspect & verify**: `get_scene_info`, `get_object_info`, `inspect_evaluated_mesh`, `get_runtime_automation_context`, `get_viewport_screenshot`, `get_node_editor_screenshot`
- **Execute**: `execute_blender_code` (use `bpy` batches + `transaction=True` rather than per-step wrappers)
- **Node graphs**: `get_node_editor_context`, `list_node_trees`, `query_node_graph`, `get_node_type_schema`, `validate_node_tree_patch`, `apply_node_tree_patch`, `modify_verify_save`

Set `BLENDER_MCP_TOOL_PROFILE=full` (or `BLENDER_MCP_EXTRA_TOOLS=tool1,tool2`) in
`mcp_config.json` when external asset providers (PolyHaven/Sketchfab/Rodin/Hunyuan),
doc lookups, or dependency-relink tools are needed.

Useful resources, loaded when relevant:
- [Existing script library](../use-script-library/SKILL.md): animation, UV, import/export and capture utilities.
- [Ground PBR material](../build-random-ground-material/SKILL.md): UV-cell texture mixing and its tested script.
