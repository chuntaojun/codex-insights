from pathlib import Path
import unittest


README_PATH = Path(__file__).resolve().parents[1] / "README_zh.md"
EXPECTED_NOTICE = "失败的 Stage 重新执行前，会自动刷新当前用户的最新 Token。"


class ChineseReadmeTests(unittest.TestCase):
    def test_git_connector_notice(self) -> None:
        sections = README_PATH.read_text(encoding="utf-8").split("\n## ")
        git_connector_section = next(
            (section for section in sections if section.startswith("Git Connector\n")),
            None,
        )

        self.assertIsNotNone(git_connector_section)
        self.assertEqual(
            EXPECTED_NOTICE,
            git_connector_section.removeprefix("Git Connector\n").strip(),
        )


if __name__ == "__main__":
    unittest.main()
