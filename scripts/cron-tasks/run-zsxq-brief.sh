#!/bin/bash
# Only macOS: invoke the local raw-forwarding Skill for the scheduled Knowledge Planet task.
set -euo pipefail
umask 077
repo_root="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="/usr/local/bin:/Users/mac/.local/bin:/Users/mac/homebrew/bin:/usr/bin:/bin:/usr/sbin:$PATH"
export TZ=Asia/Shanghai
export WECHAT_ACP_TELEMETRY=0
exec /Users/mac/homebrew/bin/python3 "$repo_root/personal/skills/zsxq-raw-brief/scripts/run.py"
