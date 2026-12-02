# PLAYBOOK — 全局 skill 怎么用(给人看的操作手册)

装了不会用等于没装。这份文档解决一个问题:**什么时候、说什么话、触发哪个 skill。**

> - **权威技能清单**在 `HARNESS.md`(自动生成,不漂移)和 `skills/global/catalog.json`。
>   本文是**用法**指南,不是清单 —— 不逐个枚举,只讲怎么用。
> - **架构和总览**在 `README.md`。**装机**在 `INSTALL.md`。

---

## 🎯 第一件事:你不需要记住全部

绝大多数 skill 是**模型按描述自动触发**的 —— 你一提"这报错了",`systematic-debugging`
自己就上来了,不用你喊。

**你真正需要记住的,是那些"不主动开口它就不会来"的。大概 11 个。** 先把这 11 个刻进脑子,
其余的忘掉也没关系。

---

## 🗣️ 需要你主动喊的 11 个

| 你心里想的 | 你说什么 | 触发 |
| --- | --- | --- |
| 这想法还没想透 / 帮我挑毛病 | **"grill me"** / **"盘问我"** | `brainstorming` |
| 这代码库到底哪里烂 | 🔒 **`/improve-codebase-architecture`** | `improve-codebase-architecture`(扫完出 HTML 报告,你挑一个再细聊) |
| 这设计行不行,先验证一下 | "先做个原型" / "spike 一下" | `prototype`(在 dev-project)|
| 我们说的好像不是一个东西 | "把术语定下来" / "写个 ADR" | `domain-modeling`(在 dev-project)|
| 上下文快满了但活没干完 | **"写个交接"** | `handoff` |
| 合并前帮我审一遍 | "review 一下我的改动" | `requesting-code-review` |
| 这个项目该装哪些技能 | "这个项目需要什么 skill" | `skill-find` |
| 想装个外面的 skill | 🔒 **`/skill-scanner`**("先扫一下安全";第二道 `/skillspector`) | `skill-scanner` |
| GitHub 上最近有什么好东西 | **"挖点宝藏项目"** / "find me good repos" | `github-gold`(在 productivity-project)|
| 现在只想要"敲哪条命令",别解释 | 🔒 **`/action-first`** | `action-first`(开关,说"normal mode"关掉) |
| 这段写得一股 AI 味 | **"去下 AI 味"** / "这段是不是很 AI" | `no-ai-slop`(在 craft-project/writing;**你得把稿子递给它**) |

其余的按需(都在 productivity-project,用 `skill-find` 装进项目):`teach`(让它教你一个概念,多轮带记忆)· `first-principles-thinking`(逼它
从第一性原理重推,别照搬惯例)。

### 🔒 标记的那些:模型**看不见**它们

上表大多数技能,模型其实**能**自己触发,只是它们属于"你不提就不会主动做"的深思熟虑动作。
但带 🔒 的不一样 —— 它的 frontmatter 里有:

```yaml
disable-model-invocation: true
```

**这意味着模型的技能列表里根本没有它**,连"想起来"的机会都没有。直接让 agent 调用会被硬拒:

```
Skill <name> cannot be used with Skill tool
due to disable-model-invocation
```

**所以只有两种用法:** ① 你敲斜杠命令,比如 `/action-first`、`/improve-codebase-architecture`、`/skill-scanner`;② 你开口要,agent 直接把那个文件读进来照做
(走 Read,不走 Skill)。

**为什么要这样设计** —— 拿 **context load 换 cognitive load**:

| | model-invoked(其余全部) | 🔒 user-invoked(点名才用) |
| --- | --- | --- |
| 常驻上下文成本 | 每轮都花(描述在窗口里) | **0** |
| 谁负责记得它存在 | 模型 | **你**(所以才有这张表) |

`action-first` 是个输出风格开关,只在你想要它的那一刻才有意义 —— 让它每轮占位置不划算。
`improve-codebase-architecture` 要通读整个代码库、很慢,只在你想做体检时才跑(上游也是这么设的)。
另外四个也是 🔒:`openspec-apply-change` / `openspec-archive-change`(走 `/opsx:` 命令)、`skill-scanner` / `skillspector`(装外部 skill 前才扫)。

> **一个踩过的坑**:写 skill 的标尺以前也是 🔒(`writing-great-skills`)。结果是你说
> "帮我写个 skill" 时,触发的是 `skill-creator`,**标尺永远不在场** —— 它就在那儿,却在最需要它的
> 那一刻缺席。现在两者合并成 model-invoked 的 `skill-creator`,标尺随它一起来。
> **教训:把一个东西设成 🔒 之前,先问它会不会在别的技能触发的场景里被需要。**

## 🤖 会自动来的(别操心)

