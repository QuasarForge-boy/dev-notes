# 多 AI Coding Agent 下的 MCP 配置统一与排障指南

> 适用场景：在同一台开发机上同时使用 Antigravity、Codex、Claude Code、Cursor、Gemini CLI 等多个 AI 编程工具，频繁遇到 MCP Server 配置分散、重复注册、迁移易错或启动无响应的问题。

---

## 1. 为什么多 Agent 环境的 MCP 容易失控？

MCP（Model Context Protocol）让不同的 AI 客户端可以共享同一批本地或远程工具，但各客户端的配置格式、存放路径和环境变量约定并不统一：

| 客户端 | 常见配置路径（示意） | 配置格式 | 常见差异点 |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/mcp_config.json` 及插件目录 | JSON | 支持全局配置与插件自带 MCP 合并 |
| **Codex** | `~/.codex/config.toml` | TOML | 使用 `[mcp_servers.<name>]` 表结构，而非 JSON `mcpServers` |
| **Claude Code** | `~/.claude.json`、项目 `.mcp.json` | JSON | 区分用户级与项目级，注意作用域覆盖 |
| **Cursor** | `~/.cursor/mcp.json`、项目 `.cursor/mcp.json` | JSON | 支持项目级共享配置，但易混入本机绝对路径 |
| **Gemini CLI** | `~/.gemini/settings.json` | JSON | MCP 配置嵌套在统一设置文件内 |

随着工具越来越多，典型痛点集中在四类：
1. **重名冲突**：同一个 MCP Server 同时出现在全局配置和项目配置里，或在不同插件中被重复定义。
2. **不可移植**：把个人电脑的绝对路径、Python 虚拟环境路径或明文密钥直接写进 `.mcp.json`。
3. **传输协议混用**：部分服务端已迁移至 `Streamable HTTP`，配置里却仍沿用过时的 `SSE` 端点或错误路径。
4. **静默失败**：命令缺失、Node/Python PATH 不一致或 `stdio` 输出混入调试日志，导致客户端卡死却看不到明确报错。

---

## 2. MCP 传输模式与高频故障排查

### 2.1 `stdio` 模式（本地进程）

`stdio` 模式通过子进程的标准输入/输出传输 JSON-RPC 消息，是最常见也最容易踩细节坑的模式：

- **坑 1：`stdout` 被日志污染**  
  MCP 协议严格要求 `stdout` 只能输出合法的 JSON-RPC 帧。如果自研或二次封装的 MCP Server 在启动时执行了 `print("starting...")` 或 `console.log(...)`，客户端解析会立刻中断。  
  **解法**：所有诊断日志一律写到 `stderr`（`console.error` / `sys.stderr`）。
- **坑 2：Windows 下 `npx` / `uvx` 找不到命令或超时**  
  部分 GUI 客户端启动子进程时未加载完整 Shell `PATH`，或 `npx` 首次拉包超时导致握手失败。  
  **解法**：
  - 优先显式检查命令是否在系统 `PATH` 中可用；
  - Windows 环境使用 `cmd /c npx -y ...` 或锁定已全局安装的二进制路径；
  - 为耗时拉包的 Server 提前执行一次预热安装。
- **坑 3：相对工作目录漂移**  
  不同客户端拉起 `stdio` Server 时的 `cwd` 不一致，相对路径读取本地配置文件会找不到文件。  
  **解法**：通过显式环境变量或命令行参数传入数据目录，而不是假设 `cwd` 就是仓库根目录。

### 2.2 HTTP / SSE 模式（本地守护进程或远端服务）

- **区分协议类型**：确认服务端提供的是 `Streamable HTTP`（单一端点支持 POST/GET）还是旧版 `SSE`（分离的事件流与消息端点），不要盲猜 URL。
- **本机监听地址**：本地 MCP 服务优先绑定 `127.0.0.1` 而非 `0.0.0.0`，避免在公共网络暴露无鉴权工具接口。
- **代理环境变量干扰**：本地回环请求（`localhost` / `127.0.0.1`）若被系统 HTTP 代理劫持，常表现为握手超时或 `502 Bad Gateway`，务必确认 `NO_PROXY` 包含 `localhost,127.0.0.1`。

---

## 3. 可移植与安全配置规范

一份适合长期维护、也适合放进团队仓库的 MCP 配置，应遵守 4 条底线：

1. **绝不硬编码密钥**：Token / API Key 统一放到环境变量或系统密钥环中引用，不写入明文 JSON/TOML。
2. **区分全局工具与项目工具**：通用能力（文档查询、时间、通用搜索）放全局；强绑定某个仓库数据库或构建链路的放项目级 `.mcp.json`。
3. **固定最小工具面**：避免一次性挂载十几个重叠的 MCP Server——过多工具 Schema 会直接膨胀上下文并降低模型选工具准确率。
4. **先 Dry-Run 再落盘**：跨客户端迁移配置（如从 Codex 同步到 Cursor）时，先预览差异再写入，避免覆盖原有配置。

---

## 4. 自动化体检与跨端转换工作流

为了不再每次手工翻 5 个不同路径的配置文件，我写了一个零依赖的 Node.js CLI 工具 [**mcp-doctor**](https://github.com/QuasarForge-boy/mcp-doctor)，日常排查基本按下面三步走：

```bash
# 1. 扫描本机和当前项目下所有已发现的 Agent MCP 配置
mcp-doctor scan

# 2. 检查命令可达性、配置可移植性问题，并执行真实 MCP 握手探活
mcp-doctor check --probe

# 3. 跨客户端转换配置前，先用 dry-run 预览目标格式（例如 Codex TOML -> Cursor JSON）
mcp-doctor convert --from codex --to cursor --dry-run
```

### 一条实用的排障顺序

```text
配置文件能否被解析？
  └─ 否 ──► 检查 JSON 尾逗号 / TOML 引号与转义
  └─ 是 ──► 目标可执行文件 / URL 是否可达？
              └─ 否 ──► 检查 PATH、代理、端口监听状态
              └─ 是 ──► 执行 initialize 握手探测
                          └─ 失败 ──► 检查 stdout 日志污染或鉴权 Header
                          └─ 成功 ──► 检查客户端是否重名覆盖或未重启重载
```

按这套顺序自底向上定位，绝大多数“MCP 配置了但 Agent 看不到工具”的问题都能在 2 分钟内锁定根因。
