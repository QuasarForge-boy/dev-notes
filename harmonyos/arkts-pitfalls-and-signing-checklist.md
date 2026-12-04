# HarmonyOS / ArkTS 高频避坑与真机签名排查清单

> 适用场景：基于 Stage 模型、ArkTS 声明式 UI（ArkUI）与 Hvigor 构建体系的 HarmonyOS 应用开发，整理自日常编码、状态管理与真机安装调试中最容易踩坑的环节。

---

## 1. ArkTS 与 TypeScript 的核心差异（最易触发编译报错）

许多开发者习惯按 TypeScript 思维写 `.ets` 文件，但在 ArkTS 严格静态检查下会直接报错（常见 `arkts-no-*` 规则）。下面是最容易踩中的 6 条红线：

| 常见 TS 写法 | ArkTS 限制说明 | 推荐替代方案 |
| :--- | :--- | :--- |
| `let x: any = ...` | 禁止使用 `any` / `unknown` 逃逸类型检查 | 定义明确的 `interface`、`class` 或联合类型 |
| `const obj = { a: 1 }` 传给强类型参数 | 对象字面量必须能静态推断出具体声明类型 | 提前声明 `interface` / `class` 并显式标注类型 |
| `obj['dynamicKey'] = val` | 禁止对普通对象动态增删属性或任意索引访问 | 使用 `Map<string, T>` 或 `Record<string, T>` |
| `const { a, b } = props` | 解构声明与展开运算符（`...`）存在严格限制 | 显式属性赋值，或对数组使用 `concat` / 遍历拷贝 |
| `for (const k in obj)` | 不支持 `for..in` 动态遍历对象键 | 使用 `Object.keys()` 配合 `for..of`，或直接遍历 `Map` |
| 运行时修改函数/原型链 | 禁用 `eval`、`Function` 构造、原型修改 | 全部收敛为静态类方法与显式工厂函数 |

### 实用编码建议

- **数据模型优先用 `class` 而非零散字面量**：尤其是配合 `@Observed` / `@ObservedV2` 或数据库序列化时，给模型类提供显式默认值与 `clone()` / `toRecord()` 方法，可大幅减少深拷贝与状态更新丢失问题。
- **异步边界统一收口错误处理**：对系统 Kit API（如 `RelationalStore`、`Preferences`、`http`）的调用统一用 `try/catch` 捕获 `BusinessError`，提取 `err.code` 和 `err.message`，避免在日志中只打印 `[object Object]`。

---

## 2. 状态管理装饰器选型速查

UI 不刷新、嵌套对象改了不触发重绘，九成源自装饰器选型或观测层级不对。

### V1 装饰器（存量项目与 API 12+ 常见）

| 装饰器 | 数据流方向 | 典型用途 | 常见误区 |
| :--- | :--- | :--- | :--- |
| `@State` | 组件内部私有 | 当前组件自管理状态 | 仅观测第一层属性变化，嵌套对象改子属性不刷新 |
| `@Prop` | 父 → 子（单向深拷贝） | 子组件只读展示或本地临时编辑 | 传递大对象开销高；子组件修改不会同步回父组件 |
| `@Link` | 父 ↔ 子（双向同步） | 表单输入、开关、抽屉双向联动 | 子组件内**禁止**赋初始值 |
| `@Provide` / `@Consume` | 跨层级双向同步 | 主题、全局筛选态、多级嵌套共享 | 避免滥用导致数据流难以追踪 |
| `@Observed` + `@ObjectLink` | 嵌套对象属性观测 | 列表项卡片、复杂嵌套对象子属性更新 | 必须配合独立子组件承载 `@ObjectLink` 才能触发重绘 |

### V2 装饰器（新工程优先关注）

在较新 API 版本的工程中，可优先评估状态管理 V2（`@ComponentV2`、`@Local`、`@Param`、`@Event`、`@ObservedV2` + `@Trace`）：
- `@ObservedV2` + `@Trace` 支持深度属性级精确观测，能显著减少为了观测嵌套属性而强行拆分子组件的样板代码。
- 注意：**不要在同一个组件内混用 V1 和 V2 装饰器**，跨代迁移应按页面或模块边界逐步切换。

---

## 3. 真机签名与 HAP 安装排障清单

很多新手第一次真机调试失败，并不是代码写错了，而是**签名产物链条**断了。

### 签名文件四件套关系

```text
keystore (.p12)
   ├── 生成证书请求 (.csr) ──► AGC 签发调试/发布证书 (.cer)
   └── 配合 App ID + 调试设备 UDID ──► AGC 签发 Profile (.p7b)
```

这四个要素在 `build-profile.json5` 的 `signingConfigs` 中必须**出自同一套密钥与同一个 AGC 应用**，任何一项替换后，下游文件都必须重新签发。

### 高频安装报错速查

| 报错关键词 / 现象 | 常见根因 | 排查动作 |
| :--- | :--- | :--- |
| `signature verification failed` / `9568322` | 证书与 Profile 不匹配、证书过期、或 `bundleName` 与 Profile 不一致 | 核对 `AppScope/app.json5` 中的 `bundleName` 与 AGC Profile 是否逐字符一致；重新下载 `.p7b` |
| `udid not in profile` / `device not authorized` | 当前真机未注册进调试 Profile | 运行 `hdc shell bm get --udid` 获取 UDID，在 AGC 添加设备后**重新生成并下载** `.p7b` |
| `install failed due to grant request permissions` | 申请了受限 ACL 权限，但 Profile 未勾选对应权限 | 优先评估能否改用 Picker / 安全控件免权限方案；确需 ACL 权限则需先在 AGC 申请对应 Profile |
| 同包名覆盖安装失败 | 旧包签名（例如自动签名）与新包签名（手动签名）不一致 | 先卸载设备上旧版本 `hdc uninstall <bundleName>` 再重新安装 |
| 模拟器正常、真机白屏或闪退 | 依赖了真机专属能力/权限未授权，或 release 混淆裁掉了反射/序列化字段 | 通过 `hdc hilog` 抓启动期崩溃堆栈，检查 `obfuscation-rules.txt` 保留规则 |

### 常用 `hdc` 排查命令

```bash
# 1. 检查设备连接状态
hdc list targets

# 2. 获取真机 UDID（用于注册调试设备）
hdc shell bm get --udid

# 3. 覆盖安装 HAP
hdc install -r ./entry/build/default/outputs/default/entry-default-signed.hap

# 4. 按关键字实时过滤应用日志
hdc hilog | findstr /I "MyAppTag"

# 5. 彻底卸载旧签名残留包
hdc uninstall com.example.myapp
```

---

## 4. Hvigor 与多端配置检查点

1. **改完配置先清缓存再疑神疑鬼**：调整 `build-profile.json5`、`module.json5` 或 `oh-package.json5` 后若出现诡异构建失败，先执行 `hvigorw clean` 再构建。
2. **离线与持久化能力先验上下文**：使用 `Preferences` 或 `RelationalStore` 时，确保在 `UIAbility` / `WindowStage` 拿到有效 `Context` 后初始化，避免在模块顶层静态代码里提前访问沙箱目录。
3. **权限最小化原则**：能用系统 Picker（相册、文件选择器、安全控件）解决的场景，尽量不申请敏感常驻权限，既减少弹窗拒权问题，也更利于应用上架审核。
