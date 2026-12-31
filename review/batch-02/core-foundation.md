---
title: 基础层——共享契约与数据模型
module: core
platforms: [android, ohos, windows, linux, macos, ios, web, esp32]
sources: [core/crates/foundation/README.md, core/crates/foundation/host-contract/README.md, core/crates/foundation/host-contract/src/lib.rs, core/crates/foundation/host-contract/src/UiAutomation.rs, core/crates/foundation/host-contract/src/FileSystemResource.rs, core/crates/foundation/host-api/src/lib.rs, core/crates/foundation/host-api/src/HostManager.rs, core/crates/foundation/model/src/ChatMessage.rs, core/crates/foundation/model/src/ModelCatalog.rs, core/crates/foundation/link/src/lib.rs, core/crates/foundation/link/src/protocol.rs]
date: 2026-11-11
---

# 基础层——共享契约与数据模型

## 概述

Foundation crates 为其他核心领域提供共享契约与数据类型。(`core/crates/foundation/README.md:3`)

本页覆盖 host-contract、host-api、model、link 四个 crate，不含 util；model 部分只覆盖聊天消息与模型目录。

相关概念见 [[arch-corenode|CoreNode]] 与 [[arch-routing|路由与转发]]，本页只写基础层，不展开。

## AI 速览

- `HostManager` — 聚合全部宿主能力的上下文 (`core/crates/foundation/host-api/src/HostManager.rs:153`)
- `HostEnvironmentDescriptor` — 平台宿主的环境描述符 (`core/crates/foundation/host-contract/src/lib.rs:129`)
- `HostPlatform` — 九个平台变体 (`core/crates/foundation/host-contract/src/lib.rs:509`)
- `HostPrivilege` — 六个特权变体 (`core/crates/foundation/host-contract/src/lib.rs:522`)
- `HostIsolation` — 四个隔离变体 (`core/crates/foundation/host-contract/src/lib.rs:532`)
- `HostCapability` — 能力 id、范围与操作 (`core/crates/foundation/host-contract/src/lib.rs:558`)
- `HostOnboardingRequirement` — 入门前置要求 (`core/crates/foundation/host-contract/src/lib.rs:566`)
- `HostResult` — 宿主边界错误的 Result 别名 (`core/crates/foundation/host-contract/src/lib.rs:78`)
- `HostErrorKind` — 四种宿主边界错误种类 (`core/crates/foundation/host-contract/src/lib.rs:999`)
- `ChatMessage` — 聊天消息 (`core/crates/foundation/model/src/ChatMessage.rs:17`)
- `ModelCatalog` — 内置 provider 定义 (`core/crates/foundation/model/src/ModelCatalog.rs:17`)
- `CoreValue` — Link 值模型，十个变体 (`core/crates/foundation/link/src/protocol.rs:9`)
- `CoreMethodProtocol` — 方法调用、订阅、推送三态 (`core/crates/foundation/link/src/protocol.rs:779`)
- `CoreCallRequest` — Link 调用请求 (`core/crates/foundation/link/src/protocol.rs:815`)
- `CoreCallResponse` — Link 调用响应 (`core/crates/foundation/link/src/protocol.rs:845`)
- `CoreLinkRequest` — 三种操作族的 Link 请求 (`core/crates/foundation/link/src/protocol.rs:995`)
- `CoreLinkResponse` — 按操作族保留关联的 Link 响应 (`core/crates/foundation/link/src/protocol.rs:1022`)
- `CoreEventStream` — 事件接收端与可选关闭回调 (`core/crates/foundation/link/src/protocol.rs:566`)
- `CoreEventKind` — 四个事件变体 (`core/crates/foundation/link/src/protocol.rs:1118`)
- `CoreLinkError` — Link 错误载体 (`core/crates/foundation/link/src/protocol.rs:1126`)
- `RoutedCoreRequest` — 跨设备空间路由的请求载体 (`core/crates/foundation/link/src/protocol.rs:1075`)
- `LinkDeviceInfo` — 设备信息 (`core/crates/foundation/link/src/protocol.rs:853`)
- `FileSystemHost` — 文件系统能力 (`core/crates/foundation/host-contract/src/lib.rs:3936`)
- `TerminalHost` — 终端能力 (`core/crates/foundation/host-contract/src/lib.rs:2027`)
- `RuntimeStorageHost` — 虚拟运行时存储 (`core/crates/foundation/host-contract/src/lib.rs:2237`)
- `SystemOperationHost` — 系统操作 (`core/crates/foundation/host-contract/src/lib.rs:3848`)
- `UiAutomationHost` — 无障碍快照与输入操作 (`core/crates/foundation/host-contract/src/UiAutomation.rs:140`)
- `LINK_VERSION` — 取自包版本 (`core/crates/foundation/link/src/lib.rs:21`)

## 核心机制

**定位与分工。**

Foundation crates 为其他核心领域提供共享契约与数据类型。 (`core/crates/foundation/README.md:3`)
Foundation 层不得承担应用归属、运行时构建、节点路由、代理运行时与访问服务器五类职责。 (`core/crates/foundation/README.md:5`)
host-contract crate 定义平台宿主能力契约。 (`core/crates/foundation/host-contract/README.md:3`)
host-api crate 重导出 host-contract 的全部契约，保留 HostManager 聚合，并新增 anr 诊断模块与 profile 模块。 (`core/crates/foundation/host-api/src/lib.rs:5`)
model crate 覆盖聊天、记忆、提示词、语音转录与合成、节点数据结构。 (`core/crates/foundation/README.md:10`)
util crate 是跨平台基础工具。 (`core/crates/foundation/README.md:11`)
link crate 承载节点间互联的协议层。 (`core/crates/foundation/README.md:12`)
contracts 列为目标布局中未来新增的跨领域 trait 载体，当前基线目录下没有该 crate。 (`core/crates/foundation/README.md:16`)

**错误模型。**

HostResult<T> 是 Result<T, HostError> 的类型别名。 (`core/crates/foundation/host-contract/src/lib.rs:75`)
HostErrorKind 有 General、NotFound、Timeout、PermissionDenied 四个变体。 (`core/crates/foundation/host-contract/src/lib.rs:996`)
HostError::new 创建 General 种类的宿主边界错误。 (`core/crates/foundation/host-contract/src/lib.rs:1008`)
HostError::timeout 创建 Timeout 种类的宿主边界错误。 (`core/crates/foundation/host-contract/src/lib.rs:1016`)
std::io::Error 转 HostError 时 NotFound 映射为 NotFound、PermissionDenied 映射为 PermissionDenied、其余映射为 General。 (`core/crates/foundation/host-contract/src/lib.rs:1035`)

