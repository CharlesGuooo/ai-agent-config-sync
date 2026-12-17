# Agents Overview — 人看的总览手册

本仓库把**一套** skill / 指令 / MCP / hook 配置装到任意电脑(Windows · macOS · Linux)上的任意几个
AI agent:Claude Code · Codex · Cursor · OpenCode · Pi · Antigravity。这份 README 是**给人看的概览**。

> **👉 怎么用这些 skill(流程 + 该说什么话)在 `PLAYBOOK.md`** —— 装了不会用等于没装,先读它。
> **给 agent 看的路由清单**在 `HARNESS.md`(pack 索引是生成的)。
> **装机步骤**在 `INSTALL.md`,**设计和原理**在 `docs/harness-v2.md`。

---

## ⚙️ 怎么装、怎么同步

```bash
node harness.mjs install --agents claude --dry-run   # 先看会做什么
node harness.mjs install --agents claude,codex       # 装哪几个 agent 由你点名
git pull && node harness.mjs update                  # 之后每次更新
node harness.mjs doctor                              # 体检:漂移、冲突、遗留、缺的环境变量
```

三条原理:

- **skill 由仓库同步**:全局和大多数项目 skill 链接回仓库(Windows 用 junction)。Antigravity 的
  pack 和项目 skill 由 `update` 同步为工作区内的副本，保留本机编辑并报告冲突。
