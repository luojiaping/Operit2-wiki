---
title: 主题的安装、作用域与同步
module: theme
platforms: [all]
sources: 35
date: 2026-11-11
---

## 概述

- 本页讲主题模板如何安装、作用域如何决定、主题配置如何随 Space 同步，见 [[plugin-theme|主题即插件（theme-as-ToolPkg）]]。`core/crates/plugin/theme/README.md:3`
- ToolPkg 的 manifest 通过 `themes` 声明多个主题模板；安装、作用域、同步、更新和卸载全部由现有包管理系统负责。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:818`
- 主题模板本身不带独立安装器：主题模块不独立寻找 manifest，也不执行脚本、安装包或创建独立归档存储。`core/crates/plugin/theme/src/lib.rs:3`
- 从模板创建的外观配置是独立配置：后续渲染读取配置与外观资源，不再依赖来源插件是否安装，也不会随来源模板更新而改写配置。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:134`
- 主题偏好走通用偏好存储：`Tools.Storage.dataStore` 暴露已有的 Rust PreferencesDataStore，参与和 Rust 偏好管理器相同的 Space 合并执行器。`tools/tests/plugin_storage_types.ts:33`

## AI 速览

- `themes` — ToolPkg manifest 声明多个主题模板。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:818`
- ToolPkgArchiveParser::`readThemeTemplates` — 通过普通 ToolPkg manifest 解析器枚举模板并校验资源。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1128`
- `previewToolPkgTheme` — 读取当前注册包，验证模板和媒体，返回规范化视觉 JSON 与资源。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1659`
- `ThemeTemplateService` — 把模板图片和字体复制到外观资源池并创建独立配置。`apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42`
- ThemeConfigManager 的 `create` — 创建独立外观配置。`apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491`
- `apply` — 选中新创建的外观配置。`core/crates/runtime/application/src/data/preferences/ThemeConfigManager.rs:270`
- `themePaletteJson` — 可选的完整明暗配色外观字段。`apps/flutter/app/lib/ui/theme/OperitTheme.dart:1167`
- `Tools.Storage.dataStore` — 暴露 Rust PreferencesDataStore 的插件偏好入口。`tools/tests/plugin_storage_types.ts:33`
- `withSchema` — 为每个版本声明一个可移植规则数组。`core/crates/plugin/sdk/src/js_sdk/storage_facade.rs:261`
- `withMigration` — 注册用户偏好文件的格式迁移，目标格式版本为 5。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- `migrateLegacyThemePreferences` — 解码旧主题偏好。`core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs:700`
- `migrateLegacyThemeSnapshot` — 迁移历史主题快照并去掉当前 schema 不再拥有的字段。`core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs:725`
- `PreferenceMergeStore` — 绑定共享合并声明与其所属偏好 store。`core/crates/persistence/store/src/PreferenceMerge.rs:34`
- PreferenceMergeSchema 的 `owner` — 按路径解析偏好 owner。`core/crates/persistence/store/src/PreferenceMerge.rs:71`
- `declarePlugin` — 登记插件偏好合并声明。`core/crates/persistence/store/src/PreferenceMerge.rs:95`
- `applyDeclaredOperations` — 重放一个数据集并提交业务状态。`core/crates/persistence/store/src/PreferenceMerge.rs:596`
- `rewriteReferences` — 按规范身份映射重写已声明引用。`core/crates/persistence/store/src/PreferenceMerge.rs:813`
- `resolveIdentity` — 沿别名映射传递解析身份。`core/crates/persistence/store/src/PreferenceMerge.rs:979`
- 主入口（外观创建）：`previewToolPkgTheme` → `ThemeTemplateService` → ThemeConfigManager 的 `create` 和 `apply`。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1659` `apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42` `apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491`
- 主入口（偏好合并）：`applyOperations` 接受 history 与 incoming 操作，返回引用映射或错误字符串。`core/crates/persistence/store/src/PreferenceMerge.rs:537`
- 数据流向（外观）：模板 → 复制到外观资源池 → 独立配置 → Space 同步。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:134`
- 数据流向（偏好）：`Tools.Storage.dataStore` 的写操作进入与 Rust 偏好管理器相同的 Space 合并执行器。`tools/tests/plugin_storage_types.ts:33`

## 核心机制

### 安装与作用域

- ToolPkg 的 manifest 通过 `themes` 声明多个主题模板，并与 main、`subpackages`、`resources`、`workspace_templates` 共存；发行格式只有 .toolpkg。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:818`
- 安装、作用域、同步、更新和卸载全部由现有包管理系统负责。`core/crates/plugin/theme/README.md:5`
- 主题模块不独立寻找 manifest，也不执行脚本、安装包或创建独立归档存储。`core/crates/plugin/theme/src/lib.rs:3`
- 模板 `id` 在同一个包中唯一；节点选择使用 `toolpkg_id:template_id` 身份；`path` 和 `preview` 是 manifest 所在目录的相对路径。`core/crates/plugin/theme/SECURITY.md:7`
- 模板及视觉定义不包含平台列表、协议字段、主题 API 版本或最低／最高应用版本；包的 `api_version` 和 `version` 沿用 ToolPkg 本身的含义，主题模块不增加版本格式要求。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:772`
- 新建外观配置时，模板来源每次打开新建对话框时通过 packageManager 的 `getToolPkgContainerRuntimes` 动态读取。`apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:53`
- 安装、卸载、更新和 device / space 归属由普通插件管理系统负责。`core/crates/plugin/theme/README.md:5`
- 插件用 `getSpaceDataDir` 取同步文件夹，或用本地数据目录存设备自有偏好；Space 不能注入设备自有偏好操作。`core/crates/plugin/sdk/src/js_sdk/toolpkg.rs:3911`
- JSON 偏好文件排除在整文件同步之外；SQLite/对象开启器拒绝偏好文件。`core/crates/persistence/store/src/PluginStorage.rs:973`

### 从模板创建外观配置

- ToolPkgArchiveParser::`readThemeTemplates` 通过普通 ToolPkg manifest 解析器枚举模板，再经 `indexedThemeTemplates` 调用 `validate_indexed_theme_templates` 校验其资源；没有 themes 声明的普通包返回空集合。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1128`、`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1136`、`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1142`
- `normalize_draft` 按视觉 schema 展开编辑态默认值；`parse_theme` 校验完整视觉状态；显式非法值、未知视觉字段、远程资源路径及非法九宫格切片会报错。`core/crates/plugin/theme/README.md:7`
- Rust operit-plugin-theme 为每个模板检查资源存在性、实际大小、视觉关系、PNG/JPEG 解码、受限静态 SVG、九宫格像素范围及静态 TrueType 字体结构；`ValidatedThemeTemplate` 和 `ThemeValidationReceipt` 只表示对应模板的渲染校验结果，trust 为 Untrusted。`core/crates/plugin/theme/README.md:10`
- 选择模板后，`previewToolPkgTheme` 读取当前注册包，验证模板和媒体，返回规范化视觉 JSON 与资源。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1659`
- `ThemeTemplateService` 将模板图片和字体复制到既有 runtime/data/user_assets/theme 资源池，把包内相对引用替换为外观资源引用。`apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42` `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:136`
- 再通过原有 ThemeConfigManager 的 `create` 和 `apply` 创建并选中独立配置。`apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491`
- 创建不会修改继承来源或此前选中的命名配置。`core/crates/runtime/application/src/data/preferences/ThemeConfigManager.rs:126`
- 完整明暗配色作为可选的 `themePaletteJson` 外观字段保存；用户重新选择配色时清除完整配色，使用原有种子配色逻辑。`apps/flutter/app/lib/ui/theme/OperitTheme.dart:1167`
- 配置和复制后的资源沿用原有 Space 同步。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:134`
- 后续渲染读取配置与外观资源，不再依赖来源插件是否安装，也不会随来源模板更新而改写配置。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:134`
- 没有独立主题库、共享模板选择、只读锁定、主题专用卸载约束或模板恢复页面。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:134`
- 运行时单张背景、气泡图片或背景视频加载失败时，只降级对应资源：同类资源切换期间保留上一张成功图片或媒体；没有可用旧资源时显示默认背景或可读的气泡颜色。其它主题设置、文字、输入草稿和当前配置不被清空。客户端显示资源提示并提供“重试”；重试重新读取失败资源的原路径，不写入外观偏好，也不重新选择配置。`apps/flutter/packages/operit_ui/lib/src/assets/theme_asset_resolver.dart:463`
- 配色、字体或外观偏好无法准备时，仍展示明确错误及“重试”“重置外观”操作；重试读取原有值；重置只由用户点击触发，保留头像与已保存配置，并显式选中自定义外观。`apps/flutter/app/lib/data/preferences/UserPreferencesManager.dart:874`
- 应用旧版配置时清除其没有声明的新增外观字段，避免沿用此前模板的输入框样式。`core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs:484`
- Studio 通过 `export_toolpkg_from_theme_transfer` 创建包含模板的普通 ToolPkg；编辑既有包时保留其他 manifest 能力、其他模板及原有资源；导出只更新所选模板及用户修改的包元数据。`core/crates/plugin/theme/src/export.rs:228`

