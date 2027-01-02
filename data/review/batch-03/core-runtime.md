---
title: Runtime 总览与 OperitApplication
module: core
platforms: [all]
sources: 5
date: 2026-11-11
---

## 概述

Runtime 域拥有核心业务服务与应用级运行时行为（`core/crates/runtime/README.md:3`）。
Runtime 域包含聊天运行时、偏好设置、工作区、面向 Host 的运行时服务、传输、插件宿主与运行时事件（`core/crates/runtime/README.md:5`）。
README 要求 Runtime 只向节点运行时暴露窄的本地能力，不自行创建节点或访问服务（`core/crates/runtime/README.md:7`）。
基线时 Runtime 域只有一个 application crate，README 把 application 称为当前聚合运行时 crate（`core/crates/runtime/README.md:11`）。
同一份 README 把 contracts、chat、preferences、workspace、host、transfer、plugin-host、events 与 application 共 9 个 crate 列为目标布局（`core/crates/runtime/README.md:13`）。
application crate 包含 OperitApplication、聊天服务、工作区服务、Provider 与工具运行时支持、插件运行时支持、运行时事件服务（`core/crates/runtime/README.md:11`）。
OperitApplication 是拥有进程级运行时初始化并暴露面向 Host 的应用操作的结构体（`core/crates/runtime/application/src/core/application/OperitApplication.rs:110`）。
AIMessageManager 是无字段的单元 struct，负责聊天消息的发送、摘要与取消（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:45`）。
CORE_VERSION 是编译进 runtime crate 的 Cargo 包版本，供 CoreNode 兼容检查使用（`core/crates/runtime/application/src/lib.rs:10`）。

## AI 速览

- OperitApplication — 进程级运行时初始化与面向 Host 的应用操作入口
- newWithContext(HostManager) — 主入口：安装 Host 默认值并组装各子 crate 服务
- onCreate() — 启动入口：初始化存储、工具、插件与运行时事件
- CORE_VERSION — 编译进 runtime crate 的 Cargo 包版本，供 CoreNode 兼容检查使用
- coreVersion() — 返回 CORE_VERSION
- AIMessageManager — 聊天消息发送、摘要与取消的无状态入口
- ChatOperationRegistry — 按聊天键登记进行中的发送操作，操作 id 递增
- sendMessage(SendMessageRequest) — 聊天发送主入口
- getMemoryFromMessages — 聊天记录转 Provider 回合
- shouldGenerateSummary — 自动摘要触发条件
- summarizeMemory — 生成摘要消息
- dispatchPluginLoading — 插件初始加载
- syncClock / syncClockDigest — 同步时钟收据与摘要
- ThemePreviewAsset / ThemePreviewReceipt — 主题预览的内存资产与回执
- 主入口函数：OperitApplication::newWithContext → OperitApplication::onCreate
- 数据流向：HostManager → newWithContext 组装服务 → onCreate 初始化 → dispatchPluginLoading 加载包与 MCP → AIMessageManager::sendMessage 发送消息

## 核心机制

### 组装：newWithContext

newWithContext 接收一个 HostManager 并安装共享 Host 默认值（`core/crates/runtime/application/src/core/application/OperitApplication.rs:145`）。
runtimeStorageHost 已提供时，newWithContext 先以 hostManager.vfs().expect("Runtime VFS must be configured for logging") 取 VFS，缺失时直接 panic（`core/crates/runtime/application/src/core/application/OperitApplication.rs:151`）。
runtimeStorageHost 已提供时，newWithContext 经 `install_log_files_if_absent` 排队绑定日志文件，绑定失败只在日志文件任务内报告、不再 expect 直接 panic（`core/crates/runtime/application/src/core/application/OperitApplication.rs:152`）。
runtimeStorageHost 已提供时，newWithContext 把日志文件解析为 /operitapp/data/logs/operit.log 与 /operitapp/data/logs/toolpkg.log 并排队安装（`core/crates/runtime/application/src/core/application/OperitApplication.rs:154`）；另一应用已持有日志时只记警告、共享首个身份的日志（`core/crates/foundation/util/src/AppLogger.rs:363`）。
日志文件已被另一应用持有时只记警告，本实例共享首个身份的日志；绑定失败经 `report_log_io_error` 报告，不 panic（`core/crates/foundation/util/src/AppLogger.rs:363`）。
HostManager 携带对应 Host 时，newWithContext 把 runtimeStorageHost、runtimeSqliteHost、hostSecretStore 注册为进程级默认值（`core/crates/runtime/application/src/core/application/OperitApplication.rs:157`）。
HostManager 携带 httpHost 与 webSocketHost 时，newWithContext 把两者注册为默认值（`core/crates/runtime/application/src/core/application/OperitApplication.rs:181`）。
HostManager 携带 serviceDiscoveryHost 与 httpServerHost 时，newWithContext 把两者注册为默认值（`core/crates/runtime/application/src/core/application/OperitApplication.rs:187`）。
HostManager 携带 tcpHost、serialPortHost 与 hostRuntimeTaskSchedulerHost 时，newWithContext 把三者注册为默认值（`core/crates/runtime/application/src/core/application/OperitApplication.rs:196`）。
开启 javascript 特性时，newWithContext 要求 HostManager 提供 HostJavaScriptRuntimeHost，缺失时 expect 直接 panic（`core/crates/runtime/application/src/core/application/OperitApplication.rs:206`）。
开启 javascript 特性时，工具运行时依赖使用 HostJsExecutionProvider 作为 JS 执行提供方（`core/crates/runtime/application/src/core/application/OperitApplication.rs:219`）。
VFS 缺失时，newWithContext 在聊天初始化的 hostManager.vfs().expect("Chat runtime requires VFS") 处直接 panic（无条件）（`core/crates/runtime/application/src/core/application/OperitApplication.rs:208`）。
newWithContext 创建 ToolRuntimeSupportService 作为运行时工具支持（`core/crates/runtime/application/src/core/application/OperitApplication.rs:215`）。
newWithContext 创建 AIToolHandler、ToolPkgBridgeRuntime 与 ProviderRuntimeSupportService，分别作为工具处理器、ToolPkg 桥运行时与 Provider 运行时上下文（`core/crates/runtime/application/src/core/application/OperitApplication.rs:221`）。
newWithContext 把工具运行时服务绑定到工具处理器与 Provider 运行时上下文，且只绑定一次，重复绑定时 expect 报错（`core/crates/runtime/application/src/core/application/OperitApplication.rs:236`）。
newWithContext 用带运行时依赖的 ChatRuntimeHolder 替换初始 holder，并把其主聊天记录管理器绑定给工具运行时支持，同样只绑定一次（`core/crates/runtime/application/src/core/application/OperitApplication.rs:248`）。
sharedCoreCommandRuntime 共享同一批服务（含 chatMessageSync 与 pluginSyncIndex）供命令使用，不创建第二个运行时或生命周期（`core/crates/runtime/application/src/core/application/OperitApplication.rs:282`）。
sharedCoreCommandRuntime 返回的副本与原应用共享同一 startup OnceCell，扩展变更与 Host 运行时事件订阅由启动成功后置入的 ApplicationSubscriptions 持有，不随副本重复创建（`core/crates/runtime/application/src/core/application/OperitApplication.rs:277`）。

### 启动与生命周期：onCreate

onCreate 先记录 appStartupTimeMs，再经 startup OnceCell 单次执行 startRuntime：先以 runtimeStorageHost 调用 `NodeIdentityReplacement::complete` 完成已暂存的节点身份替换（缺运行时存储或完成失败即返回错误中断启动），随后初始化 CoreNodeIdentityStore（`core/crates/runtime/application/src/core/application/OperitApplication.rs:308`、`core/crates/runtime/application/src/core/application/OperitApplication.rs:324`）。
runtimeStorageHost 存在时，onCreate 调用 PreferenceSpaceMerge::prepareLayout 准备偏好布局，失败时只记错误日志不中断启动（`core/crates/runtime/application/src/core/application/OperitApplication.rs:328`）。
onCreate 先配置 OpenMP 环境，再确保 cleanOnExitPath 临时目录存在并调用 FileCache::onStartup 回收缓存；目录确保失败返回错误中断启动，缓存回收失败只记警告不中断启动（`core/crates/runtime/application/src/core/application/OperitApplication.rs:335`）。
cleanOnExitFiles 已删除，其启动清理职责由 cleanOnExitPath 确保持久化容量受管临时目录存在与 FileCache::onStartup 在启动时按预算回收缓存承接（新旧对照：旧 cleanOnExitFiles 启动时清空 clean_on_exit，新机制保留缓存至启动再回收）（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1125`）。
onCreate 依次初始化 WorkManager、AIMessageManager、JSON 序列化器、应用语言与 Android 权限偏好（`core/crates/runtime/application/src/core/application/OperitApplication.rs:355`）。
onCreate 打开 AppDatabase、迁移主题外观并预加载数据库（`core/crates/runtime/application/src/core/application/OperitApplication.rs:358`）。
onCreate 调用 toolHandler.registerDefaultTools 注册默认工具（`core/crates/runtime/application/src/core/application/OperitApplication.rs:381`）。
onCreate 初始化内置插件并经 bindApplicationChatHookBridges 绑定 ToolPkg 聊天钩子桥（`core/crates/runtime/application/src/core/application/OperitApplication.rs:391`）。
onCreate 向 ToolPkg 派发 TOOLPKG_EVENT_APPLICATION_ON_CREATE 应用创建事件（`core/crates/runtime/application/src/core/application/OperitApplication.rs:405`）。
onCreate 启动 Host 运行时事件支持，其注册句柄随 ApplicationSubscriptions 保存（`core/crates/runtime/application/src/core/application/OperitApplication.rs:418`）。
onCreate 启动 ExtensionRuntimeService 并调度插件加载（`core/crates/runtime/application/src/core/application/OperitApplication.rs:430`）。
onCreate 启动 ModelCatalogService 的持续保鲜；启动序列成功后 startup OnceCell 置入订阅，initialized() 才返回 true（`core/crates/runtime/application/src/core/application/OperitApplication.rs:434`、`core/crates/runtime/application/src/core/application/OperitApplication.rs:318`）。
configureOpenMpEnvironment 与 ensureWorkManagerInitialized 在本 seed 内是空实现（`core/crates/runtime/application/src/core/application/OperitApplication.rs:462`）。
initializeJsonSerializer、initializeAppLanguage 与 initAndroidPermissionPreferences 在本 seed 内是空实现（`core/crates/runtime/application/src/core/application/OperitApplication.rs:474`）。
preloadDatabase 在本 seed 内是空实现（`core/crates/runtime/application/src/core/application/OperitApplication.rs:482`）。
runtimeFileSystem 在缺少 RuntimeStorageHost 时返回错误（`core/crates/runtime/application/src/core/application/OperitApplication.rs:297`）。
ingestRuntimeEvent 把一个归一化 Host 事件交给 RuntimeEventIngressService 派发给已注册的 ToolPkg Host 事件钩子（`core/crates/runtime/application/src/core/application/OperitApplication.rs:452`）。

