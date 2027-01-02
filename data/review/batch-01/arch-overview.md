---
title: 整体架构（总览）
module: arch
platforms: [all]
sources: [README.md, docs/core-node-space-binding-architecture.md, core/CRATE_BOUNDARIES.md, core/crates/application/core/src/lib.rs, core/crates/node/runtime/src/CoreNodeRouter.rs, core/crates/node/runtime/src/SpacePersistenceSyncService.rs, core/crates/foundation/link/src/protocol.rs, core/crates/persistence/store/src/CoreSpaceStore.rs, core/crates/persistence/store/src/CoreNodeBindingStore.rs, core/crates/command/core/src/link.rs]
date: 2026-11-11
---

# 整体架构（总览）

## 概述

Operit2 的一句话定位是 An Agent core that connects your device space（`README.md:3`）。

它是一个跨设备 Agent 项目，让手机、桌面、云设备各自发挥所长，对话、任务与上下文在个人设备空间内延续（`README.md:11`）。

README 明确标注 Preview 阶段，底层结构、数据格式、插件契约与跨设备工作流有 breaking changes 的风险（`README.md:15`）。

每个运行 Core 的实例称为 CoreNode，通过本地 Host 使用文件、终端、浏览器等能力（`README.md:19`）。

Space 组织节点间的协作与持久化同步，Binding 记录哪个节点继续执行任务（`README.md:19`）。

数据走两条独立路径：持久化业务数据在获准成员间持续同步，实时调用经转发层送到目标节点。机制细节见 [[sync-overview|同步总览：Space 持久化同步]] 与 [[core-overview|Core 总览与 crate 边界]]，本页只写总览，不展开。

## AI 速览

- `CoreNode` — 运行 Core 的实例，使用所在设备的 Host 能力（`docs/core-node-space-binding-architecture.md:10`）
- `Space` — 定义成员和协作范围，加入不自动获得存储或系统权限（`docs/core-node-space-binding-architecture.md:9`）
- `Binding` — 把业务对象绑定到节点和执行代次，决定谁推进下一步（`docs/core-node-space-binding-architecture.md:11`）
- `OperitApplication` — CoreNode 内的应用本体，持有 HostManager 与聊天运行时（`core/crates/runtime/application/src/core/application/OperitApplication.rs:110`）
- `LocalCoreProxy` — 本地类型化代理，持有 OperitApplication（`core/crates/proxy/local/src/lib.rs:38`）
- `HostManager` — 拥有活跃 host 能力集与生命周期侧 host 句柄（`core/CRATE_BOUNDARIES.md:140`）
- `CoreNodeRouter` — 本机请求路由入口，处理 Binding 与 Space 路由（`core/crates/node/runtime/src/CoreNodeRouter.rs:69`）
- `SpacePersistenceSyncService` — CoreNode 启动后变更触发的持久化同步服务（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）
- `RoutedCoreRequest<T>` — Peer Link 转发的路由信封（旧架构文档称 RoutedLink）（`core/crates/foundation/link/src/protocol.rs:1082`）
- `operit-runtime` — 父编排 crate，拥有应用启动与服务装配（`core/CRATE_BOUNDARIES.md:41`）
- `operit-host-api` — host 能力 trait 与 HostManager 的边界（`core/CRATE_BOUNDARIES.md:9`）

主入口：本地 App 经 `LocalCoreProxy` 进入本机 Core，跨节点请求经 `CoreNodeRouter`（`core/crates/application/core/src/lib.rs:257` `core/crates/node/runtime/src/CoreNodeRouter.rs:69`）。

CLI 提供配对、发现、连接、会话、传输方式与 Space 成员管理入口（`README.md:44`），link 命令面含 code、inspect、pair-start、pair-code、pair-finish、pair-cancel、connect、endpoint-set 与 host（`core/crates/command/core/src/link.rs:100`）。

