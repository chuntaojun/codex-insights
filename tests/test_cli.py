from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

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
resolve_output_paths = MODULE.resolve_output_paths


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


class EndToEndTests(unittest.TestCase):
    def test_entrypoint_generates_report_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            codex_dir = root / ".codex"
            started_at = datetime.now(timezone.utc).replace(microsecond=0)
            sessions_dir = codex_dir / "sessions" / started_at.strftime("%Y/%m/%d")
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
                    "timestamp": started_at.isoformat().replace("+00:00", "Z"),
                    "payload": {
                        "id": "sess-1",
                        "timestamp": started_at.isoformat().replace("+00:00", "Z"),
                        "cwd": "/tmp/project",
                        "source": "codex",
                        "cli_version": "1.0.0",
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=1)).isoformat().replace("+00:00", "Z"),
                    "payload": {
                        "type": "function_call",
                        "name": "update_plan",
                        "call_id": "call-plan",
                        "arguments": "{}",
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=2)).isoformat().replace("+00:00", "Z"),
                    "payload": {
                        "type": "function_call",
                        "name": "apply_patch",
                        "call_id": "call-patch",
                        "arguments": "",
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=3)).isoformat().replace("+00:00", "Z"),
                    "payload": {
                        "type": "function_call",
                        "name": "exec_command",
                        "call_id": "call-test",
                        "arguments": json.dumps({"cmd": "pytest"}),
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": (started_at + timedelta(minutes=4)).isoformat().replace("+00:00", "Z"),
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
