# WeChat Agent Bot Workspace

本仓库是供本机用户使用的**个人 AI 助手工作区**，用于替代 OpenClaw（小龙虾）作为本地 Agent 的统一入口和个人知识管理空间。不同使用者的称呼和私人数据按本机分别保存。

## 项目定位

- **核心目标**：通过 `wechat-acp` 实现微信消息驱动的本地 AI Agent，将个人知识管理、待办事项、任务执行整合在一个受控工作区内；本项目中「入库」指操作 Memex 知识库，授权范围和流程见 [`AGENTS.md`](AGENTS.md)。
- **替代关系**：本仓库替代 OpenClaw（`~/.qclaw/`）成为主要工作空间；QClow 保留历史数据和部分技能，新活动逐步迁移到此。
- **数据范围**：个人待做事项、观影清单、旅行目标、研究项目、项目进度、规则文件和必要调研资料。

## 项目功能索引

既有功能、自然语言触发词、术语别名、Skill、定时任务和原始资料入口见 [docs/project-index.md](docs/project-index.md)。索引用于快速识别和定位；执行步骤与当前机器状态分别以对应 Skill、部署文档和 [ROADMAP.md](ROADMAP.md) 为准。

## 工作方式

```text
微信消息 → wechat-acp → ACP Agent → 本地项目工作区
         ←           Agent 回复 ←
```

本仓库负责：

- 定义 Agent 在当前工作区内的行为、安全和确认规则。
- 保存本机个人清单与想法（待看影视、待读书目、待玩游戏、旅行目的地、项目等）。
- 保存稳定项目说明、当前进度和必要调研资料。
- 作为 `wechat-acp --cwd` 指向的默认工作目录。

本仓库不负责：

- 捆绑或代管 `wechat-acp`；各机器按 `docs/deployment-*.md` 完成本地部署和运行管理。
- 保存微信登录凭证、Agent token、密钥或 `.env`。
- 实现微信协议、Agent 会话服务或权限代理。

## 目录结构

```
wechat-agent-bot/
├── README.md          # 本文件
├── AGENTS.md          # 通用 Agent 规则
├── CLAUDE.md          # Claude Code 入口规则
├── ROADMAP.md         # 项目进度
├── goals/             # 本地临时执行目标（不进 Git，完成后经确认删除）
├── .tmp/              # 本次任务临时文件（不进 Git，按任务子目录清理）
├── personal/          # 本机个人数据与 Skill 源码（默认忽略；知识星球简报源码已跟踪）
│   ├── skills/        # 项目本机 Skill 源码；按 Skill 标注机器归属
│   │   ├── quota-usage/ # 全局额度 Skill 的历史本地副本，不作为当前入口
│   │   └── zsxq-raw-brief/ # 知识星球原文简报 Skill，供定时任务调用
│   ├── user-preferences.json # 本机用户偏好覆盖；被 Git 忽略
│   ├── daily-reminders.json # 仅 macOS：每日提醒事项清单
│   ├── destination/   # 旅行目的地
│   ├── game/          # 待玩或想玩的游戏
│   ├── health/        # 仅 Win10：健康管理项目与私人健康记录
│   ├── product/       # 产品想法
│   ├── project/       # 想做的项目
│   ├── rice-review/   # 仅 Win10：大米价格与评价记录
│   ├── reading/       # 待读或想读的书
│   ├── research/      # 想研究的主题
│   └── watchlist/     # 待看影视：电影、电视剧、纪录片
├── scripts/
│   ├── wechat-acp/    # 按系统区分的 wechat-acp daemon 启动/验证入口（见下）
│   └── cron-tasks/    # 本机定时任务，按系统区分
│       ├── windows/   # 仅 Win10：Task Scheduler 包装、提示词与注册脚本
│       └── launchd/   # 仅 macOS：plist 源文件（加载副本在 ~/Library/LaunchAgents/）
├── tools/
│   └── bot-switch/    # 双机共享的渠道切换入口和测试（不含本机配置）
├── docs/
│   ├── project-index.md       # 功能、Skill、定时任务与术语关键词总索引
│   ├── deployments/           # 各 Agent 部署手册（每篇含 macOS/Win10 双节；新增 Agent 复制模板加一篇）
│   │   ├── codebuddy.md       # CodeBuddy
│   │   ├── claude.md          # Claude
│   │   └── codex.md           # Codex（macOS 已核验，Win10 见文档状态）
│   └── research/              # 调研资料
└── runtime-data/      # 本地运行数据（不进 Git，见下）
    ├── vendor/wechat-acp/    # 固定提交的上游 wechat-acp 源码工作副本
    ├── codex-acp/           # 各机独立安装的固定版本 Codex ACP 运行依赖
    ├── claude-acp/           # 仅 macOS：固定版本的项目内 Claude ACP 适配器
    └── send-audit/           # 微信文本发送审计（脱敏 JSONL）
```