**能力模型与入职要求。**

hostCapabilities 对未在 defaultHostCapabilities 中定义的 id 直接 panic，错误消息是 host capability is not defined。 (`core/crates/foundation/host-contract/src/lib.rs:809`)
windowsOnboardingRequirements 返回包含 windows.admin 的前置要求。 (`core/crates/foundation/host-contract/src/lib.rs:823`)
androidOnboardingRequirements 返回包含 android.fileManagement 的前置要求。 (`core/crates/foundation/host-contract/src/lib.rs:837`)
android.shizuku 的 isRequired 为 false，动作为 OpenSystemSettings，可通过 Root 或无线调试激活，也可选择外部 Shizuku 或 Sui。 (`core/crates/foundation/host-contract/src/lib.rs:949`)
android.root 的 isRequired 为 false。 (`core/crates/foundation/host-contract/src/lib.rs:959`)
android.accessibility 的 isRequired 为 false，动作为 HostManaged，需安装内置 UI 自动化配套包并在系统无障碍设置中启用。 (`core/crates/foundation/host-contract/src/lib.rs:939`)
ohosOnboardingRequirements 返回包含 ohos.location 的前置要求。 (`core/crates/foundation/host-contract/src/lib.rs:969`)
单测验证 OpenHarmony 入门前置要求的 id 集合是 ohos.location 与 ohos.bluetooth。 (`core/crates/foundation/host-contract/src/lib.rs:4124`)

**HostManager：宿主聚合与全局默认。**

全局默认 HTTP 服务器宿主存在 OnceLock 静态变量 DEFAULT_HTTP_SERVER_HOST 中。 (`core/crates/foundation/host-api/src/HostManager.rs:16`)
setDefaultHttpServerHost 用 let _ = OnceLock::set(...) 丢弃注册结果，重复注册静默失败、第一次注册胜出。 (`core/crates/foundation/host-api/src/HostManager.rs:18`)
defaultHttpServerHost 未注册时返回 HostResult 错误，提示宿主未注册 HTTP 服务器提供方。 (`core/crates/foundation/host-api/src/HostManager.rs:20`)
defaultTcpHost 未注册时返回 HostResult 错误，提示宿主未注册 TCP 提供方。 (`core/crates/foundation/host-api/src/HostManager.rs:30`)
defaultSerialPortHost 未注册时返回 HostResult 错误，提示宿主未注册串口提供方。 (`core/crates/foundation/host-api/src/HostManager.rs:56`)
defaultServiceDiscoveryHost 未注册时返回 HostResult 错误，提示宿主未注册服务发现。 (`core/crates/foundation/host-api/src/HostManager.rs:74`)
defaultHttpHost 未注册时直接 panic，要求先配置 HTTP 宿主。 (`core/crates/foundation/host-api/src/HostManager.rs:97`)
defaultWebSocketHost 未注册时直接 panic，要求先配置 WebSocket 宿主。 (`core/crates/foundation/host-api/src/HostManager.rs:112`)
defaultHostJavaScriptRuntimeHost 未注册时直接 panic，要求先配置 JavaScript 运行时宿主。 (`core/crates/foundation/host-api/src/HostManager.rs:127`)
defaultHostRuntimeTaskSchedulerHost 未注册时直接 panic，要求先配置运行时任务调度宿主。 (`core/crates/foundation/host-api/src/HostManager.rs:142`)
CoreCommandExecutor 是宿主以 argv 风格调用核心操作的命令回调类型。 (`core/crates/foundation/host-api/src/HostManager.rs:80`)
HostManager 的 36 个宿主能力字段均为 Option<Arc<dyn 对应 Host trait>> 类型。 (`core/crates/foundation/host-api/src/HostManager.rs:153`)
HostManager 另有 hostEnvironment（HostEnvironmentDescriptor，非 Option）与 coreCommandExecutor（Option<CoreCommandExecutor>，非 Host trait）两个字段。 (`core/crates/foundation/host-api/src/HostManager.rs:187`)
HostManager::new() 创建不带任何宿主集成的上下文。 (`core/crates/foundation/host-api/src/HostManager.rs:196`)
hostEnvironment 默认取 HostEnvironmentDescriptor::android()。 (`core/crates/foundation/host-api/src/HostManager.rs:252`)
withFileSystemHost 从所给 FileSystemHost 取 environmentDescriptor 作为 hostEnvironment。 (`core/crates/foundation/host-api/src/HostManager.rs:255`)
withFileSystemWebVisitSystemOperationAndManagedRuntimeHosts 创建桌面与移动宿主用的标准完整运行时上下文。 (`core/crates/foundation/host-api/src/HostManager.rs:415`)
withBrowserAutomationHostFactory 要求先配置 FileSystemHost，否则 panic。 (`core/crates/foundation/host-api/src/HostManager.rs:629`)
HostManager 的第二个 impl 块只提供 withFloatingWindowHost，注册浮窗宿主。 (`core/crates/foundation/host-api/src/HostManager.rs:707`)
HostManager 的 withServiceDiscoveryHost 等链式方法逐个安装宿主能力。 (`core/crates/foundation/host-api/src/HostManager.rs:205`)
withUiAutomationHost 安装平台无障碍与输入提供方。 (`core/crates/foundation/host-api/src/HostManager.rs:193`)
HostManager 的 vfs() 用 RuntimeStorageHost 与 FileSystemHost 构建 VisualFileSystem，缺失任一宿主时返回错误。 (`core/crates/foundation/host-api/src/HostManager.rs:198`)

**聊天消息。**

