# codex-insights

[English README](README.md)

`codex-insights` 是一个 Codex skill 仓库，核心是 `insights` 技能和它依赖的 Python 脚本，用来分析本地 Codex 会话日志并生成结构化报告。

这个报告是启发式分析，不是绝对精确的审计日志。它更适合用来发现重复主题、重试热点、验证缺口和成功闭环。

## 为什么这个仓库是 skill 形态

这个仓库的分发单位是 skill 目录，不是通用 Python 包。你主要复用的是 `insights/` 整个目录，可以直接放进 `~/.codex/skills/`。

## 仓库结构

```text
insights/
├── SKILL.md
├── agents/openai.yaml
└── scripts/
    ├── codex_insights.py
    └── run_insights.py
```

- `SKILL.md` 定义触发条件和工作流
- `agents/openai.yaml` 提供 UI 元信息
- `scripts/` 放可直接执行的实现脚本

## 作为 Skill 安装

把 `insights/` 目录复制到本地 Codex skills 目录：

```bash
mkdir -p ~/.codex/skills
cp -R insights ~/.codex/skills/
```

复制后，Codex 就可以根据 `insights/SKILL.md` 的描述自动触发这个技能。

## 在 Codex 里如何触发

下面这些提示词都适合触发该技能：

- `使用 $insights 技能，分析最近 7 天的本地 Codex 会话`
- `看下我最近一个月的 Codex 工作模式，有没有重复返工`
- `Generate a local insights report for my recent Codex sessions`

你可以显式写 `$insights`，也可以直接描述“分析最近 Codex 会话”这种意图。

## 直接运行脚本

如果你不是通过 Codex 自动触发，也可以直接在 skill 目录里运行：

```bash
python3 scripts/run_insights.py --days 30 --max-sessions 50
```

示例：

```bash
python3 scripts/run_insights.py --lang en --days 7 --max-sessions 20
python3 scripts/run_insights.py --format html --open
python3 scripts/run_insights.py --output ./reports/codex-insights
```

## 脚本默认读取哪些数据

默认会读取：

- `~/.codex/history.jsonl`
- `~/.codex/session_index.jsonl`
- `~/.codex/sessions/**/*.jsonl`

如果你的日志不在这些位置，可以显式传参：

- `--history-path`
- `--session-index-path`
- `--sessions-root`

其他常用参数：

- `--days`
- `--max-sessions`
- `--lang`
- `--format`
- `--output`
- `--open`

## 输出内容

默认输出到 `./reports/`，同时生成 Markdown 和 HTML。

报告一般包括：

1. 范围
2. 摘要
3. 会话概览
4. 重复模式
5. 摩擦点
6. 有效行为
7. 建议
8. 证据附录

仓库里还提供了一个示例报告：[`examples/sample-report.md`](examples/sample-report.md)。

## Git Connector

Git 服务地址由管理员统一配置。每个用户只保存自己的 Git 访问 Token，并使用
自己的 Token 向管理员配置的服务进行认证。用户不能单独配置服务地址，也不能把
某个用户的 Token 当作共享或全局配置提供。

## 开发

运行测试：

```bash
python3 -m unittest discover -s tests -v
```

当前测试覆盖脚本入口、基础分析逻辑和端到端输出文件生成。

## 隐私

这个 skill 会读取本地日志。对外分享报告前，最好先检查是否包含提示词、路径或环境细节等敏感信息。