### CORE_VERSION 与节点兼容检查

CORE_VERSION 是编译进 runtime crate 的 Cargo 包版本，定义为 env!("CARGO_PKG_VERSION")（`core/crates/runtime/application/src/lib.rs:11`）。
CORE_VERSION 的文档注释写明其用途是供 CoreNode 兼容检查使用（`core/crates/runtime/application/src/lib.rs:10`）。
coreVersion 返回编译进 runtime crate 的 CORE_VERSION（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1048`）。
兼容检查的实现不在本页 seed 内，检查逻辑在节点运行时侧，见 [[core-node-runtime|节点——节点运行时]]。
application crate 的 lib.rs 声明 R、core、data、plugins、services、ui 六个顶层模块（`core/crates/runtime/application/src/lib.rs:4`）。
lib.rs 把 AIMessageManager 与 EnhancedAIService 重导出到 crate 根（`core/crates/runtime/application/src/lib.rs:12`）。
R.rs 只有一行，定义空 struct R（`core/crates/runtime/application/src/R.rs:1`）。

### 插件加载：dispatchPluginLoading

initMcpPlugins 直接调用 dispatchPluginLoading（`core/crates/runtime/application/src/core/application/OperitApplication.rs:486`）。
dispatchPluginLoading 先初始化内置插件偏好，再认领初始包注册表加载，已被认领时直接返回 Ok（`core/crates/runtime/application/src/core/application/OperitApplication.rs:502`）。
dispatchPluginLoading 在缺少 hostRuntimeTaskSchedulerHost 时把 readiness 标记为失败并返回错误（`core/crates/runtime/application/src/core/application/OperitApplication.rs:514`）。
插件启动任务以 operit-plugin-startup 为名提交给 Host 运行时任务调度器（`core/crates/runtime/application/src/core/application/OperitApplication.rs:560`）。
插件启动任务先调 reloadRegistry 重载包注册表，失败时标记 readiness 失败并记错误日志（`core/crates/runtime/application/src/core/application/OperitApplication.rs:525`）。
插件启动任务用 MCPStarter::startAllDeployedPluginsWithTimeout 启动已部署插件，超时秒数取自 ApiPreferences::getMcpStartupTimeoutSeconds（`core/crates/runtime/application/src/core/application/OperitApplication.rs:547`）。
pluginLoadingProgressFlow 返回包与插件加载进度流（`core/crates/runtime/application/src/core/application/OperitApplication.rs:571`）。
skipPluginLoading 隐藏加载遮罩但不停止加载会话（`core/crates/runtime/application/src/core/application/OperitApplication.rs:577`）。
packageManager 返回工具处理器拥有的共享包管理器（`core/crates/runtime/application/src/core/application/OperitApplication.rs:787`）。
active_package_names 返回本应用运行时中启用的包名（`core/crates/runtime/application/src/core/application/OperitApplication.rs:825`）。
mcpRepository 用本运行时 Host 与工具支持创建 MCPRepository（`core/crates/runtime/application/src/core/application/OperitApplication.rs:594`）。
skillRepository 用本运行时 Host 与工具支持创建 SkillRepository（`core/crates/runtime/application/src/core/application/OperitApplication.rs:676`）。
包工具与 MCP 工具的执行与管理见 [[core-tool-packages-mcp|工具包与 MCP 运行时]]。

### 聊天发送：AIMessageManager::sendMessage

AIMessageManager::initialize 初始化运行时的 ChatManagerState（聊天操作注册表与最近活跃聊天键，按 handler 分运行时保存）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:245`）。
无 chatId 的发送使用默认聊天键 __DEFAULT_CHAT__（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:39`）。
sendMessage 把本次发送登记进 ChatOperationRegistry 并分配递增的操作 id；无 chatId 时聊天键取默认值（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:355`）。
ChatOperationRegistry::register 用 checked_add 递增操作 id，溢出时 expect 报错（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:135`）。
ChatOperationRegistry 的 get_mut 与 remove 只在 operationId 匹配时操作，避免旧清理删掉新发送（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:150`）。
sendMessage 在 promptHistoryOverride 给定时直接用它，否则从聊天记录经 getMemoryFromMessages 生成记忆（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:390`）。
sendMessage 把历史中的图片与媒体链接上限均取 i32::MAX，不再按 ApiPreferences 的每用户回合数截断（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:403`）。
sendMessage 先问 ToolPkgMessageProcessingBridge 是否有匹配的消息处理插件（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:409`）。
插件匹配时 sendMessage 直接返回插件执行流并结束本次操作，不调用 Provider（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:433`）。
sendMessage 的流式开关取自 ApiPreferences 的 disableStreamOutput，缺省为 false 即开启流式（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:438`）。
预发送钩子等待期间操作被取消时，sendMessage 返回 RequestCancelled（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:491`）。
resume 为 true 时 sendMessage 调用 EnhancedAIService::resume，否则调用 sendMessageWithConfiguration（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:495`）。
Provider 返回流后先登记到操作记录，未登记成功时关闭流并返回 RequestCancelled（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:521`）。
响应清理以 ai-message-manager-response-cleanup 为名提交给 Host 任务调度器，收完流后结束操作（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:529`）。
清理任务提交失败时取消本次操作并返回 RequestFailed（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:539`）。
test_model_connection 使用 providerRuntimeContext 测试一个模型连接（`core/crates/runtime/application/src/core/application/OperitApplication.rs:893`）。