ChatMessage 的字段包括 sender、parts、timestamp、roleName、pluginExtensions。 (`core/crates/foundation/model/src/ChatMessage.rs:17`)
provider、modelName、inputTokens、outputTokens、cachedInputTokens 是消息的提供方与 token 计数字段。 (`core/crates/foundation/model/src/ChatMessage.rs:26`)
sentAt、outputDurationMs、waitDurationMs、completedAt 是发送/耗时/完成时间字段。 (`core/crates/foundation/model/src/ChatMessage.rs:31`)
ChatMessage 另有 timestamp: i64 时间戳字段。 (`core/crates/foundation/model/src/ChatMessage.rs:20`)
completedExecutionGeneration 字段带 #[serde(skip)]，不参与序列化。 (`core/crates/foundation/model/src/ChatMessage.rs:34`)
isVariantPreview 字段带 #[serde(skip)]，不参与序列化。 (`core/crates/foundation/model/src/ChatMessage.rs:38`)
contentStream 是 Option<CoreStream<MarkdownStreamEvent>>。 (`core/crates/foundation/model/src/ChatMessage.rs:40`)
displayText 返回聊天记录中直接渲染的文本。 (`core/crates/foundation/model/src/ChatMessage.rs:71`)
assistantProtocolMarkup 在文本模型协议边界序列化助手部分。 (`core/crates/foundation/model/src/ChatMessage.rs:76`)
new 创建带一个标准 Markdown 部分的空消息。 (`core/crates/foundation/model/src/ChatMessage.rs:81`)
new_with_parts 用 ChatMessageTimestampAllocator::next() 取时间戳。 (`core/crates/foundation/model/src/ChatMessage.rs:115`)
new_with_timestamp 先用 ChatMessageTimestampAllocator::observe 记录时间戳。 (`core/crates/foundation/model/src/ChatMessage.rs:120`)
variantCount 的默认值为 1。 (`core/crates/foundation/model/src/ChatMessage.rs:129`)
displayMode 的默认值为 ChatMessageDisplayMode::NORMAL。 (`core/crates/foundation/model/src/ChatMessage.rs:140`)

**模型目录。**

ModelCatalog 是单元结构体，提供内置 provider 定义。 (`core/crates/foundation/model/src/ModelCatalog.rs:17`)
provider 按 providerTypeId 大小写不敏感查找，找不到报错 catalog provider not found。 (`core/crates/foundation/model/src/ModelCatalog.rs:92`)
fixedModels 返回该 provider 的内置补充模型元数据（按 providerTypeId 大小写不敏感过滤固定模型行），无固定行的 provider 返回空。 (`core/crates/foundation/model/src/ModelCatalog.rs:102`)
providers 解析内置的 MODEL_CATALOG_PROVIDER_ROWS 返回 Provider 条目。 (`core/crates/foundation/model/src/ModelCatalog.rs:110`)
MODEL_CATALOG_PROVIDER_ROWS 是内置的 provider 目录行表。 (`core/crates/foundation/model/src/ModelCatalog.rs:23`)
Provider 目录行按竖线切分为 12 列（含 ru 俄语名列），列数不等于 12 时报错。 (`core/crates/foundation/model/src/ModelCatalog.rs:128`)
fixedModelRows 只解析一次内置固定模型行，解析失败即构建缺陷。 (`core/crates/foundation/model/src/ModelCatalog.rs:162`)
parseModelRow 把模型目录行按竖线切分为 15 段，段数不等于 15 时报错。 (`core/crates/foundation/model/src/ModelCatalog.rs:208`)
parseCatalogBuiltinTools 只为部分 provider 解析内置联网搜索能力。 (`core/crates/foundation/model/src/ModelCatalog.rs:255`)
OPENAI_RESPONSES、OPENAI_RESPONSES_GENERIC、DEEPSEEK、OPENAI_CODEX 的内置联网搜索用 OpenAiWebSearch 格式，可与外部工具混用。 (`core/crates/foundation/model/src/ModelCatalog.rs:264`)
handlerId 固定为 http_json。 (`core/crates/foundation/model/src/ModelCatalog.rs:328`)
list_models 操作的 requiresApiKey 在操作串冒号切分后的索引 17（第 18 段），balance 操作的在索引 5（第 6 段）。 (`core/crates/foundation/model/src/ModelCatalog.rs:341`)
除固定模型外，其他模型由运行时下载的 models.dev 目录描述。 (`core/crates/foundation/model/src/ModelCatalog.rs:16`)
OPENAI_CODEX 的内置补充模型元数据含 gpt-5.5、gpt-5.5-fast、gpt-5.4、gpt-5.4-fast、gpt-6-astra、gpt-6-astra-fast。 (`core/crates/foundation/model/src/ModelCatalog.rs:501`)

**Link 协议：值模型、增量与事件流。**

link 从 route_runtime 导出 CoreRouteRuntime、coreRouteRuntime、installCoreRouteRuntime、nextCoreRouteRequestId、coreForceLocal、withCoreForceLocal、coreRouteWatchSnapshot、clearCoreRouteRuntime。 (`core/crates/foundation/link/src/lib.rs:40`)
CoreValue 有 Null、Bool、Signed、Unsigned、Float、String、Bytes、Snapshot、List、Map 十个变体。 (`core/crates/foundation/link/src/protocol.rs:9`)
emptyMap 返回空结构化参数映射。 (`core/crates/foundation/link/src/protocol.rs:67`)
incrementalEvent 在首次更新时返回 Snapshot 事件。 (`core/crates/foundation/link/src/protocol.rs:72`)
增量事件经 selectWatchEvent 比较大小：增量更小时返回 Delta，否则返回 Changed。 (`core/crates/foundation/link/src/protocol.rs:125`)
applyIncrementalDelta 克隆后应用增量。 (`core/crates/foundation/link/src/protocol.rs:102`)
intoIncrementalDelta 出错时丢弃已消费的基础值。 (`core/crates/foundation/link/src/protocol.rs:109`)
增量标记常量 CORE_DELTA_MARKER 的值是 $coreDelta。 (`core/crates/foundation/link/src/protocol.rs:115`)
consumeValueSize 按预算扣减估算编码大小（旧 coreValueSize 已删除、由其承接）：Null 计 1、Bool 计 2、数值计 9，字符串与字节按长度加 1，Snapshot 按字节长度计，List 与 Map 计 2 加子项（Map 另加键长），预算不足即提前返回 false。 (`core/crates/foundation/link/src/protocol.rs:357`)
toCoreValue 把可序列化 Rust 值转为 Link 值模型。 (`core/crates/foundation/link/src/protocol.rs:550`)
fromCoreValue 把 Link 值转为有类型的 Rust 值。 (`core/crates/foundation/link/src/protocol.rs:558`)
CoreEventStream 包装一个事件接收端与可选关闭回调。 (`core/crates/foundation/link/src/protocol.rs:566`)
fromMappedReceiver 在消费方轮询时映射类型化源，不分配转发 worker。 (`core/crates/foundation/link/src/protocol.rs:647`)
channel 创建进程内 Link 源的发送端与流。 (`core/crates/foundation/link/src/protocol.rs:655`)
boundedChannel 创建有界传输流，停滞的消费方不得耗尽 Edge 内存。 (`core/crates/foundation/link/src/protocol.rs:669`)
withOnClose 注册流被丢弃时运行的回调。 (`core/crates/foundation/link/src/protocol.rs:682`)
CoreRequestId 是 String 的包装类型。 (`core/crates/foundation/link/src/protocol.rs:742`)

