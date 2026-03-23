from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from typing import Any


UTC = timezone.utc
DEFAULT_CODEX_HOME = Path.home() / ".codex"
DEFAULT_OUTPUT_DIR = Path.cwd() / "reports"

CORRECTION_PATTERNS = (
    "改错了",
    "改错",
    "不要每次都问我",
    "不需要问我",
    "不是这个意思",
    "你错了",
    "重新",
    "不应该",
    "调整下",
    "fix this",
    "wrong",
    "try again",
    "redo",
)
CONTINUATION_PATTERNS = ("继续", "continue")
VERIFY_PATTERNS = (
    "go test",
    "pytest",
    "cargo test",
    "npm test",
    "pnpm test",
    "curl",
    "git diff",
    "git status",
    "health",
)
EXPLORE_PREFIXES = ("rg ", "sed ", "ls", "find ", "cat ", "wc ", "head ", "tail ")
IMPLEMENT_PREFIXES = ("gofmt ", "go run", "npm run", "cargo fmt", "cargo run", "python3 ", "apply_patch")
RETRY_IGNORE_PREFIXES = ("sed ", "ls", "cat ", "find ", "wc ", "head ", "tail ", "rg ")
THEME_STOPWORDS = {
    "请",
    "帮",
    "帮忙",
    "看下",
    "看看",
    "这个",
    "那个",
    "一下",
    "现在",
    "然后",
    "这里",
    "可以",
    "继续",
    "处理",
    "功能",
    "逻辑",
    "能力",
    "问题",
    "实现",
    "需要",
    "report",
    "local",
    "recent",
    "this",
    "that",
    "with",
}
TRANSLATIONS = {
    "zh": {
        "title": "Codex Insights 报告",
        "subtitle": "基于本地 Codex 会话日志的启发式分析。",
        "scope": "范围",
        "summary": "摘要",
        "session_overview": "会话概览",
        "repeated_patterns": "重复模式",
        "frictions": "摩擦点",
        "effective_behaviors": "有效行为",
        "recommendations": "建议",
        "evidence_appendix": "证据附录",
        "generated_at": "生成时间",
        "window": "时间窗口",
        "sessions_analysed": "分析会话数",
        "session_cap": "会话上限",
        "data_sources": "数据源",
        "summary_1": "最近 {days} 天共分析 {count} 个会话。",
        "summary_2": "{count} 个会话出现了明确的用户纠正信号。",
        "summary_3": "{count} 个会话存在实现动作但没有清晰验证信号。",
        "summary_4": "{count} 个会话形成了 plan -> implementation -> verification 的完整闭环。",
        "summary_5": "平均每个会话触发 {count} 次工具调用。",
        "no_sessions": "没有匹配到指定时间窗口内的会话。",
        "no_patterns": "没有发现高置信度的跨会话重复主题。",
        "no_retries": "没有发现明显的高频重试命令。",
        "no_friction": "没有发现高置信度的摩擦模式。",
        "no_success": "没有发现完整闭环样本。",
        "generated_report": "报告已生成",
        "warning_no_opener": "没有可用的图形化打开器，报告已生成：{path}",
        "warning_open_failed": "打开报告失败：{error}",
        "repeated_theme": "重复主题",
        "retry_command": "重试命令",
        "rework_sessions": "返工较重的会话",
        "missing_verification": "缺少验证的会话",
        "over_exploration": "过度探索的会话",
        "success_sessions": "闭环较好的会话",
        "theme": "主题",
        "started": "开始时间",
        "tools": "工具调用",
        "verify": "验证",
        "plan": "计划更新",
        "corrections": "纠正",
        "path": "原始文件",
        "sources_value": "`history.jsonl`、`session_index.jsonl`、`sessions/**/*.jsonl`",
    },
    "en": {
        "title": "Codex Insights Report",
        "subtitle": "Heuristic analysis of local Codex session logs.",
        "scope": "Scope",
        "summary": "Summary",
        "session_overview": "Session Overview",
        "repeated_patterns": "Repeated Patterns",
        "frictions": "Frictions",
        "effective_behaviors": "Effective Behaviors",
        "recommendations": "Recommendations",
        "evidence_appendix": "Evidence Appendix",
        "generated_at": "Generated at",
        "window": "Window",
        "sessions_analysed": "Sessions analysed",
        "session_cap": "Session cap",
        "data_sources": "Data sources",
        "summary_1": "Analysed {count} sessions from the last {days} days.",
        "summary_2": "{count} sessions contained explicit user correction signals.",
        "summary_3": "{count} sessions performed implementation work without clear verification.",
        "summary_4": "{count} sessions formed a full plan -> implementation -> verification loop.",
        "summary_5": "Average tool calls per session: {count}.",
        "no_sessions": "No sessions matched the requested time window.",
        "no_patterns": "No high-confidence repeated cross-session theme was found.",
        "no_retries": "No obvious retry-heavy command was found.",
        "no_friction": "No high-confidence friction pattern was found.",
        "no_success": "No successful closed-loop session was found.",
        "generated_report": "Report generated",
        "warning_no_opener": "No GUI opener found. Report generated at {path}",
        "warning_open_failed": "Failed to open report: {error}",
        "repeated_theme": "Repeated theme",
        "retry_command": "Retry command",
        "rework_sessions": "Rework-heavy sessions",
        "missing_verification": "Missing verification sessions",
        "over_exploration": "Over-exploration sessions",
        "success_sessions": "Successful sessions",
        "theme": "Theme",
        "started": "Started",
        "tools": "Tool calls",
        "verify": "Verification",
        "plan": "Plan updates",
        "corrections": "Corrections",
        "path": "Raw file",
        "sources_value": "`history.jsonl`, `session_index.jsonl`, `sessions/**/*.jsonl`",
    },
}