### 用户消息内容：buildUserMessageContent

buildUserMessageContent 先经 InputProcessor::process_user_input 处理用户输入（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:256`）。
buildUserMessageContent 在 proxySenderName 非空且正文不含 proxy_sender 标记时追加 proxy_sender 标签（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:283`）。
buildUserMessageContent 在 workspacePath 非空且正文不含 workspace_attachment 标记时追加 workspace_attachment 标签（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:302`）。
buildUserMessageContent 经 buildReplyTag 为回复消息生成 reply 标签（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:290`）。
buildReplyTag 把回复内容截断到 100 字符并加省略号（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:787`）。
buildUserMessageContent 过滤掉空白部分后用空格连接成最终内容（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:330`）。
buildRecordedUserMessageContent 只序列化原始用户输入，不选参与者、不调模型、不改写已提交文本（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:338`）。

### 附件标记：buildAttachmentTag

buildAttachmentTag 对同步附件用 nodeId 拼 `VfsPath::nodePath` 地址，经 `localFilePath` 解析本机副本路径（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:836`）。
非本节点附件直接返回普通 attachment 标签，不读文件 Host（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:841`）。
直接图片附件失败时记错误日志并回退为普通附件，不中止整次发送（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:864`）。
直接音频附件经 buildDirectMediaAttachmentTag 生成媒体链接（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:877`）。
直接视频附件经 buildDirectMediaAttachmentTag 生成媒体链接（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:885`）。
直接图片附件注册要求 VFS，读不到字节或文件为空时报错；经 fileResource 与 FileSource::readBytes 读取（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:921`）。
图片池返回 imageId 为 error 时直接图片附件注册失败（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:930`）。
附件属性含 id、filename、type，nodeId 非空时加 node_id（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:998`）。
工具路径以 /app/、/operitapp/、/mnt/、/virtual/ 开头时附件属性加 path，fileSize 大于 0 时加 size（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1010`）。