**Link 协议：方法协议、请求、路由与错误。**

CORE_STREAM_TARGET 的值是 $core.stream.open，标识进程内嵌式流池的固定协议地址。 (`core/crates/foundation/link/src/protocol.rs:752`)
CoreMethodMode 有 Call、Watch、Push 三个变体。 (`core/crates/foundation/link/src/protocol.rs:761`)
CorePayloadKind 只有一个变体 Value。 (`core/crates/foundation/link/src/protocol.rs:768`)
CoreWatchInitial 有 None、Snapshot 两个变体。 (`core/crates/foundation/link/src/protocol.rs:773`)
CoreMethodProtocol 的字段是 mode、payload、initial。 (`core/crates/foundation/link/src/protocol.rs:779`)
callValue 描述结构化值请求/响应方法调用。 (`core/crates/foundation/link/src/protocol.rs:787`)
watchValue 描述结构化值订阅，初始事件行为显式指定。 (`core/crates/foundation/link/src/protocol.rs:796`)
pushValue 描述客户端拥有的结构化值输入流。 (`core/crates/foundation/link/src/protocol.rs:805`)
CoreCallRequest 的字段是 requestId、target、methodName、args。 (`core/crates/foundation/link/src/protocol.rs:815`)
registryKey 返回 target::methodName 形式的派发注册键。 (`core/crates/foundation/link/src/protocol.rs:839`)
CoreCallResponse 的字段是 requestId 与 Result<CoreValue, CoreLinkError> 类型的 result。 (`core/crates/foundation/link/src/protocol.rs:845`)
LinkDeviceInfo 的字段是 platform、model、customName、pairingIncarnation；customName 是与宿主型号和账号名无关的显式设备标签，未设置时不序列化。 (`core/crates/foundation/link/src/protocol.rs:853`)
nativeCli 把 model 写成 {role}(cli)-{架构} 形式。 (`core/crates/foundation/link/src/protocol.rs:871`)
nativeCliOnHost 用宿主名替代架构，宿主名去控制字符、最多 64 字符。 (`core/crates/foundation/link/src/protocol.rs:881`)
单测验证 LinkDeviceInfo::nativeCliOnHost 在宿主名空白时回落到架构。 (`core/crates/foundation/link/src/protocol.rs:1261`)
isLegacyCliAutoModel 只认 role 为 client、server、session 且架构等于当前架构的旧自动标签。 (`core/crates/foundation/link/src/protocol.rs:900`)
native 取 platform 为当前操作系统、model 为当前架构，customName 与 pairingIncarnation 均为 None。 (`core/crates/foundation/link/src/protocol.rs:907`)
displayName 优先返回 customName 设备标签；未设置时把 platform 与 model 用 - 连接，空段过滤掉。 (`core/crates/foundation/link/src/protocol.rs:917`)
CORE_INCREMENTAL_VALUES_ARGUMENT 的值是 $coreIncremental，标记接受通用增量值更新的订阅请求。 (`core/crates/foundation/link/src/protocol.rs:946`)
CORE_INTERNAL_TARGET 的值是 $core.internal，标识注解包装器而非 Dart 代理发出的请求。 (`core/crates/foundation/link/src/protocol.rs:949`)
CoreWatchRequest 的字段是 requestId、target、propertyName、args。 (`core/crates/foundation/link/src/protocol.rs:952`)
CorePushRequest 的字段是 requestId、target、methodName、args，args 默认取 CoreValue::emptyMap。 (`core/crates/foundation/link/src/protocol.rs:960`)
withArgs 给反向流打开请求附加一次性非流参数。 (`core/crates/foundation/link/src/protocol.rs:985`)
CoreLinkRequest 只有 Call、Watch、Push 三种操作族，节点配对与会话控制用普通 Call 消息。 (`core/crates/foundation/link/src/protocol.rs:995`)
CoreLinkWatchRequest 有 Snapshot、Open、Close 三种生命周期消息。 (`core/crates/foundation/link/src/protocol.rs:1004`)
CoreLinkPushRequestMessage 有 Open、Item、Close 三种生命周期消息。 (`core/crates/foundation/link/src/protocol.rs:1013`)
CoreLinkResponse 按操作族保留关联，操作失败时也保留。 (`core/crates/foundation/link/src/protocol.rs:1022`)
CoreLinkWatchResponse 有 Snapshot、Opened、Event、Closed 四个变体。 (`core/crates/foundation/link/src/protocol.rs:1036`)
CoreLinkPushResponse 有 Opened、ItemAccepted、Closed 三个变体。 (`core/crates/foundation/link/src/protocol.rs:1045`)
CorePushItem 的字段是 pushId、sequence、args。 (`core/crates/foundation/link/src/protocol.rs:1052`)
RoutedCoreRequestKind 有 Target、SpaceRoute、SpaceBinding、BindingWatch { generation } 四个变体，默认 Target。 (`core/crates/foundation/link/src/protocol.rs:1060`)
RoutedCoreRequest 的字段是 spaceId、originNodeId、targetNodeId、ttl、routeKind、payload。 (`core/crates/foundation/link/src/protocol.rs:1075`)
CoreEvent 的字段是 requestId、target、propertyName、kind、value。 (`core/crates/foundation/link/src/protocol.rs:1109`)
CoreEventKind 有 Snapshot、Changed、Delta、Completed 四个变体。 (`core/crates/foundation/link/src/protocol.rs:1118`)
CoreLinkError 的字段是 code、message、details、location、backtrace。 (`core/crates/foundation/link/src/protocol.rs:1126`)
methodNotFound 生成 METHOD_NOT_FOUND 错误。 (`core/crates/foundation/link/src/protocol.rs:1173`)
watchNotFound 生成 WATCH_NOT_FOUND 错误。 (`core/crates/foundation/link/src/protocol.rs:1178`)
isRoutePermissionDenied 在 code 为 ROUTE_PERMISSION_DENIED 时返回 true。 (`core/crates/foundation/link/src/protocol.rs:1197`)
internal 捕获调用方位置生成 INTERNAL_ERROR 错误。 (`core/crates/foundation/link/src/protocol.rs:1203`)