数据流向一句话：持久化业务数据经 `SpacePersistenceSyncService` 在获准成员间持续同步（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`），实时调用经 `RoutedCoreRequest<T>` 转发到 Binding 指定的 CoreNode（`core/crates/foundation/link/src/protocol.rs:1082`）。

## 核心机制

### 核心概念与执行模型

执行归属由 `CoreNode`（能在哪里执行）与 `Binding`（谁推进下一步）回答，`Space` 只定义成员和协作范围（`docs/core-node-space-binding-architecture.md:10`）。

`Space` 定义成员和协作范围，不是执行容器，不拥有 Agent、聊天或运行时（`docs/core-node-space-binding-architecture.md:9`）。

架构把协作范围、执行位置与下一步执行者拆为 `Space`、`CoreNode`、`Binding` 三个问题，不另设远程数据放置模型（`docs/core-node-space-binding-architecture.md:10`）。

一棵 Core 树由 `CoreApplication` 持有：`LocalCoreProxy`（内含 OperitApplication 与 HostManager）、`CoreNodeRouter` 与访问服务（`core/crates/application/core/src/lib.rs:70` `core/crates/proxy/local/src/lib.rs:38`）。

CoreApplication 的 `start` 只创建一个 `OperitApplication` 并装入 `LocalCoreProxy`，HostManager 由配置传入该应用（`core/crates/application/core/src/lib.rs:84`）。

Space 内节点地位对等，监听连接、发起调用、保存数据和执行任务是不同角色，不能由其中一个推出其余三个（`README.md:21` `docs/core-node-space-binding-architecture.md:13`）。

`CoreSpace` 由 `spaceId`、`spaceName`、`spaceRevision` 与 `members` 组成，members 是 nodeId 字符串集合（`core/crates/persistence/store/src/CoreSpaceStore.rs:26`）。

`Space` 定义成员和协作范围；获准提供存储的成员复制业务数据，加入空间不自动获得存储或系统权限（`docs/core-node-space-binding-architecture.md:13`）。

`Space` 不表达执行位置，也不表达数据归属；切换执行者只改变后续执行权，不搬迁副本（`docs/core-node-space-binding-architecture.md:11`）。

配对不是 Space 准入，配对完成后不会自动加入设备空间（`core/crates/node/runtime/README.md:19`）。

`CoreNodeBindingRecord` 由 `key`、`nodeId`、`generation` 组成，只表达 key 对应的下一次路由执行由哪个 CoreNode 完成（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:19`）。

聊天路由直接使用现有 `chatId` 作为 Binding key（`core/crates/runtime/application/src/services/ChatServiceCore.rs:962`）。
`Binding` 不表示业务数据位于目标节点（`docs/core-node-space-binding-architecture.md:11`）。

`compareAndSet` 比较写入成功后 `generation` 递增一；旧执行者观察到代次变化就不能再发起下一轮（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:131` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`）。

`list_core_nodes` 读取本机 Space 成员视图，并结合活跃 Peer 路由计划计算每个成员的可达性（`core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:816` `core/crates/node/runtime/src/CoreNodeRouter.rs:1673`）。

`switch_core` 在调用时按同一份路由视图校验目标，目标不是可达的 Space 成员或不能承载 Core 执行时工具直接返回失败（`core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:821` `core/crates/tool/services/src/tools/ToolRegistration.rs:1514`）。

### 两条独立的数据路径

持久化同步与实时传输是两条独立路径。

`SpacePersistenceSyncService` 是 CoreNode 启动后变更触发的服务，经认证路由与可达成员交换操作日志与同步时钟（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）。

内置 `admin` 角色为通配能力，`user` 与 `relay` 显式含 `storage.provide`；业务副本同步只在双方均获 storage.provide 且实际提供 Core 存储服务时运行（`core/crates/persistence/store/src/NetworkControlStore.rs:1316` `core/crates/node/runtime/src/peer/sync_dispatch.rs:125`）。

本地状态摘要先发布偏好 outbox，再取 `syncClockDigest` 摘要作为本机变化信号，供门控判断是否需要完整交换（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:948`）。

同步门控先处理退避、待处理工作与失败重试，退避未到期时本轮跳过；`pendingWork` 只在没有 `streamWait`（流式检查点等待）时才直接触发完整交换，有等待时须等探针输入变化（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1016`）。

未获存储复制授权的成员走 `authority_only` 分支，不调用 `probeRemoteClockSummary`，直接继续控制交换（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1031`）。

只有正常存储复制门控分支才调用 `probeRemoteClockSummary`，经 `PeerSyncMethod::SyncClockDigest` 读取对端时钟摘要（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1076`）。

