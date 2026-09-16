# Blender Plugin

Minimal Codex plugin source for reusable Blender workflows.

## Included Skills

- `manage-blender-scene`: common live Blender MCP operating rules.
- `build-random-ground-material`: randomly select PBR sets by model-UV cells, noise-blend different-material borders, and keep continuous per-set UV sampling.
- `use-script-library`: [Blender 脚本总管](plugins/blender/skills/use-script-library/SKILL.md)，按[分类索引](plugins/blender/skills/use-script-library/references/catalog.md)查找动画、骨骼、网格、UV、法线、材质、渲染、导入导出与 PostShot 工具。

### Script library source

2026-09-04 从 `D:\Resources\ProductionResources\Blender_Script` 迁入并静态整理，现保留 57 个文件：52 份 Python 脚本（其中一份无扩展名）及 5 个配套文件。原目录已按要求移除；后续维护插件内的 `skills/use-script-library/scripts/library/`，不进行双向同步。逐文件入口、历史参数与内容哈希见 [inventory.md](plugins/blender/skills/use-script-library/references/inventory.md)。

脚本按代码静态阅读整理，未进行 Blender 执行或功能兼容验证；二进制 `.blend` 仅收录，未打开检查。原始脚本含旧工程参数及全局副作用，使用前按索引和实际任务适配。

## Layout

- `AGENTS.md`: shared runtime and source rules.
- `plugins/blender/`: installable plugin source.
- `.agents/plugins/marketplace.json`: local marketplace entry.

## Local installation

From this repository root:

```powershell
codex plugin marketplace add .
codex plugin add blender@blender-agent-local
```

Open a new Codex task after installation so plugin discovery uses a fresh session.

## Codex plugin source and installation

`AGENTS.md` governs this repository's maintenance. Runtime behavior is loaded from
`plugins/blender/skills/`, not from the source-root AGENTS.md in other projects.
Each consumer project stays independent.

```powershell
codex plugin marketplace add 'F:\Resources\Projects\CodexPlugins\blender'
codex plugin add 'blender@blender-agent-local'
```

After installation, start a new Codex task to pick up the installed Skill metadata.
Read only the Skill and references relevant to the task. Native applications and
MCP dependencies must be available separately; installing Skills does not prove a
live connection or grant additional permissions.
