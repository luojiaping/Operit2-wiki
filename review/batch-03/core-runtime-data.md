---
title: Runtime——数据与插件宿主
module: core
platforms: [all]
sources: 6
date: 2026-11-11
---

## 概述

- 本页覆盖 core/crates/runtime/application 内的两块宿主职责：数据侧的 Operit1 快照导入迁移与插件侧的内置插件注册和 ToolPkg 会话创建钩子（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:335`）。
- 数据侧的导入器是 `Operit1SnapshotImportManager`，它把 Operit1（Android 一代）的备份快照解析后按所选部分写入 Operit2 运行时存储（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:335`）。
- 插件侧的注册表是 `PluginRegistry`，它是内置运行时插件的注册表，按运行时分状态保存（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:18`）。
- 快照源自 Android 一代应用：内部路径以 `com.ai.assistance.operit` 开头（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:104`）。
- 默认头像为 `file:///android_asset/operit.png`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:117`）。
- 偏好分层在本页 seed 内只在导入侧可见，详见“偏好数据的导入侧分流”小节；AgreementPreferences.rs 全文件只有一行空 struct 声明，不含分层实现（`core/crates/runtime/application/src/data/preferences/AgreementPreferences.rs:1`）。

## AI 速览

- `Operit1SnapshotImportManager` — Operit1 快照导入器，持 paths 与三个存储宿主（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:335`）。
- `inspectSnapshotSource` — 读快照返回导入前预览（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:418`）。
- `importSnapshotSource` — 按 `sections` 所选部分导入，返回导入后计数与问题（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:457`）。
- `Operit1SnapshotPreview` — 导入前预览，含聊天数、消息数、文件数与 `issues`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:122`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:134`）。
- `Operit1SnapshotImportResult` — 导入结果，含可选 `modelConfig`、`completedSections`、`issues` 与聊天、消息、统计、记忆、文件计数（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:148`）。
- `Operit1SnapshotImportProgress` — 导入进度，含 stage、title、detail、progress、active（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:171`）。
- `PluginRegistry` — 内置插件注册表，按运行时分状态（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:18`）。
- `OperitPlugin` — 运行时插件契约：`id`() 与 `register`()（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:12`）。
- `ToolboxPlugin` — id 为 `builtin.toolbox`、注册为空实现的内置插件（`core/crates/runtime/application/src/plugins/toolbox/ToolboxPlugin.rs:6`）。
- 构建期生成的插件资产引入点，全文件只有一行 `include!`（`core/crates/runtime/application/src/plugins/BuiltinPluginAssets.rs:1`）。
- `snapshot`（toolHandler 参数） — 会话创建前钩子桥的快照入口，从拥有本次聊天操作的 toolHandler 选取钩子（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:60`）。
- `CHAT_LIFECYCLE_BEFORE_CREATE` — 唯一创建生命周期阶段 `before_create`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:14`）。
- `AgreementPreferences` — 空 struct，全文件只有一行声明（`core/crates/runtime/application/src/data/preferences/AgreementPreferences.rs:1`）。
- 主入口函数：数据侧为 `importSnapshotSource`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:457`）。
- 主入口函数：插件侧为 `initializeBuiltins`（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:68`）。
- 数据流向：快照源 → 解析 → 所选部分（模型配置、语音、偏好、文件、角色和记忆、聊天、统计）→ 运行时存储（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:493`）。
- 数据流向：插件侧为注册 → 一次性初始化 → 安装 → 会话创建前钩子分发（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:68`）。

## 核心机制

### Operit1 快照导入