## 关键符号

**模块。**

声明 AtomicCounter、FileSystemResource、RuntimeStorageLayout、PluginStorage、HttpServer、PluginSdkIpc、Tcp、TerminalWorkingDirectory、TimeUtils、JavaScriptBootstrap、JavaScriptCodeCache、JavaScriptExecutionInterrupt、SerialPort、UiAutomation、ServiceDiscovery 等模块。 (`core/crates/foundation/host-contract/src/lib.rs:3`)
声明 ServiceDiscovery 模块。 (`core/crates/foundation/host-contract/src/lib.rs:4269`)

**环境描述符与能力类型。**

HostEnvironmentDescriptor 的字段包括 id、displayName、platform、privilege、isolation。 (`core/crates/foundation/host-contract/src/lib.rs:126`)
capabilities、structuredCapabilities、onboardingRequirements、workspaceRoots 也是环境描述符的字段。 (`core/crates/foundation/host-contract/src/lib.rs:138`)
Android 环境描述符声明 HostPlatform::Android、HostPrivilege::Normal 与 HostIsolation::OsAppSandbox。 (`core/crates/foundation/host-contract/src/lib.rs:146`)
ohos() 构造 OpenHarmony 环境描述符。 (`core/crates/foundation/host-contract/src/lib.rs:219`)
Windows 环境描述符声明 HostPlatform::Windows 与 HostIsolation::None。 (`core/crates/foundation/host-contract/src/lib.rs:298`)
linux() 构造 Linux 环境描述符。 (`core/crates/foundation/host-contract/src/lib.rs:369`)
Web 环境描述符声明 HostPlatform::Web 与 HostIsolation::OsAppSandbox。 (`core/crates/foundation/host-contract/src/lib.rs:407`)
esp32() 构造 ESP32 环境描述符。 (`core/crates/foundation/host-contract/src/lib.rs:475`)
esp32() 环境描述符的 capabilities 只有 device.gpio 一个值。 (`core/crates/foundation/host-contract/src/lib.rs:491`)
HostEnvironmentDescriptor 的 Default 实现返回 android() 的值。 (`core/crates/foundation/host-contract/src/lib.rs:499`)
HostPlatform 有 Android、Ohos、Windows、Linux、Macos、Ios、Web、Esp32、Other 九个变体。 (`core/crates/foundation/host-contract/src/lib.rs:507`)
HostPrivilege 有 Normal、AndroidShizuku、AndroidRoot、Administrator、Root、ServiceAccount 六个变体。 (`core/crates/foundation/host-contract/src/lib.rs:520`)
HostIsolation 有 None、OsAppSandbox、Container、VirtualMachine 四个变体。 (`core/crates/foundation/host-contract/src/lib.rs:529`)
CapabilityScope 有 FileSystem、System、Network、Runtime、Device、Media 六个变体。 (`core/crates/foundation/host-contract/src/lib.rs:538`)
CapabilityOperation 有 Read、Write、Execute、Connect 四个变体。 (`core/crates/foundation/host-contract/src/lib.rs:547`)
HostCapability 的字段包括 id、displayName、scope、operations（`Vec<CapabilityOperation>`）。 (`core/crates/foundation/host-contract/src/lib.rs:558`)
HostOnboardingRequirement 的字段包括 id、title、description、capabilityIds、isRequired、status、action。 (`core/crates/foundation/host-contract/src/lib.rs:563`)
HostRequirementStatus 有 Satisfied、Missing、Unavailable 三个变体。 (`core/crates/foundation/host-contract/src/lib.rs:573`)
HostRequirementAction 有 RuntimePermission、OpenSystemSettings、HostManaged、None 四个变体。 (`core/crates/foundation/host-contract/src/lib.rs:581`)
WorkspaceRootDescriptor 的字段包括 id、displayName、vfsRoot、physicalRoot。 (`core/crates/foundation/host-contract/src/lib.rs:589`)
defaultHostCapabilities 定义宿主能力 id 到 HostCapability 的映射。 (`core/crates/foundation/host-contract/src/lib.rs:596`)

**宿主能力 trait。**

