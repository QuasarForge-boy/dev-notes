# Dev Notes · Winters 的工程实践与排障笔记

[![Docs](https://img.shields.io/badge/Online%20Docs-GitHub%20Pages-0A59F7?style=flat-square&logo=githubpages&logoColor=white)](https://quasarforge-boy.github.io/dev-notes/)
[![Docsify](https://img.shields.io/badge/Powered%20by-Docsify-42B983?style=flat-square)](https://docsify.js.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=flat-square)](LICENSE)

> **Engineering notes, architecture checklists, and troubleshooting guides** from hands-on full-stack, HarmonyOS (ArkTS), AI Agent / MCP, and computer vision projects.  
> 记录真实开发中的**架构决策、排障清单与通用工程经验**——所有内容均经抽象脱敏，聚焦可复用的方法论与一线踩坑。

- 🌐 **在线文档站（推荐阅读）**：<https://quasarforge-boy.github.io/dev-notes/>
- 👤 **GitHub 主页**：[@QuasarForge-boy](https://github.com/QuasarForge-boy)

---

## 🖼️ 在线文档站实机预览 / Live Docs Preview

<table>
  <tr>
    <td width="50%">
      <a href="https://quasarforge-boy.github.io/dev-notes/">
        <img src="assets/preview/docs-home.jpg" alt="Dev Notes 在线文档站首页" width="100%" />
      </a><br />
      <sub><b>文档站总览与全文检索</b> — Docsify 侧边栏目录、实时关键词搜索与分类导航</sub>
    </td>
    <td width="50%">
      <a href="https://quasarforge-boy.github.io/dev-notes/#/ai-and-agents/mcp-config-and-diagnostics-guide">
        <img src="assets/preview/docs-article.jpg" alt="Dev Notes 工程排障笔记正文页" width="100%" />
      </a><br />
      <sub><b>排障手册正文页</b> — 结构化对比表格、高频故障排查清单与脱敏实战记录</sub>
    </td>
  </tr>
</table>

---

## 📚 笔记目录 / Table of Contents

### 1. HarmonyOS & ArkTS
| 笔记 | 核心内容 |
| :--- | :--- |
| [HarmonyOS / ArkTS 高频避坑与真机签名排查清单](./harmonyos/arkts-pitfalls-and-signing-checklist.md) | ArkTS 与 TypeScript 关键语法红线、状态管理装饰器选型、`p12/cer/p7b` 签名链路与 `hdc` 安装排障 |

### 2. AI Agents & Developer Tooling
| 笔记 | 核心内容 |
| :--- | :--- |
| [多 AI Coding Agent 下的 MCP 配置统一与排障指南](./ai-and-agents/mcp-config-and-diagnostics-guide.md) | 多客户端配置位置与格式差异、`stdio` / `Streamable HTTP` 常见故障、可移植规范及 [`mcp-doctor`](https://github.com/QuasarForge-boy/mcp-doctor) 诊断流 |

### 3. Computer Vision & OCR
| 笔记 | 核心内容 |
| :--- | :--- |
| [OpenCV + PaddleOCR 轻量图像特征提取与检索实战](./ai-and-cv/opencv-paddleocr-pipeline-notes.md) | HSV 颜色特征提取、轮廓多边形形状判定、PaddleOCR 文本清洗与 Streamlit + SQLite 轻量原型调优 |

### 4. Full-Stack & Architecture
| 笔记 | 核心内容 |
| :--- | :--- |
| [Contract-First 契约驱动全栈开发实践](./fullstack-web/contract-first-api-workflow.md) | OpenAPI 3.x + SQL Schema 先行联调、统一错误码与分页约定、幂等设计与多环境隔离验活 |

### 5. Software Engineering & GitHub
| 笔记 | 核心内容 |
| :--- | :--- |
| [GitHub 工程规范：提交习惯、隐私邮箱与开源脱敏清单](./engineering/github-workflow-and-privacy-checklist.md) | Conventional Commits、GitHub `noreply` 隐私邮箱配置、开源发布前五步脱敏自查与主页维护思路 |

---

## ✍️ 维护约定

1. **问题驱动，拒绝搬运**：优先沉淀亲手解决过的报错、性能瓶颈、架构取舍与验证命令。
2. **先脱敏再提交**：严禁提交任何明文密钥、私有业务源码、本机绝对路径或个人隐私邮箱；每次推送前可执行 `python scripts/verify_notes.py` 自动校验站内断链与常见敏感信息。
3. **双端可读**：所有内部链接使用相对路径，既可在 GitHub 仓库直接阅读，也可在 GitHub Pages（Docsify）侧边栏无缝浏览。

## 🚀 本地预览文档站

本仓库采用零构建依赖的 Docsify 渲染，如需本地预览（任选其一）：

```bash
# 方式 1：Python 内置静态服务器
python -m http.server 3000

# 方式 2：Node.js 临时静态服务
npx serve . -l 3000
```

随后在浏览器访问 `http://localhost:3000` 即可。