`goals/` 只保存已确认方案在实施期的临时拆分，不是项目进度源。按 `goals/<initiative-slug>/<NN>-<goal-slug>.md` 命名；每个 goal 独立定义成功标准和验证方式。整组目标完成并将结果同步到 `ROADMAP.md` 后，经火球确认再删除对应 initiative 目录。

`.tmp/<task-slug>/` 只存放当前任务产生的临时脚本和可重建产物；`.tmp/` 已加入 `.gitignore`。任务结束后仅清理本任务创建的子目录，不清空其他任务留下的内容。

`personal/` 保存本机个人清单、想法和私人记录，不进 Git，两台机器各自独立。`personal/watchlist/` 统一记录待看的电影、电视剧和纪录片；`personal/reading/` 记录待读书目；`personal/game/` 记录待玩游戏。清单按一项一份 Markdown 文件记录，使用英文短横线文件名；同一系列的多季合并在一条记录中。完成后更新原条目状态，不自动删除。

`personal/user-preferences.json`（双机通用格式，各机器各自保存）：可选的本机用户偏好覆盖，当前用于设置 `display_name`。另一台机器拉取代码后，在仓库根目录创建此文件（若 `personal/` 不存在，先创建目录），并填写本机用户指定的称呼，例如：

```json
{
  "display_name": "本机用户称呼"
}
```

项目 `AGENTS.md` 每次回复前读取该文件；字段有非空值时用作称呼，文件缺失、无效或未填写时回退到当前运行环境的全局 `AGENTS.md`。该文件被 `personal/` 忽略，不进 Git，也不自动跨机同步；不需要覆盖全局称呼时，无需创建此文件。

`personal/health/`（仅 Win10）是本机私密的健康管理项目，按报告日期保存 Markdown 摘要；身份标识默认省略，项目规则与记录入口见 `personal/health/README.md`。不进 Git，也不自动跨机同步。

`personal/rice-review/`（仅 Win10）记录大米品种、包装重量、标价或成交价、换算后的每斤价格、评分和评价；图片上的货架标价与实际成交价分开保存。项目代码和数据不进 Git、不自动跨机同步；历史记录保留，删除前须明确授权。命令与字段见 `personal/rice-review/README.md`。

`personal/skills/` 保存项目通过微信 Bot 使用的本机 Skill 源码，默认由 Git 忽略。知识星球简报的源码与测试已纳入 Git，运行仍仅适用于 macOS。运行时所需的 `.agents/skills/` 与 `.claude/skills/` 入口按 Skill 接入并链接回源码；各 Skill 的机器归属见本节和 `docs/project-index.md`。

`personal/skills/purchase-review/`（仅 Win10）统一处理已购物品的实付价格、数量和使用评价查询；使用家庭库存与物品评价数据，米类记录继续沿用 `personal/rice-review/`。Skill 源码不进 Git、不自动跨机同步；运行入口通过 `.agents/skills/purchase-review/` 和 `.claude/skills/purchase-review/` 链接回源码。需要下线时保留个人购买与评价数据，只移除 Skill 入口和源码须另行确认。

`personal/daily-reminders.json`（仅 macOS）：每日打卡提醒的数据源，使用 `version` 和 `items` 字段；每项包含稳定 `id`、提醒文本 `title` 与布尔值 `enabled`，可选 `ends_on` 使用 `YYYY-MM-DD` 日期，包含当天，过期后自动停止提醒；不填写则持续提醒。定时脚本每次运行时重新读取此文件，增删改提醒只需编辑 JSON，不用修改脚本或重载调度。该文件位于被 Git 忽略的 `personal/`，两台机器各自保存。

`personal/skills/zsxq-raw-brief/`（仅 macOS）：知识星球星主原文简报 Skill，包含 `SKILL.md` 和供 LaunchAgent 调用的脚本。每次运行通过 `wechat-acp inject` 尝试通知抓取结果。成功时报告抓取数量和筛选结果并附上近 24 小时星主原文，失败时报告脱敏原因，识别到登录页会提示重新登录。消息经 ACP Agent 转发，详见定时任务说明。Git 跟踪该 Skill 的源码和测试，浏览器登录及运行数据保留在本机。