- 快照格式版本 `FORMAT_VERSION` 为 1（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:75`）。
- 清单条目 `ENTRY_MANIFEST` 为 `manifest.json`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:76`）。
- 模型配置条目位于 `payload/files/datastore/model_configs.preferences_pb`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:77`）。
- 角色卡、角色组、提示词标签条目分别为 `character_cards`、`character_groups`、`prompt_tags.preferences_pb`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:79`）。
- 语音服务条目为 `speech_services_preferences.preferences_pb`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:82`）。
- 用户偏好条目为 `user_preferences.preferences_pb`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:84`）。
- 聊天数据库条目为 `payload/databases/app_database`，WAL 与 SHM 边车为同名加 `-wal` 与 `-shm`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:85`）。
- ObjectBox 默认数据条目为 `payload/files/objectbox/data.mdb`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:88`）。
- 快照内路径前缀：datastore 在 `payload/files/datastore/`，普通文件在 `payload/files/`，外部文件在 `payload/external_files/`，工作区为两类文件根下的 `workspace/` 子目录（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:91`）。
- Operit1 内部文件前缀列出 4 条 Android 路径，包名 `com.ai.assistance.operit` 及其 `.debug` 变体（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:104`）。
- 外部应用文件前缀含 `/storage/emulated/0/Android/data/com.ai.assistance.operit/files/` 等 4 条，下载前缀 `OPERIT1_DOWNLOAD_PREFIXES` 列 `/storage/emulated/0/Download/Operit/` 与 `/sdcard/Download/Operit/` 两条（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:116`）。
- 快照条目复制缓冲区为 256 * 1024 字节（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:102`）。
- 导入先校验所选部分非空且都在七个有效部分内，再解析快照；异常内容跳过并记入问题（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:493`）。
- model_config 部分调 `importAllModelConfigsFromParsed` 迁移模型配置（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:509`）。
- speech 部分只调 `importSpeechPreferences` 迁移语音配置，仅导入 TTS 配置（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:510`）。
- preferences 部分调 `importDataStorePreferences` 迁移偏好设置（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:512`）。
- files 部分调 `importSnapshotFiles` 迁移资源文件（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:514`）。
- characters 部分调 `importCharactersAndMemory` 迁移角色和记忆，chats 部分调 `importChatDatabase` 迁移聊天记录，statistics 部分调 `importTokenStatistics` 迁移用量统计（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:521`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:532`）。
- `importSpeechPreferences` 只采纳语音配置，旧角色卡、角色组、提示词标签与记忆记录仍留在源数据（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:552`）。
- 预览的 `detectedDomains` 报告源中实际检测到的域，包括恢复时永不采纳的旧域，`issues` 记录解析问题（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:134`）。
- 导入结果的 `importedMemories` 计数角色插件实际采纳的记忆记录（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:159`）。
- 导入结果的 `importedMemoryLinks` 计数采纳的记忆链接数，不是源快照中存在的链接数（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:161`）。
- 空闲导入进度 stage 为 `idle`，title 为 `等待导入`，progress 为 0.0，active 为 false（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:182`）。
- 完成导入进度 stage 为 `completed`，progress 为 1.0，active 为 false（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:202`）。
- 进度节流在完成数达到总数、首次发布或距上次发布达到 `OPERIT1_PROGRESS_REPORT_INTERVAL_MS` 时才发布进度（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:283`）。
- 进度节流间隔 `OPERIT1_PROGRESS_REPORT_INTERVAL_MS` 为 250 毫秒（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:103`）。
- `observeOperit1SnapshotImportProgress` 返回导入进度的 `StateFlow` 供订阅（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:227`）。
- 导入进度经 `operit1SnapshotImportProgressFlow().set_value` 发布（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:244`）。
- 聊天数据库条目 `ENTRY_DATABASE` 暂存到 `OPERIT1_STAGING` 下每次导入私有的 UUID 目录中的 `source.sqlite`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:370`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:957`）。
- WAL 与 SHM 边车仅当快照中存在对应条目时才暂存为 `source.sqlite` 的 `-wal` 与 `-shm` 后缀文件（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:960`）。
- 暂存的聊天库经 sqliteHost 的 `openSqliteDatabase` 打开，再经 `prepareOperit1RoomImport` 规范化（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:964`）。
- 暂存目录由 `StagedRoom` 的 `cleanup` 先关连接再经 storageHost 的 `delete` 递归删除，含 SQLite 自行生成的边车（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:358`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:376`）。
- 聊天解析先用 `readOperit1ChatMetadata` 从旧库读取聊天元数据，消息再逐条流式读取，单条聊天失败记入问题（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:789`）。
- 角色与记忆导入由 characters 部分调 `importCharactersAndMemory` 完成，并启用已导入角色（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:521`）。
- 归档绑定按每批 64 个聊天由 `resolveOperit1ArchiveBindings` 解析并返回冲突 id 集合，解析失败记入 `issues` 并跳过该批（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:796`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:808`）。
- 成功写入且带角色插件扩展的聊天 id 按批收集，由 `publishChatDrafts` 发布绑定，失败记入 `issues` 并保留为草稿（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:852`）。
- 聊天经 ChatHistoryManager 的 `appendArchivedChatStream` 逐条流式写入（新旧对照：旧调用 importArchivedChatStream，现改调不刷新观察者的 `appendArchivedChatStream`，全部批次写完后统一调 `finishChatImport`），消息由 `streamOperit1Messages` 逐条读出并经 `adoptOperit1Authors` 采纳作者，失败聊天记入 `issues` 并继续下一条（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:826`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:827`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:856`）。
- `importTokenStatistics` 仅当源 schema 为 `Operit1RoomSchemaVersion::V21` 时导入，否则返回 (0, 0)（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:861`）。
- token 用量从 `token_usage_records` 表按 id 键集分页读取（每页上限 512 行），经 `importTokenPage` 写入（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:885`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:899`）。
- 定价模型从 `token_stats_models` 表按 rowid 键集分页读取（每页上限 512 行），经同一 `importTokenPage` 写入（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:885`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:905`）。
- 文件复制按 `buildSnapshotFileCopyPlan` 逐条进行（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:922`）。
- 复制逐条经 `writeArchiveEntryToStorage` 写入目标存储，单条失败记入 `issues` 并继续（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:928`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:936`）。
- 导入器文件末尾用 `include!` 引入 6 个 `operit1` 子文件，子文件内的映射表与转换细节不在本页 seed 内（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:970`）。
- 导入器文件末尾还用 `include!` 引入 `Operit1CharacterPluginMigration.rs`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:981`）。

### 单个模型配置导入

- `inspectModelConfigSnapshotSource` 只读模型配置预览（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:563`）。
- `importModelConfigSnapshotSource` 按 `configId` 与 `modelId` 导入单个模型配置（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:572`）。
- 模型配置的 `modelId` 须在其 `modelIds` 内，否则报错（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:599`）。
- 配置的 `apiEndpoint` 非空，否则报错缺少服务地址（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:606`）。
- 单配置导入用 `buildOperit1ProviderProfile` 以 `DEFAULT_PROVIDER_ID` 构建供应商档案（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:609`）。
- 单配置导入调用 ModelConfigManager 的 `replaceDefaultProviderProfile` 替换默认供应商档案（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:615`）。
- 单配置导入调用 FunctionalConfigManager::setModelForFunction(FunctionType::CHAT, DEFAULT_PROVIDER_ID, modelId) 绑定聊天功能模型（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:621`）。
- 导入结果 `Operit1ModelConfigImportResult` 含 `providerId`、`providerTypeId`、`providerName`、`modelId`、`importedModelCount`、`chatBindingUpdated`、`skippedFields`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:327`）。

### 偏好数据的导入侧分流

- 导入只统计含非未采纳键的偏好文件，未采纳键由 `isOperit1UnadoptedPreferenceKey` 过滤（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:643`）。
- `user_preferences` 文件先跑 UserPreferencesManager 的 `migratePreferences`(1)，再经 `UserPreferencesManager::store` 写入（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:661`）。
- `ENTRY_USER_PREFERENCES` 在写入前先做主题偏好迁移与不兼容外观跳过，再跑 `migratePreferences`(2) 与 `migratePreferences`(3)（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:689`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:702`）。
- `api_settings` 文件跑 ApiPreferences 的 `migratePreferences`(1) 后经 `ApiPreferences::store` 写入（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:665`）。
- `github_auth` 文件先跑 `migrateOperit1GitHubUserInfo`，再跑 GitHubAuthPreferences 的 `migratePreferences`(1)（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:671`）。
- 其余偏好文件默认写入 `PreferencesDataStore::newWithStoragePath(self.storageHost.clone(), filePath)`（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:678`）。
- 非字符串偏好值经 `toTargetNativePreferenceEntry` 转为目标原生条目（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:685`）。
- 导入时 `active_theme_config_id` 置为 `Value::Null`，因为导入的普通外观不属于目标已选保存主题（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:713`）。
- 偏好存储的落盘实现见 [[core-persistence-store|持久化——store 聚合 crate]]（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:694`）。

### 插件注册表

- `OperitPlugin` trait 要求 `Send` 与 `Sync`，含 `id`() 与 `register`() 两个方法（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:12`）。
- 注册表按运行时分状态：`PluginRegistryState` 的 `plugins` 与 `installedIds` 为 `PluginSnapshot` 快照字段、`builtinsInitialized` 为 `AtomicBool`，各运行时状态由 `PLUGIN_REGISTRY_STATES` 全局 `PluginSnapshot` 映射保存（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:19`）。
- `register` 按 id 去重替换：先 `retain` 掉同 id 的已注册插件再 `push`（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:51`）。
- `register` 记录 `plugin.registry.register` 日志并带 `pluginId`（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:60`）。
- `initializeBuiltins` 用 `builtinsInitialized` 布尔门控保证每个运行时内置插件只初始化一次（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:68`）。
- 初始化注册 `ToolboxPlugin` 与 ToolPkgCommonBridgePlugin 的 `new`(toolpkg_runtime)，随后调 `installAll`（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:78`）。
- 克隆插件列表并记录 `plugin.registry.install.scan` 日志，含 `pluginCount`（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:93`）。
- 每个插件只安装一次：已安装 id 集合 `insert` 成功才调 `plugin.register()`（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:102`）。
- `ToolboxPlugin` 实现 `OperitPlugin`，id 为 `builtin.toolbox`（`core/crates/runtime/application/src/plugins/toolbox/ToolboxPlugin.rs:6`）。
- ToolboxPlugin 的 `register`() 为空实现（`core/crates/runtime/application/src/plugins/toolbox/ToolboxPlugin.rs:10`）。
- BuiltinPluginAssets.rs 全文件只有一行 `include!`，引入构建期生成的 `builtin_plugin_assets.rs`（`core/crates/runtime/application/src/plugins/BuiltinPluginAssets.rs:1`）。

### ToolPkg 会话创建钩子桥

- `CHAT_LIFECYCLE_BEFORE_CREATE` 为 `before_create`，是唯一支持的创建生命周期阶段（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:14`）。
- `ToolPkgChatCreationKind` 分 `New` 与 `Branch` 两类，序列化为小写（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:21`）。
- `ToolPkgChatCreationChat` 含 `id`、`title`、`workspaceId`、`parentChatId`，只携带通用已分配草稿身份（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:31`）。
- `ToolPkgChatCreationDraft` 含 `creationKind`、`chat`、`sourceChatId`、`sourceMessageTimestamp`、`input`，不含角色、群组、记忆或完整扩展映射字段（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:41`）。
- `ToolPkgChatLifecycleDispatchContext` 持有分离的已就绪运行时快照，`await` 期间不保留包管理器互斥锁（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:50`）。
- `snapshot`（toolHandler 参数） 返回 `ToolPkgChatLifecycleDispatchContext`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:60`）。
- `dispatchBeforeCreate` 先调 `validateCreationDraft` 校验草稿，再按序执行各所有者钩子（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:68`）。
- 无钩子时直接返回空 `BTreeMap`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75`）。
- 钩子超时预算取自 ApiPreferences 的 `getToolPkgPreHookTimeoutSeconds`，经 `ToolPkgPreHookTimeout::fromSeconds` 换算（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:80`）。
- 每个钩子经 `ToolPkgPreHookTimeout::runHook` 以 `TOOLPKG_EVENT_CHAT_LIFECYCLE` 与 `CHAT_LIFECYCLE_BEFORE_CREATE` 事件执行（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:87`）。
- 同一包名重复出现时报错 `Duplicate chat lifecycle hook owner`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:105`）。
- 草稿校验要求草稿 id 非空（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:151`）。
- 草稿校验要求 `sourceChatId` 与 `parentChatId` 与草稿 id 不同（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:166`）。
- `New` 创建不得带 `sourceMessageTimestamp`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:173`）。
- `Branch` 创建必须带 `sourceChatId` 与正数 `sourceMessageTimestamp`，且 `parentChatId` 等于 `sourceChatId`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:180`、`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:190`）。
- `collectLifecycleHooks` 跳过无钩子的容器，空包名报错（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:206`）。
- 每包多于 1 个聊天生命周期钩子即报 `Duplicate chat lifecycle hook owner`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:211`）。
- 钩子 id 或函数为空时报错（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:218`）。
- 包名重复时报 `Duplicate chat lifecycle hook owner`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:231`）。
- 载荷只把选中所有者自己的源扩展放进 `sourceExtension`，非对象源扩展报错（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:254`）。
- 创建载荷含 `eventName`、`creationKind`、`chat`、`sourceChatId`、`sourceMessageTimestamp`、`input`、`sourceExtension` 七个键（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:266`）。
- 钩子返回 `undefined` 时报错 `Lifecycle handler returned undefined`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:272`）。
- 钩子须返回恰好含 `extension` 一个字段的 JSON 对象（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:281`）。
- `extension` 为对象时返回 `Some`，为 `null` 时返回 `None`，其他类型报错（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:289`）。
- 桥的包工具与 MCP 执行细节见 [[core-tool-packages-mcp|工具系统——包、技能与 MCP]]（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:87`）。
- 桥文件末尾含 `#[cfg(test)]` 测试模块，含新建、分支、源扩展隔离与重复所有者等测试（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:291`）。

## 关键符号

- `Operit1SnapshotImportManager` — Operit1 快照导入器（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:335`）。
- `Operit1SnapshotPreview` — 导入前预览（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:122`）。
- `Operit1SnapshotImportResult` — 导入结果（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:148`）。
- `Operit1SnapshotImportProgress` — 导入进度（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:171`）。
- `Operit1ModelConfigImportResult` — 单配置导入结果（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:323`）。
- `inspectSnapshotSource` — 读快照返回预览（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:418`）。
- `importSnapshotSource` — 按所选部分导入（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:457`）。
- `importModelConfigSnapshotSource` — 按 configId 与 modelId 导入单个模型配置（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:572`）。
- `AgreementPreferences` — 空 struct，全文件只有一行声明（`core/crates/runtime/application/src/data/preferences/AgreementPreferences.rs:1`）。
- `PluginRegistry` — 内置插件注册表，按运行时分状态（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:18`）。
- `OperitPlugin` — 运行时插件契约（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:12`）。
- `ToolboxPlugin` — 内置工具箱插件，注册为空实现（`core/crates/runtime/application/src/plugins/toolbox/ToolboxPlugin.rs:6`）。
- 构建期生成的插件资产引入点，全文件只有一行 `include!`（`core/crates/runtime/application/src/plugins/BuiltinPluginAssets.rs:1`）。
- `snapshot`（toolHandler 参数） — 会话创建前钩子桥的快照入口，从拥有本次聊天操作的 toolHandler 选取钩子（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:60`）。
- `ToolPkgChatLifecycleDispatchContext` — 分离的已就绪运行时快照（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:50`）。
- `ToolPkgChatCreationDraft` — 会话创建草稿（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:41`）。
- `validateCreationDraft` — 草稿校验（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:151`）。
- `collectLifecycleHooks` — 收集已启用容器的生命周期钩子（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:206`）。
- `parseCreationResult` — 解析钩子返回结果（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:270`）。

## 调用链

### 快照导入

1. `inspectSnapshotSource` 解析快照并返回 `Operit1SnapshotPreview`，含数据库计数（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:418`）。
2. `importSnapshotSource` 按 `sections` 所选部分启动导入（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:457`）。
3. 先校验所选部分有效，再解析快照，问题记入结果（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:493`）。
4. model_config 部分调 `importAllModelConfigsFromParsed`，起始进度 0（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:509`）。
5. speech 部分调 `importSpeechPreferences`，起始进度 1/7（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:510`）。
6. preferences 部分调 `importDataStorePreferences`，起始进度 2/7（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:512`）。
7. files 部分调 `importSnapshotFiles`，起始进度 3/7（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:514`）。
8. characters、chats、statistics 部分依次调 `importCharactersAndMemory`、`importChatDatabase`、`importTokenStatistics`，起始进度 4/7、5/7、6/7（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:521`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:532`）。
9. 聊天库经 `StagedRoom` 惰性暂存到私有目录，角色、聊天、统计三部分共用同一打开的 Room（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:369`、`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:500`）。
10. 暂存库经 `openSqliteDatabase` 打开、经 `prepareOperit1RoomImport` 规范化后导入（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:964`）。
11. 导入完成时发布 `completed` 进度，progress 为 1.0（`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:202`）。