同步页单侧一页最多 `DEFAULT_SYNC_PAGE_BYTES`（8 MiB）（`core/crates/persistence/store/src/SyncOperationStore.rs:44`）。

下列数据保持节点本地，不进入 Space 持久化同步：CoreNode 身份与私钥、两两配对密钥和 session、HostManager 平台状态、本机监听地址、本机平台能力与临时交互句柄（`README.md:129` `core/crates/persistence/store/src/CoreNodeIdentityStore.rs:112`）。

实时传输的线协议只有 `Call`、`Watch`、`Push` 三族，承载 Core 调用、订阅事件、流式输入、Agent continuation 与 Space 路由控制消息（`core/crates/foundation/link/README.md:8`）。

实时 Link 承载结果流，离线后可恢复的事实由持久化同步保证；收到交接消息本身不能推进同步时钟（`docs/core-node-space-binding-architecture.md:28` `docs/core-node-space-binding-architecture.md:38`）。

交接前先以 `prepareChatHandoff` 确认目标聊天上下文完整（离线接管、目标与原归属相同除外），再以当前 owner 为期望比较写入 Binding；execution generation 来自该比较写入，聊天文件订阅在 Binding 安装后异步调度（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1234` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240`）。

### 路由与转发

`RoutedCoreRequest<T>` 由 `spaceId`、`originNodeId`、`targetNodeId`、`ttl`、`routeKind`、`payload` 组成（`core/crates/foundation/link/src/protocol.rs:1082` `core/crates/foundation/link/src/protocol.rs:1076`）。

外层字段只有上述六项，不携带 chatId、envId、文件路径或 Host 配置；`SpaceBinding` 变体表示在相邻 Space 路由器解析 `Binding`，`BindingWatch`（带 `generation`）变体标识已解析的 Binding watch 段并跨全部跳保留 Binding 代次（`core/crates/foundation/link/src/protocol.rs:1082` `core/crates/foundation/link/src/protocol.rs:1068` `core/crates/foundation/link/src/protocol.rs:1070`）。

每个 CoreNode 保存 Space 拓扑记录，转发时第一跳取活跃且获准承载该 Space 流量的直接 Peer（`core/crates/persistence/store/src/CoreSpaceStore.rs:119` `core/crates/node/runtime/src/CoreNodeRouter.rs:765`）。

转发时 `ttl` 减一；ttl 为零、目标不属于 Space 或无活跃路径时属于路由失败（`core/crates/node/runtime/src/CoreNodeRouter.rs:757` `core/crates/node/runtime/src/CoreNodeRouter.rs:745`）。

本地 App 经 `LocalCoreProxy` 进入本机 Core，跨节点请求再经本机 `CoreNodeRouter` 路由（`core/crates/application/core/src/lib.rs:257` `core/crates/node/runtime/src/CoreNodeRouter.rs:69`）。

带 `Binding` 注解的方法（聊天发送、恢复、取消、本地推理、ToolPkg 路由等）进入 Binding 路由；未注解的方法留在本地 Core 执行（`core/crates/runtime/application/src/services/ChatServiceCore.rs:962` `core/crates/runtime/application/src/services/ChatServiceCore.rs:610`）。

请求类型由真实 Core 方法上的 `operit_core_route` 注解声明，经 codegen 生成 `GeneratedSpaceRoute` 路由表（`core/crates/node/route-macros/src/lib.rs:101` `core/crates/node/runtime/src/lib.rs:28`）。

### 工具边界切换 CoreNode

切换执行节点的边界是工具结果已持久化、下一轮模型请求尚未发起（`docs/core-node-space-binding-architecture.md:25`）。

任务交接的边界是工具结果已持久化且下一轮模型请求尚未开始；交接不移动进行中的模型请求、终端进程或浏览器会话（`README.md:23`）。

Binding 路由段以 nodeId 与 `generation` 双重确认仍为当前段（`bindingStillCurrent`）；Agent 发起的切换以当前 owner 为期望提交，离线接管是另一条路径（`core/crates/node/runtime/src/CoreNodeRouter.rs:1653`）。

每一跳的 `previousNodeId` 必须来自运行时认证，收到信封后验证上一跳、原始发起者与目标均为该 Space 成员（`core/crates/node/runtime/src/CoreNodeRouter.rs:1900` `core/crates/node/runtime/src/CoreNodeRouter.rs:812`）。