### 历史投影与摘要

getMemoryFromMessages 从最后一条 summary 消息起取相关消息，无 summary 时取全部消息（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:710`）。
getMemoryFromMessages 把 sender 为 summary 的消息转为 SUMMARY 回合（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:752`）。
labelUserMessages 开启时，getMemoryFromMessages 给用户消息加 [From user] 前缀（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:747`）。
isolateParticipants 开启时，getMemoryFromMessages 按持久化参与者 id 区分己方与他人消息，他人发言转为 [From role: 名字] 的用户回合（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:725`）。
isolateParticipants 开启时，AI 消息缺持久化作者或缺展示身份时 getMemoryFromMessages 返回错误（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:723`）。
applyConfigurationIdentity 给 sender 为 ai 的消息写入 host.chat.identity（配置档案名与头像 URI），其余 sender 移除该键（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:229`）。
applyConfigurationIdentity 在 extensionOwner 键下写入 participantId（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:240`）。
assistantPromptTurnsFromParts 把消息的规范 parts 原样装入单个 ASSISTANT 回合，不再转成文本协议（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:782`）。
ToolCall 部分保留在同一 ASSISTANT 回合的 parts 中，不再拆为 TOOL_CALL 回合（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:782`）。
ToolResult 部分保留在同一 ASSISTANT 回合的 parts 中，不再拆为 TOOL_RESULT 回合（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:782`）。
shouldGenerateSummary 要求开启摘要、maxTokens 大于 0 且当前 token 占比达到 tokenUsageThreshold（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:704`）。
summarizeMemory 的待汇总集只取上一次 summary 之后的用户与 AI 消息（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:563`）。
待汇总消息为空时 summarizeMemory 返回 Ok(None)（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:600`）。
summarizeMemory 把摘要正文与对话回顾拆为 `summary-body` 与 `summary-review` 两个 part，autoContinue 为 true 时在回顾 part 后追加中文继续句（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:635`）。
摘要消息的输入/输出 token 取自生成摘要返回的 usage（input/output/cached_input）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:646`）。
summarizeMemory 返回 sender 为 summary 的 ChatMessage（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:642`）。
对话回顾条目上限为 100 条，其中头部保留 30 条（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:42`）。
appendConversationReview 把对话回顾上限控制在 100 条：超限时保留前 30 条与后 70 条，中间省略并注明条数（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1146`）。
cleanSummarySourceMessage 对 AI 消息经 condenseAssistantMessageForReview 取回顾文本（空结果返回空串），对其他消息去掉 memory 标签块与媒体链接（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1182`）。
condenseAssistantMessageForReview 丢弃 Thinking 部分（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1218`）。
condenseAssistantMessageForReview 超过 25 段时只保留前 12 段与后 10 段并注明省略段数（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1218`）。
calculateStableContextWindow 委托 calculateStableContextWindowWithBreakdown 估算窗口，该方法经 getMemoryFromMessages 生成记忆后调用 estimateRequestWindowFromMemoryWithBreakdown（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:658`）。