### 本地临时源码与运行数据（均不进 Git）

`runtime-data/skills-home/workspace/data/drawdown-alert-state.json`（仅 Win10）：股价监控去重状态；`levels` 保存回撤档位，`qqqiFocusSwitch` 保存 QQQI／分众换仓观察的前复权基准日期与已触发标记。每批实际交易后，按最新持仓和价格重设下一批基准；该文件只记录提醒状态，不代表已交易。

`runtime-data/skills-home/workspace/data/qqqi-tax.json`（仅 Win10）：按证券代码保存券商分红账本，记录分红、预扣税、费用、月份和汇率。QQQI 年度表纳入券商流水或火球确认的分红记录；已知现金到账、再投资或部分再投资方式时标注，再投资仍计入分红但不视为可用现金。火球明确要求计入的估值以独立估算行标明假设与券商未确认，合计注明包含估算，不冒充券商实收。其他未核实分配保持待核对。文件位于本机忽略目录，不进 Git、不自动同步。

`runtime-data/skills-home/workspace/data/home-inventory.json` 与 `scripts/inventory.js`（仅 Win10）：本机家庭物品库存。可补货的消耗品和替换耗材使用现有 `tags` 字段标记「囤货」，通过 `stockpile` 命令集中查看数量与位置；原有品类保留，耐用物品不纳入。数据与脚本位于本机忽略目录，不进 Git。

`/Users/mac/.codex/skills/quota-usage/`（仅 macOS）：智谱 GLM Coding Plan 与 Codex 共用的全局额度查询 Skill。手动查询及每天 09:00 的定时任务都调用其 `scripts/query.py`，按 `--glm`、`--codex` 或 `--all` 获取原文卡片；同一份接口数据使用相同校验与渲染逻辑，实际额度和时间戳会随用量及重置变化。若手动查询在受限沙箱中返回网络／运行权限错误，先申请宿主权限，再用同一入口和查询范围重跑一次；仍失败时只返回脱敏错误，不使用历史数据。`personal/skills/quota-usage/` 保留旧版本地副本，不作为查询入口。Codex 按 Skill 通过当前登录 CLI 的 `account/rateLimits/read` 查询账号额度桶，不直接读取凭据、不创建模型会话、不主动发起登录或注销；额度不表示 API 现金余额，也不冒充 `gpt-6-luna max` 独享额度。

`personal/skills/task-calendar-routing/`（仅 Win10）：滴答清单与 Google Calendar 的任务／日程分流 Skill 源码；一般有日期 Dida365 待办手动单向镜像到 Google Calendar；银行卡／平台红包、返现、抽奖、优惠券等羊毛类提醒直接微信推送，不创建日历事件或镜像；`.agents/skills/task-calendar-routing` 和 `.claude/skills/task-calendar-routing` 作为本机 Agent 入口链接到同一源码，不进 Git，也不自动同步到 macOS。分流口径见对应 Skill 和项目索引。

`personal/skills/fire-gap-switch-analysis/`（仅 Win10）：按 FIRE 年度现金流缺口计算持仓换仓后的分配收入变化；年缺口以最近资产日报严格口径为准，以最新快照为持仓数量来源，扣除卖出资产失去的现金流，不使用 ¥1,000,000 本金目标代替年缺口。`.agents/skills/fire-gap-switch-analysis` 和 `.claude/skills/fire-gap-switch-analysis` 是指向同一源码的 Junction，不进 Git，也不自动同步到 macOS；关键词包括「FIRE 缺口」「卖分众／茅台换 QQQI」「换仓后还差多少」。

`runtime-data/codex-acp/`（双机通用目录，依赖按机器分别安装）：微信 Bot 专用的固定版本 Codex ACP 适配器与项目内依赖；macOS 与 Win10 均固定调用 `@agentclientprotocol/codex-acp@2.2.2`，Win10 同目录固定安装 `wechat-acp@0.10.0` 与 `@openai/codex@0.163.0`，不使用该版本内置且已弃用的 `@zed-industries/codex-acp` preset。Win10 启动入口通过 `CODEX_PATH` 明确调用项目内 Codex CLI，避免回落到适配器嵌套的旧版本或全局 CLI；启动参数指定 `gpt-6-luna` 与 `model_reasoning_effort="max"`，不修改全局 Codex 默认配置。沿用各机本地 Codex 登录，不跨机器复制或输出凭据。启动与恢复入口见 [Codex 部署说明](docs/deployments/codex.md) 。依赖目录按本节运行数据约定保留，删除须明确授权。

