# Blender Agent

Minimal Codex plugin source for reusable Blender workflows.

## Included Skill

- `build-random-ground-material`: randomly select PBR sets by model-UV cells, noise-blend different-material borders, and keep continuous per-set UV sampling.

## Layout

- `AGENTS.md`: shared runtime and source rules.
- `plugins/blender-agent/`: installable plugin source.
- `.agents/plugins/marketplace.json`: local marketplace entry.

## Local installation

From this repository root:

```powershell
codex plugin marketplace add .
codex plugin add blender-agent@blender-agent-local
```

Open a new Codex task after installation so plugin discovery uses a fresh session.
