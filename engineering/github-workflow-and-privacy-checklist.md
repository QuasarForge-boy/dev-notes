# GitHub 工程规范：提交习惯、隐私邮箱与开源脱敏清单

> 适用场景：长期维护个人 GitHub 主页、开源工具仓库和技术笔记库，确保仓库既专业可读，又不会在公开提交历史中意外泄露个人隐私或敏感凭证。

---

## 1. 隐私邮箱防泄漏：公开仓库第一条安全线

很多人第一次往 GitHub 推送公开仓库或创建公开 Gist 时，会直接沿用本地配置的个人常用邮箱（如 QQ 邮箱、学校邮箱或工作邮箱）。一旦推上公开仓库，**邮箱地址会永久写入 Git Commit 元数据**，很容易被自动化爬虫抓取。

### 正确配置方式

1. 登录 GitHub → **Settings** → **Emails**；
2. 勾选以下两项：
   - `Keep my email addresses private`（使用 GitHub 分配的 `<id>+<username>@users.noreply.github.com`）
   - `Block command line pushes that expose my email`（硬拦截携带明文邮箱的推送，强烈建议开启）
3. 在本地配置 Git 邮箱：

```bash
# 全局配置（所有新仓库默认生效）
git config --global user.email "<id>+<username>@users.noreply.github.com"

# 或仅针对某个公开仓库局部配置（不影响其他仓库）
git config user.email "<id>+<username>@users.noreply.github.com"

# 核验生效结果
git config user.email
```

---

## 2. 开源发布前“五查脱敏清单”

在执行 `gh repo create --public` 或把私有仓库转为公开之前，建议按顺序核对以下 5 项：

| 检查项 | 风险示例 | 处理方式 |
| :--- | :--- | :--- |
| **1. 密钥与凭证** | API Key、数据库密码、签名 `.p12`/`.jks`、Cloud Token、`.env` | 全部移出仓库，仅保留不含真实值的 `.env.example`；若已误推，**立刻吊销轮换密钥**（仅删提交不够） |
| **2. 本机绝对路径** | 个人用户名目录路径、临时脚本里的绝对盘符路径 | 改为相对路径、环境变量或 `<PROJECT_ROOT>` 占位符 |
| **3. 内部网络信息** | 内网 IP、测试域名、数据库真实库名/账号 | 替换为 RFC 5737 示例地址（如 `192.0.2.1`）或 `example.com` |
| **4. 隐私与授权边界** | 真实学号/手机号/邮箱、未获授权的比赛或企业内部文档 | 使用合成测试数据替代；项目复盘只保留通用技术方案 |
| **5. 构建产物与垃圾文件** | `node_modules/`、`dist/`、`__pycache__/`、`.DS_Store`、大型二进制缓存 | 配齐 `.gitignore`，必要时用 `git status --ignored` 复核 |

### 一条推送前快速自查命令

```bash
# 查看本次即将提交的变更中是否混入敏感关键字
git diff --cached | grep -iE "(api_key|secret|password|token|private_key|@qq\.com)"
```

---

## 3. 提交规范与分支卫生

不需要把个人项目搞得过度繁琐，但遵守最轻量的 **Conventional Commits** 能让提交历史一眼看懂：

```text
feat(notes): add HarmonyOS ArkTS signing troubleshooting guide
fix(docs): repair relative link in sidebar navigation
docs(readme): update featured project index
chore(ci): add markdown link and privacy check workflow
```

常用前缀只需要记住 5 个：
- `feat`：新增功能或新笔记
- `fix`：修复 Bug、断链或错误结论
- `docs`：文档结构调整、润色
- `refactor`：重构结构但不改变外部行为
- `chore`：CI、依赖、配置等工程杂项

---

## 4. 用“仓库 + 主页 + 文档站”打造长期个人主页

如果目标是持续完善自己的 GitHub 主页，建议采用清晰的分工，而不是把内容全塞进 Gist：

1. **Profile README（`<username>/<username>`）**：作为名片总入口，30 秒内说清你的方向、3~5 个代表项目、以及精选笔记直达链接。
2. **核心开源仓库（Pinned）**：放真正有 README、测试/CI 和明确使用说明的代表作；早期练手/测试空仓库可转私有，避免稀释主页观感。
3. **公开笔记仓库（`dev-notes` + GitHub Pages）**：持续沉淀通用排障清单与架构思考。每次写一篇高质量笔记既能积累复用资产，也能让主页保持健康的长期活跃度。
4. **GitHub Gist（仅作辅助）**：留给 20~50 行的单文件工具脚本、某段配置片段或临时分享代码，不承担体系化知识库角色。