`Space` 定义协作范围；`Binding` 把业务对象绑定到节点和执行代次（`docs/core-node-space-binding-architecture.md:11`）。

入口节点保持一条逻辑响应流，按新 Binding 接入下一段执行（`docs/core-node-space-binding-architecture.md:38`）。

### 平台入口与能力边界

Flutter App 是移动与桌面主图形入口，也能托管 CoreNode；Host 与构建条件在 Android、Windows、Linux、macOS、iOS、OpenHarmony、Web 上不同（`README.md:97`）。

当前 CLI Host 主要覆盖 Windows、Linux、macOS（`README.md:98`）。

PB_SBC01_H3 是运行完整 Core 的 Linux 硬件控制入口，应用入口是 edge/boards/pb_sbc01_h3（`README.md:99`）。

Linux 云设备是 Space 内普通 CoreNode，始终在线可承担更多任务，但不因此获得中心身份（`README.md:102`）。

ESP32 Edge Node 拥有本地配置与有界操作，参与 Space 控制并可消费 Core 服务，没有完整业务副本（`README.md:103`）。

当前仓库没有可直接发布的完整 Server 产品（`README.md:104`）。

单节点 Agent 的能力在各平台不完全相同，能否执行取决于目标节点的 Host 描述、系统权限、已装服务与当前用户批准（`README.md:40`）。

Web Access 让浏览器访问正在运行的 CoreNode，打开页面不会自动使浏览器成为 Space 内独立节点（`README.md:73`）。

WebAssembly/browser Host 是浏览器运行时的本地能力边界，与 Web Access 是两条不同工程路径（`README.md:101`）。

能力模型从外到内分四层：外层两层是 App Runtime Sandbox 与 Host Authorization（`README.md:113`）。

第三层是 AI Capability Limit（`Disabled`、`ReadOnly`、`WorkspaceWrite`、`Full` 四档）（`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:17`）。

第四层是 User Tool Approval（`README.md:122`）。

Space 成员资格不授予其他节点读取本机文件、使用本机终端或获得管理员/root 能力（`README.md:128`）。

README 声明 API 密钥、设备私钥、配对密钥、会话与本地平台权限默认属于节点本地，加入 Space 不自动复制（`README.md:129`）。

实现与该原则存在冲突：`ModelConfigManager` 的 `preferenceStore` 经 `PreferencesDataStore::newWithStorage` 打开 Space 偏好存储（`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:227` `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:223` `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:209`）。

`writeProvider` 把完整 `ProviderProfile` 作为同步偏好值写入 `provider_<id>` 键（`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2281`）。

`ProviderProfile` 包含 `apiKey` 与 `apiKeyPool`（`core/crates/foundation/model/src/ModelConfigData.rs:860` `core/crates/foundation/model/src/ModelConfigData.rs:869`）。

Space 偏好存储构造时创建同步描述符 `PreferencesSyncDescriptor`（`core/crates/persistence/store/src/PreferencesDataStore.rs:1945`）。

Space 偏好存储构造时创建同步日志 `SyncOperationStore`（`core/crates/persistence/store/src/PreferencesDataStore.rs:1942`）。

