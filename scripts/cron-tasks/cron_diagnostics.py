"""Only macOS: content-free cron/CLI timings and bounded slow-process sampling."""
import json
import os
import re
import subprocess
import time
import uuid
from contextlib import contextmanager
from datetime import datetime


class Trace:
    def __init__(self, root, task):
        self.path = root / 'runtime-data' / 'cron' / f'{task}.trace.jsonl'
        self.preload = root / 'scripts' / 'cron-tasks' / 'inject-trace.cjs'
        self.task = task
        self.run_id = uuid.uuid4().hex

    def emit(self, stage, event, **fields):
        record = dict(ts=datetime.now().astimezone().isoformat(timespec='milliseconds'),
                      task=self.task, run_id=self.run_id, pid=os.getpid(),
                      stage=stage, event=event, **fields)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, (json.dumps(record, ensure_ascii=True) + '\n').encode())
            finally:
                os.close(fd)
        except OSError:
            # Diagnostics must not turn a working notification into a failure.
            pass

    @contextmanager
    def step(self, stage):
        started = time.monotonic()
        self.emit(stage, 'started')
        try:
            yield
        except BaseException as exc:
            self.emit(stage, 'failed', error_type=type(exc).__name__,
                      elapsed_ms=round((time.monotonic()-started)*1000, 2))
            raise
        else:
            self.emit(stage, 'finished', elapsed_ms=round((time.monotonic()-started)*1000, 2))

    def command(self, stage, command, *, timeout, inject=False, **kwargs):
        with self.step(stage):
            env = dict(kwargs.pop('env', os.environ))
            if inject:
                command = [command[0], '--require', str(self.preload), *command[1:]]
                env.update(WECHAT_INJECT_TRACE=str(self.path), WECHAT_INJECT_RUN=self.run_id,
                           WECHAT_INJECT_TASK=self.task)
            started = time.monotonic()
            child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, env=env, **kwargs)
            self.emit(stage, 'spawned', child_pid=child.pid, timeout_seconds=timeout)
            try:
                try:
                    out, err = child.communicate(timeout=min(5, timeout) if inject else timeout)
                except subprocess.TimeoutExpired:
                    if inject and time.monotonic()-started < timeout:
                        self.emit(stage, 'slow', child_pid=child.pid)
                        self._sample(child, min(2, max(0.01, timeout-(time.monotonic()-started))))
                        out, err = child.communicate(timeout=max(0.001, timeout-(time.monotonic()-started)))
                    else:
                        raise
            except subprocess.TimeoutExpired:
                child.kill()
                out, err = child.communicate()
                job = re.search(r'^Queued injection (inj_[A-Za-z0-9_-]+)$', out, re.MULTILINE)
                self.emit(stage, 'timeout', child_pid=child.pid,
                          queued_marker='Queued injection ' in out,
                          job_id=job.group(1) if job else None)
                raise subprocess.TimeoutExpired(command, timeout, output=out, stderr=err)
            except BaseException:
                if child.poll() is None:
                    child.kill()
                child.communicate()
                raise
            job = re.search(r'^Queued injection (inj_[A-Za-z0-9_-]+)$', out, re.MULTILINE) if inject else None
            self.emit(stage, 'exited', child_pid=child.pid, exit_code=child.returncode,
                      **({'queued_marker': 'Queued injection ' in out,
                          'job_id': job.group(1) if job else None} if inject else {}))
            return subprocess.CompletedProcess(command, child.returncode, out, err)

    def _sample(self, child, budget):
        if child.poll() is not None:
            return
        try:
            sample = subprocess.run(['/usr/bin/sample', str(child.pid), '1', '1', '-file', '/dev/stdout'],
                                    capture_output=True, text=True, timeout=budget)
            # Exclude headers, command lines, environment, paths and binary image listings.
            frames = []
            for line in sample.stdout.splitlines():
                if re.match(r'^\s*[+!:| ]*\d+\s+', line) and '(in ' in line:
                    frame = line.split('(in ', 1)[0].strip()
                    frame = re.sub(r'0x[0-9a-fA-F]+', '<address>', frame)
                    if '/' not in frame and '\\' not in frame:
                        frames.append(frame[:220])
                if len(frames) >= 60:
                    break
            self.emit('inject.sample', 'finished' if sample.returncode == 0 and frames else 'unavailable', child_pid=child.pid,
                      exit_code=sample.returncode, frames=frames)
        except (OSError, subprocess.TimeoutExpired) as exc:
            self.emit('inject.sample', 'unavailable', error_type=type(exc).__name__)
