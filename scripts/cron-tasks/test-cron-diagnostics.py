"""Only macOS: isolated regression checks; never use the live injection queue."""
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from cron_diagnostics import Trace

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / 'runtime-data/vendor/wechat-acp/dist/bin/wechat-acp.js'


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT/'.tmp', prefix='cron-trace-test-')
        self.work = Path(self.temp.name)
        self.trace = Trace(ROOT, 'test')
        self.trace.path = self.work/'trace.jsonl'

    def tearDown(self):
        self.temp.cleanup()

    def records(self):
        return [json.loads(line) for line in self.trace.path.read_text().splitlines()]

    def test_actual_cli_stages_and_privacy(self):
        secret = 'PRIVATE_SENTINEL_DO_NOT_LOG'
        payload = self.work/'payload.txt'
        payload.write_text(secret)
        config = self.work/'config.json'
        config.write_text(json.dumps({'storage': {'dir': str(self.work/'queue')}}))
        result = self.trace.command('inject.command', ['/usr/local/bin/node',str(CLI),'inject',
            '--config',str(config),'--file',str(payload)], timeout=10, inject=True)
        self.assertEqual(result.returncode, 0)
        records = self.records()
        stages = {r['stage'] for r in records}
        self.assertTrue({'node.preload','module.load','cli.payload_read','queue.writeFile',
                         'queue.rename','node.exit'}.issubset(stages))
        self.assertTrue(any(r.get('queued_marker') is True for r in records))
        rename = next(r for r in records if r['stage']=='queue.rename' and r['event']=='finished')
        exited = next(r for r in records if r['stage']=='inject.command' and r['event']=='exited')
        self.assertEqual(rename['job_id'], exited['job_id'])
        self.assertEqual({r['run_id'] for r in records}, {self.trace.run_id})
        text = self.trace.path.read_text()
        self.assertNotIn(secret, text)
        self.assertNotIn(str(payload), text)
        self.assertEqual(len(list((self.work/'queue/inject/pending').glob('*.json'))),1)
        self.assertEqual(self.trace.path.stat().st_mode & 0o777, 0o600)

    def test_validation_failure_is_not_queued(self):
        result = self.trace.command('inject.command', ['/usr/local/bin/node',str(CLI),'inject',
            '--text',''], timeout=10, inject=True)
        self.assertNotEqual(result.returncode, 0)
        records = self.records()
        self.assertFalse(any(r['stage'].startswith('queue.') for r in records))
        self.assertFalse(records[-2]['queued_marker'])

    def test_timeout_kills_child_and_never_logs_output(self):
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            self.trace.command('probe', [sys.executable,'-u','-c',
                'import time; print("PRIVATE_OUTPUT"); time.sleep(10)'], timeout=.15)
        self.assertLess(time.monotonic()-started, 2)
        self.assertTrue(any(r['event']=='timeout' for r in self.records()))
        self.assertNotIn('PRIVATE_OUTPUT',self.trace.path.read_text())

    def test_sampling_failure_keeps_original_deadline(self):
        with patch('cron_diagnostics.subprocess.run', side_effect=OSError('PRIVATE_ERROR')):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.trace.command('inject.command', ['/usr/local/bin/node','-e',
                    'setTimeout(()=>{},10000)'], timeout=5.3, inject=True)
        records = self.records()
        self.assertTrue(any(r['stage']=='inject.sample' and r['event']=='unavailable' for r in records))
        self.assertTrue(any(r['event']=='timeout' for r in records))
        self.assertNotIn('PRIVATE_ERROR',self.trace.path.read_text())

    def test_sample_keeps_frames_only(self):
        class Child:
            pid = 123
            def poll(self):
                return None
        report = ('Command: PRIVATE_ARGUMENT\nEnvironment: PRIVATE_ENV\n'
                  '    + 100 uv__io_poll (in libuv) [0x123]\n'
                  '    + 99 /private/sensitive (in binary)\n')
        result = subprocess.CompletedProcess([], 0, report, '')
        with patch('cron_diagnostics.subprocess.run', return_value=result):
            self.trace._sample(Child(), 2)
        text = self.trace.path.read_text()
        self.assertIn('uv__io_poll', text)
        self.assertNotIn('PRIVATE_', text)
        self.assertNotIn('/private/sensitive', text)


if __name__ == '__main__':
    unittest.main()
