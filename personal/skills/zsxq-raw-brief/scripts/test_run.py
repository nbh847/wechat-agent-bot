"""Only macOS: regression checks with a simulated crawler and injection queue."""

import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import run as brief


class ResultNotificationTests(unittest.TestCase):
    def run_task(self, *crawler_results, inject_code=0, skill_file=brief.SKILL_FILE):
        def command(stage, arguments, **_options):
            if stage == "inject.command":
                message_path = Path(arguments[-1])
                queued.append(message_path.read_text())
                return subprocess.CompletedProcess([], inject_code, "", "")
            result = next(results)
            if isinstance(result, Exception):
                raise result
            return result

        brief.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        queued = []
        results = iter(crawler_results)
        with tempfile.TemporaryDirectory(dir=brief.TEMP_DIR) as temp:
            work = Path(temp)
            trace = brief.Trace(work, "zsxq-test")
            with (
                patch.multiple(brief, TRACE=trace, RUNTIME_DIR=work, LOCK_FILE=work / "lock",
                               TEMP_DIR=work, SKILL_FILE=skill_file),
                patch.object(trace, "command", side_effect=command),
                redirect_stdout(io.StringIO()),
                redirect_stderr(io.StringIO()),
            ):
                code = brief.run()
            self.assertEqual(len(queued), 1)
            self.assertEqual(list(work.glob("brief-*.txt")), [])
            return code, queued[0], trace.path.read_text()

    @staticmethod
    def process(code=0, stdout="", stderr=""):
        return subprocess.CompletedProcess([], code, stdout, stderr)

    @staticmethod
    def topic(author=brief.OWNER_AUTHOR, **fields):
        return {
            "author": author,
            "time": datetime.now(timezone.utc).isoformat(),
            "content": "原文首行\n\n原文末行",
            "is_collapsed": False,
        } | fields

    def test_success_preserves_original_post_and_reports_counts(self):
        post = self.topic()
        result, prompt, trace = self.run_task(self.process(), self.process(stdout=json.dumps([post])))
        self.assertEqual(result, 0)
        self.assertIn("抓取成功", prompt)
        self.assertIn("抓取 1 条", prompt)
        self.assertIn("有 1 条", prompt)
        self.assertIn(post["content"], prompt)
        self.assertNotIn("原文首行", trace)

    def test_no_owner_update_still_queues_success(self):
        topics = [self.topic(author="other")]
        result, prompt, _ = self.run_task(self.process(), self.process(stdout=json.dumps(topics)))
        self.assertEqual(result, 0)
        self.assertIn("没有星主发言", prompt)
        self.assertNotIn("原文首行", prompt)

    def test_feed_failures_report_the_observed_reason(self):
        for error, expected in (
            ("知识星球需要登录，请在独立调试浏览器中登录后重试", "重新登录知识星球"),
            ("当前显示星球公开介绍页", "访问权限"),
            ("未加载到知识星球帖子列表", "原因未确认"),
            ("知识星球帖子全文展开未完成或正文未稳定", "全文未能展开"),
            ("PRIVATE_RAW_ERRORED", "未能确定具体原因"),
        ):
            with self.subTest(error=error):
                stderr = json.dumps({"error": error + "；PRIVATE_RAW_ERRORED"})
                result, prompt, trace = self.run_task(self.process(), self.process(1, stderr=stderr))
                self.assertEqual(result, 1)
                self.assertIn("抓取失败", prompt)
                self.assertIn(expected, prompt)
                self.assertNotIn("PRIVATE_RAW_ERRORED", prompt + trace)

    def test_browser_failure_and_fetch_timeout_also_queue_notice(self):
        for steps, expected in (
            ([self.process(2, stderr="无法检查端口监听：缺少 lsof")], "找不到 lsof"),
            ([self.process(), subprocess.TimeoutExpired("feed", 90)], "抓取知识星球帖子列表超时"),
        ):
            with self.subTest(expected=expected):
                result, prompt, _ = self.run_task(*steps)
                self.assertEqual(result, 1)
                self.assertIn(expected, prompt)

    def test_bad_body_only_queues_failure(self):
        topics = [self.topic(), self.topic(content="折叠内容", is_collapsed=True)]
        result, prompt, _ = self.run_task(self.process(), self.process(stdout=json.dumps(topics)))
        self.assertEqual(result, 1)
        self.assertIn("正文完整性", prompt)
        self.assertNotIn("原文首行", prompt)
        self.assertNotIn("折叠内容", prompt)

    def test_missing_relay_rules_still_queues_failure(self):
        result, prompt, _ = self.run_task(skill_file=brief.TEMP_DIR / "nonexistent-skill.md")
        self.assertEqual(result, 1)
        self.assertIn("转发规则无法读取", prompt)

    def test_injection_failure_returns_nonzero_without_retry(self):
        topics = [self.topic()]
        result, prompt, trace = self.run_task(
            self.process(), self.process(stdout=json.dumps(topics)), inject_code=1,
        )
        self.assertEqual(result, 1)
        self.assertIn("抓取成功", prompt)
        self.assertIn('"notification_queued": false', trace)


if __name__ == "__main__":
    unittest.main()
