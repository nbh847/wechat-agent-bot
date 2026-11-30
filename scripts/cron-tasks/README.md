# macOS 定时任务

## 调用链诊断（仅 macOS）

星球、额度及打卡任务使用同目录 `cron_diagnostics.py` 和 `inject-trace.cjs` 记录阶段时间、耗时、运行标识和 PID。记录写入 `runtime-data/cron/<task>.trace.jsonl`，不进 Git；包含 Node 启动、模块加载、正文读取和队列文件操作，不包含正文、凭据、用户标识或原始错误响应。`run_id` 关联父子进程，队列落盘时的 `job_id` 用于核对 Bot 既有注入消费日志，微信发送结果另查现有脱敏发送审计。注入超过 5 秒时尝试一次原生堆栈采样，只保留有限的调用帧；采样失败不影响注入。超时仍按原预算终止，不自动重试，入队标记不等于微信实收。日志用于后续故障核对，删除须遵循项目确认规则；诊断源码作为本机定时脚本保留，不依赖 `.tmp/`。

仅适用于 2026-10-02 起的新 Mac。时间表使用 macOS 当前本地时区（部署前核对北京时间）；不涉及 Win10。

| 任务 | 时间 | 当前恢复状态 |
| --- | --- | --- |
| 星球原文简报（仅 macOS） | 每天 12:00、18:00 | LaunchAgent 已加载至 `gui/501`。本地 `zsxq-raw-brief` Skill 为成功和失败生成结果通知 |
| 每日打卡提醒（仅 macOS） | 每天 06:00 | LaunchAgent 已加载；调度时间已调整为 06:00 |
| AI 日报 | 每天 08:30 | plist 时间表重建；旧 Skill／来源与格式缺失，未加载 |
| 智谱与 Codex 用量 | 每天 09:00 | 已加载；同一轮各查询一次，按智谱、Codex 顺序合并推送 |
| Bot 受控重启 | 每周二 04:00 | 脚本重建并通过身份校验测试；按散帅要求暂缓，未加载 |

`launchd/` 是 plist 源目录，运行副本安装到 `/Users/mac/Library/LaunchAgents/`。Git 跟踪星球简报的 plist 源文件，其他定时任务源文件默认由项目 `.gitignore` 忽略。未恢复数据源的任务只有时间表，不存在执行脚本，禁止加载；不得用占位消息代替真实产物。

`run-daemon-restart.sh` 调用 `restart-daemon.py`：构建与登录前提验证通过后，只对固定 CLI／Claude／工作目录匹配的 PID 发 SIGTERM，等旧实例退出最多 90 秒，再调用唯一启动入口；失败只补试一次；旧进程未退出不启动第二实例。互斥锁及日志位于 `runtime-data/cron/`。不创建额外心跳或登录提醒。

加载命令仅用于已验收的任务：

```bash
launchctl bootstrap "gui/$(id -u)" /Users/mac/Library/LaunchAgents/com.sanshuai.wechat-agent-bot.daemon-restart.plist
launchctl print "gui/$(id -u)/com.sanshuai.wechat-agent-bot.daemon-restart"
```

停用恢复方式为 `launchctl bootout` 对应服务；保留源文件、日志及锁文件，不修改其他 LaunchAgents。日志不记录消息、凭据或完整接口数据。

数据源恢复后，内容任务沿用本地固定 CLI 的 `inject --file`，由 daemon 消费；队列消费不证明微信实际到达，发送失败需核对脱敏审计。当前 iLink 无人值守推送限制仍未解决。

## 星球简报（仅 macOS）

`run-zsxq-brief.sh` 直接调用本机 `personal/skills/zsxq-raw-brief/scripts/run.py`，在 `PATH` 中包含 `/usr/sbin`，供浏览器启动器在冷启动时调用 `lsof`。旧入口 `zsxq-brief.py` 保留为兼容转交脚本。Skill 脚本每次运行读取其 `SKILL.md` 转发规则，检查全局 Web Crawler Skill 所需的 Node.js 和 `ws` 依赖，通过 `start-edge-cdp.sh` 复用或启动 CDP，并调用全局 Skill 的 `scripts/platforms/zsxq.js feed` handler，读取知识星球「帅张和他的朋友们」（group `2421112121`）最近最多 20 条帖子，筛选近 24 小时的星主作者 `stormzhang`。

每次抓取尝试入队一条微信结果通知，包含北京时间。成功通知报告抓取数量和筛选结果，有符合条件的发言时附全文，无更新也通知。失败通知说明脱敏原因。抓取器识别到登录页时提示在独立浏览器重新登录，公开介绍页和帖子列表未加载时分别报告可确认的现象，浏览器故障、抓取超时和全文校验失败也会提示。抓取失败后即使通知已入队，任务仍返回失败退出码，便于通过 LaunchAgent 排查。发送通道故障时，本机日志保留入队错误。

入队仍使用本地固定 `wechat-acp inject --file`；该命令把内容交给 ACP Agent，再由 Agent 经微信回复。当前实现移除了 AI 摘要步骤并明确要求只转发标记内正文，但不能保证传输层字节级原样直发；微信实际送达仍需单独观察，iLink 无人值守推送限制仍可能影响送达。

LaunchAgent `com.sanshuai.wechat-agent-bot.zsxq-brief` 使用北京时间每天 12:00、18:00 调度，`RunAtLoad` 关闭，不会在加载时立即发送。任务依赖全局 Web Crawler Skill、CDP 浏览器与 Skill 独立配置中的知识星球登录态和访问权限；启动器会复用现有 CDP，缺少实例时按 Skill 启动专用 Edge／Chrome 配置。Skill 每次只创建并清理本次抓取标签页，不关闭浏览器窗口或已有页面。脚本只读帖子，日志不记录帖子正文。2026-11-30 手动补发已确认手机实收，iLink 无人值守推送仍受微信会话上下文限制。