`localStateSummary` 调用 `publishPreferenceOutboxes` 发布偏好同步 outbox（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:948`）。

偏好（`preferences`）是 Space 持久化同步的操作域（`core/crates/persistence/store/src/PreferencesDataStore.rs:1404`）。

因此 Provider 凭证存在随配置同步的路径，不能与设备身份、配对密钥及 OS 权限统称为“不复制”。

本次修订未做真实双设备同步实验，结论只覆盖代码路径。

`Full` 只表示放宽 AI 能力限制，不提升 Host 特权，也不创造操作系统没有的能力（`README.md:130`）。

不要用默认开发 token 对公网监听，也不要把 token、私钥或真实业务数据放进公开日志或截图（`README.md:54`）。

### 依赖方向与父级行为

依赖方向是 plugin-sdk/host-api → util → model → store → tools/local-models/providers/js-bridge → runtime → core-proxy/command-core（`core/CRATE_BOUNDARIES.md:63`）。

子 crate 不得依赖 operit-runtime；operit-runtime 可依赖全部子 crate（`core/CRATE_BOUNDARIES.md:66`）。

`operit-plugin-sdk` 只依赖公共生态 crate（`core/CRATE_BOUNDARIES.md:74`）。

`operit-plugin-theme` 只依赖公共生态 crate；runtime 与未来浏览器/审计适配器可消费它，绝不反向（`core/CRATE_BOUNDARIES.md:75`）。

子 crate 需要父级行为时定义 trait 并消费 trait 对象，由父级 runtime 实现并安装（`core/CRATE_BOUNDARIES.md:99`）。

`ToolRuntimeSupport` 由 operit-runtime 在 services/ToolRuntimeSupportService.rs 实现（`core/CRATE_BOUNDARIES.md:104`）。

`ProviderRuntimeSupport` 由 operit-runtime 在 services/ProviderRuntimeSupportService.rs 实现（`core/CRATE_BOUNDARIES.md:109`）。

`LocalModelRuntimeSupport` 定义本地模型侧请求；operit-runtime 拥有具体实现（`core/CRATE_BOUNDARIES.md:113`）。

`JsExecutionHost` 定义完整的 JavaScript 到应用的执行边界；operit-tools 以真实工具、包、资源与 IPC 逻辑实现它（`core/CRATE_BOUNDARIES.md:123`）。

`JsExecutionProvider` 定义引擎 provider 边界；operit-js-bridge 以 QuickJsExecutionProvider 实现，operit-runtime 把 provider 注入 operit-tools（`core/CRATE_BOUNDARIES.md:126`）。

`HostManager` 拥有活跃 host 能力集与生命周期侧 host 句柄；Host 集成位于 operit-host-api 之后（`core/CRATE_BOUNDARIES.md:140`）。

仓库与持久化数据结构属于 operit-store；可复用值模型属于 operit-model；runtime 服务可组合仓库，但仓库所有权留在 store（`core/CRATE_BOUNDARIES.md:150`）。

`operit-proxy-local` 是桌面投影层，扫描选定公共面并生成面向传输的 Rust 与 Dart 代理代码（`core/CRATE_BOUNDARIES.md:181`）。

`operit-proxy-edge` 是 Edge Service 的类型化投影；`operit-edge-contract` 只含稳定 Edge 地址，远端载体无需导入本地 Edge Node 即可使用同一契约（`core/CRATE_BOUNDARIES.md:184`）。

两个 proxy crate 都不拥有运行时行为、host 实现、provider 逻辑、工具逻辑或存储（`core/CRATE_BOUNDARIES.md:187`）。

旧架构文档的模块对照表已随文档缩减删除，下表按当前 crate 名与职责核对。

node/peer-link 目录对应当前 crate `operit-peer-link`（`core/crates/node/peer-link/Cargo.toml:2`）。

node/runtime 目录对应当前 crate `operit-node-runtime`（`core/crates/node/runtime/Cargo.toml:2`）。

runtime/application 目录对应当前 crate `operit-runtime`（`core/crates/runtime/application/Cargo.toml:2`）。

application/core 目录对应当前 crate `operit-core-application`（`core/crates/application/core/Cargo.toml:2`）。

| 模块（现名） | 职责 | 目录式写法 |
| --- | --- | --- |
| operit-store | 操作日志、收据、Binding 与各存储 owner 的提交；拓扑记录与确定性路由计算（`core/CRATE_BOUNDARIES.md:15` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:19`） | `operit-store` |
| operit-link | `Call`、`Watch`、`Push` 三族线协议，含事件、错误和流的契约（`core/crates/foundation/link/README.md:8`） | `operit-link` |
| operit-peer-link | transport-only 承载契约，只搬运标准 Link 操作，不做配对、授权、路由或持久化（`core/crates/node/peer-link/src/lib.rs:2`） | node/peer-link |
| operit-node-runtime | 路由、配对、认证会话、Space 成员资格、Peer 连接生命周期与同步调度（`core/crates/node/runtime/README.md:3`） | node/runtime |
| operit-proxy-local | 本机类型化代理生成与本地分发（`core/CRATE_BOUNDARIES.md:45`） | `operit-proxy-local` |
| operit-runtime | 父编排 crate，拥有应用启动、服务装配与聊天服务生命周期（`core/CRATE_BOUNDARIES.md:41`） | runtime/application |
| operit-core-application | `CoreApplication` 组装 Core、Proxy、Node 与 Host 的应用树（`core/crates/application/core/src/lib.rs:70`） | application/core |

