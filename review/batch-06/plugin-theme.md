---
title: 主题即插件（theme-as-ToolPkg）
module: plugins
platforms: [all]
sources: 37
date: 2026-11-11
---

## 概述

- 主题是 ToolPkg 的一种能力：ToolPkg 的 manifest 通过 `themes` 数组声明多个主题模板，与 main、`subpackages`、`resources`、`workspace_templates` 等能力共存。(core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:818)
- 主题模板的发行格式只有 `.toolpkg`，安装、作用域、同步、更新和卸载全部由现有包管理系统负责。(tools/apps/external/theme-studio/studio/README.md:3)
- 模板只是创建源：应用模板时烘焙成独立命名的 ThemeConfig，后续渲染只读配置与已复制的外观资源，不再依赖来源插件是否安装。(core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:128)
- 模板的视觉定义由 `theme-v1.schema.json` 约束，模板声明由 `theme-template.schema.json` 约束。(core/crates/plugin/theme/src/lib.rs:43)
- 本页写 manifest 用法与安装同步，schema 本身的约束细节见 [[core-plugin-theme|插件——主题 v1 契约]]，包管理总貌见 [[plugin-toolpkg-overview|插件——ToolPkg 总览]]。(core/crates/plugin/theme/README.md:3)
- 内置例子包含 `moss` 模板。(plugins/packages/external/moss_atelier/manifest.json:29)
- 内置例子还包含 `dune` 模板。(plugins/packages/external/moss_atelier/manifest.json:48)

## AI 速览

- `themes` — manifest 中声明主题模板的数组。(core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:818)
- ToolPkgArchiveParser::readThemeTemplates — 通过普通 ToolPkg manifest 解析器枚举模板，再经 `indexedThemeTemplates` 调用 validate_indexed_theme_templates 校验其资源。(core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1136)
- `validate_declared_theme_templates` — 校验已声明模板的资源。(core/crates/plugin/theme/src/toolpkg.rs:117)
- `ValidatedThemeTemplate` — 对应模板的渲染校验结果。(core/crates/plugin/theme/src/lib.rs:158)
- `ThemeValidationReceipt` — 对应模板的渲染校验收据，trust 为 Untrusted。(core/crates/plugin/theme/README.md:10)
- packageManager 的 `getToolPkgContainerRuntimes` — 新建对话框每次打开时动态读取模板来源。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:53)
- `previewToolPkgTheme` — 读取当前注册包，验证模板和媒体，返回规范化视觉 JSON 与资源。(core/crates/runtime/application/src/core/application/OperitApplication.rs:1508)
- `ThemeTemplateService` — 把模板图片和字体复制到 runtime/data/user_assets/theme 资源池并替换引用。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42) (core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:130)
- ThemeConfigManager 的 `create` 与 `apply` — 创建并选中独立配置的原有入口。(apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491)
- `themePaletteJson` — 保存完整明暗配色的可选外观字段。(apps/flutter/app/lib/ui/theme/OperitTheme.dart:1167)
- `export_toolpkg_from_theme_transfer` — Studio 创建包含模板的普通 ToolPkg 的入口。(core/crates/plugin/theme/src/export.rs:228)
- `normalizeThemeDraft` — 校验并展开编辑态草稿默认值，返回 `canonicalThemeJson` 与 `themeSha256`。(core/crates/plugin/theme/src/wasm.rs:8)
- exportToolPkgFromTheme — 生成确定性 Stored ZIP（.toolpkg）的 WASM 绑定。(core/crates/plugin/theme/src/wasm.rs:20)
- `validateAuthoredToolPkg` — 导出已有 ToolPkg 时对合并后归档的所有模板执行校验。(core/crates/plugin/theme/src/wasm.rs:50)
- `operit.theme.preview.load.v1` — Studio 向预览核加载规范化主题草稿的消息。(tools/apps/external/theme-studio/studio_message_port.ts:205)
- `operit.theme.preview.rendered.v1` — 真实 Flutter 帧绘制完成后发出的回执。(tools/apps/external/theme-studio/studio_message_port.ts:27)
- 主入口是 `previewToolPkgTheme` 与 `ThemeTemplateService`，另一主入口是 Studio 的 `exportToolPkgFromTheme`。(core/crates/runtime/application/src/core/application/OperitApplication.rs:1508) (apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42) (core/crates/plugin/theme/src/wasm.rs:20)
- 数据流向：manifest 声明模板 → 包管理安装 → 新建时读取模板 → 预览校验 → 复制资源并烘焙成独立 ThemeConfig → 配置随 Space 同步 → 渲染只读配置与资源。(core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:128)

