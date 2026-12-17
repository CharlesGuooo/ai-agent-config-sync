# Antigravity harness 适配

同一份仓库配置供 Antigravity 桌面版和 `agy` 使用。用户已确认将 `antigravity` 注册为正式 agent，接入全局指令、19 个全局 skill、10 个 pack、MCP 目录及凭证 guard。客户端范围是已装的 Antigravity App 2.41.1 与 CLI 1.5.32，权限由客户端采用其默认值，现有 LSP bridge 继续由 Codex 使用。

## 配置归属

| 内容 | 路径 | 安装器管理的内容 |
| --- | --- | --- |
| 全局指令 | `~/.gemini/config/AGENTS.md` | `prompt/core.md` 生成的标记块及 Antigravity 的 MCP 使用说明 |
| 全局 skill | `~/.gemini/config/skills/` | 指向仓库的 skill 链接 |
| Pack 与项目 skill | `<pack 或项目>/.agents/skills/` | 按选定的 pack 或 `harness add` 同步 skill |
| MCP | `~/.gemini/config/mcp_config.json` | `mcpServers` 下由 catalog 生成的各个条目 |
| 凭证 guard | `~/.gemini/config/hooks.json` | `ai-agent-config-sync-guard` 这个命名的 `PreToolUse` hook |

桌面和 CLI 读取上述全局指令、技能、MCP 和 hook。工作区信任沿用客户端机制。[配置发现](https://antigravity.google/docs/customization-discovery/) · [规则](https://antigravity.google/docs/rules/) · [工作区信任](https://antigravity.google/docs/workspace-trust/)

新 adapter 复用 `buildPlan`、按 JSON 键合并和三方比较。`install`、`update`、`doctor`、`add`、`remove`、`resolve` 和 `uninstall` 通过现有入口处理它。客户端设置、登录数据、其他 hook、个人 MCP 和个人 skill 由本机管理。

## 工作区 skill 发现

本机两个版本都含有工作区路径检查，公开复现显示工作区外的目录链接和外部发现清单都可能被跳过。优先用隔离的 skill 样例验证客户端实际发现路径。若工作区外链无法加载，或登录前无法证实能加载，则采用已在同类环境验证过的工作区实体目录。全局 skill 使用能在两端发现的仓库引用，优先沿用目录链接。[技能发现文档](https://antigravity.google/docs/customization-discovery/#discovery-manifests) · [macOS 复现](https://discuss.ai.google.dev/t/workspace-skills-under-agents-skills-are-not-discovered-when-using-directory-symlinks-antigravity-2-0-macos/206205)

工作区副本由仓库生成，保留 skill 的 `SKILL.md` 和随附资源。`update` 同步 harness 拥有的副本，内容指纹用于发现本机改动。副本标记记录目标和源路径，需要相邻 skill 或仓库资源的脚本从源目录执行。已有的个人 skill 或改过的副本保留并走冲突流程，移除与卸载只清理 harness 拥有且未修改的副本。`harness add` 生成的副本继续使用项目的 `.git/info/exclude`。另一种做法是逐个项目附加共享仓库目录，让客户端在工作区内读取源文件，这会改变桌面项目和 CLI 的打开方式。

## MCP 和凭证

- 依据 catalog 的平台筛选和开关渲染。在当前 macOS 上预期 20 个条目，8 个默认开、12 个以 `disabled: true` 保留。普通远程条目使用原生 `serverUrl`，本地条目使用 `command`、`args` 和字面量 `env`。同名的凭证环境变量由本地进程继承。[MCP 配置](https://antigravity.google/docs/mcp/)
- 对需要 Bearer 凭证或在 URL 中使用环境变量的远程条目，由仓库脚本在运行时处理 URL 变量，再通过固定版本的 `mcp-remote` 启动 Streamable HTTP 转发。Bearer header 参数只含变量名和占位符，由桥接进程从环境读取。缺少必需变量时，错误只报变量名。安装与更新结果可以在凭证尚未设置时生成，包括默认关闭的 Supabase 条目。[CLI 配置变量的现状](https://taskhold.com/guides/antigravity-cli-mcp-server-not-connecting#var-in-headers-is-sent-as-written) · [mcp-remote 的 header 配置](https://github.com/punkpeye/mcp-remote#custom-headers)
- `doctor` 沿用默认启用服务的环境变量检查，通过安装预演发现工作区副本的修改。`doctor --deep` 通过 `agy mcp list` 检查 CLI 能否读取配置，真实连接和工具列表另行验证。桌面进程按现有方式取得 PATH 和环境变量。

## 凭证 guard

沿用 `scripts/hooks/guard.mjs` 的凭证文件规则，为 Antigravity 接入 `toolCall.args` 中的 `Path` 和 `CommandLine`。匹配原生文件读写、编辑和终端工具。命中时向 stdout 传 JSON `deny` 并以 0 退出，正常调用继续由客户端的权限策略处理。原因只包含命中的路径。全局 hook 由两端直接加载，工作区 hook 另有信任规则。[Hook 配置和协议](https://antigravity.google/docs/hooks/) · [工作区信任](https://antigravity.google/docs/workspace-trust/)

## 验收

1. 用临时 home 验证安装、重复更新、技能同步、按条目冲突和卸载。预先放入用户自有指令、MCP、hook 和技能，检查其内容保留。对副本覆盖新增、更新、撤销和本机修改。
2. 用虚拟凭证测试配置渲染、stdio 继承和转发的 HTTP 握手。凭证值只在测试进程环境和本地测试服务收到的 header 中出现。
3. 用已安装版本的 payload 样例检验 guard。读写凭证文件和终端读取时应收到 `deny`，样例文件及普通命令应继续执行。现有 Claude Code 和 Codex 的 guard 测试通过。
4. 跑全量测试、`harness check` 和生成文档检查。审核本机 `install --agents antigravity --dry-run --verbose` 后再安装，随后检查 `update --dry-run`、`doctor --deep` 及 `agy mcp list`。
5. 本机登录后，在两个客户端检查全局和工作区 skill 的实际发现及 MCP 状态，分别用临时 `.env` 样例验证 guard 的实际拦截。仅通过配置读取或脚本测试的项目按实际验证层级记录。