`runtime-data/claude-acp/`（仅 macOS）：新 Mac 部署使用的固定版本 Claude ACP 适配器及项目内依赖，不依赖运行时下载。与 vendor 构建一起保留，删除前需明确授权；不保存登录凭据。

`runtime-data/vendor/wechat-acp/`：基于官方固定提交的 `wechat-acp` 源码工作副本，包含“发送失败假成功”的本地根因修复并先在 macOS 验证。项目直接运行使用这个固定构建，不修改 `/Users/mac/node_modules/wechat-acp`，也不以 `npx ...@latest` 作为修复后生产入口。复制到本目录后按 `runtime-data/` 清理规则处理；如需删除必须先经火球单独批准。

本地会话恢复补丁（仅 macOS）：单次 ACP 回合准备或模型响应等待最多 15 分钟；超时后确认旧 Agent 进程树清理成功，再为尚未执行的排队消息创建新会话。超时任务不会自动重跑，迟到回复会被拦截；清理失败时拒绝启动替代进程并提示恢复失败。启动时后台处理注入任务，停止时并行停止注入与会话，避免定时任务阻塞微信轮询或退出。补丁及回归测试保存在上述被忽略的本机源码目录，构建指纹由启动入口校验；不代表 Win10 已同步。异常处理与验证入口见 [Codex 部署说明](docs/deployments/codex.md) 。

`runtime-data/send-audit/`：微信消息发送尝试的脱敏 JSONL 审计，仅本机保留，`.gitignore` 忽略，不在 Git 跟踪。2026-10-02 新 Mac 实现记录时间、耗时、`client_id`、`ret`、成功／失败与具名错误类型；不包含消息正文、token、用户 ID、`context_token`、headers 或请求/响应体。该实现不包含旧 Mac 审计的尝试序号和 HTTP 状态字段，不代表历史完整补丁已恢复。首次实现不追加日志轮转，先观察真实增长量，再决定是否需要清理机制。删除审计文件或目录必须经火球单独批准。

`scripts/wechat-acp/`（双机通用目录，脚本按系统区分）：macOS 的 Claude 与 Codex 分别使用 `start-claude-daemon.sh`、`start-codex-daemon.sh`；Win10 的 Codex 使用 `start-codex-daemon.ps1` 与 `codex-config.win10.json`。各入口只调用本机固定版本依赖，找不到依赖时直接失败；Codex 默认使用 `gpt-6-luna`、`max` 和 `workspace-write`，不修改全局 Codex 配置。macOS 脚本继续校验构建、配置指纹与单实例；Win10 脚本校验 `wechat-acp@0.10.0`、`codex-acp@2.2.2`、`@openai/codex@0.163.0` 与专用配置，并通过 `CODEX_PATH` 指向项目内 CLI，由 `wechat-acp` 的 PID 门禁防止重复 daemon。`verify-send-failure.sh` 只调用测试夹具；`verify-codex.py` 创建隔离 ACP 会话并验证真实模型响应，不发送微信。整目录由 `scripts/` 整目录忽略，不进 Git。

`tools/bot-switch/`（双机共享入口，按系统检查本机依赖）：保存终端切换 Claude、Codex、CodeBuddy 的脚本与测试，可由 Git 跟踪；本机启动脚本、配置和运行依赖仍保存在忽略目录，各机分别准备和验证。目录仅存放共享源码和测试，临时数据遵循 `.tmp/` 约定；源码删除须明确授权。使用方式和当前验收状态见 [切换说明](docs/deployments/bot-switch.md) 。

统一入口支持在 macOS 切换 Codex 时通过 `--model` 与 `--effort` 指定本次配置；不指定时沿用固定默认值。脚本根据本地快照校验模型与强度组合，使用 `--list-models` 查看；清单未覆盖时停止并核对。Win10 的自定义参数待核验本机启动脚本，暂时拒绝执行。

新 Mac 启动脚本通过 `build-manifest.json` 校验上游提交、源码及构建指纹，并拒绝已有 Node 微信 Bot 实例。Claude preset 固定调用项目内 `0.85.1` 适配器，不在启动时下载依赖。登录数据位于本机 `/Users/mac/.wechat-acp/`，不进入仓库；启动入口不注册开机自启，也不恢复旧 Mac 定时任务。