### 取消

cancelCurrentOperation 取消最近活跃聊天的操作（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1060`）。
cancelOperation 把空 chatId 当作默认聊天键（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1069`）。
cancelOperationForId 先从注册表取走操作，无操作时直接返回 Ok（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1074`）。
取消时立即调用 cancellationToken.cancel()（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1086`）。
取消时关闭 operation.responseStream（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1100`）。
取消最后调用 enhancedAiService.cancelConversation 并返回其结果（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1102`）。
cancelAllOperations 快照当前全部操作并逐个按 id 取消（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1127`）。
cancelAllOperations 把各聊天的取消错误用分号连接后返回（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1123`）。

### 同步入口

syncClock 返回同步回执与 stateSummary 摘要，摘要把同步操作摘要与插件存储探针合并摘要而成，流式检查点时另附 streamingCheckpoint 为 true（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1208`）。
syncClock 还返回待处理操作数与 id、待传 blob 与错误列表，并经 chatMessageSync.advertise 附带可复用的聊天消息基线哈希 chatMessageBases（无可复用基线时不附带）（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1211`）。
syncClockDigest 经 syncProbe 返回与 syncClock 相同的合并摘要（同步操作摘要加插件存储探针）（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1312`）。
syncOperationsSince 从 clock JSON 读取 includeProgress 标志、经 chatMessageSync.peerBases 取对端聊天消息基线并校验 receipt，聊天域操作导出时经 chatMessageSync.export 在有匹配基线时把未变或纯追加的 part 压成 delta（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1386`）。
syncApplyOperations 先经 RuntimeFileSyncStore 把文件类操作水合为原始操作，聊天域操作再经 chatMessageSync.restore 还原 part delta，失败的记入 errors 与 failedOperationIds（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1422`）。
syncApplyOperations 把操作接收进 journal 后应用待处理操作（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1445`）。
syncApplyOperations 应用后先经 chatMessageSync.committed 更新聊天消息基线记录，再发布已应用变更（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1475`）。
syncApplyImmediateBindingOperation 对单个路由传输的 Binding 操作直接应用，不移动持久同步时钟（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1489`）。
dispatchSynchronizedChatChanges 对有活跃本地流的聊天跳过刷新（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1544`）。
dispatchSynchronizedChatChanges 对无活跃本地流的聊天调用 refreshChatMessagesFromPersistence 刷新（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1573`）。
dispatchSynchronizedChatChanges 在缺少任务调度 Host 时返回错误（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1552`）。
syncBlobExists 检查本地 blob 是否存在而不读内容，保留各文件的独立失败（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1588`）。
syncReadBlobChunk 读取一个有界同步 blob 分块供传给另一 CoreNode（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1610`）。
runtimeSyncOperationStore 用 RUNTIME_SYNC_DIR_PATH 创建本应用实例拥有的持久同步操作存储（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1691`）。
runtimeBindingStore 创建本应用实例拥有的 Binding 存储（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1703`）。
runtimeNetworkControlStore 创建本应用实例拥有的同步 Space 授权与控制存储（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1712`）。
runtimeFileSyncStore 创建本应用实例拥有的内容寻址运行时文件存储（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1736`）。
pluginSqliteHost 要求已注册的运行时 SQLite Host，用于插件存储同步（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1748`）。
applyNonPreferenceSyncOperation 处理 RUNTIME_FILE_SYNC_DOMAIN 下 file 实体的 upsert 与 delete 操作，并把 USAGE_SYNC_DOMAIN 操作交给 applySyncedUsageReset 应用用量重置（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1765`）。
applyNonPreferenceSyncOperation 对其他域、实体或操作返回 unsupported sync operation 错误（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1783`）。
synchronizationDataset 按域解析数据集：聊天走 synchronizedChatId，插件存储走 PluginStorage::syncDatasetPath，网络控制走 spaceId，其余用 (entityType, entityId)（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1790`）。
synchronizedChatId 只在 CHAT_SYNC_DOMAIN 下返回聊天 id；message 实体按冒号切分出聊天 id（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1801`）。