@dataclass
class HistoryEntry:
    session_id: str
    ts: int
    text: str
    normalized: str


@dataclass
class SessionStats:
    session_id: str
    raw_path: Path
    started_at: datetime | None = None
    cwd: str = ""
    source: str = ""
    cli_version: str = ""
    thread_name: str = ""
    user_entries: list[HistoryEntry] = field(default_factory=list)
    user_messages: int = 0
    assistant_messages: int = 0
    assistant_finals: int = 0
    commentary_messages: int = 0
    plan_updates: int = 0
    subagent_calls: int = 0
    tool_calls: int = 0
    tool_failures: int = 0
    distinct_tools: set[str] = field(default_factory=set)
    command_counts: Counter[str] = field(default_factory=Counter)
    failed_commands: Counter[str] = field(default_factory=Counter)
    verification_signals: int = 0
    exploration_actions: int = 0
    implementation_actions: int = 0
    correction_signals: int = 0
    continue_signals: int = 0
    last_ts: datetime | None = None

    @property
    def session_theme(self) -> str:
        for entry in self.user_entries:
            if is_informative_prompt(entry.normalized):
                return shorten(entry.text, 80)
        return self.thread_name or self.session_id

    @property
    def is_rework_heavy(self) -> bool:
        return self.correction_signals + self.continue_signals >= 2

    @property
    def is_missing_verification(self) -> bool:
        return self.implementation_actions > 0 and self.verification_signals == 0

    @property
    def is_over_exploration(self) -> bool:
        landing = self.implementation_actions + self.verification_signals
        return self.exploration_actions >= 8 and self.exploration_actions >= max(landing * 3, 8)

    @property
    def is_success_loop(self) -> bool:
        return self.plan_updates > 0 and self.implementation_actions > 0 and self.verification_signals > 0


@dataclass
class InsightsReport:
    generated_at: datetime
    lang: str
    days: int
    max_sessions: int
    sessions: list[SessionStats]
    repeated_themes: list[tuple[str, int, int]]
    retry_commands: list[tuple[str, int, int]]
    rework_sessions: list[SessionStats]
    missing_verification_sessions: list[SessionStats]
    over_exploration_sessions: list[SessionStats]
    success_sessions: list[SessionStats]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate local insights reports from Codex session logs.")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--max-sessions", type=int, default=50)
    parser.add_argument("--lang", choices=("zh", "en"), default="zh")
    parser.add_argument("--history-path", default=str(DEFAULT_CODEX_HOME / "history.jsonl"))
    parser.add_argument("--session-index-path", default=str(DEFAULT_CODEX_HOME / "session_index.jsonl"))
    parser.add_argument("--sessions-root", default=str(DEFAULT_CODEX_HOME / "sessions"))
    parser.add_argument("--format", choices=("markdown", "html", "both"), default="both")
    parser.add_argument("--output", default="", help="Output file path or base path.")
    parser.add_argument("--open", action="store_true", help="Open the generated report in the system browser.")
    return parser


