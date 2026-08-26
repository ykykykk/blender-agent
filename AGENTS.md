# Blender Agent

## Runtime behavior

- Use the connected Blender MCP by default for scene inspection, edits, script execution, screenshots, rendering, and validation. Prefer dedicated MCP tools; use generic Blender code execution only when no narrower MCP tool fits.
- If Blender MCP is unavailable, reconnect it or report the blocked live operation. Do not silently fall back to filesystem scripts, UI automation, background Blender, or guessed scene state unless the user explicitly requests that route.
- Inspect the connected live Blender scene, active object, material, images, and rendered or viewport result before claiming success.
- Run ordinary inspection, experiments, and edits in the live Blender instance. Do not save a `.blend` file or create filesystem helper scripts unless the user explicitly requests a persistent deliverable.
- Preserve unrelated nodes, materials, images, transforms, and user-authored settings. Make the smallest change that satisfies the active Skill.
- Validate both the node graph and the visible material result; file or node existence alone is not completion proof.

## Source behavior

- This repository is the authoritative editable source. Installed plugin caches are derived state and must not be edited directly.
- Put triggered Blender procedures in focused Skills. Add scripts, assets, hooks, or integrations only when a demonstrated workflow needs them.