WebVisitHost 声明 visitWeb，入参为 WebVisitRequest，返回 `HostOperationFuture<'_, WebVisitResult>`。 (`core/crates/foundation/host-contract/src/lib.rs:1163`)
BrowserAutomationHost 声明 executeBrowserTool，入参为 BrowserAutomationRequest，返回 `HostOperationFuture<'_, BrowserAutomationResponse>`。 (`core/crates/foundation/host-contract/src/lib.rs:1179`)
BrowserSessionHost 声明 listBrowserSessions 与 createBrowserSession。 (`core/crates/foundation/host-contract/src/lib.rs:1229`)
ComposeDslWebViewHost 声明 handleControllerCommand 与 openFilePicker，均返回 `HostOperationFuture<'_, Value>`；handleControllerCommand 入参为 Value。 (`core/crates/foundation/host-contract/src/lib.rs:1411`)
saveFile 把导出内容保存到宿主用户选定的目标，返回 `HostOperationFuture<'_, Value>`。 (`core/crates/foundation/host-contract/src/lib.rs:1417`)
ComposeDslFilePickerMode 有 Document、Photo、Image、Video、Media、Directory 六个变体。 (`core/crates/foundation/host-contract/src/lib.rs:1264`)
文件选择请求的校验在 executionContextKey 为空时报错。 (`core/crates/foundation/host-contract/src/lib.rs:1327`)
文件选择请求的校验在 maxContentBytes 为 0 时报错。 (`core/crates/foundation/host-contract/src/lib.rs:1337`)
文件选择请求的校验在 Directory 模式带内容时报错。 (`core/crates/foundation/host-contract/src/lib.rs:1341`)
文件保存请求的校验检查 suggestedName 与 mimeType。 (`core/crates/foundation/host-contract/src/lib.rs:1393`)
文件保存请求的校验在任一 extensions token 为空串或含非字母数字字符时报错；extensions 为空列表时不报错。 (`core/crates/foundation/host-contract/src/lib.rs:1399`)
HttpRequestData 的字段包括 url、method、headers、body、formFields、fileParts。 (`core/crates/foundation/host-contract/src/lib.rs:1450`)
connectTimeoutSeconds、readTimeoutSeconds、followRedirects、ignoreSsl、proxyHost、proxyPort 分别是连接超时、读取超时、跟随重定向、忽略证书与代理主机端口。 (`core/crates/foundation/host-contract/src/lib.rs:1454`)
httpDownloadPartialTargetPath 在目标路径后追加 .operit-download.partial 后缀。 (`core/crates/foundation/host-contract/src/lib.rs:1492`)
HttpDownloadProgressState 有 Started、Downloading、Completed 三个变体。 (`core/crates/foundation/host-contract/src/lib.rs:1510`)
HttpDownloadControl 用 AtomicBool 记录取消状态。 (`core/crates/foundation/host-contract/src/lib.rs:1545`)
HttpDownloadControl 提供 cancel 方法请求取消下载。 (`core/crates/foundation/host-contract/src/lib.rs:1585`)
onCancel 订阅取消回调。 (`core/crates/foundation/host-contract/src/lib.rs:1608`)
isCancelled 返回是否已请求取消。 (`core/crates/foundation/host-contract/src/lib.rs:1628`)
openWebSocket 打开一个二进制 WebSocket。 (`core/crates/foundation/host-contract/src/lib.rs:1671`)
sendWebSocketMessage、sendWebSocketText、closeWebSocket 分别发送二进制消息、文本帧与关闭连接。 (`core/crates/foundation/host-contract/src/lib.rs:1686`)
HttpHost 声明 imageDelivery 选择图片交付方式。 (`core/crates/foundation/host-contract/src/lib.rs:1719`)
HttpHost 的 executeHttpRequest 是 async 默认实现，收集异步响应为带缓冲的 HTTP 响应。 (`core/crates/foundation/host-contract/src/lib.rs:1722`)
downloadToFile 接收 &dyn FileTarget 目标，默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:1726`)
downloadFilesTo 把下载写入绑定的 VFS 目标，文件与目标数量不一致时报错。 (`core/crates/foundation/host-contract/src/lib.rs:1737`)
downloadFiles 以有界工作并发下载文件并上报进度。 (`core/crates/foundation/host-contract/src/lib.rs:1753`)
HttpStreamHost 声明 openHttpByteStream 打开一个 HTTP 响应体有序字节流。 (`core/crates/foundation/host-contract/src/lib.rs:1765`)
openHttpResponseStream 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:1782`)
closeHttpByteStream 关闭一个已打开的 HTTP 字节流。 (`core/crates/foundation/host-contract/src/lib.rs:1793`)
runtimeWorkspaceDir、resolveRuntimeExecutable、startRuntimeProcess、runRuntimeCommand 分别定位运行时工作区、可执行文件、启动进程与运行命令。 (`core/crates/foundation/host-contract/src/lib.rs:1867`)
ManagedRuntimeHost 的 openPath 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:1861`)
openFilePath 打开 VFS 能力，位置只在宿主边界翻译。 (`core/crates/foundation/host-contract/src/lib.rs:1842`)
runRuntimeCommandAt 在所给 VFS 能力拥有的目录中运行命令。 (`core/crates/foundation/host-contract/src/lib.rs:1846`)
startRuntimeProcessAt 在所给 VFS 能力拥有的目录中启动进程。 (`core/crates/foundation/host-contract/src/lib.rs:1851`)
startRuntimeProcessWithFiles 用绑定的目录与可执行文件能力启动进程。 (`core/crates/foundation/host-contract/src/lib.rs:1856`)
TerminalHost 的 mountWorkingDirectory 默认拒绝文档与资源挂载路径、拒绝进入 shell，非资源路径原样返回。 (`core/crates/foundation/host-contract/src/lib.rs:2096`)
startPtySession 创建会话。 (`core/crates/foundation/host-contract/src/lib.rs:2122`)
readPtySession、writePtySession、resizePtySession、pollPtyExitCode、closePtySession 覆盖会话的读写、尺寸调整、退出码轮询与关闭。 (`core/crates/foundation/host-contract/src/lib.rs:2131`)
listSessions 列出会话。 (`core/crates/foundation/host-contract/src/lib.rs:2140`)
createOrGetSession 在宿主默认终端创建或复用命名会话。 (`core/crates/foundation/host-contract/src/lib.rs:2142`)
executeInSession 在会话中执行命令。 (`core/crates/foundation/host-contract/src/lib.rs:2159`)
executeInSessionStreaming 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:2169`)
executeHiddenCommand 执行隐藏命令。 (`core/crates/foundation/host-contract/src/lib.rs:2209`)
getSessionScreen 读取会话屏幕。 (`core/crates/foundation/host-contract/src/lib.rs:2227`)
RuntimeStorageHost 的 openWriteSession 默认返回 None，允许小型旧宿主走普通有界写入路径。 (`core/crates/foundation/host-contract/src/lib.rs:2264`)
openTransactionDatabase 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:2269`)
retainPreferencesCache 默认返回 true。 (`core/crates/foundation/host-contract/src/lib.rs:2282`)
nodeLocalApplicationHistoryLimit 默认返回 None。 (`core/crates/foundation/host-contract/src/lib.rs:2285`)
readBytes 从虚拟运行时存储路径读字节。 (`core/crates/foundation/host-contract/src/lib.rs:2296`)
readBytesRange 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:2298`)
writeBytes 向虚拟运行时存储路径写字节。 (`core/crates/foundation/host-contract/src/lib.rs:2305`)
writeBytesAtomically 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:2316`)
appendBytes、delete、exists、list 分别追加、删除、判存与列出虚拟运行时存储条目。 (`core/crates/foundation/host-contract/src/lib.rs:2346`)
RuntimeStorageWriteSession 声明 openStagedSqlite（默认返回 Ok(None)，把空私有文件作为数据库打开、发布前关闭）、writeChunk、commit、commitFile、commitFast。 (`core/crates/foundation/host-contract/src/lib.rs:2443`)
discard 丢弃待发布文件。 (`core/crates/foundation/host-contract/src/lib.rs:2465`)
RuntimeStorageWriteHost 声明 createWriteSession 创建顺序写入器。 (`core/crates/foundation/host-contract/src/lib.rs:2471`)
ArchiveStagingHost 声明 createArchive 创建空暂存归档。 (`core/crates/foundation/host-contract/src/lib.rs:2477`)
sealArchive 定稿归档并返回持久化字节长度。 (`core/crates/foundation/host-contract/src/lib.rs:2492`)
HostSecretStore 声明 readSecret、writeSecret、deleteSecret。 (`core/crates/foundation/host-contract/src/lib.rs:2502`)
SqliteValue 有 Null、Integer、Real、Text、Blob 五个变体。 (`core/crates/foundation/host-contract/src/lib.rs:2508`)
valueAt 按下标取值，越界报错。 (`core/crates/foundation/host-contract/src/lib.rs:2557`)
valueNamed 按列名取值，未找到列报错。 (`core/crates/foundation/host-contract/src/lib.rs:2563`)
RuntimeSqliteConnection 声明 executeBatch、execute、query。 (`core/crates/foundation/host-contract/src/lib.rs:2585`)
lastInsertRowId 与 beginTransaction 分别读最后插入行 id 与开始事务。 (`core/crates/foundation/host-contract/src/lib.rs:2597`)
visit_sqlite_pages 按 LIMIT 1 OFFSET 逐页访问行。 (`core/crates/foundation/host-contract/src/lib.rs:2574`)
RuntimeSqliteHost 声明 openSqliteDatabase 打开数据库。 (`core/crates/foundation/host-contract/src/lib.rs:2658`)
HostRuntimeEventHost 声明 startHostRuntimeEventStream 启动宿主运行时事件流。 (`core/crates/foundation/host-contract/src/lib.rs:2668`)
HostRuntimeEventSchedule 的字段包括 scheduleId、containerPackageName、hookId、kind、delayMs、intervalMs。 (`core/crates/foundation/host-contract/src/lib.rs:2683`)
HostRuntimeEventSchedulerHost 声明 replaceHostRuntimeEventSchedules 替换全部活动 ToolPkg 定时并安装触发回调。 (`core/crates/foundation/host-contract/src/lib.rs:2701`)
HostJavaScriptRuntimeHost 声明 createHostJavaScriptRuntime 在当前归属执行器上创建一个具体 JavaScript 运行时。 (`core/crates/foundation/host-contract/src/lib.rs:2917`)
HostRuntimeTaskSchedulerHost 声明 monotonicTimeMillis 读取与墙钟变化无关的单调毫秒。 (`core/crates/foundation/host-contract/src/lib.rs:2986`)
scheduleHostRuntimeTask 调度命名一次性运行时任务。 (`core/crates/foundation/host-contract/src/lib.rs:2993`)
AppInstallState 有 PermissionRequired、InstallerOpened、RestartRequired、Completed 四个变体。 (`core/crates/foundation/host-contract/src/lib.rs:3069`)
AppInstallTiming 有 Immediate、AfterProcessExit 两个变体，默认 Immediate。 (`core/crates/foundation/host-contract/src/lib.rs:3816`)
requireImmediate 对 AfterProcessExit 返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:3824`)
SystemOperationHost 的 applicationUpdateTarget 默认返回 None，禁用应用内更新。 (`core/crates/foundation/host-contract/src/lib.rs:3870`)
startAppWithActivity 是 async 方法，在指定 activity 时返回不支持错误，否则调用 startApp。 (`core/crates/foundation/host-contract/src/lib.rs:3892`)
installApp、uninstallApp、listInstalledApps、startApp 均为 async 方法，覆盖应用安装、卸载、列表与启动。 (`core/crates/foundation/host-contract/src/lib.rs:3885`)
stopApp 与 getNotifications 均为 async 方法，分别停止应用与读取通知。 (`core/crates/foundation/host-contract/src/lib.rs:3898`)
getDeviceLocation 与 getDeviceInfo 均为 async 方法，分别读取设备位置与设备信息。 (`core/crates/foundation/host-contract/src/lib.rs:3907`)
captureScreenshot 是 async 方法并截屏；recognizeText 是 async 方法，对指定图片能力做 OCR 识别文本。 (`core/crates/foundation/host-contract/src/lib.rs:3914`)
captureScreenshotTo 是 async 方法，把截屏字节发布到选定的 VFS 目标，默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:3916`)
AudioPlaybackHost 声明 playFile、playAudio、playMusicFile、playMusic、pauseMusic、resumeMusic、stopMusic、seekMusic、setMusicVolume、musicStatus，均为 async 方法。 (`core/crates/foundation/host-contract/src/lib.rs:3238`)
BluetoothHost 声明 supportsClassicListening 声明入站 RFCOMM 支持。 (`core/crates/foundation/host-contract/src/lib.rs:3436`)
scanBluetoothDevices 是 async 方法并扫描设备。 (`core/crates/foundation/host-contract/src/lib.rs:3441`)
DeviceIoHost 声明 setDigitalOutput 写数字输出并返回已提交状态。 (`core/crates/foundation/host-contract/src/lib.rs:3519`)
getDigitalOutput 读一个数字输出的最后已提交状态。 (`core/crates/foundation/host-contract/src/lib.rs:3525`)
RobotFaceHost 声明 setExpression 写一个机器人表情并返回已提交显示状态。 (`core/crates/foundation/host-contract/src/lib.rs:3543`)
RobotFaceHost 声明 getExpression 读当前机器人表情显示状态。 (`core/crates/foundation/host-contract/src/lib.rs:3546`)
TtsSynthesisHost 声明 async 的 synthesizeSpeech 合成一次语音。 (`core/crates/foundation/host-contract/src/lib.rs:3569`)
synthesizeSpeechBytes 是 async 方法，直接返回合成音频字节，默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:3571`)
TtsPlaybackHost 声明 supportsSystemSpeech 判断宿主能否用平台系统语音朗读。 (`core/crates/foundation/host-contract/src/lib.rs:3605`)
speakText 是 async 方法，发起一次平台系统语音请求。 (`core/crates/foundation/host-contract/src/lib.rs:3611`)
playFile 是 async 方法，播放文件能力并把可移植标识返回给 Core。 (`core/crates/foundation/host-contract/src/lib.rs:3599`)
LocalInferenceHost 声明 async 的 transcribeLocalSpeech 通过平台推理引擎转录本地音频。 (`core/crates/foundation/host-contract/src/lib.rs:3699`)
synthesizeLocalSpeech 是 async 方法，通过平台推理引擎合成语音。 (`core/crates/foundation/host-contract/src/lib.rs:3705`)
generateLocalChat 用平台宿主解析的模型能力生成聊天文本，新增 cancelled 回调参数、在首个输出 token 前也能观察取消，默认返回不可用错误。 (`core/crates/foundation/host-contract/src/lib.rs:3667`)
unloadLocalChat 释放宿主上的原生模型缓存。 (`core/crates/foundation/host-contract/src/lib.rs:3679`)
transcribeLocalFiles 是 async 方法，转录文件能力指向的本地音频，原生位置不出宿主。 (`core/crates/foundation/host-contract/src/lib.rs:3681`)
synthesizeLocalFiles 是 async 方法，把语音合成进 VFS 输出能力并保留其公开标识。 (`core/crates/foundation/host-contract/src/lib.rs:3688`)
ToastHost 声明 toast 在前端内呈现一条短暂消息。 (`core/crates/foundation/host-contract/src/lib.rs:3729`)
ClipboardHost 声明 setClipboardText 替换系统剪贴板文本，返回 `HostOperationFuture<'_, String>`。 (`core/crates/foundation/host-contract/src/lib.rs:3747`)
FloatingWindowHost 声明 command 处理一条浮窗命令。 (`core/crates/foundation/host-contract/src/lib.rs:3774`)
FileSystemHost 声明 envLabel 与 environmentDescriptor。 (`core/crates/foundation/host-contract/src/lib.rs:3936`)
FileSystemHost 声明 readFile、readFileWithLimit、readFileBytes。 (`core/crates/foundation/host-contract/src/lib.rs:3940`)
writeFile 与 writeFileBytes 分别写文本与字节。 (`core/crates/foundation/host-contract/src/lib.rs:3951`)
deleteFile、fileExists、moveFile、copyFile、makeDirectory 覆盖删除、判存、移动、复制与建目录。 (`core/crates/foundation/host-contract/src/lib.rs:3966`)
findFiles、fileInfo、grepCode、zipFiles、unzipFiles、openFile、shareFile 覆盖查找、元信息、代码检索、压缩、解压、打开与分享，其中 openFile 与 shareFile 为 async 方法。 (`core/crates/foundation/host-contract/src/lib.rs:3972`)
readFileBytesRange 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:3945`)
openAppendFile 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:3955`)
appendFileBytes 默认返回不支持错误。 (`core/crates/foundation/host-contract/src/lib.rs:3960`)
FileSource 声明 vfsPath、readBytes、readBytesRange、fileInfo、nativePath 五个方法。 (`core/crates/foundation/host-contract/src/FileSystemResource.rs:14`)
FileTarget 声明 vfsPath、writeBytes、nativePath 三个方法。 (`core/crates/foundation/host-contract/src/FileSystemResource.rs:27`)