### 扩展、市场与主题预览

getExtensionCatalogSnapshot 返回一份归一化本地扩展目录快照（`core/crates/runtime/application/src/core/application/OperitApplication.rs:689`）。
getExtensionScopes 按 kind 分 package 与 skill 等类别处理（`core/crates/runtime/application/src/core/application/ExtensionCatalogSupport.rs:525`）。
getExtensionScopes 对 package、skill、mcp、a2a 之外的 kind 返回 Unknown extension kind 错误（`core/crates/runtime/application/src/core/application/ExtensionCatalogSupport.rs:541`）。
extensionCatalogRevisionFlow 观测本地操作与设备空间同步带来的扩展目录变更（`core/crates/runtime/application/src/core/application/OperitApplication.rs:682`）。
checkExtensionCatalogUpdates 把已安装市场条目与最新发布版本对照检查（`core/crates/runtime/application/src/core/application/OperitApplication.rs:699`）。
deleteExtensionCatalogDiagnostic 在重新设计的卡片确认后删除一条包管理器诊断（`core/crates/runtime/application/src/core/application/OperitApplication.rs:708`）。
inputMenuToggleBridge 创建由本应用工具包运行时支撑的输入菜单桥（`core/crates/runtime/application/src/core/application/OperitApplication.rs:766`）。
chatComposerSlotBridge 创建由 Host 组合的聊天输入框槽位桥（`core/crates/runtime/application/src/core/application/OperitApplication.rs:772`）。
themeConfigManager 在缺少 RuntimeStorageHost 时返回错误（`core/crates/runtime/application/src/core/application/OperitApplication.rs:779`）。
importA2AConfig 把可移植 A2A 连接定义导入扩展与包注册表（`core/crates/runtime/application/src/core/application/OperitApplication.rs:600`）。
getA2AConfig 读取已保存的连接清单供编辑或导出（`core/crates/runtime/application/src/core/application/OperitApplication.rs:612`）。
discoverA2AAgent 在用户保存连接前获取并校验 Agent Card（`core/crates/runtime/application/src/core/application/OperitApplication.rs:622`）。
setA2AEnabled 通过规范的归属记录启用或禁用已安装的 A2A 包（`core/crates/runtime/application/src/core/application/OperitApplication.rs:636`）。
deleteA2A 删除 A2A 安装并移除其包工具（`core/crates/runtime/application/src/core/application/OperitApplication.rs:648`）。
invokeA2A 执行已安装包的工具所用的同一批 A2A 操作（`core/crates/runtime/application/src/core/application/OperitApplication.rs:660`）。
getInstalledMarketVersions 返回仍已安装插件的市场条目与版本标记（`core/crates/runtime/application/src/core/application/OperitApplication.rs:806`）。
installMarketEntry 安装市场条目并把成功安装的版本持久化进 Core（`core/crates/runtime/application/src/core/application/OperitApplication.rs:814`）。
installMarketArtifact 拒绝含 / 或 \ 或不是纯文件名的文件名（`core/crates/runtime/application/src/core/application/MarketInstallSupport.rs:191`）。
installMarketArtifact 要求 SHA-256 为 64 位十六进制字符，输入先统一转小写再校验（`core/crates/runtime/application/src/core/application/MarketInstallSupport.rs:197`）。
installMarketArtifact 先调用 prepareMarketArtifactDownload 准备下载目标（`core/crates/runtime/application/src/core/application/MarketInstallSupport.rs:202`）。
installMarketArtifact 下载产物文件后以归一化 SHA-256 登记产物文件（`core/crates/runtime/application/src/core/application/MarketInstallSupport.rs:207`）。
checkApplicationUpdate 使用 ApplicationUpdateManager 与 systemOperationHost 检查应用更新（`core/crates/runtime/application/src/core/application/OperitApplication.rs:969`）。
applicationUpdateProgressFlow 观测 Host 下载进度而不暴露 URL 或原生文件路径（`core/crates/runtime/application/src/core/application/OperitApplication.rs:978`）。
downloadApplicationUpdate 下载选定版本并返回不透明原生回执（`core/crates/runtime/application/src/core/application/OperitApplication.rs:988`）。
installApplicationUpdate 在 Core 内解析回执并经本地 Host 准备安装（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1037`）。
ThemePreviewAsset 是只交给预览界面的内存资产，不是库记录，预览 API 从不写入它（`core/crates/runtime/application/src/core/application/OperitApplication.rs:84`）。
ThemePreviewAsset 的 bytes 经 serde_bytes 以 MessagePack 二进制穿越 CoreLink 边界（`core/crates/runtime/application/src/core/application/OperitApplication.rs:86`）。
ThemePreviewReceipt 携带校验回执、theme_id、version、theme_json 与 assets，不带选择或持久化结果（`core/crates/runtime/application/src/core/application/OperitApplication.rs:94`）。
previewThemeArchive 只把 preview.png 与 assets/ 下的文件收进预览资产（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1637`）。
previewToolPkgTheme 要求模板由该 ToolPkg 声明，否则返回 Theme template is not declared by this ToolPkg 错误（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1670`）。
validateThemeArchive 在归档中按 theme_id 查找模板，找不到时返回 Selected theme template is not declared by this ToolPkg 错误（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1686`）。
单元测试 preview_asset_bytes_use_messagepack_binary 校验主题预览资产可转为 CoreValue 映射（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1848`）。
该测试断言 bytes 字段转为 CoreValue::Bytes（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1857`）。