- **按条目合并**：仓库只同步它定义的 MCP、hook、指令等条目。Claude 和 Codex 可按机器启用
  [个人偏好](INSTALL.md#personal-preferences)，同步默认模型、推理等级、权限，以及 Codex 快捷键和五个模型预设。
- **三方比较**:本机改过仓库管的条目,安装器不覆盖,报冲突,用 `node harness.mjs resolve` 决定用哪边。

---

## 🤖 Agents

| Agent | 入口 | 指令 | skill | MCP |
| --- | --- | --- | --- | --- |
| **Claude Code** | `claude` | `~/.claude/CLAUDE.md` | `~/.claude/skills/` | `~/.claude.json` |
| **Codex CLI** | `codex` | `~/.codex/AGENTS.md` | `~/.codex/skills/` | `~/.codex/config.toml` |
| **Cursor** | 打开目录 | 设置 → Rules(粘贴一次) | `~/.cursor/skills/` | `~/.cursor/mcp.json` |
| **OpenCode** | `opencode` | `~/.config/opencode/AGENTS.md` | `~/.config/opencode/skills/` | `~/.config/opencode/opencode.json` |
| **Pi** | `pi` | `~/.pi/agent/AGENTS.md` | `~/.pi/agent/skills/` | `~/.pi/agent/mcp.json` |
| **Antigravity** | 桌面 App / `agy` | `~/.gemini/config/AGENTS.md` | `~/.gemini/config/skills/` | `~/.gemini/config/mcp_config.json` |

**能力矩阵(诚实版)**:

| | Claude Code | Codex | Cursor | OpenCode | Pi | Antigravity |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| 6 条核心原则 | ✅ | ✅ | ✅(手动粘贴) | ✅ | ✅ | ✅ |
| 全局 skill | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 本地 pack skill | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ 工作区副本 |
| MCP | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| guard/format hooks | ✅ | ✅ | ❌ | ❌ | ❌ 无声明式 hooks | ✅ guard |
| 子 agent(并行扇出) | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| LSP | ✅ 4 语言 | ❌ | ✅ 内建 | ✅ 原生 40+ | ❌ | 桌面内含语言服务组件 |

Pi 上有 5 个 skill 会降级为顺序执行(`requesting-code-review` 双轴、`codebase-design`
DESIGN-IT-TWICE、`improve-codebase-architecture`、`dispatching-parallel-agents`、
`subagent-driven-development`)—— 处理办法写在 `agents/pi/notes.md` 里,它会照做并**主动
声明自己是顺序跑的**,不会假装并行过。

---

## 📜 Core Principles(6 条,启动即载入)

每个 agent 的 system prompt 顶部是 6 条**可执行**原则(不是抽象口号,带自检):

1. **Think before acting** — 说清假设;多种解释都摆出来,不默默选一个。
2. **Simplicity first** — 最小可行代码;200 行能 50 行做完就重写。
3. **Surgical changes** — 只碰任务需要的;每一行改动都能追溯到需求。
4. **Exhaust options before giving up** — "不行"是待验证的假设,不是结论。
5. **Verify before claiming success** — 用证据(跑/测/看)证明,再说"完成"。
6. **Preserve context and align with the goal** — 不为子任务牺牲真实目标。

> 对齐 andrej-karpathy-skills 的 `karpathy-guidelines`,装在 system-prompt 层,零 skill-match 开销。
> 源头是 `prompt/core.md`,安装时拼进每个 agent 的指令。

---

## 🌐 Global Skills(19 个,6 agent 共享,每次会话都在)

每个 agent 的 skill 目录里各有一份指向仓库的链接。按分类(权威清单见 `skills/global/catalog.json`):

| 分类 | 数 | 是什么 |
| --- | --- | --- |
| Process | 7 | 流程纪律:**brainstorming**(盘问引擎)/ writing-plans / TDD / systematic-debugging / verification / **handoff** / **action-first** |
| Routing & Meta | 4 | `skill-find`(给项目找 pack 技能并装进去)/ **`skill-creator`**(写 skill + 审 skill,含标尺与 eval 工具)/ `skill-scanner` + **`skillspector`**(两道安全扫描) |
| Code Review | 1 | `requesting-code-review`(**双轴并行**) |
| **Design & Architecture** | 1 | `improve-codebase-architecture` |
| OpenSpec | 4 | explore / propose / apply-change / archive-change |
| Document | 2 | **officecli**(Word/Excel/PPT 引擎,取代旧 docx/xlsx/pptx)/ markitdown;`pdf` 是 Anthropic 的,条款不许转载,2026-12-01 起不在仓库里,本机自装(INSTALL.md) |

其中 6 个只在你点名时才用(模型的技能列表里没有它们):`action-first` / `improve-codebase-architecture` / `openspec-apply-change` / `openspec-archive-change` / `skill-scanner` / `skillspector`。

其余的技能搬进了 pack,用 `skill-find`(`node harness.mjs add`)装进项目:`dev-project` 有 `codebase-design` / `domain-modeling` / `prototype` / `dispatching-parallel-agents` / `subagent-driven-development` / `executing-plans` / `using-git-worktrees` / `receiving-code-review` / `finishing-a-development-branch`,`dev-project/testing-qa` 有 `playwright-interactive`,`productivity-project` 有 `first-principles-thinking` / `github-gold` / `teach` / `book-to-skill`,`craft-project/writing` 有 `no-ai-slop`。`using-superpowers` 和 `high-agency` 已删除。

---

## 📦 Local Project Packs(10 个)

按领域组织。**日常用法:在自己的项目里说要做什么,`skill-find` 从 pack 里推荐几个 skill,你同意后它跑
`node harness.mjs add <skill>[,<skill>…] <项目目录>` 把它们装进项目**(给本机每个已装的 agent;`remove` 撤掉;
生成的链接和副本由项目的 `.git/info/exclude` 忽略)。在 pack 目录里启动 agent(Cursor:打开那个目录)仍然能加载整个 pack;
已经开着的会话里 `cd` 过去不算。每个 pack 的完整 skill 清单和数量见 `HARNESS.md`(生成、不漂移):

| Pack | 领域 / 何时进 |
| --- | --- |
| `~/dev-project/` | 软件开发(8 层:frontend / backend / cloud-platform / testing-qa / devops-sre / agent-dev / ml + 根) |
| `~/finance-project/` | 量化/交易(容器:trading / research / portfolio / quant-methods) |
| `~/research-project/` | 学术/科研(AI/CS 取向。容器,5 个子包:literature / gates / manuscript / review / talks) |
| `~/marketing-project/` | 营销/SEO/增长/音频(ElevenLabs 套件)/ 小红书 · WeChat |
| `~/productivity-project/` | 工作流(Notion / Obsidian / NotebookLM / Google Workspace)、求职与简历、调研到决策 |
| `~/data-analysis-project/` | 数据分析/EDA/统计/可视化 |
| `~/ios-project/` | iOS/SwiftUI(widget/Live Activity / Rive / 动画 / HIG 设计 / Mac 构建 runbook) |
| `~/craft-project/` | 跨领域「功力」(writing:中文去 AI 味;design:审美/anti-slop) |
| `~/media-project/` | 视频剪辑(ffmpeg / 多机位同步与剪辑 / 字幕 / 叠加 / 降噪) |
| `~/life-project/` | 命理(八字 / 风水 / 六壬 / 梅花 / 奇门 / 塔罗 / 星盘)与情感 |

新开一个任意项目时:说要做什么,`skill-find` 会按本仓库 `HARNESS.md` 的 pack 索引推荐 skill。

---

## 🔌 MCP Servers

唯一来源 `mcp/catalog.json`,安装时按各 agent 的格式和当前系统生成。API key 全走环境变量(见 `INSTALL.md`)。

**默认开(8)**:`github` · `memory` · `filesystem` · `context7` · `sequential-thinking` ·
`brave-search` · `playwright` · `chrome-devtools`。

**默认关,按项目打开(11)**:`supabase` · `vercel` · `railway` · `expo-mcp` · `magic` ·
`cloudflare-{docs,workers-builds,workers-bindings,observability}` · `revenuecat` · `lsp`(只给 Codex);
macOS 上另有 `xcodebuildmcp` · `ios-simulator`。

怎么打开:每个 agent 的指令里都写了(Claude:`claude --mcp-config ~/.claude/mcp-templates/<名>.mcp.json`,
或把那个文件拷进项目当 `.mcp.json`;Codex:`codex -c mcp_servers.<名>.enabled=true`)。

---

## 🪝 Hooks

`scripts/hooks/guard.mjs`(在 Bash / PowerShell / Read / Edit / Write 之前运行,只拦"会读或外发密钥文件"的调用:
`.env*` / `auth.json` / `id_rsa*` / `*.pem|p12|pfx` / `secrets/`、`credentials/` 目录;危险命令不再拦,那交给 agent 自己判断)
和 `format.mjs`(项目有 formatter 配置才格式化),直接从仓库运行,装在 Claude Code 和 Codex。
Codex 要在它自己里面信任一次这些 hook 才会运行(装好后、clone 挪了位置后)。
Antigravity 的桌面 App 和 CLI 共用 `~/.gemini/config/hooks.json` 中的凭证 guard。
Cursor / OpenCode / Pi 没有 hook,它们的指令里写了:危险命令先确认,不读凭证文件。

---

## 📁 仓库结构

| 路径 | 是什么 |
| --- | --- |
| `harness.mjs` + `lib/` | 安装器(Node 20+,零依赖) |
| `skills/global/` | 全局 skill + `catalog.json` |
| `skills/project-packs/` | 各领域 pack |
| `prompt/core.md` + `agents/<agent>/notes.md` | 提示词的公共部分和各 agent 自己的那一段 |
| `agents/claude/commands/` · `agents/opencode/commands/` | 斜杠命令 |
| `mcp/catalog.json` | MCP 清单 |
| `scripts/hooks/` | guard / format |
| `scripts/gen-harness.mjs` | 生成 `HARNESS.md` 的 pack 索引 |
| `tests/` | `node --test "tests/*.test.mjs"` |
| `docs/harness-v2.md` | 设计、规则、已知限制 |
| `.local/`(不提交) | 本机的安装状态 + 生成的 Cursor 规则;挪 clone 时要一起带走 |

---

# 📖 Meta:如何写好一个 Skill(Matt Pocock)

> 出自 Matt Pocock 的演讲 *"The Missing Manual: How to Write Great Skills"*。这套标尺现在活在
> `skills/global/skill-creator/references/rubric.md`(术语定义在同目录 `writing-for-agents.md` 和
> `SKILL-MECHANICS.md`,逐字跟随上游 `writing-for-agents`),由 **model-invoked** 的 `skill-creator`
> 在写/审 skill 时自动读进去 —— 不用你记得喊。同一套标尺也用来审 CLAUDE.md / AGENTS.md /
> `prompt/core.md` 这类每轮都加载的说明。
> 下面是给**人**看的浓缩版。核心目标叫 **Predictability**:让 agent 每次走**同一套过程**(不是同一个输出)。

## 四个维度

**① Triggering(怎么被调用)**
- **model-invoked**:保留 `description`,agent 自动触发、别的 skill 也能调 —— 但每条 description
  常驻上下文,增加 **context load**。
- **user-invoked**(`disable-model-invocation: true`):只有人敲名字能调,**零 context load**,
  但增加 **cognitive load**(你得记得它存在)。太多时用一个 **router skill** 统管。
- **写 description**:把**引导词前置**;**一个 branch 一个触发**(同义词重复 = duplication,合并);
  砍掉正文已有的身份介绍。

**② Structure(内部布局)**
- 两种内容:**steps**(有序动作)和 **reference**(支撑资料),可自由混合。
- **信息层级阶梯**:in-skill step → in-skill reference → **external reference(context 指针)**。
  只在主 `SKILL.md` 放**每个 branch 都要**的;只有某 branch 用的,推到 `references/*.md` 后面挂指针
  (**progressive disclosure**)。
- 每个 step 收在一个**完成判据**上,要**可检验**且(必要时)**穷尽**("每个改过的 model 都交代了",
  不是"产出一个变更列表")—— 模糊判据会招致 **premature completion**。

**③ Steering(让它照你的意思做)**
- **引导词(leading words)**:模型预训练里已有的紧凑概念(*vertical slice* / *tight* / *red* /
  *tracer bullets*),写进 skill 反复出现,用最少 token 锚定一整片行为。可在推理轨迹里**验证**它被采纳。
- **拆步骤隐藏未来**:agent 常在准备步骤(如"提澄清问题")偷懒赶着去做最终目标。把后续步骤**拆成独立
  skill**、当前只让它看到这一步,能逼它在当前步多投入。

**④ Trimming(修剪)**
- **单一权威源**:每个含义只有一处,改行为 = 改一处。
- **相关性**:每行还切题吗?
- **别当缓存**:`package.json` 脚本、目录结构、`--help` 这类一查就有的,别抄进文档(抄了会过期);
  只写查不到的:没写下来的约定、为什么这么选、配置里看不出的坑。
- **no-op 删除测试**(逐句):删掉这句,行为会变吗?不变就整句删,**要狠**。

## 八个失败模式(拿来自查)
- **Premature completion** —— 步骤没真做完就收(注意力滑向"完成")。先磨判据,再考虑拆步骤。
- **Duplication** —— 同一含义多处出现,费 token 又抬高它的层级权重。
- **Cache** —— 照抄环境里一查就有的东西,迟早过期。
- **Sediment(沉积)** —— 加着安全、删着危险,于是攒下过时废料。没有修剪纪律的默认下场。
- **Sprawl** —— 单纯太长(哪怕每行都活)。解药是阶梯:reference 推到指针后、按 branch/序列拆。
- **No-op** —— 模型本来就会做的话,白占 load。弱引导词(*be thorough*,它本来就 thorough)= no-op,
  换更强的词(*relentless*),不是换技巧。
- **Negation** —— 用禁令引导会反噬:*别想大象*,大象就来了。改成**正向陈述目标行为**,让被禁的那个
  压根不出现在文本里;实在没法正着说的硬护栏,也要配一句"那该怎么做"。
- **Restatement** —— 同一个特质在几处用一串词描述("快、确定、低开销"),收成一个现成的词(*tight*)。

---

# 🗂️ 文档地图

| 文档 | 给谁 | 干嘛 |
| --- | --- | --- |
| **README.md**(本文) | 人 | 概览 / 架构 / 怎么用 + skill meta 知识 |
| **PLAYBOOK.md** | 人 | 什么时候用哪个 skill、该说什么话 |
| **HARNESS.md** | agent | 运行时路由(pack 索引是生成的) |
| **INSTALL.md** | 装机的人/agent | 新机器怎么装、环境变量怎么设 |
| **docs/harness-v2.md** | 维护者 | 安装器的设计、规则和已知限制 |