## 核心机制

### manifest 如何声明主题模板

- 模板声明 schema 只约束 `themes` 的一项，不定义另一份包 manifest。(core/crates/plugin/theme/src/toolpkg.rs:141)
- 模板声明必填 `id`、`path`、`preview`、`files` 四项。(core/crates/plugin/theme/schema/theme-template.schema.json:50)
- 模板声明项的 `id` 在同一个包中唯一，节点选择使用 `toolpkg_id:template_id` 身份。(core/crates/plugin/theme/SECURITY.md:7)
- `path` 和 `preview` 是 manifest 所在目录的相对路径。(core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1228)
- 资源清单中的 `theme.json`、`preview.png` 对应 `path` 与 `preview` 两个显式引用。(tools/apps/external/theme-studio/studio/src/toolpkg_import.test.ts:167)
- `assets/images/*` 和 `assets/fonts/*` 相对于视觉定义所在目录解析，校验回执中的资源路径是渲染器使用的模板内路径。(tools/apps/external/theme-studio/studio/README.md:9)
- 模板的 `files` 数组最少 2 项、最多 63 项。(core/crates/plugin/theme/schema/theme-template.schema.json:7)
- 资源清单每项必填 `path` 与 `mediaType`。(core/crates/plugin/theme/schema/theme-template.schema.json:32)
- 模板资源路径只允许 theme.json、preview.png、licenses/*.txt、assets/images/* 图片与 assets/fonts/*.ttf 五类路径。(core/crates/plugin/theme/schema/theme-template.schema.json:17)
- 资源清单的 `mediaType` 只允许 `application/json`、`image/png`、`image/jpeg`、`image/svg+xml`、`font/ttf`、`text/plain` 六种。(core/crates/plugin/theme/schema/theme-template.schema.json:22)
- files 只登记该模板引用的资源路径和媒体类型，无需填写字节数或 SHA-256。(core/crates/plugin/theme/README.md:15)
- 旧包残留的 `bytes`、`sha256` 字段会被忽略，文件大小限制根据实际资源检查，内部缓存摘要由系统自动计算。(core/crates/plugin/theme/README.md:15)
- 模板校验只读取 files 登记的资源，包内其他脚本、模板、协议文本和资源不受主题文件白名单限制。(core/crates/plugin/theme/SECURITY.md:5)
- 模板及视觉定义不包含平台列表、协议字段、主题 API 版本或最低／最高应用版本。(core/crates/plugin/theme/README.md:17)
- 包的 `api_version` 和 `version` 沿用 ToolPkg 本身的含义，主题模块不增加版本格式要求。(core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:773)
- 可选的包级 `license` 引用包内协议原文，使用普通安全相对路径，不要求 SPDX 枚举或每个图片、字体另附协议。(core/crates/plugin/theme/README.md:17)

### 视觉定义长什么样

- 视觉定义顶层必填 `palette`、`background`、`surfaces`、`chat`、`input`、`typography` 六个分区。(core/crates/plugin/theme/schema/theme-v1.schema.json:1063)
- 配色 `light` 与 `dark` 两套均必填。(core/crates/plugin/theme/schema/theme-v1.schema.json:765)
- 配色值是 8 位十六进制颜色字符串，格式为 `^#[0-9A-F]{8}$`。(core/crates/plugin/theme/schema/theme-v1.schema.json:17)
- 视觉 schema 的逐项约束与校验函数见 [[core-plugin-theme|插件——主题 v1 契约]]，本页不重复展开。(core/crates/plugin/theme/README.md:3)

### 模板如何校验

- `normalize_draft` 按视觉 schema 展开编辑态默认值，`parse_theme` 校验完整视觉状态。(core/crates/plugin/theme/README.md:7)
- 显式非法值、未知视觉字段、远程资源路径及非法九宫格切片会报错。(core/crates/plugin/theme/src/lib.rs:320)
- Rust `operit-plugin-theme` 为每个模板检查资源存在性、实际大小、视觉关系、PNG/JPEG 解码、受限静态 SVG、九宫格像素范围及静态 TrueType 字体结构。(tools/apps/external/theme-studio/preview/web/theme_contract_client.js:33)
- `ValidatedThemeTemplate` 和 `ThemeValidationReceipt` 只表示对应模板的渲染校验结果，trust 为 Untrusted。(core/crates/plugin/theme/README.md:10)
- ToolPkgArchiveParser::readThemeTemplates 通过普通 ToolPkg manifest 解析器枚举模板，再经 `indexedThemeTemplates` 调用 validate_indexed_theme_templates 校验其资源。(core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1136)
- 没有 `themes` 的普通包调用 `readThemeTemplates` 返回空集合。(core/crates/plugin/theme/README.md:8)
- 主题模块不独立寻找 manifest，也不执行脚本、安装包或创建独立归档存储。(core/crates/plugin/theme/src/lib.rs:3)
- `validate_toolpkg_theme_templates` 和 `validate_toolpkg_theme_template` 用于检查 Studio 明确生成的根目录 manifest 输出。(core/crates/plugin/theme/README.md:9)

### 模板与 ThemeConfig 的关系

- 客户端沿用原有外观设置和命名配置管理，外观编辑分区为主题、背景、排版、交互四类。(apps/flutter/app/lib/ui/features/settings/appearance/AppearanceSettingsPanel.dart:53)
- 新建配置时可选择默认外观、当前外观、继承已有配置，或者使用已安装 ToolPkg 声明的模板。(apps/flutter/app/lib/ui/features/settings/appearance/ThemeCreationDialog.dart:527)
- 模板来源每次打开新建对话框时通过 packageManager 的 `getToolPkgContainerRuntimes` 动态读取。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:53)
- 选择模板后，`previewToolPkgTheme` 读取当前注册包，验证模板和媒体，返回规范化视觉 JSON 与资源。(core/crates/runtime/application/src/core/application/OperitApplication.rs:1508)
- `ThemeTemplateService` 将模板图片和字体复制到既有 runtime/data/user_assets/theme 资源池，把包内相对引用替换为外观资源引用。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42) (core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:130)
- 模板应用通过原有 ThemeConfigManager 的 `create` 和 `apply` 创建并选中独立配置，模板只是创建源，不是运行时主题本身。(apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491)
- 从模板创建配置不会修改继承来源或此前选中的命名配置。(core/crates/runtime/application/src/data/preferences/ThemeConfigManager.rs:126)
- 新配置的颜色、背景、字体、输入样式和气泡都可以继续编辑。(apps/flutter/app/lib/ui/features/settings/appearance/AppearanceSettingsPanel.dart:53)
- 完整明暗配色作为可选的 `themePaletteJson` 外观字段保存，用户重新选择配色时清除完整配色，使用原有种子配色逻辑。(apps/flutter/app/lib/ui/theme/OperitTheme.dart:1167)

### 安装、作用域、同步、更新与卸载

- 主题模板的安装、卸载、更新和 device / space 归属由普通插件管理系统负责，主题模块不另设安装流程。(core/crates/plugin/theme/README.md:5)
- 配置和复制后的资源沿用原有 Space 同步。(core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:128)
- 后续渲染读取配置与外观资源，不再依赖来源插件是否安装，也不会随来源模板更新而改写配置。(core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:128)
- 主题没有独立主题库、共享模板选择、只读锁定、主题专用卸载约束或模板恢复页面。(core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:128)
- 普通 ToolPkg 的 `themes` 声明、模板校验、共享 Flutter 渲染，以及 Studio 编辑和导出继续保留。(core/crates/plugin/theme/README.md:5)
- 运行时单张背景、气泡图片或背景视频加载失败时，只降级对应资源：同类资源切换期间保留上一张成功图片或媒体，没有可用旧资源时显示默认背景或可读的气泡颜色；其它主题设置、文字、输入草稿和当前配置不被清空，客户端显示资源提示并提供“重试”，重试重新读取失败资源的原路径，不写入外观偏好，也不重新选择配置。(apps/flutter/packages/operit_ui/lib/src/assets/theme_asset_resolver.dart:463)
- 配色、字体或外观偏好无法准备时，客户端仍展示明确错误及“重试”“重置外观”操作，重试读取原有值；重置只由用户点击触发，保留头像与已保存配置，并显式选中自定义外观，运行时的临时图层回退不会自动改写保存值。(apps/flutter/app/lib/data/preferences/UserPreferencesManager.dart:873)
- 应用旧版配置时清除其没有声明的新增外观字段，避免沿用此前模板的输入框样式。(core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs:484)

### 气泡贴图编辑

- 气泡贴图编辑以完整原图为固定编辑区，支持缩放、平移和恢复完整显示。(apps/flutter/app/lib/ui/features/settings/appearance/BubbleImageAdjustEditor.dart:36)
- 气泡贴图编辑用白框标出裁切边界，框外保留原图并压暗；蓝色两横两竖按渲染器实际像素切片分出九宫格。(apps/flutter/packages/operit_ui/lib/src/render/bubble_surface.dart:136)
- 九宫格四角保留，上下边、左右边及中间区域按所选模式分别平铺或拉伸。(apps/flutter/packages/operit_ui/lib/src/render/bubble_surface.dart:299)
- 裁切、九宫格、缩放分为独立页签，参数两列排布，原图不随参数滚走。(apps/flutter/app/lib/ui/features/settings/appearance/BubbleImageAdjustEditor.dart:7)
- 效果预览不叠加切线；关闭取消草稿，保存沿用既有气泡图片字段。(apps/flutter/app/lib/ui/features/settings/appearance/BubbleImageAdjustEditor.dart:36)

### moss_atelier：两套模板的例子

- `moss_atelier` 的 `toolpkg_id` 为 `com.operit.moss_atelier`，`version` 为 `0.1.1`，`api_version` 为 `2.0.0`。(plugins/packages/external/moss_atelier/manifest.json:3)
- `moss_atelier` 的中文显示名为苔庭，英文显示名为 Moss Atelier。(plugins/packages/external/moss_atelier/manifest.json:8)
- moss_atelier 的中文描述为苔绿与暖砂两套外观模板，配有完整明暗配色、柔和背景与悬浮输入框。(plugins/packages/external/moss_atelier/manifest.json:12)
- 示例包的 `enabled_by_default` 为 false。(plugins/packages/external/moss_atelier/manifest.json:18)
- 示例包的 `themes` 包含 `moss` 模板。(plugins/packages/external/moss_atelier/manifest.json:29)
- 第二套模板的 `id` 为 `dune`。(plugins/packages/external/moss_atelier/manifest.json:48)
- `moss` 模板的 `path` 为 `templates/moss/theme.json`，`preview` 为 `templates/moss/preview.png`。(plugins/packages/external/moss_atelier/manifest.json:30)
- 模板资源清单登记 `theme.json`（`application/json`）、`preview.png`（`image/png`）、`assets/images/ambient.png`（`image/png`）三项。(plugins/packages/external/moss_atelier/manifest.json:38)
- `dune` 模板的 `path` 为 `templates/dune/theme.json`，`preview` 为 `templates/dune/preview.png`。(plugins/packages/external/moss_atelier/manifest.json:49)
- 第二套模板的资源清单也是 `theme.json`、`preview.png`、`assets/images/ambient.png` 三项。(plugins/packages/external/moss_atelier/manifest.json:58)

### Studio 预览与导出协议

- 主题作者只提供声明式 JSON、PNG/JPEG、受限静态 SVG 和静态 TrueType（`.ttf`）字节，不含任何可执行脚本。(tools/apps/external/theme-studio/studio/README.md:8)
- 预览核在自身同源 Rust/WASM Worker 中独立执行闭合 JSON Schema/语义校验以及与客户端导入完全一致的 L4 图片/SVG/字体/九宫格像素检查。(tools/apps/external/theme-studio/preview/README.md:9)
- 预览核校验通过后才允许调用 Flutter 图片解码与 FontLoader。(apps/flutter/packages/operit_ui/lib/src/fonts/theme_font_registry.dart:134)
- SVG 仅支持标准命名空间下的路径、基本图形、分组、渐变和本地 clip/paint 引用，最大 1 MiB、512 个元素、32 层深、4096×4096 且不超过 16,777,216 像素。(core/crates/plugin/theme/src/media.rs:232)
- SVG 拒绝 DTD/实体、脚本、事件属性、CSS/style、外链、foreignObject、滤镜、动画、嵌入式文档和未知属性。(core/crates/plugin/theme/src/media.rs:237)
- 握手第一步：Studio 加载部署生成的 `theme-studio-config.json`，获取固定的 `rendererReleaseId`、`fixtureVersion` 与 `fixtureSourceSha256`，并先订阅 window.message。(tools/apps/external/theme-studio/studio/src/main.ts:1134)
- 预览核在自身 Rust/WASM Worker 启动就绪后，向 `window.parent` 发送 `operit.theme.preview.available.v1`。(tools/apps/external/theme-studio/preview/lib/protocol/theme_studio_message_port.dart:137)
- Studio 通过 `operit.theme.studio.connect.v1` 向子页转移唯一一个端口（channel.port2）。(tools/apps/external/theme-studio/studio_message_port.ts:143)
- 子页核对 exact origin、window.parent 消息源、相同协议头、单一端口且无既有连接后，在私有端口返回 `operit.theme.preview.ready.v1` 与 `nextRevision`。(tools/apps/external/theme-studio/preview/lib/protocol/theme_studio_message_port.dart:128)
- 所有协议消息均携带固定头部：`protocolVersion: 1`、`nonce`（16～128 个 URL-safe 字符，由 Studio 用加密安全随机源生成）、`rendererReleaseId`。(tools/apps/external/theme-studio/studio_message_port.ts:22)
- 初始内置样例占用 revision 1，Studio 从 `nextRevision` 开始递增，通道不可重复握手或在致命协议错误后复用。(tools/apps/external/theme-studio/studio_message_port.ts:24)
- 单次 Worker 契约操作超时为 15 秒，首次 Flutter Web 场景帧等待上限为 60 秒。(tools/apps/external/theme-studio/preview/web/theme_contract_client.js:3)
- operit.theme.preview.load.v1 的 `canonicalThemeJson` 是 Rust normalizeThemeDraft 输出的完整规范化 JSON 字符串。(tools/apps/external/theme-studio/studio_message_port.ts:148)
- 预览的 `brightness` 为 `light` 或 `dark`，是预览环境亮暗模式，不写入 theme.json。(tools/apps/external/theme-studio/studio_message_port.ts:149)
- 预览的 `viewport` 逻辑像素整数取 1280×800 / 390×844 / 768×1024 / 1440×900 四档。(tools/apps/external/theme-studio/studio/src/main.ts:60)
- 预览的 `showConversation` 是固定场景对话开关，Studio 默认开启 true，不写入 theme.json。(tools/apps/external/theme-studio/studio/src/main.ts:139)
- 预览素材通过 structured clone 的 `Uint8Array` 传输，不使用 base64 或 JSON 整数数组。(tools/apps/external/theme-studio/studio_message_port.ts:5)
- 新 revision 一经接收立即撤销旧回执。(tools/apps/external/theme-studio/studio_message_port.ts:159)
- `loaded.v1` 仅表示资源准备完成，`rendered.v1` 在真实 Flutter 帧绘制完成后发出。(tools/apps/external/theme-studio/preview/README.md:14)
- 预览核注册 6 个可检视部件目标：`background`、`navigation.sidebar`、`chat.topBar`、`chat.userMessage`、`chat.aiMessage`、`chat.composer`。(tools/apps/external/theme-studio/studio_message_port.ts:245)
- `operit.theme.preview.sceneMode.v1` 在不改 theme.json 的前提下切换正常对话与空白会话，并等待真实帧结束后刷新 rendered.v1 回执。(tools/apps/external/theme-studio/studio_message_port.ts:231)
- 帧捕获 `operit.theme.preview.capture.v1` 要求当前未处于 Inspector 高亮描边状态，且 revision / viewport / showConversation 与当前 rendered.v1 回执完全一致。(tools/apps/external/theme-studio/studio_message_port.ts:274)
- 预览核调用 Flutter `RepaintBoundary` 的 `toImage`（pixelRatio: 1） 截取真实渲染帧，通过 operit.theme.preview.captured.v1 返回 pngBytes 与 pngSha256。(tools/apps/external/theme-studio/preview/lib/main.dart:352)
- 导出 .toolpkg 时若当前处于暗色、非 1280×800 视口、空白会话或存在未重新渲染的草稿改动，Studio 自动切换至亮色 + 1280×800 桌面视口 + 正常对话场景完成真实帧渲染与 `preview.png` 捕获。(tools/apps/external/theme-studio/studio/README.md:26)
- exportToolPkgFromTheme 生成固定顺序、固定 DOS 时间戳与权限的 Stored ZIP（.toolpkg），并在返回前立刻用导入校验器 validate_toolpkg_theme_templates 对生成字节执行完整自检。(core/crates/plugin/theme/README.md:13)
- `validateAuthoredToolPkg` 导出已有 ToolPkg 时对合并后归档的所有模板执行校验，校验失败时不提供下载。(core/crates/plugin/theme/src/wasm.rs:50)
- Studio 通过 `export_toolpkg_from_theme_transfer` 创建包含模板的普通 ToolPkg。(core/crates/plugin/theme/src/export.rs:228)
- 编辑既有包时 Studio 保留其他 manifest 能力、其他模板及原有资源，导出只更新所选模板及用户修改的包元数据。(core/crates/plugin/theme/README.md:12)
- 编辑既有 ToolPkg 时，Studio 将所选模板的渲染结果写回对应声明，保留其他脚本、资源和模板，原包及所选模板 ID 随本地草稿一起保存在 IndexedDB。(tools/apps/external/theme-studio/studio/src/draft_store.ts:12)
- 协议与契约测试入口为 cargo test --manifest-path core/Cargo.toml -p operit-plugin-theme 与 node --experimental-strip-types --test tools/apps/external/theme-studio/studio_message_port.test.ts。(tools/apps/external/theme-studio/README.md:11)

## 关键符号

- `themes` — manifest 的主题模板数组，每项含 `id`、`path`、`preview`、`files`。(tools/apps/external/theme-studio/studio/src/toolpkg_import.test.ts:254)
- ToolPkgArchiveParser::`readThemeTemplates` — 枚举并校验包内主题模板的入口。(core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1128)
- `validate_declared_theme_templates` — 校验已声明模板资源的函数。(core/crates/plugin/theme/src/toolpkg.rs:117)
- `validate_toolpkg_theme_templates` — 检查 Studio 生成的根目录 manifest 输出的函数。(core/crates/plugin/theme/src/toolpkg.rs:256)
- `ValidatedThemeTemplate` — 对应模板的渲染校验结果。(core/crates/plugin/theme/src/lib.rs:158)
- `ThemeValidationReceipt` — 对应模板的渲染校验收据。(core/crates/plugin/theme/src/lib.rs:172)
- `previewToolPkgTheme` — 读取注册包并验证模板与媒体的函数。(core/crates/runtime/application/src/core/application/OperitApplication.rs:1508)
- `ThemeTemplateService` — 复制模板资源并替换引用的服务。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42)
- ThemeConfigManager 的 `create` — 创建独立命名配置的原有入口。(apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491)
- ThemeConfigManager 的 apply — 选中独立配置的原有入口。(apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491)
- `themePaletteJson` — 保存完整明暗配色的可选外观字段。(apps/flutter/app/lib/ui/theme/OperitTheme.dart:1167)
- `export_toolpkg_from_theme_transfer` — Studio 创建含模板 ToolPkg 的入口。(core/crates/plugin/theme/src/export.rs:228)
- `normalizeThemeDraft` — WASM 绑定，校验并展开编辑态草稿默认值。(core/crates/plugin/theme/src/wasm.rs:5)
- `exportToolPkgFromTheme` — WASM 绑定，生成确定性 Stored ZIP（.toolpkg）。(core/crates/plugin/theme/src/wasm.rs:20)
- `validateAuthoredToolPkg` — WASM 绑定，校验合并后归档的全部模板。(core/crates/plugin/theme/src/wasm.rs:50)
- packageManager 的 `getToolPkgContainerRuntimes` — 新建对话框动态读取模板来源的调用。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:53)

## 调用链

1. 包管理安装 `.toolpkg`：主题模板的安装、作用域、同步、更新和卸载全部由现有包管理系统负责。(tools/apps/external/theme-studio/studio/README.md:3)
2. 用户打开外观新建对话框：模板来源通过 packageManager 的 `getToolPkgContainerRuntimes` 动态读取。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:53)
3. 用户选择模板：`previewToolPkgTheme` 读取当前注册包，验证模板和媒体，返回规范化视觉 JSON 与资源。(core/crates/runtime/application/src/core/application/OperitApplication.rs:1508)
4. 烘焙：`ThemeTemplateService` 将模板图片和字体复制到 `runtime/data/user_assets/theme` 资源池，把包内相对引用替换为外观资源引用。(apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42) (core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:130)
5. 建配置：原有 ThemeConfigManager 的 `create` 和 `apply` 创建并选中独立配置，模板只是创建源。(apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491)
6. 同步与渲染：配置和复制后的资源沿用原有 Space 同步，后续渲染读取配置与外观资源，不再依赖来源插件是否安装。(core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:128)
7. Studio 导出：草稿经 `normalizeThemeDraft` 规范化后由 operit.theme.preview.load.v1 加载，真实帧渲染后经 operit.theme.preview.capture.v1 捕获 preview.png，再由 exportToolPkgFromTheme 生成确定性 Stored ZIP（.toolpkg）。(core/crates/plugin/theme/src/wasm.rs:8)

## 来源

- `apps/flutter/app/lib/data/preferences/UserPreferencesManager.dart`（913 行）
- `apps/flutter/app/lib/ui/features/settings/appearance/AppearanceSettingsPanel.dart`（10012 行）
- `apps/flutter/app/lib/ui/features/settings/appearance/BubbleImageAdjustEditor.dart`（367 行）
- `apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart`（638 行）
- `apps/flutter/app/lib/ui/features/settings/appearance/ThemeCreationDialog.dart`（737 行）
- `apps/flutter/app/lib/ui/theme/OperitTheme.dart`（2188 行）
- `apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart`（201 行）
- `apps/flutter/packages/operit_ui/lib/src/assets/theme_asset_resolver.dart`（585 行）
- `apps/flutter/packages/operit_ui/lib/src/fonts/theme_font_registry.dart`（138 行）
- `apps/flutter/packages/operit_ui/lib/src/render/bubble_surface.dart`（599 行）
- `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs`（792 行）
- `core/crates/plugin/sdk/src/toolpkg/ToolPkgLoader.rs`（150 行）
- `core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs`（3785 行）
- `core/crates/plugin/theme/README.md`（19 行）
- `core/crates/plugin/theme/SECURITY.md`（9 行）
- `core/crates/plugin/theme/schema/theme-template.schema.json`（58 行）
- `core/crates/plugin/theme/schema/theme-v1.schema.json`（1247 行）
- `core/crates/plugin/theme/src/export.rs`（288 行）
- `core/crates/plugin/theme/src/lib.rs`（565 行）
- `core/crates/plugin/theme/src/media.rs`（949 行）
- `core/crates/plugin/theme/src/toolpkg.rs`（295 行）
- `core/crates/plugin/theme/src/wasm.rs`（60 行）
- `core/crates/runtime/application/src/core/application/OperitApplication.rs`（1707 行）
- `core/crates/runtime/application/src/data/preferences/PreferenceSpaceMerge.rs`（1356 行）
- `core/crates/runtime/application/src/data/preferences/ThemeConfigManager.rs`（582 行）
- `core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs`（982 行）
- `plugins/packages/external/moss_atelier/manifest.json`（67 行）
- `tools/apps/external/theme-studio/README.md`（45 行）
- `tools/apps/external/theme-studio/preview/README.md`（30 行）
- `tools/apps/external/theme-studio/preview/lib/main.dart`（941 行）
- `tools/apps/external/theme-studio/preview/lib/protocol/theme_studio_message_port.dart`（281 行）
- `tools/apps/external/theme-studio/preview/web/theme_contract_client.js`（133 行）
- `tools/apps/external/theme-studio/studio/README.md`（60 行）
- `tools/apps/external/theme-studio/studio/src/draft_store.ts`（49 行）
- `tools/apps/external/theme-studio/studio/src/main.ts`（2454 行）
- `tools/apps/external/theme-studio/studio/src/toolpkg_import.test.ts`（315 行）
- `tools/apps/external/theme-studio/studio_message_port.ts`（449 行）
- 第57轮基线同步：原锚定的主题契约/协议与插件存储文档已被上游删除，锚点已迁到上列源码与存活文档。