### 日志与目录

logEntries 与 logText 分别返回内存中的应用日志条目与日志文件文本（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1054`）。
packageLogText 返回包管理器日志文件文本（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1066`）。
logFilePath 与 packageLogFilePath 返回两个日志文件路径（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1072`）。
operitRootPath 返回用户可见的 Operit 根目录路径并确保目录存在（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1084`）。
exportsPath 返回导出用户产物的目录路径并确保目录存在（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1092`）。
cleanOnExitPath 返回持久化、容量受管的临时文件目录路径并确保目录存在（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1125`）。
messageTimingNow 记录当前毫秒时间戳（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:205`）。
logMessageTiming 按“阶段 耗时=Nms”记录阶段耗时（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:218`）。

## 关键符号

- OperitApplication — 进程级运行时初始化与面向 Host 的应用操作入口（`core/crates/runtime/application/src/core/application/OperitApplication.rs:110`）。
- newWithContext(HostManager) — 安装 Host 默认值并组装服务的主入口（`core/crates/runtime/application/src/core/application/OperitApplication.rs:145`）。
- onCreate() — 启动入口：初始化存储、工具、插件与运行时事件（`core/crates/runtime/application/src/core/application/OperitApplication.rs:311`）。
- CORE_VERSION — 编译进 runtime crate 的 Cargo 包版本（`core/crates/runtime/application/src/lib.rs:11`）。
- coreVersion() — 返回 CORE_VERSION（`core/crates/runtime/application/src/core/application/OperitApplication.rs:1048`）。
- AIMessageManager — 聊天消息发送、摘要与取消的无状态入口（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:45`）。
- ChatOperationRegistry — 按聊天键登记进行中的发送操作（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:121`）。
- ActiveChatOperation — 同一次发送的取消句柄与响应流（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:113`）。
- SendMessageRequest — 发送请求结构（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:72`）。
- ToolRuntimeDependencies — 工具运行时依赖（含 JS 执行提供方）（`core/crates/runtime/application/src/core/application/OperitApplication.rs:116`）。
- ToolPkgBridgeRuntime — ToolPkg 桥运行时（`core/crates/runtime/application/src/core/application/OperitApplication.rs:118`）。
- ProviderRuntimeContext — Provider 运行时上下文（`core/crates/runtime/application/src/core/application/OperitApplication.rs:119`）。
- dispatchPluginLoading — 插件初始加载（`core/crates/runtime/application/src/core/application/OperitApplication.rs:468`）。
- ThemePreviewAsset — 主题预览的内存资产（`core/crates/runtime/application/src/core/application/OperitApplication.rs:84`）。
- ThemePreviewReceipt — 主题预览阶段回执（`core/crates/runtime/application/src/core/application/OperitApplication.rs:97`）。