**link 导出。**

声明 client、isolation、session、codec 模块。 (`core/crates/foundation/link/src/lib.rs:1`)
声明 protocol 与 route_runtime 模块。 (`core/crates/foundation/link/src/lib.rs:15`)
LINK_VERSION 取自 CARGO_PKG_VERSION。 (`core/crates/foundation/link/src/lib.rs:21`)
link 导出 CoreLinkClient、CoreLinkPushSession、CoreLinkSharedClient。 (`core/crates/foundation/link/src/lib.rs:23`)
link 导出 encodeLink、decodeLink、decodeLinkOwned、encodeLinkInto、encodedLinkSize、CoreLinkCodecError。 (`core/crates/foundation/link/src/lib.rs:24`)
link 从 protocol 导出 CoreCallRequest、CoreCallResponse、CoreEvent、CoreLinkError、CoreLinkRequest、CoreLinkResponse。 (`core/crates/foundation/link/src/lib.rs:30`)
link 从 protocol 导出 CoreValue、CoreWatchRequest、LinkDeviceInfo、RoutedCoreRequest、RoutedCoreRequestKind。 (`core/crates/foundation/link/src/lib.rs:33`)

## 调用链

以下 13 步是 HostManager、ModelCatalog、Link 三组关键操作序列，步骤之间没有同一条数据流，不构成单条调用链。

