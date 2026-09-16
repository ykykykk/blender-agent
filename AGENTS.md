# Blender plugin repository maintenance

This file governs work on this source repository. It is not a runtime instruction
entrypoint for projects that install the plugin.

## Source and installed state

- `plugins/blender/` is the installable plugin. Put reusable operating rules in its
  Skills and route detailed references/scripts from the relevant `SKILL.md`.
- `.agents/plugins/marketplace.json` registers this source. Installed Codex caches
  and user-level registrations are derived state; never edit caches as source.
- Keep consumer projects, real documents/scenes, credentials, generated outputs,
  machine-specific facts, and runtime dependencies out of reusable knowledge.
- Preserve this repository's Git history and existing uncommitted work. Do not
  create a Git repository for the containing `CodexPlugins` directory.

## Maintenance workflow

- Inspect only the manifest, Skill, implementation, and callers affected by the change.
- Preserve existing behavior and native tool/package layouts. Keep one editable source.
- Ensure runtime rules are reachable from installed Skills; adding them only to this
  file or attaching this repository as a secondary folder does not activate them elsewhere.
- Keep installation paths plugin-relative. Treat external MCP servers/applications as
  explicit dependencies; do not silently bundle another server or duplicate a registration.
- On Windows use PowerShell 7+ and UTF-8; route destructive changes through the current
  user's `.codex/hooks/fs_change.ps1`, following the user's current filesystem policy.
- For requested implementation, perform only the smallest manifest/Skill syntax check
  needed to avoid a broken installation, update the cachebuster, and reinstall.
  Tests, full builds, source/cache comparisons, live application checks, screenshots,
  and fresh-session acceptance run only when explicitly requested or required by a
  concrete destructive/data-loss/security risk. Do not claim checks that were not run.
- Do not commit, push, publish, or widen permissions unless the user requests it.

## Repository-specific constraints

- `manage-blender-scene` owns common live-session rules; `build-random-ground-material` owns the specialized UV/PBR algorithm. Preserve the existing material script and its authored defaults.