一写代码 → `test-driven-development` · 一报错 → `systematic-debugging` ·
一说"完成了" → `verification-before-completion` · 一提 PDF/Word/Excel/PPT →
`officecli` / `markitdown`(PDF 用本机自装的 `pdf`,见 INSTALL.md)· 多步实现 → `writing-plans`(`executing-plans` 在 dev-project)。

OpenSpec 那 4 个走 `/opsx:` 命令,不靠描述触发。

> 想知道某个技能到底属于哪一类?看它的 frontmatter 有没有 `disable-model-invocation: true`
> —— 有就是 🔒(模型看不见,只能你喊),没有就是描述匹配自动触发。Codex 不认这个字段,
> 🔒 的 skill 还要在 `agents/openai.yaml` 里写 `allow_implicit_invocation: false`。
> 一行命令列出所有 🔒 的:
> `grep -l "disable-model-invocation" ~/.claude/skills/*/SKILL.md`

---

## 🚀 主线:vibe coding 一个程序(0 → 合并)

### ① 想清楚 —— 别跳过,这步最省时间

> 你:**"我想做个 X。grill me"**

`brainstorming` 上场。它的规矩是:

- **先定规模**:说清楚的小事直接做;小改动在聊天里对齐;项目才写设计文档
- **一轮问完互不依赖的问题**(最多 4 个,编号);依赖没答的问题留到下一轮
- **每个问题都先给出它推荐的答案**,回"是"就等于采纳 —— 你的活是"纠正它",比"从零想一个"便宜得多
- **能从代码库/文件系统查到的事实,它自己去查**,只把**决策**交给你
- **设计文档写完先过"实施者检查"**:子 agent 扮演实施者读一遍,只把会改变做法的问题带回来
- **你不点头,它不动手**

> 术语对不齐 → 顺手 `domain-modeling`,把词钉死在 `GLOSSARY.md`
> 核心设计没把握 → `prototype`,花 20 分钟写个一次性玩具验证,别在纸上吵

### ② 落成计划

> "写个实现计划" → `writing-plans`
> 或 `/opsx:propose` → OpenSpec 生成 proposal / design / tasks

### ③ 把技能装进项目

> "这个项目需要什么 skill" → `skill-find` → 你同意后它跑 `node harness.mjs add frontend-design,frontend-dev-guidelines <项目目录>`

**装进项目的技能,Claude Code 在当前会话就能用(刚建的 `.claude/skills/` 先 `/reload-skills`);Codex、Cursor、OpenCode、Pi 在项目里新开会话。** 不要了就 `node harness.mjs remove <技能>|all <项目目录>`。
这是分层的意义:不装就完全不花钱。

### ④ 写

`test-driven-development` 自动上场:先写会失败的测试 → 最小代码通过 → 重构。
新增的三条硬规矩:

- **只在系统边界 mock**(外部 API / DB / 时间 / 随机),**绝不 mock 自己的模块**
- **禁止同义反复的断言** —— 期望值不能用实现的算法再算一遍,要写死成独立的字面量
- **通过接口验证**,不要绕到数据库里查

> 设计模块接口时 → `codebase-design`(深模块、接缝切在哪、"删除测试")

### ⑤ 卡住了

> 报错 → `systematic-debugging`

**新增的 Phase 0 硬门禁:先造出一条稳定会变红的命令,才准开始猜原因。**
"还没有复现命令就开始读代码找理论" —— 这正是它要拦的失败模式。

### ⑥ 收尾

> "完成了" → `verification-before-completion` 会拦你:**拿证据来**
> "review 一下" → `requesting-code-review`:派**两个并行子 agent**,一个只查代码规范
> (含 Fowler 坏味道基线),一个只查是否符合原始需求 —— **两份报告分开呈现,不合并**
> (一个通过、另一个挂,是常事)
> 有意见 → `receiving-code-review`(技术性回应,不是无脑照做)
> "收掉这个分支" → `finishing-a-development-branch`

### ⑦ 没干完就要断了

> **"写个交接"** → `handoff` 把状态压成项目根目录的 `HANDOFF.md`(自动脱敏 key/密码;已有就原地更新;
> 默认不进 git,要换机器接手时才提交,公开仓库永不提交),下个会话直接接上。

---

## 🔁 另外几条高频路径

**修 bug**
`systematic-debugging`(先造复现命令)→ `test-driven-development`(把 bug 写成失败测试)
→ `verification-before-completion`

**接手一个烂代码库**
🔒 `/improve-codebase-architecture`(扫出候选 + 可视化 HTML 报告,带 before/after 图和推荐强度)
→ 你挑一个 → `brainstorming` 盘问细节 → `codebase-design` 定接口 → `domain-modeling` 同步术语