## 关键符号

- `operit-host-api` — host 能力 trait 与 HostManager；平台 host 实现该边界，core crate 通过 trait 消费 host 行为（`core/CRATE_BOUNDARIES.md:9`）
- `operit-util` — 共享工具代码、流 helper、日志 helper、序列化、路径布局常量与媒体/文档 helper（`core/CRATE_BOUNDARIES.md:11`）
- `operit-model` — runtime、store、tools、providers、proxy 生成与 host-facing DTO 共用的数据结构（`core/CRATE_BOUNDARIES.md:13`）
- `operit-store` — 持久化层，含 DAO/repository 代码、偏好存储、SQLite/ObjectBox 风格 helper、同步存储与存储 host 注册（`core/CRATE_BOUNDARIES.md:15`）
- `operit-plugin-sdk` — 可发布的插件契约、独立 JavaScript 包解析与管理、固定 JavaScript 工具 API、Compose DSL、`ToolPkg` 归档解析/加载、完整包查询、hook 分发与 JavaScript 执行契约（`core/CRATE_BOUNDARIES.md:17`）
- `operit-plugin-theme` — 只含运行时无关的 theme v1 schema；只依赖公共生态 crate；不做 I/O、Host 调用、运行时启动、插件执行、持久化或主题应用（`core/CRATE_BOUNDARIES.md:21`）
- `operit-tools` — 工具系统，含内置工具、`ToolPkg`、`MCP`、skill 包、权限感知工具注册、包生命周期管理、工具执行元数据与工具侧运行时支持 trait（`core/CRATE_BOUNDARIES.md:27`）
- `operit-local-models` — 本地模型清单、已装模型注册表契约、存储路径 helper 与本地 STT/TTS/聊天会话接口；运行时侧操作经 `LocalModelRuntimeSupport` 暴露（`core/CRATE_BOUNDARIES.md:31`）
- `operit-providers` — provider 契约与内置实现，含 `AIService`、provider 请求/结果/流类型、`ProviderRuntimeSupport`、LLM 适配器、对话编排、TTS/STT/market 服务（`core/CRATE_BOUNDARIES.md:34`）
- `operit-js-bridge` — JavaScript 引擎集成与 JS 侧 ToolPkg 执行面，实现 operit-plugin-sdk 暴露的 JS 执行 trait（`core/CRATE_BOUNDARIES.md:38`）
- `operit-runtime` — 父编排 crate，拥有应用启动、服务装配、插件资产、偏好、工作区服务、聊天服务生命周期、provider 支持实现与 tool 支持实现（`core/CRATE_BOUNDARIES.md:41`）
- `operit-proxy-local` — 构建时代理生成与本地分发，扫描选定公共面并生成 Rust 与 Dart 代理代码（`core/CRATE_BOUNDARIES.md:45`）
- `operit-link` — 传输协议与 client/server 原语（`core/CRATE_BOUNDARIES.md:48`）
- `operit-edge-contract` — 只含共享 Edge Service 地址与属性名，不含 Host 实现或 Link 分发（`core/CRATE_BOUNDARIES.md:49`）
- `operit-node-edge` — 轻量设备侧 Edge Core 节点，是设备能力节点，不是 Space 架构定义的完整 CoreNode 组合（`core/CRATE_BOUNDARIES.md:51`）
- `operit-command-core` — 面向 CLI 的命令层，构建于 runtime 与拆分后的 core crate 之上（`core/CRATE_BOUNDARIES.md:56`）

## 调用链