`scripts/cron-tasks/windows/`（仅 Win10）：保存 Windows Task Scheduler 的任务包装脚本、提示词和注册入口；脚本存在不代表任务已注册或微信已送达。`calendar-event-reminder` 源文件按每天北京时间 09:30 检查次日 Google Calendar 日程并经 wechat-acp 投递微信，注册状态见 `ROADMAP.md`。新任务的状态日志只记录时间和退出码，不记录提醒正文。

`scripts/cron-tasks/launchd/`（仅 macOS）：保存本机定时任务的 plist 源文件，运行副本位于 `/Users/mac/Library/LaunchAgents/`。`runtime-data/cron/` 保存本机任务日志与互斥锁，不进 Git；成功仅表示脚本完成，微信到达需单独核验。脚本或 Skill 数据源缺失时任务失败退出，不生成占位内容。日志不得记录消息正文、凭据或原始接口响应。来源未恢复的任务不加载；当前恢复状态见项目 ROADMAP 与本地任务清单。停止任务使用对应 label 的 `launchctl bootout`，保留项目源文件和日志；删除须明确授权。

星球简报定时任务（仅 macOS）调用 `personal/skills/zsxq-raw-brief/` 中的 Skill 脚本；该脚本通过全局 `/Users/mac/.codex/skills/web-crawler/SKILL.md` 的知识星球 `feed` handler 抓取，并用 CDP 访问已登录的独立浏览器配置；任务细节见 `scripts/cron-tasks/README.md`。

`runtime-data/cron/glm-credentials.json`（仅 macOS）：智谱只读查询专用配置，权限为 `600`，不进 Git；不得复制到 plist 或日志。`scripts/cron-tasks/setup-glm-credentials.command` 提供隐藏输入的本机录入入口，不改变 Claude Code 的认证配置。全局额度 Skill 在环境变量和用户标准配置均未指定时，可将此文件作为本项目的 macOS 回退配置；所有手动查询与定时任务均调用全局 Skill 入口。

智谱额度手动查询、定时推送与转发统一使用 [固定卡片模板](/Users/mac/workspace/wechat-agent-bot/docs/deployments/glm-usage-template.md) ，不由 Agent 临时改版。

手动查询成功时只返回本次智谱或 Codex 额度卡片；只有查询报错时才返回脱敏错误，不输出执行过程或进度。每日 09:00 任务成功时只推送两张卡片；任一查询失败则不推送部分结果或旧卡片，当前包装脚本仅记录脱敏错误日志。

## Agent 入口

- Codex 读取 [`AGENTS.md`](AGENTS.md) 。
- Claude Code 先读取 [`CLAUDE.md`](CLAUDE.md) ，再按其指引读取通用规则。
- CodeBuddy Code 读取全局 `CODEBUDDY.md`（已内嵌本项目规则），并以 `AGENTS.md` 为通用规则源；作为 `wechat-acp` Agent 时用 `wechat-acp --agent "codebuddy --acp"` 拉起，macOS 与 Win10 部署见 [`docs/deployments/codebuddy.md`](docs/deployments/codebuddy.md)。
- macOS 或 Win10 使用 Claude 部署时读取 [`docs/deployments/claude.md`](docs/deployments/claude.md)；使用 Codex 部署时读取 [`docs/deployments/codex.md`](docs/deployments/codex.md)（macOS 模型、后台启动与微信实收验收通过；Win10 项目内依赖、真实模型请求和后台启动已验证；两机的规则读取与安全边界专项验收待补，Win10 微信实收另待确认）。后续新增 Agent 时，在 `docs/deployments/` 下复制既有手册模板新增一篇，并回填本段入口。
- 当前阶段和明确待办以 [`ROADMAP.md`](ROADMAP.md) 为准。

## 安全边界

当前 `wechat-acp` 会自动批准 ACP Agent 发出的权限请求。因此，仓库规则要求 Agent 在敏感操作前通过对话向火球说明具体动作、目标、风险和影响，并等待一次性确认。

这属于 Agent 行为约束，不是强制权限隔离。没有独立权限代理时，不得把 ACP 的自动批准视为火球已经确认。

## 历史与迁移

- 历史微信接入调研保留在 [`docs/research/`](docs/research/)
- 旧版自研 Bot 的完整代码和文档保存在 Git 分支 `archive/goal7-agent-v2-20260815`
- OpenClaw（`~/.qclaw/`）中的个人数据（如 `second-brain/items/`）逐步迁移到本仓库的 `personal/` 目录