### 会话创建前钩子分发

1. `snapshot`（toolHandler 参数） 从拥有本次聊天操作的 toolHandler 取分离的已就绪运行时快照并收集已启用钩子（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:60`）。
2. `dispatchBeforeCreate` 先调 `validateCreationDraft` 校验草稿（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:68`）。
3. 无钩子时直接返回空 `BTreeMap`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:75`）。
4. 超时预算取自 ApiPreferences 的 `getToolPkgPreHookTimeoutSeconds`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:80`）。
5. 每个钩子经 `ToolPkgPreHookTimeout::runHook` 按序执行（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:87`）。
6. 钩子结果由 `parseCreationResult` 解析（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:270`）。
7. 全部钩子成功后返回按包名分组的扩展映射（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs:105`）。

### 内置插件初始化

1. `initializeBuiltins` 用布尔门控保证每个运行时只初始化一次（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:68`）。
2. 注册 `ToolboxPlugin` 与 ToolPkgCommonBridgePlugin 的 `new`(toolpkg_runtime)（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:78`）。
3. 逐个安装未安装插件，每个插件只调一次 `register()`（`core/crates/runtime/application/src/plugins/PluginRegistry.rs:106`）。

## 来源

- `core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs`（981 行）
- `core/crates/runtime/application/src/data/preferences/AgreementPreferences.rs`（1 行）
- `core/crates/runtime/application/src/plugins/PluginRegistry.rs`（116 行）
- `core/crates/runtime/application/src/plugins/BuiltinPluginAssets.rs`（1 行）
- `core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatLifecycleHookBridge.rs`（561 行）
- `core/crates/runtime/application/src/plugins/toolbox/ToolboxPlugin.rs`（11 行）
