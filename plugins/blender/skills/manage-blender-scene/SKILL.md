---
name: manage-blender-scene
description: Inspect and edit the connected Blender scene through Blender MCP. Use for Blender modeling, objects, geometry, materials, nodes, UVs, lighting, animation, scene organization, exports, and Blender troubleshooting; do not use for maintaining this plugin's source code.
---

# Manage Blender scenes

Use the connected user-visible Blender instance as the working target. This is the
common Blender operating entrypoint; load specialized procedures only when needed.

## Live-session rules

- Use the connected Blender MCP for the smallest scene inspection and edit required
  by the task. Prefer dedicated tools; use generic Blender code execution only when
  no narrower tool fits.
- If MCP is unavailable, reconnect it or report the blocked operation. Do not silently
  fall back to filesystem scripts, GUI automation, background Blender, or guessed state
  unless the user explicitly requests that route.
- Inspect only the objects, materials, images, UVs, or other live data needed to identify
  and edit the target. Do not inspect viewport/rendered results by default.
- Run ordinary inspection, experiments and edits in the live instance. Put editable code
  in a Blender Text datablock. When a script is reusable, also maintain its authoritative
  copy in the matching plugin Skill's `scripts/` directory; do not create duplicate
  project-local helper copies. Do not save `.blend` unless the user requests it.
- Preserve unrelated nodes, materials, images, transforms and authored settings.
- After the requested edit, stop without screenshots, renders, temporary visual tests,
  node-by-node read-back or visual acceptance. If checking is explicitly requested,
  perform the relevant comprehensive MCP and visual checks. Otherwise perform at most
  a smallest key-object/save/error-directed check required to catch an obvious failure
  or prevent concrete data-loss/security risk, and report unperformed checking honestly.

## Specialized route

- For existing user scripts, animation/bone utilities, UV/normal cleanup, batch
  rendering, import/export or PostShot capture, consult
  [use-script-library](../use-script-library/SKILL.md) and its function catalog
  before rewriting a matching utility. Read only the matching script.
- For model-UV cell selection and noise-blended ground PBR sets, read
  [build-random-ground-material](../build-random-ground-material/SKILL.md), then use its
  bundled script and authored defaults. Preserve continuous, independently tiled UV
  sampling for each texture set.
- For other Blender tasks, apply the live-session rules directly. Do not load the
  ground-material script or impose its UV/material assumptions on unrelated work.

Blender and the existing Blender MCP installation remain native dependencies. Plugin
installation does not start Blender, enable its bridge, or grant permission to save scenes.
