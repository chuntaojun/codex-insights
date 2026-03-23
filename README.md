# codex-insights

[![CI](https://github.com/chuntaojun/codex-insights/actions/workflows/ci.yml/badge.svg)](https://github.com/chuntaojun/codex-insights/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

`codex-insights` is a Codex skill repository. It packages the `insights` skill plus bundled Python scripts that analyze local Codex session artifacts and generate a structured report.

The report is heuristic-first: useful for spotting repeated themes, retry hotspots, verification gaps, and successful delivery loops, but not intended to be a perfect audit log.

中文说明：`codex-insights` 是一个 Codex skill 仓库，核心是 `insights` 技能和它依赖的脚本。它会分析本地 Codex 会话日志，生成结构化复盘报告。

## Why This Repo

This repository is designed for Codex skill distribution, not as a generic Python package. The main unit of reuse is the `insights/` skill folder, which you can drop into `~/.codex/skills/`.

中文说明：这个仓库的分发单位是 skill 目录，不是通用 Python 包。你主要会复用 `insights/` 整个目录。

## Repository Layout

```text
insights/
├── SKILL.md
├── agents/openai.yaml
└── scripts/
    ├── codex_insights.py
    └── run_insights.py
```

中文说明：`SKILL.md` 负责定义触发条件和工作流，`agents/openai.yaml` 负责 UI 元信息，`scripts/` 里是可直接执行的实现脚本。

## Install As A Skill

Copy the `insights/` folder into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -R insights ~/.codex/skills/
```

After that, Codex can trigger the skill when the task matches the description in `insights/SKILL.md`.

中文说明：把 `insights/` 目录复制到 `~/.codex/skills/` 之后，Codex 就能按技能描述自动触发它。

## Trigger From Codex

Example prompts that should trigger this skill:

- `使用 $insights 技能，分析最近 7 天的本地 Codex 会话`
- `看下我最近一个月的 Codex 工作模式，有没有重复返工`
- `Generate a local insights report for my recent Codex sessions`

中文说明：你既可以显式写 `$insights`，也可以直接描述“分析最近 Codex 会话”这类意图。

## Run The Bundled Script Directly

From the skill directory:

```bash
python3 scripts/run_insights.py --days 30 --max-sessions 50
```

Examples:

```bash
python3 scripts/run_insights.py --lang en --days 7 --max-sessions 20
python3 scripts/run_insights.py --format html --open
python3 scripts/run_insights.py --output ./reports/codex-insights
```

中文说明：如果你不是通过 Codex 触发 skill，也可以直接跑脚本生成报告。

## What The Skill Reads

By default the bundled script reads:

- `~/.codex/history.jsonl`
- `~/.codex/session_index.jsonl`
- `~/.codex/sessions/**/*.jsonl`

You can override those paths with flags:

- `--history-path`
- `--session-index-path`
- `--sessions-root`

Other useful flags:

- `--days`
- `--max-sessions`
- `--lang`
- `--format`
- `--output`
- `--open`

中文说明：默认数据源是 `~/.codex` 下的历史和会话文件；如果你的日志位置不同，可以显式传路径。

## Output

Reports are written to `./reports/` by default and include:

1. Scope
2. Summary
3. Session Overview
4. Repeated Patterns
5. Frictions
6. Effective Behaviors
7. Recommendations
8. Evidence Appendix

A synthetic example is available at [`examples/sample-report.md`](examples/sample-report.md).

中文说明：默认输出是 Markdown 和 HTML。仓库里还放了一个示例报告，方便快速判断产出结构。

## Development

Run tests:

```bash
python3 -m unittest discover -s tests -v
```

中文说明：当前测试覆盖的是脚本入口、基础分析逻辑和端到端输出文件生成。

## Privacy

This skill works on local files. Review generated reports before sharing them externally, because session prompts, paths, and environment details may be sensitive.

中文说明：报告基于本地日志生成，分享前最好先检查是否包含路径、提示词或环境细节等敏感信息。
