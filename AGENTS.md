# Blender Agent

## Runtime behavior

- Inspect the connected live Blender scene, active object, material, images, and rendered or viewport result before claiming success.
- Run ordinary inspection, experiments, and edits in the live Blender instance. Do not save a `.blend` file or create filesystem helper scripts unless the user explicitly requests a persistent deliverable.
- Preserve unrelated nodes, materials, images, transforms, and user-authored settings. Make the smallest change that satisfies the active Skill.
- Validate both the node graph and the visible material result; file or node existence alone is not completion proof.

## Source behavior

- This repository is the authoritative editable source. Installed plugin caches are derived state and must not be edited directly.
- Put triggered Blender procedures in focused Skills. Add scripts, assets, hooks, or integrations only when a demonstrated workflow needs them.

