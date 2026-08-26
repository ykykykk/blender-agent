# Blender Agent

Minimal Codex plugin source for reusable Blender workflows.

## Included Skill

- `build-random-ground-material`: build and validate a Blender 5.2 ground material that distributes three or four coordinated PBR texture sets with continuous region masks and per-cell sampling variation.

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

