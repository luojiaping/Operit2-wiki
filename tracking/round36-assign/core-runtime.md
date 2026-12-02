# core-runtime（batch-03）

事实总数：194，初测坏项：0，盲区 A 80 / B 3 / C 18（C 不动），纯中文无反引号 2。

## 初测坏项（机械核验 ±5 窗口未命中）

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #14 core/crates/runtime/application/src/core/application/OperitApplication.rs:136 -> mapped 117 :: OperitApplication 还持有 applicationUpdate、extensionChanges 与 hostRuntimeEventRegistration。 | terms: ['OperitApplication', 'applicationUpdate', 'extensionChanges', 'hostRuntimeEventRegistration']
- #20 core/crates/runtime/application/src/core/application/OperitApplication.rs:161 -> mapped 145 :: 日志文件已被另一应用持有时只记警告，本实例共享首个身份的日志；安装出错时 expect 直接 panic。 | terms: ['expect', 'panic']
- #22 core/crates/runtime/application/src/core/application/OperitApplication.rs:191 -> mapped 175 :: HostManager 携带 httpHost 与 webSocketHost 时，newWithContext 把两者注册为默认值。 | terms: ['HostManager', 'httpHost', 'newWithContext', 'webSocketHost']
- #23 core/crates/runtime/application/src/core/application/OperitApplication.rs:198 -> mapped 181 :: HostManager 携带 serviceDiscoveryHost 与 httpServerHost 时，newWithContext 把两者注册为默认值。 | terms: ['HostManager', 'httpServerHost', 'newWithContext', 'serviceDiscoveryHost']
- #24 core/crates/runtime/application/src/core/application/OperitApplication.rs:207 -> mapped 190 :: HostManager 携带 tcpHost、serialPortHost 与 hostRuntimeTaskSchedulerHost 时，newWithContext 把三者注册为默认值。 | terms: ['HostManager', 'hostRuntimeTaskSchedulerHost', 'newWithContext', 'serialPortHost', 'tcpHost']
- #26 core/crates/runtime/application/src/core/application/OperitApplication.rs:228 -> mapped 213 :: 开启 javascript 特性时，工具运行时依赖使用 HostJsExecutionProvider 作为 JS 执行提供方。 | terms: ['HostJsExecutionProvider', 'javascript']
- #27 core/crates/runtime/application/src/core/application/OperitApplication.rs:224 -> mapped 209 :: newWithContext 创建 ToolRuntimeSupportService 作为运行时工具支持。 | terms: ['ToolRuntimeSupportService', 'newWithContext']
- #28 core/crates/runtime/application/src/core/application/OperitApplication.rs:230 -> mapped 215 :: newWithContext 创建 AIToolHandler、ToolPkgBridgeRuntime 与 ProviderRuntimeSupportService，分别作为工具处理器、ToolPkg 桥运行时与 Provider 运行 | terms: ['AIToolHandler', 'Provider', 'ProviderRuntimeSupportService', 'ToolPkg', 'ToolPkgBridgeRuntime', 'newWithContext']
- #30 core/crates/runtime/application/src/core/application/OperitApplication.rs:256 -> mapped 241 :: newWithContext 用带运行时依赖的 ChatRuntimeHolder 替换初始 holder，并把其主聊天记录管理器绑定给工具运行时支持，同样只绑定一次。 | terms: ['ChatRuntimeHolder', 'holder', 'newWithContext']
- #31 core/crates/runtime/application/src/core/application/OperitApplication.rs:286 -> mapped 271 :: sharedCoreCommandRuntime 共享同一批服务供命令使用，不创建第二个运行时或生命周期。 | terms: ['sharedCoreCommandRuntime']
- #32 core/crates/runtime/application/src/core/application/OperitApplication.rs:299 -> mapped 284 :: sharedCoreCommandRuntime 返回的副本不持有 extensionChanges 与 hostRuntimeEventRegistration，原始应用仍是唯一的生命周期与订阅持有者。 | terms: ['extensionChanges', 'hostRuntimeEventRegistration', 'sharedCoreCommandRuntime']
- #33 core/crates/runtime/application/src/core/application/OperitApplication.rs:307 -> mapped 292 :: cleanOnExitFiles 清理 /operitapp/data/temp/clean_on_exit 下的文件。 | terms: ['cleanOnExitFiles', 'clean_on_exit', 'data', 'operitapp', 'temp']
- #34 core/crates/runtime/application/src/core/application/OperitApplication.rs:319 -> mapped 304 :: runtimeFileSystem 在缺少 RuntimeStorageHost 时返回错误。 | terms: ['RuntimeStorageHost', 'runtimeFileSystem']
- #35 core/crates/runtime/application/src/core/application/OperitApplication.rs:331 -> mapped 316 :: onCreate 首先记录 appStartupTimeMs 并把 HostManager 存入进程级静态变量。 | terms: ['HostManager', 'appStartupTimeMs', 'onCreate']
- #36 core/crates/runtime/application/src/core/application/OperitApplication.rs:335 -> mapped 319 :: runtimeStorageHost 存在时，onCreate 调用 PreferenceSpaceMerge::prepareLayout 准备偏好布局，失败时只记错误日志不中断启动。 | terms: ['PreferenceSpaceMerge', 'onCreate', 'prepareLayout', 'runtimeStorageHost']
- #38 core/crates/runtime/application/src/core/application/OperitApplication.rs:355 -> mapped 339 :: onCreate 依次初始化 WorkManager、AIMessageManager、JSON 序列化器、应用语言与 Android 权限偏好。 | terms: ['AIMessageManager', 'Android', 'JSON', 'WorkManager', 'onCreate']
- #40 core/crates/runtime/application/src/core/application/OperitApplication.rs:383 -> mapped 365 :: onCreate 调用 toolHandler.registerDefaultTools 注册默认工具。 | terms: ['onCreate', 'toolHandler.registerDefaultTools']
- #42 core/crates/runtime/application/src/core/application/OperitApplication.rs:408 -> mapped 389 :: onCreate 向 ToolPkg 派发 TOOLPKG_EVENT_APPLICATION_ON_CREATE 应用创建事件。 | terms: ['TOOLPKG_EVENT_APPLICATION_ON_CREATE', 'ToolPkg', 'onCreate']
- #44 core/crates/runtime/application/src/core/application/OperitApplication.rs:433 -> mapped 414 :: onCreate 启动 ExtensionRuntimeService 并调度插件加载。 | terms: ['ExtensionRuntimeService', 'onCreate']
- #45 core/crates/runtime/application/src/core/application/OperitApplication.rs:437 -> mapped 418 :: onCreate 启动 ModelCatalogService 的持续保鲜并把 initialized 置为 true。 | terms: ['ModelCatalogService', 'initialized', 'onCreate', 'true']
- #46 core/crates/runtime/application/src/core/application/OperitApplication.rs:456 -> mapped 437 :: ingestRuntimeEvent 把一个归一化 Host 事件交给 RuntimeEventIngressService 派发给已注册的 ToolPkg Host 事件钩子。 | terms: ['Host', 'RuntimeEventIngressService', 'ToolPkg', 'ingestRuntimeEvent']
- #47 core/crates/runtime/application/src/core/application/OperitApplication.rs:466 -> mapped 447 :: configureOpenMpEnvironment 与 ensureWorkManagerInitialized 在本 seed 内是空实现。 | terms: ['configureOpenMpEnvironment', 'ensureWorkManagerInitialized', 'seed']
- #48 core/crates/runtime/application/src/core/application/OperitApplication.rs:478 -> mapped 459 :: initializeJsonSerializer、initializeAppLanguage 与 initAndroidPermissionPreferences 在本 seed 内是空实现。 | terms: ['initAndroidPermissionPreferences', 'initializeAppLanguage', 'initializeJsonSerializer', 'seed']
- #49 core/crates/runtime/application/src/core/application/OperitApplication.rs:486 -> mapped 467 :: preloadDatabase 在本 seed 内是空实现。 | terms: ['preloadDatabase', 'seed']
- #50 core/crates/runtime/application/src/core/application/OperitApplication.rs:491 -> mapped 472 :: initMcpPlugins 直接调用 dispatchPluginLoading。 | terms: ['dispatchPluginLoading', 'initMcpPlugins']
- #52 core/crates/runtime/application/src/core/application/OperitApplication.rs:511 -> mapped 492 :: dispatchPluginLoading 在缺少 hostRuntimeTaskSchedulerHost 时把 readiness 标记为失败并返回错误。 | terms: ['dispatchPluginLoading', 'hostRuntimeTaskSchedulerHost', 'readiness']
- #53 core/crates/runtime/application/src/core/application/OperitApplication.rs:522 -> mapped 503 :: 插件启动任务先调 reloadRegistry 重载包注册表，失败时标记 readiness 失败并记错误日志。 | terms: ['readiness', 'reloadRegistry']
- #54 core/crates/runtime/application/src/core/application/OperitApplication.rs:544 -> mapped 525 :: 插件启动任务用 MCPStarter::startAllDeployedPluginsWithTimeout 启动已部署插件，超时秒数取自 ApiPreferences::getMcpStartupTimeoutSeconds。 | terms: ['ApiPreferences', 'MCPStarter', 'getMcpStartupTimeoutSeconds', 'startAllDeployedPluginsWithTimeout']
- #56 core/crates/runtime/application/src/core/application/OperitApplication.rs:568 -> mapped 549 :: pluginLoadingProgressFlow 返回包与插件加载进度流。 | terms: ['pluginLoadingProgressFlow']
- #57 core/crates/runtime/application/src/core/application/OperitApplication.rs:574 -> mapped 555 :: skipPluginLoading 隐藏加载遮罩但不停止加载会话。 | terms: ['skipPluginLoading']
- #58 core/crates/runtime/application/src/core/application/OperitApplication.rs:580 -> mapped 561 :: aiToolHandler 返回本运行时拥有的工具处理器。 | terms: ['aiToolHandler']
- #59 core/crates/runtime/application/src/core/application/OperitApplication.rs:591 -> mapped 572 :: mcpRepository 用本运行时 Host 与工具支持创建 MCPRepository。 | terms: ['Host', 'MCPRepository', 'mcpRepository']
- #60 core/crates/runtime/application/src/core/application/OperitApplication.rs:644 -> mapped 625 :: skillRepository 用本运行时 Host 与工具支持创建 SkillRepository。 | terms: ['Host', 'SkillRepository', 'skillRepository']
- #61 core/crates/runtime/application/src/core/application/OperitApplication.rs:657 -> mapped 638 :: getExtensionCatalogSnapshot 返回一份归一化本地扩展目录快照。 | terms: ['getExtensionCatalogSnapshot']
- #64 core/crates/runtime/application/src/core/application/OperitApplication.rs:729 -> mapped 710 :: themeConfigManager 在缺少 RuntimeStorageHost 时返回错误。 | terms: ['RuntimeStorageHost', 'themeConfigManager']
- #65 core/crates/runtime/application/src/core/application/OperitApplication.rs:737 -> mapped 718 :: packageManager 返回工具处理器拥有的共享包管理器。 | terms: ['packageManager']
- #70 core/crates/runtime/application/src/core/application/OperitApplication.rs:773 -> mapped 754 :: active_package_names 返回本应用运行时中启用的包名。 | terms: ['active_package_names']
- #72 core/crates/runtime/application/src/core/application/OperitApplication.rs:919 -> mapped 900 :: checkApplicationUpdate 使用 ApplicationUpdateManager 与 systemOperationHost 检查应用更新。 | terms: ['ApplicationUpdateManager', 'checkApplicationUpdate', 'systemOperationHost']
- #73 core/crates/runtime/application/src/core/application/OperitApplication.rs:928 -> mapped 909 :: applicationUpdateProgressFlow 观测 Host 下载进度而不暴露 URL 或原生文件路径。 | terms: ['Host', 'applicationUpdateProgressFlow']
- #74 core/crates/runtime/application/src/core/application/OperitApplication.rs:938 -> mapped 919 :: downloadApplicationUpdate 下载选定版本并返回不透明原生回执。 | terms: ['downloadApplicationUpdate']
- #75 core/crates/runtime/application/src/core/application/OperitApplication.rs:987 -> mapped 968 :: installApplicationUpdate 在 Core 内解析回执并经本地 Host 准备安装。 | terms: ['Core', 'Host', 'installApplicationUpdate']
- #76 core/crates/runtime/application/src/core/application/OperitApplication.rs:998 -> mapped 979 :: coreVersion 返回编译进 runtime crate 的 CORE_VERSION。 | terms: ['CORE_VERSION', 'coreVersion', 'crate', 'runtime']
- #77 core/crates/runtime/application/src/core/application/OperitApplication.rs:1004 -> mapped 985 :: logEntries 与 logText 分别返回内存中的应用日志条目与日志文件文本。 | terms: ['logEntries', 'logText']
- #78 core/crates/runtime/application/src/core/application/OperitApplication.rs:1016 -> mapped 997 :: packageLogText 返回包管理器日志文件文本。 | terms: ['packageLogText']
- #79 core/crates/runtime/application/src/core/application/OperitApplication.rs:1022 -> mapped 1003 :: logFilePath 与 packageLogFilePath 返回两个日志文件路径。 | terms: ['logFilePath', 'packageLogFilePath']
- #81 core/crates/runtime/application/src/core/application/OperitApplication.rs:1042 -> mapped 1023 :: exportsPath 返回导出用户产物的目录路径并确保目录存在。 | terms: ['exportsPath']
- #82 core/crates/runtime/application/src/core/application/OperitApplication.rs:1050 -> mapped 1031 :: cleanOnExitPath 返回退出时清理维护所用文件的目录路径并确保目录存在。 | terms: ['cleanOnExitPath']
- #85 core/crates/runtime/application/src/core/application/OperitApplication.rs:1126 -> mapped 1096 :: syncClock 返回同步回执与 stateSummary 摘要。 | terms: ['stateSummary', 'syncClock']
- #86 core/crates/runtime/application/src/core/application/OperitApplication.rs:1127 -> mapped 1097 :: syncClock 还返回待处理操作数与 id、待传 blob 与错误列表。 | terms: ['blob', 'syncClock']
- #87 core/crates/runtime/application/src/core/application/OperitApplication.rs:1171 -> mapped 1141 :: syncClockDigest 返回同步摘要。 | terms: ['syncClockDigest']
- #88 core/crates/runtime/application/src/core/application/OperitApplication.rs:1180 -> mapped 1150 :: syncOperationsSince 从 clock JSON 读取 includeProgress 标志并校验 receipt。 | terms: ['JSON', 'clock', 'includeProgress', 'receipt', 'syncOperationsSince']
- #89 core/crates/runtime/application/src/core/application/OperitApplication.rs:1220 -> mapped 1190 :: syncApplyOperations 先经 RuntimeFileSyncStore 把文件类操作水合为原始操作，失败的记入 errors 与 failedOperationIds。 | terms: ['RuntimeFileSyncStore', 'errors', 'failedOperationIds', 'syncApplyOperations']
- #90 core/crates/runtime/application/src/core/application/OperitApplication.rs:1228 -> mapped 1198 :: syncApplyOperations 把操作接收进 journal 后应用待处理操作。 | terms: ['journal', 'syncApplyOperations']
- #92 core/crates/runtime/application/src/core/application/OperitApplication.rs:1272 -> mapped 1242 :: syncApplyImmediateBindingOperation 对单个路由传输的 Binding 操作直接应用，不移动持久同步时钟。 | terms: ['Binding', 'syncApplyImmediateBindingOperation']
- #94 core/crates/runtime/application/src/core/application/OperitApplication.rs:1302 -> mapped 1288 :: dispatchSynchronizedChatChanges 对无活跃本地流的聊天调用 refreshChatMessagesFromPersistence 刷新。 | terms: ['dispatchSynchronizedChatChanges', 'refreshChatMessagesFromPersistence']
- #95 core/crates/runtime/application/src/core/application/OperitApplication.rs:1289 -> mapped 1275 :: dispatchSynchronizedChatChanges 在缺少任务调度 Host 时返回错误。 | terms: ['Host', 'dispatchSynchronizedChatChanges']
- #96 core/crates/runtime/application/src/core/application/OperitApplication.rs:1313 -> mapped 1299 :: syncBlobExists 检查本地 blob 是否存在而不读内容，保留各文件的独立失败。 | terms: ['blob', 'syncBlobExists']
- #97 core/crates/runtime/application/src/core/application/OperitApplication.rs:1322 -> mapped 1308 :: syncReadBlobChunk 读取一个有界同步 blob 分块供传给另一 CoreNode。 | terms: ['CoreNode', 'blob', 'syncReadBlobChunk']
- #104 core/crates/runtime/application/src/core/application/OperitApplication.rs:1400 -> mapped 1386 :: runtimeSyncOperationStore 用 RUNTIME_SYNC_DIR_PATH 创建本应用实例拥有的持久同步操作存储。 | terms: ['RUNTIME_SYNC_DIR_PATH', 'runtimeSyncOperationStore']
- #105 core/crates/runtime/application/src/core/application/OperitApplication.rs:1412 -> mapped 1398 :: runtimeBindingStore 创建本应用实例拥有的 Binding 存储。 | terms: ['Binding', 'runtimeBindingStore']
- #106 core/crates/runtime/application/src/core/application/OperitApplication.rs:1421 -> mapped 1407 :: runtimeNetworkControlStore 创建本应用实例拥有的同步 Space 授权与控制存储。 | terms: ['Space', 'runtimeNetworkControlStore']
- #107 core/crates/runtime/application/src/core/application/OperitApplication.rs:1444 -> mapped 1430 :: runtimeFileSyncStore 创建本应用实例拥有的内容寻址运行时文件存储。 | terms: ['runtimeFileSyncStore']
- #108 core/crates/runtime/application/src/core/application/OperitApplication.rs:1456 -> mapped 1442 :: pluginSqliteHost 要求已注册的运行时 SQLite Host，用于插件存储同步。 | terms: ['Host', 'SQLite', 'pluginSqliteHost']
- #109 core/crates/runtime/application/src/core/application/OperitApplication.rs:1473 -> mapped 1459 :: applyNonPreferenceSyncOperation 只处理 RUNTIME_FILE_SYNC_DOMAIN 下 file 实体的 upsert 与 delete 操作。 | terms: ['RUNTIME_FILE_SYNC_DOMAIN', 'applyNonPreferenceSyncOperation', 'delete', 'file', 'upsert']
- #111 core/crates/runtime/application/src/core/application/OperitApplication.rs:1518 -> mapped 1484 :: synchronizationDataset 按域解析数据集：聊天走 synchronizedChatId，插件存储走 PluginStorage::syncDatasetPath，网络控制走 spaceId，其余用 (entityType | terms: ['PluginStorage', 'entityId', 'entityType', 'spaceId', 'syncDatasetPath', 'synchronizationDataset', 'synchronizedChatId']
- #112 core/crates/runtime/application/src/core/application/OperitApplication.rs:1529 -> mapped 1495 :: synchronizedChatId 只在 CHAT_SYNC_DOMAIN 下返回聊天 id；message 实体按冒号切分出聊天 id。 | terms: ['CHAT_SYNC_DOMAIN', 'message', 'synchronizedChatId']
- #114 core/crates/runtime/application/src/core/application/OperitApplication.rs:1582 -> mapped 1542 :: 单元测试 preview_asset_bytes_use_messagepack_binary 校验主题预览资产可转为 CoreValue 映射。 | terms: ['CoreValue', 'preview_asset_bytes_use_messagepack_binary']
- #115 core/crates/runtime/application/src/core/application/OperitApplication.rs:1591 -> mapped 1551 :: 该测试断言 bytes 字段转为 CoreValue::Bytes。 | terms: ['Bytes', 'CoreValue', 'bytes']
- #116 core/crates/runtime/application/src/core/application/OperitApplication.rs:597 -> mapped 578 :: importA2AConfig 把可移植 A2A 连接定义导入扩展与包注册表。 | terms: ['importA2AConfig']
- #117 core/crates/runtime/application/src/core/application/OperitApplication.rs:605 -> mapped 586 :: getA2AConfig 读取已保存的连接清单供编辑或导出。 | terms: ['getA2AConfig']
- #118 core/crates/runtime/application/src/core/application/OperitApplication.rs:612 -> mapped 593 :: discoverA2AAgent 在用户保存连接前获取并校验 Agent Card。 | terms: ['Agent', 'Card', 'discoverA2AAgent']
- #119 core/crates/runtime/application/src/core/application/OperitApplication.rs:620 -> mapped 601 :: setA2AEnabled 通过规范的归属记录启用或禁用已安装的 A2A 包。 | terms: ['setA2AEnabled']
- #120 core/crates/runtime/application/src/core/application/OperitApplication.rs:628 -> mapped 609 :: deleteA2A 删除 A2A 安装并移除其包工具。 | terms: ['deleteA2A']
- #121 core/crates/runtime/application/src/core/application/OperitApplication.rs:636 -> mapped 617 :: invokeA2A 执行已安装包的工具所用的同一批 A2A 操作。 | terms: ['invokeA2A']
- #122 core/crates/runtime/application/src/core/application/OperitApplication.rs:650 -> mapped 631 :: extensionCatalogRevisionFlow 观测本地操作与设备空间同步带来的扩展目录变更。 | terms: ['extensionCatalogRevisionFlow']
- #123 core/crates/runtime/application/src/core/application/OperitApplication.rs:665 -> mapped 646 :: checkExtensionCatalogUpdates 把已安装市场条目与最新发布版本对照检查。 | terms: ['checkExtensionCatalogUpdates']
- #124 core/crates/runtime/application/src/core/application/OperitApplication.rs:673 -> mapped 654 :: deleteExtensionCatalogDiagnostic 在重新设计的卡片确认后删除一条包管理器诊断。 | terms: ['deleteExtensionCatalogDiagnostic']
- #125 core/crates/runtime/application/src/core/application/OperitApplication.rs:716 -> mapped 697 :: inputMenuToggleBridge 创建由本应用工具包运行时支撑的输入菜单桥。 | terms: ['inputMenuToggleBridge']
- #126 core/crates/runtime/application/src/core/application/OperitApplication.rs:722 -> mapped 703 :: chatComposerSlotBridge 创建由 Host 组合的聊天输入框槽位桥。 | terms: ['Host', 'chatComposerSlotBridge']
- #127 core/crates/runtime/application/src/core/application/OperitApplication.rs:756 -> mapped 737 :: getInstalledMarketVersions 返回仍已安装插件的市场条目与版本标记。 | terms: ['getInstalledMarketVersions']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）
- #83 core/crates/runtime/application/src/core/application/OperitApplication.rs:1064 -> mapped None :: hostManager() 静态方法返回启动后全局注册的 HostManager，未初始化时 panic。 | terms: ['HostManager', 'hostManager', 'panic']
- #113 core/crates/runtime/application/src/core/application/OperitApplication.rs:1544 -> mapped None :: OperitApplication 的 Default 实现直接调用 new()。 | terms: ['Default', 'OperitApplication']
- #194 core/crates/runtime/application/src/core/application/OperitApplication.rs:193 -> mapped None :: newWithContext 无条件把 GitHub 登录 token 源注册为默认值。 | terms: ['GitHub', 'newWithContext', 'token']

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #37 core/crates/runtime/application/src/core/application/OperitApplication.rs:343 :: onCreate 先配置 OpenMP 环境再清理退出时删除文件，清理失败时返回错误中断启动。
- #39 core/crates/runtime/application/src/core/application/OperitApplication.rs:366 :: onCreate 打开 AppDatabase、迁移主题外观并预加载数据库。
- #51 core/crates/runtime/application/src/core/application/OperitApplication.rs:499 :: dispatchPluginLoading 先认领初始包注册表加载，已被认领时直接返回 Ok。
- #66 core/crates/runtime/application/src/core/application/MarketInstallSupport.rs:189 :: installMarketArtifact 拒绝含 / 或 \ 或不是纯文件名的文件名。
- #67 core/crates/runtime/application/src/core/application/MarketInstallSupport.rs:195 :: installMarketArtifact 要求 SHA-256 为 64 位十六进制字符，输入先统一转小写再校验。
- #69 core/crates/runtime/application/src/core/application/MarketInstallSupport.rs:205 :: installMarketArtifact 下载产物文件后以归一化 SHA-256 登记产物文件。
- #84 core/crates/runtime/application/src/core/application/OperitApplication.rs:1514 :: setHostManager 把 HostManager 存入 HOST_MANAGER 静态变量。
- #91 core/crates/runtime/application/src/core/application/OperitApplication.rs:1249 :: syncApplyOperations 最后发布已应用变更。
- #93 core/crates/runtime/application/src/core/application/OperitApplication.rs:1301 :: dispatchSynchronizedChatChanges 对有活跃本地流的聊天跳过刷新。
- #98 core/crates/runtime/application/src/core/application/OperitApplication.rs:76 :: ThemePreviewAsset 是只交给预览界面的内存资产，不是库记录，预览 API 从不写入它。
- #139 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:316 :: buildUserMessageContent 过滤掉空白部分后用空格连接成最终内容。
- #141 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:354 :: sendMessage 把本次发送登记进 ChatOperationRegistry 并分配递增的操作 id；无 chatId 时聊天键取默认值。
- #145 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:393 :: sendMessage 把历史中的图片与媒体链接上限均取 i32::MAX，不再按 ApiPreferences 的每用户回合数截断。
- #147 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:423 :: 插件匹配时 sendMessage 直接返回插件执行流并结束本次操作，不调用 Provider。
- #154 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:588 :: summarizeMemory 只汇总上一次 summary 之后的用户与 AI 消息。
- #169 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:885 :: buildAttachmentTag 对有 VFS 定位的同步附件先在本地解析物理路径并核对存在性与大小。
- #185 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1228 :: cancelAllOperations 把各聊天的取消错误用分号连接后返回。
- #191 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:204 :: logMessageTiming 按“阶段 耗时=Nms”记录阶段耗时。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #132 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:40 :: 对话回顾条目上限为 100 条，其中头部保留 30 条。
- #171 core/crates/runtime/application/src/core/chat/AIMessageManager.rs:915 :: 直接图片附件失败时记错误日志并回退为普通附件，不中止整次发送。
