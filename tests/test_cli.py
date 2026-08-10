from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "insights" / "scripts" / "codex_insights.py"
SPEC = importlib.util.spec_from_file_location("codex_insights_script", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC is not None
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)

HistoryEntry = MODULE.HistoryEntry
SessionStats = MODULE.SessionStats
analyze_sessions = MODULE.analyze_sessions
entrypoint = MODULE.entrypoint
parse_sessions = MODULE.parse_sessions
resolve_output_paths = MODULE.resolve_output_paths

FIXED_NOW = datetime(2030, 1, 15, 12, 0, tzinfo=timezone.utc)


class FixedDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        if tz is None:
            return FIXED_NOW.replace(tzinfo=None)
        return FIXED_NOW.astimezone(tz)


class OutputPathTests(unittest.TestCase):
    def test_resolve_output_paths_for_both_formats(self) -> None:
        paths = resolve_output_paths("reports/demo", "both")
        self.assertEqual(Path("reports/demo.md"), paths["markdown"])
        self.assertEqual(Path("reports/demo.html"), paths["html"])


class AnalysisTests(unittest.TestCase):
    def test_analyze_sessions_clusters_repeated_themes(self) -> None:
        now = datetime.now(timezone.utc)
        first = SessionStats(
            session_id="s1",
            raw_path=Path("/tmp/s1.jsonl"),
            started_at=now,
            plan_updates=1,
            implementation_actions=2,
            verification_signals=1,
            tool_calls=4,
            user_entries=[
                HistoryEntry("s1", 1, "修复 oauth 登录回调失败", "修复 oauth 登录回调失败"),
            ],
        )
        second = SessionStats(
            session_id="s2",
            raw_path=Path("/tmp/s2.jsonl"),
            started_at=now,
            tool_calls=3,
            correction_signals=1,
            user_entries=[
                HistoryEntry("s2", 2, "排查 oauth 登录回调超时", "排查 oauth 登录回调超时"),
            ],
        )

        report = analyze_sessions([first, second], days=30, max_sessions=50, lang="zh")
        self.assertTrue(report.repeated_themes)
        self.assertEqual(1, len(report.success_sessions))


class SessionParsingTests(unittest.TestCase):
    def test_parse_sessions_includes_cutoff_and_excludes_earlier_session(self) -> None:
        days = 30
        cutoff = FIXED_NOW - timedelta(days=days)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = []
            for session_id, started_at in (
                ("at-cutoff", cutoff),
                ("before-cutoff", cutoff - timedelta(microseconds=1)),
            ):
                path = root / f"{session_id}.jsonl"
                record = {
                    "type": "session_meta",
                    "timestamp": started_at.isoformat(),
                    "payload": {
                        "id": session_id,
                        "timestamp": started_at.isoformat(),
                    },
                }
                path.write_text(json.dumps(record), encoding="utf-8")
                paths.append(path)

            with patch.object(MODULE, "datetime", FixedDateTime):
                sessions = parse_sessions(paths, {}, {}, days=days, max_sessions=10)

        self.assertEqual(["at-cutoff"], [session.session_id for session in sessions])


class EndToEndTests(unittest.TestCase):
    def test_entrypoint_generates_report_files(self) -> None:
        started_at = FIXED_NOW - timedelta(days=1)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            codex_dir = root / ".codex"
            sessions_dir = codex_dir / "sessions" / "2030" / "01" / "14"
            sessions_dir.mkdir(parents=True)

            history_path = codex_dir / "history.jsonl"
            session_index_path = codex_dir / "session_index.jsonl"
            session_path = sessions_dir / "session.jsonl"
            output_base = root / "out" / "insights-report"

            history_records = [
                {"session_id": "sess-1", "ts": 1, "text": "修复登录回调失败"},
                {"session_id": "sess-1", "ts": 2, "text": "继续处理"},
            ]
            session_index_records = [
                {"id": "sess-1", "thread_name": "login callback"},
            ]
            session_records = [
                {
                    "type": "session_meta",
                    "timestamp": started_at.isoformat(),
                    "payload": {
                        "id": "sess-1",
                        "timestamp": started_at.isoformat(),
                        "cwd": "/tmp/project",
                        "source": "codex",
                        "cli_version": "1.0.0",
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=1)).isoformat(),
                    "payload": {
                        "type": "function_call",
                        "name": "update_plan",
                        "call_id": "call-plan",
                        "arguments": "{}",
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=2)).isoformat(),
                    "payload": {
                        "type": "function_call",
                        "name": "apply_patch",
                        "call_id": "call-patch",
                        "arguments": "",
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=3)).isoformat(),
                    "payload": {
                        "type": "function_call",
                        "name": "exec_command",
                        "call_id": "call-test",
                        "arguments": json.dumps({"cmd": "pytest"}),
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=4)).isoformat(),
                    "payload": {
                        "type": "function_call_output",
                        "call_id": "call-test",
                        "output": "Process exited with code 0",
                    },
                },
            ]

            history_path.write_text("\n".join(json.dumps(item) for item in history_records), encoding="utf-8")
            session_index_path.write_text("\n".join(json.dumps(item) for item in session_index_records), encoding="utf-8")
            session_path.write_text("\n".join(json.dumps(item) for item in session_records), encoding="utf-8")

            with patch.object(MODULE, "datetime", FixedDateTime):
                code = entrypoint(
                    [
                        "--days",
                        "30",
                        "--max-sessions",
                        "10",
                        "--format",
                        "both",
                        "--history-path",
                        str(history_path),
                        "--session-index-path",
                        str(session_index_path),
                        "--sessions-root",
                        str(codex_dir / "sessions"),
                        "--output",
                        str(output_base),
                    ]
                )

            self.assertEqual(0, code)
            self.assertTrue(output_base.with_suffix(".md").exists())
            self.assertTrue(output_base.with_suffix(".html").exists())


if __name__ == "__main__":
    unittest.main()