### 偏好 owner 声明与物化协调

- `PreferenceMergeStore` 绑定一条共享数据声明与其所属偏好 store，字段为 `path`、`encrypted`、`open` 与 `merge`。`core/crates/persistence/store/src/PreferenceMerge.rs:34`
- 无目录 owner 的合并描述符 `version` 为 1，`catalog` 为 None，`references` 为空，`projection` 为 None。`core/crates/persistence/store/src/PreferenceMerge.rs:53`
- PreferenceMergeSchema 的 `owner` 回退到 `CoreSpaceStore::preferenceSyncStore` 解析路径的 owner。`core/crates/persistence/store/src/PreferenceMerge.rs:71`
- 插件偏好路径要求规范路径等于传入路径且以 `.preferences.json` 结尾，否则返回 Invalid synchronized plugin preference path 错误。`core/crates/persistence/store/src/PreferenceMerge.rs:84`
- `runtimeStorageOwnership(path)` 不为 `RuntimeStorageOwnership::Space` 时返回 None。`core/crates/persistence/store/src/PreferenceMerge.rs:88`
- `declarePlugin` 先经 `validatePluginDeclaration` 校验，再把合并声明写入已登记 owner 或新建一个 owner；已加密的 owner 拒绝插件偏好声明。`core/crates/persistence/store/src/PreferenceMerge.rs:95`
- `validateDeclaration` 要求合并声明的 `version` 为 1 且 `references` 不超过 256 条，否则返回 Invalid preference merge declaration 错误。`core/crates/persistence/store/src/PreferenceMerge.rs:122`
- 聚合校验限制目录不超过 64 个、引用总数不超过 256 条、投影不超过 64 个，否则返回声明超出资源限制错误。`core/crates/persistence/store/src/PreferenceMerge.rs:192`
- `combineDeclarations` 要求两份声明的 `version`、`catalog`、`projection` 相同且较长一方的 `references` 以较短一方为前缀，否则拒绝合并。`core/crates/persistence/store/src/PreferenceMerge.rs:248`
- 合并声明冲突时返回 Conflicting preference merge declarations 错误。`core/crates/persistence/store/src/PreferenceMerge.rs:258`
- `isMergeMetadata` 把 domain 为 `preferences` 且 operation 为 `alias` 的操作，或 payload key 为 `PLUGIN_MERGE_DECLARATION_KEY` 或 `PluginPreferenceSchema::KEY` 的操作判定为合并元数据。`core/crates/persistence/store/src/PreferenceMerge.rs:24`
- `applyDeclaredOperations` 重放一个数据集，并把业务状态、原始身份与归档意图一起提交。`core/crates/persistence/store/src/PreferenceMerge.rs:596`
- 重放前调用 `crate::Transaction::preference::migrate_entries(store, version, preferences, &mut entries)` 对同步条目执行迁移（原 store.migrateSyncedEntries 方法已删除，改直调该函数）。`core/crates/persistence/store/src/PreferenceMerge.rs:675`
- `PreferenceMergeOutcome` 记录 `paths`、`operations`、`skipped` 与 `result`；`skipped` 表示布局已显式退役该目标，原始记录仍留在日志中。`core/crates/persistence/store/src/PreferenceMerge.rs:264`
- `applyIndependentOperations` 对每个数据集独立应用；稳定引用不合并提交或失败边界。`core/crates/persistence/store/src/PreferenceMerge.rs:273`
- `registry` 构造的注册表由普通同步与最终比较/纠正共享。`core/crates/persistence/store/src/PreferenceMerge.rs:356`
- `applyOperations` 接受 `history` 与 `incoming` 操作，返回引用映射或错误字符串。`core/crates/persistence/store/src/PreferenceMerge.rs:537`
- `declaredAliases` 只解析已显式记录的别名决定，绝不从内容推断身份。`core/crates/persistence/store/src/PreferenceMerge.rs:566`
- `rewriteReferences` 按执行器的规范身份映射重写已声明的引用。`core/crates/persistence/store/src/PreferenceMerge.rs:813`
- 引用路径走完时，被引用的值必须是字符串或 null，否则返回 Declared preference reference must be a string or null 错误。`core/crates/persistence/store/src/PreferenceMerge.rs:934`
- `resolveIdentity` 沿别名映射传递解析身份。`core/crates/persistence/store/src/PreferenceMerge.rs:979`
- 别名映射成环时返回 Cyclic preference identity mapping 错误。`core/crates/persistence/store/src/PreferenceMerge.rs:988`
- 合并把一个身份别名到存活的规范身份时，该决定持久化在数据库的合并映射里，对插件不可见：别名根键或子键下的本地提交被重定向到规范行，打开已合并数据库时会把旧写入者留在退役键下的行移回规范身份。`core/crates/persistence/store/src/PreferenceMerge.rs:681`
- 每个偏好文件与内存数据库各有自己的事务边界；跨这些文件与内存引擎的多 owner 业务操作不是单个原子事务。`core/crates/persistence/store/src/PreferenceMerge.rs:273`