def entrypoint(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output_paths = resolve_output_paths(args.output, args.format)

    history = load_history(Path(args.history_path))
    session_index = load_session_index(Path(args.session_index_path))
    session_files = discover_session_files(Path(args.sessions_root), args.max_sessions * 3)
    sessions = parse_sessions(session_files, history, session_index, args.days, args.max_sessions)

    if not sessions:
        print(t(args.lang, "no_sessions"))
        return 1

    report = analyze_sessions(sessions, args.days, args.max_sessions, args.lang)
    write_outputs(report, output_paths)
    for path in output_paths.values():
        print(f"{t(args.lang, 'generated_report')}: {path}")
    if args.open:
        open_report(select_open_target(output_paths), args.lang)
    return 0


def default_output_base() -> Path:
    stamp = datetime.now(UTC).astimezone().strftime("%Y%m%d-%H%M")
    return DEFAULT_OUTPUT_DIR / f"codex-insights-{stamp}"


def resolve_output_paths(raw_output: str, output_format: str) -> dict[str, Path]:
    if raw_output:
        candidate = Path(raw_output)
        if output_format == "markdown":
            return {"markdown": ensure_suffix(candidate, ".md")}
        if output_format == "html":
            return {"html": ensure_suffix(candidate, ".html")}
        if candidate.suffix in {".md", ".html"}:
            candidate = candidate.with_suffix("")
        return {
            "markdown": ensure_suffix(candidate, ".md"),
            "html": ensure_suffix(candidate, ".html"),
        }

    base = default_output_base()
    if output_format == "markdown":
        return {"markdown": base.with_suffix(".md")}
    if output_format == "html":
        return {"html": base.with_suffix(".html")}
    return {"markdown": base.with_suffix(".md"), "html": base.with_suffix(".html")}


def ensure_suffix(path: Path, suffix: str) -> Path:
    return path if path.suffix == suffix else path.with_suffix(suffix)


def select_open_target(output_paths: dict[str, Path]) -> Path:
    if "html" in output_paths:
        return output_paths["html"]
    return output_paths["markdown"]


def write_outputs(report: InsightsReport, output_paths: dict[str, Path]) -> None:
    rendered = {
        "markdown": render_markdown(report),
        "html": render_html(report),
    }
    for kind, path in output_paths.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered[kind], encoding="utf-8")


def open_report(path: Path, lang: str) -> None:
    opener = shutil.which("open") or shutil.which("xdg-open")
    if not opener:
        print(t(lang, "warning_no_opener", path=path))
        return
    try:
        subprocess.run([opener, str(path)], check=True)
    except subprocess.CalledProcessError as exc:
        print(t(lang, "warning_open_failed", error=exc))


def load_history(path: Path) -> dict[str, list[HistoryEntry]]:
    sessions: dict[str, list[HistoryEntry]] = defaultdict(list)
    if not path.exists():
        return sessions

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip():
            continue
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        session_id = str(obj.get("session_id", "")).strip()
        text = str(obj.get("text", "")).strip()
        ts = int(obj.get("ts", 0))
        if not session_id or not text:
            continue
        sessions[session_id].append(
            HistoryEntry(
                session_id=session_id,
                ts=ts,
                text=text,
                normalized=normalize_text(text),
            )
        )

    for entries in sessions.values():
        entries.sort(key=lambda item: item.ts)
    return sessions