知识星球时间按北京时间解析；全局 Web Crawler Skill 返回的帖子不足 20 条时使用实际已抓取条目。若返回 20 条且最早帖子仍在近 24 小时内，原文通知会标记结果可能不完整。真实页面用 CSS 折叠已存在的全文；handler 只点击可见的 `showAll` 展开控件，忽略短帖隐藏控件，并从 `.talk-content-container > .content` 读取正文，排除展开／收起及省略提示 UI。最多等待 6 秒，要求没有可见展开控件、正文无 CSS 裁切且稳定至少 450 毫秒；点击过的卡片另需出现「收起」状态、原有 CSS 裁切解除或正文更新之一，再返回 `is_collapsed: false`。超时、Skill 脚本报错、完整性标记缺失／为真或正文仍以独立「展开全部」控件结尾时，只入队失败通知。

## 每日打卡提醒（仅 macOS）

数据源为 `/Users/mac/workspace/wechat-agent-bot/personal/daily-reminders.json`，格式为 `{ "version": 1, "items": [{ "id": "...", "title": "...", "enabled": true, "ends_on": "YYYY-MM-DD" }] }`；`ends_on` 可省略，填写时包含结束日期当天，之后自动停止该项提醒；过期项保留在 JSON 中，不再发送。每天 06:00 按当前系统时区调度（当前时区为北京时间）；脚本每次读取 JSON，启用且未过期的项会合并为一条提醒，经本地 `wechat-acp inject --file` 入队，最多等待入队命令 60 秒。超时后队列状态记为未知且不自动重试，避免重复提醒。添加、修改、停用或移除事项只需编辑 JSON；无需改脚本或重载 LaunchAgent。所有项停用或过期时不入队。

当前清单包含「完成拼多多点亮任务」和限期使用建行云闪付首绑礼的提醒。首次启用时，将源 plist 复制到 `/Users/mac/Library/LaunchAgents/` 后运行 `launchctl bootstrap "gui/$(id -u)" /Users/mac/Library/LaunchAgents/com.sanshuai.wechat-agent-bot.daily-checkin.plist`；验证使用 `launchctl print "gui/$(id -u)/com.sanshuai.wechat-agent-bot.daily-checkin"`。`RunAtLoad` 为关闭，启用时不会立即发送。停用服务使用 `launchctl bootout "gui/$(id -u)" /Users/mac/Library/LaunchAgents/com.sanshuai.wechat-agent-bot.daily-checkin.plist`；保留源文件和数据。入队成功不等同于微信已送达，iLink 无人值守发送仍受最近一次入站上下文限制。

## 智谱与 Codex 额度查询

本机手动录入入口：`scripts/cron-tasks/setup-glm-credentials.command`，在 Terminal 中隐藏输入 Key；保存到 `runtime-data/cron/glm-credentials.json`（600），已有配置不覆盖。国内站个人套餐为默认目标；团队套餐不支持。

只查询、不推送：

```bash
bash /Users/mac/workspace/wechat-agent-bot/scripts/cron-tasks/run-glm-usage.sh --query-only
```

查询并注入微信卡片：

```bash
bash /Users/mac/workspace/wechat-agent-bot/scripts/cron-tasks/run-glm-usage.sh
```

每天 09:00 的现有 LaunchAgent 与手动查询都调用全局 `/Users/mac/.codex/skills/quota-usage/scripts/query.py`：定时任务使用 `--all`，手动按范围使用 `--glm`、`--codex` 或 `--all`。每日任务将两张原文卡片按智谱、Codex 顺序合并后只注入一条微信消息。任一查询失败、输出格式无效或查询超时都不注入，日志只记录脱敏错误，不重试；注入命令最多等待 60 秒，超时后队列状态记为未知且不重试，避免重复卡片。手动运行 `--query-only` 仍只查询并输出智谱卡片；默认运行用于每日双额度推送。Codex 使用全局 Skill 通过当前登录 CLI 的 `account/rateLimits/read` 查询，不创建模型会话或读取凭据文件。

用户手动查询时，成功只回复本次结果卡片，只有查询报错时才回复脱敏错误；不发送查询进度、执行过程或额外说明。每日任务成功时只推送两张额度卡片；失败时不推送部分结果或旧卡片，当前包装脚本只在本机日志记录脱敏错误，不向微信注入错误消息。手动与定时路径必须复用同一个 Skill 入口；底层实时额度会随服务端用量变化，但相同输入范围使用相同查询实现和格式。

智谱 API Key 保持在 `runtime-data/cron/glm-credentials.json`（权限 600），由既有脚本读取；Codex 认证由项目 Codex CLI 管理。查询卡片与手动 GLM 查询共用 [智谱固定模板](/Users/mac/workspace/wechat-agent-bot/docs/deployments/glm-usage-template.md)。每日任务仍为北京时间 09:00，现有 LaunchAgent 无需重载；修改后的包装脚本会在下一次运行时生效。入队不等同于微信实收。

2026-10-02 本机凭据与智谱真实只读查询已验证；此前一次人工触发的发送审计为成功。两额度合并包装尚未到下一次自然调度，首次合并查询与微信实收待观察。

智谱手动查询与推送模板变更仅按散帅明确要求执行；不需要重新加载 LaunchAgent。

2026-10-02 21:11：散帅取消热点新闻每日 07:00 任务，源 plist 已删除，任务未加载且无运行副本，不再列入恢复计划。