### schema 迁移在哪里执行

- withSchema 为每个版本声明一个可移植规则数组，从版本 0 开始；规则包括 `rename_key`、`rename_field`、`split_object`、`split_records`、`drop_key`、`decode_json`、`set_object_field`。`core/crates/persistence/store/tests/plugin_preferences.rs:643`
- 新版本应追加步骤而不是重写已发布步骤；声明持久化在引擎自有元数据里，包含在导出的初始化事务中，由后台同步恢复，无需启动插件；普通编辑回调保留当前格式。`core/crates/persistence/store/src/PluginPreferenceSchema.rs:91`
- 插件改动已发布契约时，引擎自动解析有效契约：最高版本胜出，版本相同时按字典序最大的规范 JSON 排序；引擎只选一条完整链条，不拼接步骤，不降级已存格式，不重跑已应用版本；同一解析同时规范检查点重放与同步。`core/crates/persistence/store/src/PluginPreferenceSchema.rs:31`
- 原生引擎通过 `Transaction::migration::Context` 对完整数据与旧原子事务执行同一套规则；它保留事务身份、业务优先级、修改作用域与原子边界，并校验 `m(Apply(A,T)) = Apply(m(A),m_A(T))`。`core/crates/persistence/store/src/PreferencesDataStore.rs:1992` `core/crates/persistence/store/src/transaction/Migration.rs:272`
- 状态迁移与声明发布共享一次持久提交并保留原始业务 revision；不支持的规则保持待处理等待引擎升级，独立 owner 继续；任意 JavaScript schema 回调会被拒绝。`core/crates/persistence/store/src/PluginPreferenceSchema.rs:91`
- 这些声明描述的是格式迁移；跨文件所有权变更仍是布局迁移，使用共享原生布局机制：提交目标、发布其路由或退役决定、保留本地进度；带编号的格式步骤不意味着旧路径退役。`core/crates/persistence/store/src/PreferenceLayout.rs:1`
- 第一个插件 schema 是 v1；不存在未发布的插件 v2 格式，也不存在 v1 到 v2 的迁移；已发布的备份格式各有独立版本号。`core/crates/persistence/store/src/PluginPreferenceSchema.rs:36`
- Rust 侧执行点：`store` 打开 `USER_PREFERENCES_PATH` 时以 `withMigration(5, Self::migration)` 注册迁移，目标格式版本为 5。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- `migratePreferences` 的 3 分支先以 `skipUnsupported` 为假调用 `migrateLegacyThemePreferences` 解码旧主题偏好（按 `snapshotFields` 并额外含 `use_system_theme` 逐字段解码，失败报错），再逐条处理 `THEME_CONFIG_PREFIX` 开头的配置。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:176` `core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:206` `core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs:704`
- 逐条配置反序列化为 `ThemeConfig` 后调用 `migrateLegacyThemeSnapshot` 迁移快照，再经 `validateConfig` 校验后写回。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:213`
- 4 分支把 `chat_style` 拆分为 `user_chat_style` 与 `ai_chat_style`，只在新键缺失时继承旧值。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:222`
- 4 分支同时把已存配置快照里的 `chatStyle` 拆分为 `userChatStyle` 与 `aiChatStyle`，已显式设置的值不被覆盖。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:238`
- 插件 schema（当前 v1）与用户偏好文件 format 0–5 是两套体系；不存在未发布的插件 v2 格式，也不存在 v1 到 v2 的迁移。`core/crates/persistence/store/src/PluginPreferenceSchema.rs:36`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- 偏好文件侧是 format 0–5：`store` 打开 `USER_PREFERENCES_PATH` 时以 `withMigration(5, Self::migration)` 注册迁移，目标格式版本为 5。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- 原先只搜 `withSchema` 会漏检：`withSchema(3` 的两处生产代码命中分别是同步偏好布局与包管理器偏好，均非主题偏好迁移；真正的主题偏好迁移走 `withMigration`。`core/crates/runtime/application/src/data/preferences/PreferenceSpaceMerge.rs:206` `core/crates/tool/services/src/tools/packTool/RuntimePackageManager.rs:547` `core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- data 返回不可变快照；get 把已存的 null 与缺失键（undefined）区分开；edit 接受同步或异步回调，通过原生偏好事务发布变更；回调抛异常时不发布任何偏好变更。`plugins/types/v200/storage.d.ts:292`
- 原生快照校验拒绝并发编辑且不重跑回调；回调结束后可变视图不可再用。`plugins/types/v200/storage.d.ts:296`

### 插件 dataStore 与 Rust PreferencesDataStore 是否同一套合并执行器

- 是同一套：`Tools.Storage.dataStore` 暴露已有的 Rust PreferencesDataStore，使用原生偏好操作日志，参与和 Rust 偏好管理器相同的 Space 合并执行器。`tools/tests/plugin_storage_types.ts:33`
- 它不使用对象表、插件专属合并引擎或整文件 last-write-wins 同步。`core/crates/persistence/store/src/PluginDataStore.rs:54`
- 插件提供的有界纯数据合并声明随偏好日志保留，并适配到已有的原生 `PreferenceMerge` 执行器；Space 重放期间不运行 TypeScript 合并回调。`core/crates/persistence/store/src/CoreSpaceStore.rs:1513`
- `declarePlugin` 把插件合并声明写入已登记 owner 或新建一个 owner。`core/crates/persistence/store/src/PreferenceMerge.rs:95`

## 关键符号

- `themes` — ToolPkg manifest 声明多个主题模板。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:818`
- `toolpkg_id:template_id` — 包内模板的节点选择身份。`core/crates/plugin/theme/SECURITY.md:7`
- `normalize_draft` — 按视觉 schema 展开编辑态默认值。`core/crates/plugin/theme/src/lib.rs:320`
- `parse_theme` — 校验完整视觉状态。`core/crates/plugin/theme/src/lib.rs:303`
- `ValidatedThemeTemplate` — 对应模板的渲染校验结果。`core/crates/plugin/theme/src/lib.rs:158`
- `ThemeValidationReceipt` — 对应模板的渲染校验回执。`core/crates/plugin/theme/src/lib.rs:172`
- ToolPkgArchiveParser::`readThemeTemplates` — 枚举并校验包内声明的模板。`core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs:1128`
- `validate_declared_theme_templates` — 校验已声明主题模板的资源。`core/crates/plugin/theme/src/toolpkg.rs:117`
- `export_toolpkg_from_theme_transfer` — 从主题传输导出包含模板的普通 ToolPkg。`core/crates/plugin/theme/src/export.rs:228`
- packageManager 的 `getToolPkgContainerRuntimes` — 动态读取模板来源。`apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:53`
- `previewToolPkgTheme` — 读取当前注册包并返回规范化视觉 JSON 与资源。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1659`
- `ThemeTemplateService` — 复制模板图片和字体到外观资源池。`apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42`
- ThemeConfigManager 的 `create` — 创建独立外观配置。`apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491`
- `themePaletteJson` — 可选的完整明暗配色外观字段。`apps/flutter/app/lib/ui/theme/OperitTheme.dart:1167`
- `Tools.Storage.dataStore` — 暴露 Rust PreferencesDataStore 的插件偏好入口。`tools/tests/plugin_storage_types.ts:33`
- PreferencesDataStore — Rust 偏好存储，类型化 JSON 存 .preferences.json 文件。`core/crates/persistence/store/src/PluginDataStore.rs:54`
- `withSchema` — 声明各版本的可移植迁移规则。`core/crates/plugin/sdk/src/js_sdk/storage_facade.rs:261`
- `store` — 打开用户偏好文件并注册格式迁移。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- `withMigration` — 注册用户偏好文件的格式迁移。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- `USER_PREFERENCES_PATH` — 用户偏好文件的存储路径。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:152`
- `migratePreferences` — 按版本号执行用户偏好迁移。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:176`
- `migrateLegacyThemePreferences` — 解码旧主题偏好。`core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs:700`
- `migrateLegacyThemeSnapshot` — 迁移历史主题快照并去掉当前 schema 不再拥有的字段。`core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs:725`
- `chat_style` — 旧版聊天样式键，4 分支拆分为用户与 AI 两键。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:222`
- `user_chat_style` — 拆分出的用户聊天样式键。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:222`
- `ai_chat_style` — 拆分出的 AI 聊天样式键。`core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs:222`
- `rename_key` — 迁移规则：重命名键。`core/crates/persistence/store/src/PluginPreferenceSchema.rs:158`
- `decode_json` — 迁移规则：解码 JSON 字符串。`core/crates/persistence/store/tests/plugin_preferences.rs:646`
- `Transaction::migration::Context` — 原生引擎执行迁移规则的上下文。`core/crates/persistence/store/src/PreferencesDataStore.rs:1992`
- `getSpaceDataDir` — 取插件的同步文件夹。`core/crates/plugin/sdk/src/js_sdk/toolpkg.rs:3911`
- `PreferenceMergeStore` — 绑定共享合并声明与其所属偏好 store。`core/crates/persistence/store/src/PreferenceMerge.rs:34`
- `isMergeMetadata` — 判定操作是否为合并元数据。`core/crates/persistence/store/src/PreferenceMerge.rs:24`
- `PLUGIN_MERGE_DECLARATION_KEY` — 合并声明在操作 payload 中的键。`core/crates/persistence/store/src/PreferenceMerge.rs:26`
- `PluginPreferenceSchema::KEY` — 插件偏好 schema 在操作 payload 中的键。`core/crates/persistence/store/src/PreferenceMerge.rs:26`
- PreferenceMergeSchema 的 `owner` — 按路径解析偏好 owner。`core/crates/persistence/store/src/PreferenceMerge.rs:71`
- `declarePlugin` — 登记插件偏好合并声明。`core/crates/persistence/store/src/PreferenceMerge.rs:95`
- `validateDeclaration` — 校验单份合并声明。`core/crates/persistence/store/src/PreferenceMerge.rs:122`
- `validateSchema` — 校验整份合并 schema 的聚合限制。`core/crates/persistence/store/src/PreferenceMerge.rs:172`
- `combineDeclarations` — 保留两份声明中较完整的一份。`core/crates/persistence/store/src/PreferenceMerge.rs:248`
- `PreferenceMergeOutcome` — 单个数据集的合并执行结果。`core/crates/persistence/store/src/PreferenceMerge.rs:264`
- `applyIndependentOperations` — 对每个数据集独立应用合并操作。`core/crates/persistence/store/src/PreferenceMerge.rs:273`
- `registry` — 构造普通同步与最终比较/纠正共享的注册表。`core/crates/persistence/store/src/PreferenceMerge.rs:356`
- `applyOperations` — 汇总各数据集的合并执行结果。`core/crates/persistence/store/src/PreferenceMerge.rs:537`
- `declaredAliases` — 只解析已显式记录的别名决定。`core/crates/persistence/store/src/PreferenceMerge.rs:566`
- `applyDeclaredOperations` — 重放一个数据集并提交业务状态。`core/crates/persistence/store/src/PreferenceMerge.rs:596`
- `migrate_entries` — 对同步条目执行迁移（原 store.migrateSyncedEntries 方法已删除，改直调 crate::Transaction::preference::migrate_entries）。`core/crates/persistence/store/src/PreferenceMerge.rs:675`
- `rewriteReferences` — 按规范身份映射重写已声明引用。`core/crates/persistence/store/src/PreferenceMerge.rs:813`
- `rewriteReferenceValue` — 按有界显式选择器重写已声明引用值。`core/crates/persistence/store/src/PreferenceMerge.rs:920`
- `resolveIdentity` — 沿别名映射传递解析身份。`core/crates/persistence/store/src/PreferenceMerge.rs:979`
- `referenceKey` — 为规范身份映射构造带命名空间的键。`core/crates/persistence/store/src/PreferenceMerge.rs:996`

## 调用链

主题安装 → 外观配置：

1. 用户新建外观配置，选择默认外观、当前外观、继承已有配置，或已安装 ToolPkg 声明的模板。`apps/flutter/app/lib/ui/features/settings/appearance/ThemeCreationDialog.dart:527`
2. 模板来源每次打开新建对话框时通过 packageManager 的 `getToolPkgContainerRuntimes` 动态读取。`apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:53`
3. `previewToolPkgTheme` 读取当前注册包，验证模板和媒体，返回规范化视觉 JSON 与资源。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1659`
4. `ThemeTemplateService` 把模板图片和字体复制到 runtime/data/user_assets/theme 资源池，把包内相对引用替换为外观资源引用。`apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart:42` `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:136`
5. ThemeConfigManager 的 `create` 和 `apply` 创建并选中独立配置。`apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart:491`
6. 配置和复制后的资源沿用原有 Space 同步；后续渲染不再依赖来源插件是否安装。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:134`

偏好写操作 → 合并执行器：

1. 插件 edit 回调通过原生偏好事务发布变更；回调抛异常时不发布任何偏好变更。`tools/tests/v1_shared_preferences.test.mjs:76`
2. `withSchema` 声明持久化在引擎自有元数据里，包含在导出的初始化事务中，由后台同步恢复，无需启动插件。`tools/tests/daily_life_plugin.test.mjs:144`
3. 原生引擎通过 `Transaction::migration::Context` 对完整数据与旧原子事务执行同一套规则。`core/crates/persistence/store/src/PreferencesDataStore.rs:1992`
4. 重放前调用 `crate::Transaction::preference::migrate_entries(store, version, preferences, &mut entries)` 对同步条目执行迁移（原 store.migrateSyncedEntries 方法已删除，改直调该函数）。`core/crates/persistence/store/src/PreferenceMerge.rs:675`
5. `declaredAliases` 只解析已显式记录的别名决定，绝不从内容推断身份。`core/crates/persistence/store/src/PreferenceMerge.rs:566`
6. `rewriteReferences` 按执行器的规范身份映射重写已声明的引用。`core/crates/persistence/store/src/PreferenceMerge.rs:813`
7. `applyIndependentOperations` 对每个数据集独立应用；稳定引用不合并提交或失败边界。`core/crates/persistence/store/src/PreferenceMerge.rs:273`

## 来源

- `apps/flutter/app/lib/data/preferences/UserPreferencesManager.dart`（914 行）
- `apps/flutter/app/lib/ui/features/settings/appearance/ThemeConfigurationControl.dart`（638 行）
- `apps/flutter/app/lib/ui/features/settings/appearance/ThemeCreationDialog.dart`（737 行）
- `apps/flutter/app/lib/ui/theme/OperitTheme.dart`（2188 行）
- `apps/flutter/app/lib/ui/theme/ThemeTemplateService.dart`（201 行）
- `apps/flutter/packages/operit_ui/lib/src/assets/theme_asset_resolver.dart`（585 行）
- `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs`（804 行）
- `core/crates/persistence/store/src/CoreSpaceStore.rs`（3190 行）
- `core/crates/persistence/store/src/PluginDataStore.rs`（196 行）
- `core/crates/persistence/store/src/PluginPreferenceSchema.rs`（178 行）
- `core/crates/persistence/store/src/PluginStorage.rs`（3482 行）
- `core/crates/persistence/store/src/PreferenceLayout.rs`（198 行）
- `core/crates/persistence/store/src/PreferenceMerge.rs`（998 行）
- `core/crates/persistence/store/src/PreferencesDataStore.rs`（3144 行）
- `core/crates/persistence/store/src/transaction/Migration.rs`（333 行）
- `core/crates/persistence/store/tests/plugin_preferences.rs`（922 行）
- `core/crates/plugin/sdk/src/js_sdk/storage_facade.rs`（286 行）
- `core/crates/plugin/sdk/src/js_sdk/toolpkg.rs`（4053 行）
- `core/crates/plugin/sdk/src/toolpkg/ToolPkgLoader.rs`（150 行）
- `core/crates/plugin/sdk/src/toolpkg/ToolPkgParser.rs`（3785 行）
- `core/crates/plugin/theme/README.md`（19 行）
- `core/crates/plugin/theme/SECURITY.md`（9 行）
- `core/crates/plugin/theme/src/export.rs`（288 行）
- `core/crates/plugin/theme/src/lib.rs`（565 行）
- `core/crates/plugin/theme/src/toolpkg.rs`（295 行）
- `core/crates/runtime/application/src/core/application/OperitApplication.rs`（1859 行）
- `core/crates/runtime/application/src/data/preferences/PreferenceSpaceMerge.rs`（1471 行）
- `core/crates/runtime/application/src/data/preferences/ThemeConfigManager.rs`（582 行）
- `core/crates/runtime/application/src/data/preferences/ThemePreferenceSnapshot.rs`（994 行）
- `core/crates/runtime/application/src/data/preferences/UserPreferencesManager.rs`（305 行）
- `core/crates/tool/services/src/tools/packTool/RuntimePackageManager.rs`（6628 行）
- `plugins/types/v200/storage.d.ts`（347 行）
- `tools/tests/daily_life_plugin.test.mjs`（519 行）
- `tools/tests/plugin_storage_types.ts`（40 行）
- `tools/tests/v1_shared_preferences.test.mjs`（190 行）
- 第57轮基线同步：原锚定的主题契约/协议与插件存储文档已被上游删除，锚点已迁到上列源码与存活文档。
- 主题契约见 [[core-plugin-theme|插件——主题 v1 契约]]；主题即插件见 [[plugin-theme|主题即插件（theme-as-ToolPkg）]]。