**改这个 harness 本身**
`skill-creator` —— 写新 skill、审已有 skill、审 CLAUDE.md / AGENTS.md(在这个仓库里改
`prompt/core.md`)都是它,自带标尺(`references/rubric.md`)、术语、注册契约和 eval 工具。
说"帮我写个 skill""审一下这个 SKILL.md"或"审一下 CLAUDE.md"就来,不用喊。
外面挖来的:`book-to-skill`(在 productivity-project,把一本书挖成 skill)→ `skill-scanner`(装任何外部 skill 前先扫)
→ 跑 `node scripts/gen-harness.mjs`,再 `node harness.mjs check`,最后 `node harness.mjs update`

> ⚠️ **别把外部 skill 直接 clone 进 `~/.claude/skills/`** —— 那样它只在这一个 agent、这一台电脑上有;
> 和仓库里的 skill 同名的话,安装器还会报冲突。要装就装进仓库 `skills/global/`(或某个 pack),再 `update`。

**非代码工作(研究 / 写作 / 金融 / 营销)**
`skill-find` 把对应 pack 的技能装进项目。全局层里仍然好用的:`brainstorming`(盘问任何决策,
不限代码)· `handoff` · `officecli` / `markitdown`(`teach` 在 productivity-project)。

**挖 GitHub 上的好东西** —— `github-gold`,用法有三点反直觉,知道了才用得对:

- **它可以空手而归。** "这周 agent-memory 方向没有值得看的" 是有效结果,不是失败。
  会凑数的搜索才是没用的 —— 它扫 40–80 个候选,只给你 3–7 个。
- **看它砍掉的("also-rans")比看它推荐的更有用。** 那几行写了每个被砍的理由,
  你觉得砍错了就说,它的口味才校得准。第一次跑基本都要校一轮。
- **它记得给你看过什么**(seen 列表存在系统临时目录),所以第二次跑不会重复推荐。
  想让它重新考虑某个项目,直说。

给方向能显著提高命中率:"最近两周的 AI agent 工具" 比 "有什么好项目" 好得多。

---

## 🧠 一句话记法

> **想不清就 grill,动手前先 plan,写代码自动 TDD,说完成前先验证,
> 合并前双轴 review,做不完就 handoff。**

---

## 📐 为什么不是全部塞进全局

全局层是**常驻收费**的:每个技能的 description 每轮都在上下文里。实测(2026-07):

| | |
| --- | --- |
| 全局技能常驻成本(仅 name + description) | **~3,300 tokens / 轮** |
| 若所有正文都加载(实际不会) | ~87,500 tokens |
| 常驻部分占技能全文比例 | **3.8%** |

在 1M 上下文里常驻成本约 **0.3%** —— 渐进式披露有效,正文只在触发时才读。
**所以"token 太贵"已经不再是限制因素。**

真正的限制变成了**区分度**:

> 早期的问题是"模型不够强,选错技能"。
> 现在的问题是"两个技能描述重叠,导致**根本不存在**正确答案可选"。
> 模型再强也救不了设计缺陷。

**因此加新 skill 的判据是这一条:**

> **能不能用一句话说清 —— 什么时候该用它,而不该用它旁边那个?**
> 说不清 → 它和旧的是同一件事,**该合并进旧的,不该新增。**

这也是为什么每个 skill 的 description 里都硬写了区分句("Distinct from …")。
2026-07 引入 `mattpocock/skills` 时按这条执行:重叠的 5 个**改造进已有技能**,
只有真空白的 5 个才新增 —— 所以是 31→36,不是 31→53。

**分层规则:**

| 层 | 放什么 | 成本 |
| --- | --- | --- |
| **全局** `skills/global/` | 零领域假设的流程 / 路由 / 元技能 | 常驻,每轮都花 |
| **本地包** `skills/project-packs/` | 领域专属(论文 figure、DCF 模型、SwiftUI…) | **进目录才加载,不进免费** |

判断题:**"这个技能,我写论文时用得上吗?做金融建模时用得上吗?"**
都用不上 → 进本地包。

---

## ⚠️ 常见误区

- **"技能装了它就会自动变好"** —— 不会。`brainstorming` 这类要你开口喊。
- **"全局技能越多越强"** —— 重叠的技能会互相稀释,让模型无从选择。宁可合并。
- **"跳过 grill 直接写"** —— 最常见的浪费。需求没问透写出来的东西大概率要返工。
- **"说完成了就是完成了"** —— `verification-before-completion` 存在的理由:证据优先于断言。
- **手改生成的内容** —— `HARNESS.md` 里 `<!-- PACKS:BEGIN -->` 之间的内容跑 `node scripts/gen-harness.mjs`,
  别手写,`node harness.mjs check` 会拦你;各 agent 指令文件里 `ai-agent-config-sync` 标记之间的那段
  改仓库的 `prompt/core.md`,别在本机改 —— 本机改了 `update` 会报冲突。