1. HostManager::new() 创建不带任何宿主集成的上下文。 (`core/crates/foundation/host-api/src/HostManager.rs:196`)
2. HostManager 的 withServiceDiscoveryHost 等链式方法逐个安装宿主能力。 (`core/crates/foundation/host-api/src/HostManager.rs:205`)
3. withFileSystemHost 从所给 FileSystemHost 取 environmentDescriptor 作为 hostEnvironment。 (`core/crates/foundation/host-api/src/HostManager.rs:255`)
4. setDefaultHttpServerHost 注册全局默认 HTTP 服务器宿主，重复注册静默失败、第一次注册胜出。 (`core/crates/foundation/host-api/src/HostManager.rs:18`)
5. defaultHttpServerHost 未注册时返回 HostResult 错误，提示宿主未注册 HTTP 服务器提供方。 (`core/crates/foundation/host-api/src/HostManager.rs:20`)
6. defaultHttpHost 未注册时直接 panic，要求先配置 HTTP 宿主。 (`core/crates/foundation/host-api/src/HostManager.rs:97`)
7. ModelCatalog::providers 解析内置的 MODEL_CATALOG_PROVIDER_ROWS 返回 Provider 条目。 (`core/crates/foundation/model/src/ModelCatalog.rs:110`)
8. provider 按 providerTypeId 大小写不敏感查找，找不到报错 catalog provider not found。 (`core/crates/foundation/model/src/ModelCatalog.rs:92`)
9. CoreCallRequest::registryKey 返回 target::methodName 形式的派发注册键。 (`core/crates/foundation/link/src/protocol.rs:839`)
10. CoreLinkRequest 只有 Call、Watch、Push 三种操作族，节点配对与会话控制用普通 Call 消息。 (`core/crates/foundation/link/src/protocol.rs:995`)
11. CoreLinkResponse 按操作族保留关联，操作失败时也保留。 (`core/crates/foundation/link/src/protocol.rs:1022`)
12. incrementalEvent 在首次更新时返回 Snapshot 事件。 (`core/crates/foundation/link/src/protocol.rs:72`)
13. 增量事件经 selectWatchEvent 比较大小：增量更小时返回 Delta，否则返回 Changed。 (`core/crates/foundation/link/src/protocol.rs:125`)

## 来源

- `core/crates/foundation/README.md`
- `core/crates/foundation/host-contract/README.md`
- `core/crates/foundation/host-contract/src/lib.rs`
- `core/crates/foundation/host-contract/src/UiAutomation.rs`
- `core/crates/foundation/host-contract/src/FileSystemResource.rs`
- `core/crates/foundation/host-api/src/lib.rs`
- `core/crates/foundation/host-api/src/HostManager.rs`
- `core/crates/foundation/model/src/ChatMessage.rs`
- `core/crates/foundation/model/src/ModelCatalog.rs`
- `core/crates/foundation/link/src/lib.rs`
- `core/crates/foundation/link/src/protocol.rs`