1. 本地 App 发起请求，经 `LocalCoreProxy` 进入本机 Core（`core/crates/application/core/src/lib.rs:257`）。
2. 普通请求在本地分发；带注解的 Binding 请求生成 `GeneratedCoreRoute` 的 Binding 变体并按 Binding 记录解析目标 CoreNode（`core/crates/node/runtime/src/lib.rs:9`）。
3. 模型产生 switch_core 后，`requestChangeRoute` 校验目标为可达的 Space 成员且具执行能力，在当前 owner 上执行 beforeChangeRoute、确认目标聊天上下文完整，再比较写入 Binding 并把提交操作安装到目标节点（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1128`）。
4. 目标节点安装 Binding 操作后经 `afterChangeRoute` 以随路由携带的 resumeContext 恢复聊天，发起下一轮模型请求（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1260` `core/crates/runtime/application/src/services/ChatServiceCore.rs:1100`）。
5. 响应流属于一次用户发起的 execution；入口节点保持这条逻辑流，按新 Binding 接入下一段执行，CoreNodeRouter 维护路由段（`docs/core-node-space-binding-architecture.md:38` `core/crates/application/core/src/lib.rs:267`）。
6. `SpacePersistenceSyncService` 经认证路由与可达成员交换操作日志与同步时钟，同步不依赖当前 Binding（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）。
7. CLI 入口：link discover、code、inspect、pair-start、pair-code、pair-finish、pair-cancel、connect、endpoint-set、host、listen、session、space、control、doctor（`core/crates/command/core/src/link.rs:100` `apps/cli/src/cli/link.rs:242`）。

## 来源

- README.md（266 行）
- docs/core-node-space-binding-architecture.md（50 行）
- core/CRATE_BOUNDARIES.md（188 行）
- core/crates/application/core/src/lib.rs（320 行，CoreApplication 组合与入口）
- core/crates/node/runtime/src/CoreNodeRouter.rs（6225 行，Binding/Space 路由与转发）
- core/crates/node/runtime/src/SpacePersistenceSyncService.rs（2591 行，同步门控与偏好 outbox 发布）
- core/crates/node/runtime/src/RuntimeRemoteLinkService.rs（1575 行，路由切换提交）
- core/crates/node/runtime/src/peer/sync_dispatch.rs（143 行，存储复制授权门控）
- core/crates/node/runtime/README.md（198 行，node runtime 职责与配对边界）
- core/crates/node/runtime/src/lib.rs（219 行，生成路由表类型）
- core/crates/foundation/link/README.md（89 行，Call/Watch/Push 线协议）
- core/crates/foundation/link/src/protocol.rs（1295 行，RoutedCoreRequest 信封）
- core/crates/node/peer-link/src/lib.rs（298 行，transport-only 契约）
- core/crates/persistence/store/src/CoreSpaceStore.rs（3190 行，CoreSpace 与拓扑记录）
- core/crates/persistence/store/src/CoreNodeBindingStore.rs（414 行，Binding 记录与比较写入）
- core/crates/persistence/store/src/NetworkControlStore.rs（1966 行，内置角色）
- core/crates/persistence/store/src/SyncOperationStore.rs（2996 行，同步页上限）
- core/crates/persistence/store/src/CoreNodeIdentityStore.rs（147 行，节点本地身份存储）
- core/crates/persistence/store/src/PreferencesDataStore.rs（3144 行，Space 偏好存储的同步日志与描述符）
- core/crates/runtime/application/src/services/ChatServiceCore.rs（4782 行，Binding 注解方法与路由恢复）
- core/crates/runtime/application/src/core/application/OperitApplication.rs（1859 行，应用本体）
- core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs（4245 行，Provider 配置经 Space 偏好存储同步）
- core/crates/foundation/model/src/ModelConfigData.rs（1092 行，ProviderProfile 含 apiKey、apiKeyPool）
- core/crates/proxy/local/src/lib.rs（674 行，LocalCoreProxy）
- core/crates/tool/services/src/tools/ToolPermissionSystem.rs（298 行，AI 能力四档）
- core/crates/tool/services/src/tools/ToolRegistration.rs（1740 行，switch_core 目标校验）
- core/crates/provider/services/src/chat/config/SystemToolPrompts.rs（915 行，list_core_nodes/switch_core 工具说明）
- core/crates/node/route-macros/src/lib.rs（1035 行，operit_core_route 注解）
- core/crates/command/core/src/link.rs（112 行，link 命令面）
- apps/cli/src/cli/link.rs（341 行，link usage）
- core/crates/node/peer-link/Cargo.toml（31 行，crate 名核对用）
- core/crates/node/runtime/Cargo.toml（72 行，crate 名核对用）
- core/crates/runtime/application/Cargo.toml（73 行，crate 名核对用）
- core/crates/application/core/Cargo.toml（32 行，crate 名核对用）