def load_session_index(path: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    if not path.exists():
        return mapping

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip():
            continue
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        session_id = str(obj.get("id", "")).strip()
        thread_name = str(obj.get("thread_name", "")).strip()
        if session_id and thread_name:
            mapping[session_id] = thread_name
    return mapping


def discover_session_files(root: Path, limit: int) -> list[Path]:
    if not root.exists():
        return []
    files = sorted(root.rglob("*.jsonl"))
    return files[-limit:]


def parse_sessions(
    paths: list[Path],
    history: dict[str, list[HistoryEntry]],
    session_index: dict[str, str],
    days: int,
    max_sessions: int,
) -> list[SessionStats]:
    cutoff = datetime.now(UTC) - timedelta(days=days)
    deduped: dict[str, SessionStats] = {}

    for path in reversed(paths):
        stats = parse_session_file(path, history, session_index)
        if not stats or not stats.started_at or stats.started_at < cutoff:
            continue
        current = deduped.get(stats.session_id)
        if current is None or score_session(stats) >= score_session(current):
            deduped[stats.session_id] = stats

    return sorted(
        deduped.values(),
        key=lambda item: item.started_at or datetime.min.replace(tzinfo=UTC),
        reverse=True,
    )[:max_sessions]


def parse_session_file(
    path: Path,
    history: dict[str, list[HistoryEntry]],
    session_index: dict[str, str],
) -> SessionStats | None:
    call_map: dict[str, tuple[str, str]] = {}
    stats: SessionStats | None = None

    with path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                obj = json.loads(raw_line)
            except json.JSONDecodeError:
                continue

            event_ts = parse_iso_ts(obj.get("timestamp"))
            if event_ts and stats:
                if not stats.started_at:
                    stats.started_at = event_ts
                stats.last_ts = event_ts

            if obj.get("type") == "session_meta":
                payload = obj.get("payload", {})
                session_id = str(payload.get("id", "")).strip()
                if not session_id:
                    continue
                stats = SessionStats(
                    session_id=session_id,
                    raw_path=path,
                    started_at=parse_iso_ts(payload.get("timestamp")) or event_ts,
                    cwd=str(payload.get("cwd", "")),
                    source=str(payload.get("source", "")),
                    cli_version=str(payload.get("cli_version", "")),
                    thread_name=session_index.get(session_id, ""),
                    user_entries=list(history.get(session_id, [])),
                )
                stats.user_messages = len(stats.user_entries)
                apply_user_signal_counts(stats)
                continue

            if not stats:
                continue

            if obj.get("type") == "event_msg":
                payload = obj.get("payload", {})
                payload_type = payload.get("type")
                if payload_type == "agent_message":
                    stats.commentary_messages += 1
                continue

            if obj.get("type") != "response_item":
                continue

            payload = obj.get("payload", {})
            payload_type = payload.get("type")

            if payload_type == "function_call":
                tool_name = str(payload.get("name", "")).strip()
                call_id = str(payload.get("call_id", "")).strip()
                command = ""
                if tool_name == "exec_command":
                    command = extract_command_from_arguments(payload.get("arguments", ""))
                    normalized_command = normalize_command(command)
                    if normalized_command:
                        stats.command_counts[normalized_command] += 1
                        if is_verification_command(command):
                            stats.verification_signals += 1
                        if is_exploration_command(command):
                            stats.exploration_actions += 1
                        if is_implementation_command(command):
                            stats.implementation_actions += 1
                elif tool_name == "apply_patch":
                    stats.implementation_actions += 1
                elif tool_name == "update_plan":
                    stats.plan_updates += 1
                elif tool_name in {"spawn_agent", "send_input", "wait_agent", "close_agent", "resume_agent"}:
                    stats.subagent_calls += 1

                if call_id:
                    call_map[call_id] = (tool_name, normalize_command(command))
                if tool_name:
                    stats.distinct_tools.add(tool_name)
                    stats.tool_calls += 1
                continue

            if payload_type == "function_call_output":
                call_id = str(payload.get("call_id", "")).strip()
                output = str(payload.get("output", ""))
                tool_name, command = call_map.get(call_id, ("", ""))
                exit_code = extract_exit_code(output)
                if exit_code not in (None, 0):
                    stats.tool_failures += 1
                    if tool_name == "exec_command" and command:
                        stats.failed_commands[command] += 1
                continue

            if payload_type == "message" and payload.get("role") == "assistant":
                stats.assistant_messages += 1
                if payload.get("phase") == "final":
                    stats.assistant_finals += 1

    return stats


def apply_user_signal_counts(stats: SessionStats) -> None:
    for entry in stats.user_entries:
        if contains_correction_signal(entry.normalized):
            stats.correction_signals += 1
        if contains_continuation_signal(entry.normalized):
            stats.continue_signals += 1


def score_session(stats: SessionStats) -> int:
    return (
        stats.tool_calls
        + stats.plan_updates * 3
        + stats.verification_signals * 4
        + stats.implementation_actions * 3
        + stats.user_messages
    )


def analyze_sessions(sessions: list[SessionStats], days: int, max_sessions: int, lang: str) -> InsightsReport:
    retry_counts: Counter[str] = Counter()
    retry_failures: Counter[str] = Counter()
    for session in sessions:
        for command, count in session.command_counts.items():
            failures = session.failed_commands.get(command, 0)
            if is_retry_candidate(command, failures, count):
                retry_counts[command] += count
                retry_failures[command] += failures

    repeated_themes = cluster_session_themes(sessions)[:10]
    retry_commands = [
        (command, retry_counts[command], retry_failures[command])
        for command, _ in sorted(
            retry_counts.items(),
            key=lambda item: (retry_failures[item[0]], item[1]),
            reverse=True,
        )[:10]
    ]
    rework_sessions = sorted(
        [session for session in sessions if session.is_rework_heavy],
        key=lambda item: (item.correction_signals + item.continue_signals, item.tool_failures),
        reverse=True,
    )[:10]
    missing_verification_sessions = [session for session in sessions if session.is_missing_verification][:10]
    over_exploration_sessions = [session for session in sessions if session.is_over_exploration][:10]
    success_sessions = sorted(
        [session for session in sessions if session.is_success_loop],
        key=lambda item: (item.verification_signals, item.implementation_actions, item.plan_updates),
        reverse=True,
    )[:10]

    return InsightsReport(
        generated_at=datetime.now(UTC),
        lang=lang,
        days=days,
        max_sessions=max_sessions,
        sessions=sessions,
        repeated_themes=repeated_themes,
        retry_commands=retry_commands,
        rework_sessions=rework_sessions,
        missing_verification_sessions=missing_verification_sessions,
        over_exploration_sessions=over_exploration_sessions,
        success_sessions=success_sessions,
    )


def compute_metrics(report: InsightsReport) -> dict[str, float | int]:
    total_sessions = len(report.sessions)
    avg_tools = round(sum(session.tool_calls for session in report.sessions) / total_sessions, 1) if total_sessions else 0
    return {
        "total_sessions": total_sessions,
        "with_corrections": sum(1 for session in report.sessions if session.correction_signals > 0),
        "with_verification_gap": len(report.missing_verification_sessions),
        "success_loops": len(report.success_sessions),
        "avg_tools": avg_tools,
    }


def render_markdown(report: InsightsReport) -> str:
    lang = report.lang
    metrics = compute_metrics(report)
    parts = [
        f"# {t(lang, 'title')}",
        "",
        t(lang, "subtitle"),
        "",
        f"## {t(lang, 'scope')}",
        "",
        f"- {t(lang, 'generated_at')}: {report.generated_at.astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')}",
        f"- {t(lang, 'window')}: {report.days}",
        f"- {t(lang, 'sessions_analysed')}: {metrics['total_sessions']}",
        f"- {t(lang, 'session_cap')}: {report.max_sessions}",
        f"- {t(lang, 'data_sources')}: {t(lang, 'sources_value')}",
        "",
        f"## {t(lang, 'summary')}",
        "",
        f"- {t(lang, 'summary_1', count=metrics['total_sessions'], days=report.days)}",
        f"- {t(lang, 'summary_2', count=metrics['with_corrections'])}",
        f"- {t(lang, 'summary_3', count=metrics['with_verification_gap'])}",
        f"- {t(lang, 'summary_4', count=metrics['success_loops'])}",
        f"- {t(lang, 'summary_5', count=metrics['avg_tools'])}",
        "",
        f"## {t(lang, 'session_overview')}",
        "",
    ]
    parts.extend(render_session_rows(report.sessions[:10], lang))
    parts.extend(
        [
            "",
            f"## {t(lang, 'repeated_patterns')}",
            "",
        ]
    )
    if report.repeated_themes:
        parts.extend(
            f"- {t(lang, 'repeated_theme')}: `{label}` | sessions={sessions} | mentions={count}"
            for label, count, sessions in report.repeated_themes
        )
    else:
        parts.append(f"- {t(lang, 'no_patterns')}")
    if report.retry_commands:
        parts.append("")
        parts.extend(
            f"- {t(lang, 'retry_command')}: `{command}` | calls={count} | failures={failures}"
            for command, count, failures in report.retry_commands
        )
    else:
        parts.extend(["", f"- {t(lang, 'no_retries')}"])

    parts.extend(["", f"## {t(lang, 'frictions')}", ""])
    friction_lines = build_friction_lines(report, lang)
    parts.extend(friction_lines or [f"- {t(lang, 'no_friction')}"])

    parts.extend(["", f"## {t(lang, 'effective_behaviors')}", ""])
    success_lines = build_success_lines(report, lang)
    parts.extend(success_lines or [f"- {t(lang, 'no_success')}"])

    parts.extend(["", f"## {t(lang, 'recommendations')}", ""])
    parts.extend(f"- {line}" for line in build_recommendations(report, lang))

    parts.extend(["", f"## {t(lang, 'evidence_appendix')}", ""])
    parts.extend(render_evidence(report, lang))
    return "\n".join(parts).strip() + "\n"


def render_session_rows(sessions: list[SessionStats], lang: str) -> list[str]:
    if not sessions:
        return [f"- {t(lang, 'no_sessions')}"]
    rows = []
    for session in sessions:
        started = session.started_at.astimezone().strftime("%Y-%m-%d %H:%M") if session.started_at else "n/a"
        rows.append(
            f"- {t(lang, 'theme')}: `{session.session_theme}` | "
            f"{t(lang, 'started')}: {started} | "
            f"{t(lang, 'tools')}: {session.tool_calls} | "
            f"{t(lang, 'verify')}: {session.verification_signals} | "
            f"{t(lang, 'plan')}: {session.plan_updates} | "
            f"{t(lang, 'corrections')}: {session.correction_signals} | "
            f"{t(lang, 'path')}: `{session.raw_path}`"
        )
    return rows


def build_friction_lines(report: InsightsReport, lang: str) -> list[str]:
    lines: list[str] = []
    for session in report.rework_sessions[:5]:
        lines.append(
            f"- {t(lang, 'rework_sessions')}: `{session.session_theme}` | corrections={session.correction_signals} | continues={session.continue_signals}"
        )
    for session in report.missing_verification_sessions[:5]:
        lines.append(
            f"- {t(lang, 'missing_verification')}: `{session.session_theme}` | implementation={session.implementation_actions} | verification={session.verification_signals}"
        )
    for session in report.over_exploration_sessions[:5]:
        lines.append(
            f"- {t(lang, 'over_exploration')}: `{session.session_theme}` | exploration={session.exploration_actions} | landing={session.implementation_actions + session.verification_signals}"
        )
    return lines


def build_success_lines(report: InsightsReport, lang: str) -> list[str]:
    lines: list[str] = []
    for session in report.success_sessions[:5]:
        lines.append(
            f"- {t(lang, 'success_sessions')}: `{session.session_theme}` | plans={session.plan_updates} | implementation={session.implementation_actions} | verification={session.verification_signals}"
        )
    return lines


def build_recommendations(report: InsightsReport, lang: str) -> list[str]:
    theme_labels = [label for label, _, _ in report.repeated_themes[:2]]
    top_theme = ", ".join(theme_labels) if theme_labels else ""
    top_retry = report.retry_commands[0][0] if report.retry_commands else ""
    if lang == "zh":
        lines = [
            f"把重复主题 {top_theme or '整理出的高频任务'} 沉淀成模板、skill 或项目文档，减少重复发现成本。",
            "把验证步骤固定到收尾流程里，至少留下测试、curl、构建或 diff 证据之一。",
            "出现用户纠正时先复述当前假设和边界，再继续实现，避免边改边猜。",
        ]
        if top_retry:
            lines.append(f"把高频重试命令 `{top_retry}` 收敛成 helper 脚本，减少机械重跑。")
        return lines

    lines = [
        f"Turn recurring themes like {top_theme or 'the top repeated tasks'} into templates, skills, or project docs.",
        "Make verification a default closeout step and keep at least one artifact such as tests, curl output, a build, or a diff.",
        "When the user corrects direction, restate the active assumption before continuing implementation.",
    ]
    if top_retry:
        lines.append(f"Wrap retry-heavy commands like `{top_retry}` in a helper script.")
    return lines


def render_evidence(report: InsightsReport, lang: str) -> list[str]:
    lines: list[str] = []
    groups = [
        (t(lang, "rework_sessions"), report.rework_sessions),
        (t(lang, "missing_verification"), report.missing_verification_sessions),
        (t(lang, "over_exploration"), report.over_exploration_sessions),
        (t(lang, "success_sessions"), report.success_sessions),
    ]
    for label, sessions in groups:
        lines.append(f"### {label}")
        lines.append("")
        if not sessions:
            lines.append("- none")
            lines.append("")
            continue
        for session in sessions[:5]:
            started = session.started_at.astimezone().strftime("%Y-%m-%d %H:%M") if session.started_at else "n/a"
            lines.append(
                f"- `{session.session_theme}` | {t(lang, 'started')}: {started} | "
                f"{t(lang, 'tools')}: {session.tool_calls} | {t(lang, 'path')}: `{session.raw_path}`"
            )
        lines.append("")
    return lines


def render_html(report: InsightsReport) -> str:
    markdown = render_markdown(report)
    paragraphs = []
    for block in markdown.split("\n\n"):
        stripped = block.strip()
        if not stripped:
            continue
        if stripped.startswith("# "):
            paragraphs.append(f"<h1>{escape(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            paragraphs.append(f"<h2>{escape(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            paragraphs.append(f"<h3>{escape(stripped[4:])}</h3>")
        else:
            items = [line[2:] for line in stripped.splitlines() if line.startswith("- ")]
            if items and len(items) == len(stripped.splitlines()):
                paragraphs.append("<ul>" + "".join(f"<li>{htmlize_inline_code(item)}</li>" for item in items) + "</ul>")
            else:
                paragraphs.append(f"<p>{htmlize_inline_code(stripped)}</p>")
    return f"""<!doctype html>
<html lang="{escape(report.lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(t(report.lang, "title"))}</title>
  <style>
    :root {{
      --bg: #f5f1e8;
      --panel: rgba(255, 255, 255, 0.84);
      --text: #1f2421;
      --muted: #56615b;
      --accent: #8f2d1c;
      --line: rgba(31, 36, 33, 0.12);
      --shadow: 0 18px 40px rgba(31, 36, 33, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      color: var(--text);
      background:
        radial-gradient(circle at top left, rgba(143, 45, 28, 0.14), transparent 32%),
        radial-gradient(circle at right 20%, rgba(46, 107, 89, 0.14), transparent 28%),
        linear-gradient(180deg, #f8f4ec 0%, #eee4d3 100%);
    }}
    main {{
      max-width: 980px;
      margin: 0 auto;
      padding: 40px 20px 72px;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 28px;
      box-shadow: var(--shadow);
      backdrop-filter: blur(14px);
    }}
    h1, h2, h3 {{ line-height: 1.15; }}
    h1 {{ margin: 0 0 16px; font-size: clamp(2rem, 4vw, 3.25rem); }}
    h2 {{
      margin-top: 28px;
      padding-top: 20px;
      border-top: 1px solid var(--line);
      font-size: 1.4rem;
    }}
    h3 {{ margin: 18px 0 8px; font-size: 1.05rem; color: var(--accent); }}
    p, li {{ font-size: 1rem; line-height: 1.7; }}
    ul {{ padding-left: 20px; }}
    code {{
      padding: 0.1rem 0.35rem;
      border-radius: 6px;
      background: rgba(31, 36, 33, 0.08);
      font-size: 0.95em;
    }}
  </style>
</head>
<body>
  <main>
    <section class="panel">
      {''.join(paragraphs)}
    </section>
  </main>
</body>
</html>
"""


def cluster_session_themes(sessions: list[SessionStats]) -> list[tuple[str, int, int]]:
    clusters: list[dict[str, Any]] = []
    for session in sessions:
        tokens = extract_theme_tokens(session.session_theme)
        if not tokens:
            continue
        matched = None
        for cluster in clusters:
            if jaccard(tokens, cluster["tokens"]) >= 0.2:
                matched = cluster
                break
        if matched is None:
            clusters.append(
                {
                    "tokens": set(tokens),
                    "count": max(1, len(session.user_entries)),
                    "sessions": {session.session_id},
                    "label": build_theme_label(session.session_theme, tokens),
                }
            )
            continue
        matched["tokens"].update(tokens)
        matched["count"] += max(1, len(session.user_entries))
        matched["sessions"].add(session.session_id)
        candidate = build_theme_label(session.session_theme, tokens)
        if len(candidate) < len(matched["label"]):
            matched["label"] = candidate

    ranked = sorted(
        (
            (cluster["label"], cluster["count"], len(cluster["sessions"]))
            for cluster in clusters
            if len(cluster["sessions"]) > 1
        ),
        key=lambda item: (item[2], item[1]),
        reverse=True,
    )
    return ranked


def extract_theme_tokens(text: str) -> set[str]:
    normalized = normalize_text(text)
    english_tokens = re.findall(r"[a-z][a-z0-9_-]{2,}", normalized)
    chinese_tokens = re.findall(r"[\u4e00-\u9fff]{2,}", normalized)
    tokens = set(english_tokens + chinese_tokens)
    return {token for token in tokens if token not in THEME_STOPWORDS and len(token) >= 2}


def build_theme_label(text: str, tokens: set[str]) -> str:
    meaningful = sorted(tokens, key=lambda item: (-len(item), item))
    if meaningful:
        return shorten(" / ".join(meaningful[:4]), 80)
    return shorten(text, 80)


def jaccard(left: set[str], right: set[str]) -> float:
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)


def is_retry_candidate(command: str, failures: int, count: int) -> bool:
    lowered = command.lower()
    if lowered.startswith(RETRY_IGNORE_PREFIXES):
        return failures > 0 and count > 1
    return failures > 0 or count > 1


def parse_iso_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        dt = datetime.fromisoformat(value)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


def extract_command_from_arguments(arguments: str) -> str:
    if not arguments:
        return ""
    try:
        payload = json.loads(arguments)
    except json.JSONDecodeError:
        return ""
    return str(payload.get("cmd", "")).strip()


def extract_exit_code(output: str) -> int | None:
    match = re.search(r"Process exited with code (\d+)", output)
    if match:
        return int(match.group(1))
    if "Operation not permitted" in output:
        return 1
    return None


def normalize_text(text: str) -> str:
    normalized = text.strip().lower()
    normalized = re.sub(r"\[[^\]]+\]\([^)]+\)", " ", normalized)
    normalized = re.sub(r"https?://\S+", " <url> ", normalized)
    normalized = re.sub(r"/(?:users|home)/[^/\s]+(?:/[^\s]*)?", " <path> ", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"\s+", " ", normalized)
    normalized = re.sub(r"[`*_#>\[\]\(\)]", " ", normalized)
    return normalized.strip()


def normalize_command(command: str) -> str:
    normalized = command.strip()
    normalized = re.sub(r"/(?:Users|home)/[^/\s]+(?:/[^\s]*)?", "<path>", normalized)
    normalized = re.sub(r"\b\d{2,}\b", "<num>", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized[:160]


def contains_correction_signal(text: str) -> bool:
    return any(pattern in text for pattern in CORRECTION_PATTERNS)


def contains_continuation_signal(text: str) -> bool:
    return any(pattern in text for pattern in CONTINUATION_PATTERNS)


def is_informative_prompt(text: str) -> bool:
    cleaned = re.sub(r"[^\w\u4e00-\u9fff]+", "", text)
    return len(cleaned) >= 6


def is_verification_command(command: str) -> bool:
    lowered = command.lower()
    return any(pattern in lowered for pattern in VERIFY_PATTERNS)


def is_exploration_command(command: str) -> bool:
    lowered = command.lower()
    return any(lowered.startswith(prefix) for prefix in EXPLORE_PREFIXES)


def is_implementation_command(command: str) -> bool:
    lowered = command.lower().strip()
    return any(lowered.startswith(prefix.strip()) for prefix in IMPLEMENT_PREFIXES)


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def htmlize_inline_code(text: str) -> str:
    parts = text.split("`")
    if len(parts) == 1:
        return escape(text)
    rendered = []
    for index, part in enumerate(parts):
        if index % 2 == 0:
            rendered.append(escape(part))
        else:
            rendered.append(f"<code>{escape(part)}</code>")
    return "".join(rendered)


def t(lang: str, key: str, **kwargs: Any) -> str:
    template = TRANSLATIONS.get(lang, TRANSLATIONS["zh"]).get(key, key)
    return template.format(**kwargs)