## 调用链

应用启动链：
1. newWithContext 安装 Host 默认值并创建 ToolRuntimeSupportService、AIToolHandler、ToolPkgBridgeRuntime、ProviderRuntimeSupportService（`core/crates/runtime/application/src/core/application/OperitApplication.rs:224`）。
2. newWithContext 把工具运行时服务绑定到工具处理器与 Provider 运行时上下文，且只绑定一次（`core/crates/runtime/application/src/core/application/OperitApplication.rs:228`）。
3. onCreate 先记录 appStartupTimeMs，再经 startup OnceCell 单次完成已暂存的节点身份替换（`NodeIdentityReplacement::complete`）并初始化 CoreNodeIdentityStore（`core/crates/runtime/application/src/core/application/OperitApplication.rs:308`、`core/crates/runtime/application/src/core/application/OperitApplication.rs:324`）。
4. onCreate 在 runtimeStorageHost 存在时准备偏好布局（失败只记日志），确保 cleanOnExitPath 临时目录存在（失败返回错误中断启动）并调用 FileCache::onStartup 回收缓存（失败只记警告），打开数据库并注册默认工具（`core/crates/runtime/application/src/core/application/OperitApplication.rs:385`）。
5. onCreate 初始化内置插件并派发 TOOLPKG_EVENT_APPLICATION_ON_CREATE 事件（`core/crates/runtime/application/src/core/application/OperitApplication.rs:404`）。
6. onCreate 启动 Host 运行时事件支持、ExtensionRuntimeService 并调度插件加载（`core/crates/runtime/application/src/core/application/OperitApplication.rs:428`）。
7. dispatchPluginLoading 认领初始加载并以 operit-plugin-startup 为名提交异步任务（`core/crates/runtime/application/src/core/application/OperitApplication.rs:560`）。
8. 异步任务加载可用包并启动已部署的 MCP 插件（`core/crates/runtime/application/src/core/application/OperitApplication.rs:531`）。
9. onCreate 启动 ModelCatalogService 的持续保鲜，启动成功后 initialized() 才返回 true（`core/crates/runtime/application/src/core/application/OperitApplication.rs:434`）。

聊天发送链：
1. AIMessageManager::sendMessage 把本次发送登记进 ChatOperationRegistry 并分配递增的操作 id（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:337`）。
2. sendMessage 从聊天记录经 getMemoryFromMessages 生成记忆，或直接使用 promptHistoryOverride（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:359`）。
3. sendMessage 把历史中的图片与媒体链接上限均取 i32::MAX，不再按 ApiPreferences 的每用户回合数截断（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:403`）。
4. sendMessage 先问 ToolPkgMessageProcessingBridge 是否有匹配的消息处理插件，匹配时直接返回插件执行流（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:435`）。
5. sendMessage 按 resume 标志调用 EnhancedAIService::resume 或 sendMessageWithConfiguration（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:467`）。
6. Provider 返回流后先登记到操作记录，未登记成功时关闭流并返回 RequestCancelled（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:521`）。
7. 响应清理以 ai-message-manager-response-cleanup 为名提交给 Host 任务调度器，收完流后结束操作（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:529`）。

## 来源

- `core/crates/runtime/README.md`
- `core/crates/runtime/application/src/lib.rs`
- `core/crates/runtime/application/src/core/application/OperitApplication.rs`
- `core/crates/runtime/application/src/core/chat/AIMessageManager.rs`
- `core/crates/runtime/application/src/R.rs`
