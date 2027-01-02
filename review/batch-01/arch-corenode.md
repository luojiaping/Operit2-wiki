---
title: CoreNode
module: arch
platforms: [all]
sources: [docs/core-node-space-binding-architecture.md, core/CRATE_BOUNDARIES.md, core/crates/README.md, core/crates/application/core/src/lib.rs, core/crates/node/runtime/src/CoreNodeRouter.rs, core/crates/proxy/local/src/lib.rs, core/crates/tool/services/src/tools/ToolRegistration.rs, core/crates/node/runtime/src/SpacePersistenceSyncService.rs]
date: 2026-11-11
---

# CoreNode

## 概述

一个运行 Operit Core 的应用实例就是一个 `CoreNode`（`docs/core-node-space-binding-architecture.md:10`）。

CoreNode 由 nodeId、`OperitApplication`、`LocalCoreProxy`、`hostManager` 四部分组成（`core/crates/application/core/src/lib.rs:87`）。

`Flutter` App、`CLI` 和其他平台 App 使用同一种 `CoreNode` 身份（`README.md:97`）。

执行归属由 `CoreNode` 与 `Binding` 决定；`Space` 只划定协作范围，不决定执行位置（`docs/core-node-space-binding-architecture.md:9`）。

[[arch-space|Space]] 划定协作范围，[[arch-binding|Binding]] 决定一个聊天的下一步在哪个 `CoreNode` 执行（`docs/core-node-space-binding-architecture.md:10`）。

注意：代码中不存在名为 `CoreNode` 的 struct 类型；`CoreNode` 是架构文档的概念，代码侧的组装根是 `CoreApplication`（`core/crates/application/core/src/lib.rs:70`）。

## AI 速览

- `CoreNode` — 一个运行 Operit Core 的应用实例（`docs/core-node-space-binding-architecture.md:10`）
- `OperitApplication` — 单节点业务运行时（`core/crates/runtime/application/src/core/application/OperitApplication.rs:110`）
- `LocalCoreProxy` — 本机类型化代理，包起 OperitApplication（`core/crates/proxy/local/src/lib.rs:38`）
- `HostManager` — 本节点宿主能力集（`core/crates/foundation/host-api/src/HostManager.rs:151`）
- `CoreApplication` — 组装根，拥有一棵运行中的 Core 树（`core/crates/application/core/src/lib.rs:70`）
- `CoreApplicationConfig` — 启动一棵 Core 树所需的宿主输入（`core/crates/application/core/src/lib.rs:25`）
- `CoreNodeRouter` — 本机路由器，Binding 路由与 Space 路由的入口（`core/crates/node/runtime/src/CoreNodeRouter.rs:69`）
- `CoreNodeLocalRuntime` — 本地 Core 能力容器，供服务端 Space 路由器使用（`core/crates/node/runtime/src/CoreNodeRouter.rs:83`）
- `BindingRouteStatus` — 对话执行节点的状态提示（`core/crates/node/runtime/src/CoreNodeRouter.rs:45`）
- `SpacePersistenceSyncService` — CoreNode 启动后长期运行的持久化同步服务（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）
- `RoutedCoreRequest<T>` — 经过 Peer Link 时附加的外层（旧文档称 RoutedLink）（`core/crates/foundation/link/src/protocol.rs:1075`）

主入口（组装）：`CoreApplication` 的 `start`（`core/crates/application/core/src/lib.rs:84`）。

主入口（请求）：本机 `CoreNodeRouter`（`core/crates/application/core/src/lib.rs:267`）。

数据流向：

本地 App → 本机 `CoreNodeRouter`（`core/crates/application/core/src/lib.rs:267`）。

普通请求在本机执行；标注 `Binding` 的请求按其 key 路由到目标 CoreNode（`core/crates/node/runtime/src/CoreNodeRouter.rs:67`）。

持久化数据由 `SpacePersistenceSyncService` 在获准存储的成员之间持续同步（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）。

## 核心机制

### 组成与唯一性

每个 CoreNode 只有当前应用实例已有的一套 `OperitApplication` + `LocalCoreProxy` + `hostManager`（`core/crates/application/core/src/lib.rs:87`）。

文件系统、终端、浏览器、HTTP 和平台交互都来自该节点自己的 `HostManager`（`core/crates/foundation/host-api/src/HostManager.rs:151`）。

一个 CoreNode 只有一个 `OperitApplication` 和一个 hostManager（`core/crates/application/core/src/lib.rs:87`）。

CoreNode 之间地位对等；服务监听方、连接发起方和请求执行方只是一次连接或调用中的角色，不形成主节点和从节点（`README.md:21`）。

CoreNode 不持有环境注册表；需要使用另一台设备或另一套 Host 能力时，Agent 切换到另一个 `CoreNode`（`docs/core-node-space-binding-architecture.md:11`）。

### 用户身份

每个身份独立拥有设备身份、直接配对记录、设备空间成员关系、聊天、配置和工作区（`docs/core-node-space-binding-architecture.md:13`）。

身份不进入设备空间同步，也不通过 Link 传播（`docs/core-node-space-binding-architecture.md:13`）。

Flutter 切换身份时优先进程内切换到目标身份目录，平台不支持时重启应用；CLI 在 Core 创建前通过 identity 命令选择身份（`apps/flutter/app/lib/core/runtime/RuntimeBootstrapManager.dart:322`）。

浏览器端运行时存储根按活动身份隔离，Worker、OPFS、IndexedDB 与本机数据随活动身份切换（`apps/flutter/app/web/runtime/src/operit_runtime_bridge.ts:108`）。

### Space 与 Binding 的关系

`Space` 是节点成员、路由和持久化同步的范围，它不是执行容器，不拥有 Agent、聊天或运行时（`docs/core-node-space-binding-architecture.md:9`）。

代码中的聊天运行模块只是 CoreNode 内部实现，不是可寻址的分布式实体，也不拥有独立身份、网络路由或绑定关系（`core/crates/proxy/local/src/lib.rs:47`）。

架构只用 `Space`、`CoreNode`、`Binding` 三个概念划分协作范围、执行位置与下一步归属，不另设远程数据放置模型（`docs/core-node-space-binding-architecture.md:9`）。

`Space` 只负责三件事：确定协作范围成员、确定可承载 Space 流量的已认证连接、确定持续同步的成员范围（`docs/core-node-space-binding-architecture.md:9`）。

`Space` 不表达执行位置，也不表达数据归属；业务副本由具备 storage.provide 且实际提供 Core 存储服务的成员保存和同步（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:936`）。

`Binding` 由 `key`、`nodeId`、`generation` 三个字段组成（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:18`）。

`Binding` 只表达一句话：这个 `key` 对应的下一次路由执行由哪个 `CoreNode` 完成（`core/crates/node/runtime/src/CoreNodeRouter.rs:257`）。

`Binding` 层不知道 `key` 是否来自聊天、任务或其他业务对象；聊天路由直接使用现有 `chatId` 作为 `key`（`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:2440`）。

`Binding` 不表示业务数据位于目标节点；Agent、聊天、消息、记忆、工具结果、配置和 `Binding` 本身都由 Space 持久化同步服务复制到获准参与业务存储的成员（`docs/core-node-space-binding-architecture.md:11`）。

同一个 Agent 的不同聊天可以绑定不同 `CoreNode`；切换 `Binding` 不会移动 Agent，也不会移动其对话（`docs/core-node-space-binding-architecture.md:11`）。

`Binding` 只决定 chat 的下一步执行节点；`Binding` 改变不移动数据（`docs/core-node-space-binding-architecture.md:11`）。

### 发现、配对与加入

配对完成后不会自动加入设备空间（`core/crates/node/runtime/src/RuntimePeerService.rs:128`）。

加入走 node.space 的 `requestJoin` 等普通 service call，退出是本机 leaveDeviceSpace；没有 space/join-request 一类协议路径（`core/crates/node/runtime/src/NodeSpaceService.rs:389`）。

加入申请只合并一个与目标不同的源空间；目标 `spaceId` 与本地相同时不提交新申请，已是成员直接报错，成员表分裂先对账（`core/crates/node/runtime/src/peer/space_join.rs:583`）。

成员表分裂通过共享空间对账 `reconcileSharedSpace` 收敛；控制日志是唯一权威（`core/crates/node/runtime/src/NodeSpaceService.rs:390`）。

退出设备空间只重写本机成员记录，保留完整业务数据和直接配对记录，并创建新的单设备空间（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:939`）。

每个身份首次启动时都会创建一个单设备空间，初始名称使用该设备的显示名称（`core/crates/persistence/store/src/CoreSpaceStore.rs:208`）。

### 节点工具：查看与切换

Agent 通过 `list_core_nodes` 获得节点列表，通过 `switch_core` 切换执行节点（`core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:821`）。

list_core_nodes 返回包含 `currentNodeId` 与 `nodes` 的对象（`core/crates/tool/services/src/tools/ToolRegistration.rs:185`）。

`nodes` 是对象数组，每项有 `nodeId`、`displayName`、`userName`、`platform`、`model`、`reachable`、`canExecute`（`core/crates/tool/services/src/tools/ToolRegistration.rs:191`）。

只有 `relayHops` 或 `relayPath` 有值时才出现在每项里（`core/crates/tool/services/src/tools/ToolRegistration.rs:196`）。

list_core_nodes 只读取本机 Space 成员视图与当前路由可达性（`core/crates/node/runtime/src/CoreNodeRouter.rs:1673`）。

`switch_core` 在调用时按同一份路由视图校验目标：目标不是 Space 成员或当前不可达时，工具直接返回失败（`core/crates/tool/services/src/tools/ToolRegistration.rs:1534`）。

目标引用解析按精确 ID、精确名称、大小写不敏感名称、唯一前缀的顺序进行，重名或前缀歧义时返回候选列表而不猜测（`core/crates/tool/services/src/runtime_support.rs:209`）。

`BindingRouteStatus` 表示对话的执行节点，不表示模型推理位置或请求是否需要联网（`core/crates/node/runtime/src/CoreNodeRouter.rs:45`）。

`Binding` 的冲突顺序由同步操作的确定性顺序决定；同步元数据不是 `Binding` 的业务字段（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:355`）。

### 两条独立的数据路径

#### 持久化同步

内置 admin、user 和 relay 角色均具有 `storage.provide`（`core/crates/persistence/store/src/NetworkControlStore.rs:1319`）。

业务副本同步只在双方都具备 storage.provide 且实际提供 Core 存储服务时运行；后台任务和接收端均检查当前授权（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:936`）。

授权变更通过独立的同空间控制交换传播，不依赖业务存储授权，也不推进业务同步时钟（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:860`）。

`SpacePersistenceSyncService` 是 CoreNode 启动后长期运行的服务，经认证路由与可达成员持续交换本地操作日志和向量时钟（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）。

节点断开后保留自己的操作日志；重新连接时从双方时钟差异继续同步；同步不是由用户触发的一次事务，也不依赖当前 Binding（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:533`）。

全量交换由变更门控调度，空闲设备不重复搬运未变化的状态（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:71`）。

同步门控先检查 `backoffElapsed`：退避未到期时本周期不做完整交换；`pendingWork` 存在且无 `streamWait`，或 `consecutiveFailures` 大于 0 且无 `correctionError` 时，直接安排完整交换；有 `streamWait`（流式检查点等待）时须等探针输入变化，有校正错误时不直接重试、须等同步输入变化或手动同步复查（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1016`）。

未获存储复制授权的成员走 `authority_only` 分支，直接继续控制交换，不发摘要探针（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1028`）。

只有具备存储复制授权、处于正常变更门控状态的可达成员，才用 `syncClockDigest` 判断是否需要完整交换（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:71`）。

传输失败按对端指数退避（2 秒起、60 秒封顶），成功后复位；业务校正失败不退避、也不直接重试（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:45`）。

同步页按字节与条数双重上限导出：单侧一页最多 `DEFAULT_SYNC_PAGE_BYTES`（8 MiB）（`core/crates/persistence/store/src/SyncOperationStore.rs:44`），条数上限 `MAX_SYNC_PAGE_OPERATIONS`（8192）（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:43`）。

一个同步回合持续换页直到某次交换为空；单回合最多 `MAX_SYNC_PAGES_PER_PASS`（64）页（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:41`）。

单条操作自身超过上限时，本端直接以 `SYNC_OPERATION_TOO_LARGE` 报错（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2256`）；链路层超限以 `MESSAGE_TOO_LARGE_ERROR` 与鉴权失败分开报告（`core/crates/node/peer-link/src/lib.rs:20`）。

`RuntimeStorageRepository` 读取路径归属元数据决定写入是否记录同步 operation（`core/crates/persistence/store/src/repository/RuntimeStorageRepository.rs:17`）。

`RuntimeFileSyncStore` 只处理已经声明为 Space 的文件，不维护业务路径清单（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:116`）。

下列数据保持节点本地，不进入 `Space` 持久化同步：CoreNode 身份私钥、两两配对密钥和 session、HostManager 平台状态、本机监听地址、应用界面缩放、本机平台能力和临时交互句柄（`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:274`）。

每个需要路由的业务 `key` 必须有一条 `Binding`；创建可执行聊天时，Chat 仓库单独写入以 `chatId` 为 key 的 Binding（`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:2440`）。

每次比较写入成功后 `generation` 单调递增，它同时标识目标节点即将执行的 continuation（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`）。

`Binding` 缺失时读取与比较写入返回明确错误；目标不是 Space 成员时路由校验返回明确错误（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:139`）。

#### 实时传输

实时传输承载 `Call`、`Watch`、`Push` 三种操作（`core/crates/foundation/link/README.md:11`）。

实时传输还承载事件流与 Space 路由控制消息；Agent turn continuation 经 `CoreRouteResumeContext` 传递（`core/crates/tool/services/src/runtime_support.rs:27`）。

实时传输不负责复制持久化业务数据；交接时目标须等本地副本覆盖交接要求的写入，该数据进度只是交接屏障，不表示数据迁移（`docs/core-node-space-binding-architecture.md:28`）。

数据进度是持久化同步屏障；execution generation 来自 Binding 比较写入并随交接递增，不复用模型进程内部的 execution 或 round 身份（`docs/core-node-space-binding-architecture.md:27`）。

### 转发层

经过 Peer Link 时只增加一个外层 `RoutedCoreRequest<T>`（旧文档称 RoutedLink）（`core/crates/foundation/link/src/protocol.rs:1075`）。

转发外层（`payload`）是现有 Link 消息或 Space 控制消息；外层不携带 chatId、Binding、envId、文件路径或 Host 配置（`core/crates/foundation/link/src/protocol.rs:1083`）。

每个 CoreNode 保存 Space 拓扑，第一跳必须是当前活跃且获准承载该 Space 流量的直接 Peer Link（`core/crates/node/runtime/src/CoreNodeRouter.rs:765`）。

只公告当前活跃、已准入且未断开的直连对端；链路失效后本机拓扑记录随之修剪，远端公告不能证明本机第一跳在线（`core/crates/node/runtime/src/peer/space_topology.rs:16`）。

路由结果随设备投影与 list_core_nodes 暴露给上层；非本机直连的状态标记为 `Announced`（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:105`）。

`ttl` 每转发一次减一；无有效路径、TTL 用尽或目标不属于 Space 时属于路由失败（`core/crates/node/runtime/src/CoreNodeRouter.rs:757`）。

转发先解析路由与下一跳，再等待网络响应；等待期间不持有路由解析的互斥锁（`core/crates/node/runtime/src/route_forwarding.rs:123`）。

每一跳向 `nextNodeId` 发起一个下游 call 并等待结果；目标节点解开 RoutedCoreRequest，把原始 `CoreCallRequest` 交给本机 Core 执行（`core/crates/node/runtime/src/RuntimePeerService.rs:155`）。

每一跳经 `forwardWatch` 把订阅交给本跳 `WatchDistribution` 分发器：可共享的状态型 watch 只由首位观察者向 nextNodeId 打开物理下游订阅，后续同键观察者加入共享组，不可共享的仍独立打开；下游 `CoreEvent` 按顺序写给上游，上游关闭、下游完成或 Peer Link 断开时该跳释放对应订阅（`core/crates/node/runtime/src/route_forwarding.rs:159` `core/crates/node/runtime/src/watch_distribution.rs:26`）。

Binding 不参与普通 watch 转发；持久化聊天界面优先观察本地同步数据，明确观察某个 CoreNode 实时状态的 watch 才发送到该节点（`core/crates/node/runtime/src/CoreNodeRouter.rs:2453`）。

每一跳的 push 路由在打开时固定，并保持同一 `pushId` 内的 sequence 顺序；关闭上游 push 时，该跳关闭下游 push；路由中断返回流错误，不把同一个 push 静默改送另一节点（`core/crates/node/runtime/src/CoreNodeRouter.rs:55`）。

### 请求路由

本地 App 始终首先进入本机 `CoreNodeRouter`（`core/crates/application/core/src/lib.rs:266`）。

普通请求走 `GeneratedCoreRoute::Local` 留在本机 Core 执行（`core/crates/node/runtime/src/CoreNodeRouter.rs:441`）。

标注了 `Binding` 的请求经其 `key` 路由到目标 CoreNode（`core/crates/node/runtime/src/CoreNodeRouter.rs:443`）。

传输定向的 `CoreNode` 请求直接发往目标 `CoreNode`（`core/crates/node/runtime/src/CoreNodeRouter.rs:833`）。

聊天历史读取、配置编辑和其他持久化数据操作在本地 Core 执行，由持续同步传播；只有模型执行、工具循环、取消当前执行、实时执行状态和每会话上下文修订流进入 Binding 路由（`core/crates/runtime/application/src/services/ChatServiceCore.rs:962` `core/crates/runtime/application/src/services/ChatServiceCore.rs:3191`）。

整段会话删除属于本地持久化操作，删除所选会话及其后代组成的整棵子树，不要求存在 Binding，也不要求执行节点在线（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1613`）。

会话 ID 的删除是终态，由 SQL owner 在同一事务内删除历史并记录删除事实；迟到的消息、快照或 Binding 不能重建该 ID，新建或恢复会话必须使用新 ID（`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:407`）。

请求类型由真实 Core 方法上的 `operit_core_route` 注解声明，经 typed Core codegen 生成，不通过对象名、方法名或路径字符串猜测业务含义（`core/crates/node/route-macros/src/lib.rs:101`）。

Flutter、CLI 和其他客户端仍调用普通 Core 方法，不创建 Binding 引用路径（`core/crates/node/route-macros/src/lib.rs:99`）。

请求按注解声明的 binding 参数从 args 解析 Binding key；未标注的方法生成 `GeneratedCoreRoute::Local` 路由，始终留在本地 Core（`core/crates/node/runtime/build.rs:445`）。

### 切换边界与单一执行者

切换 CoreNode 直接携带当前运行上下文续接，不触发会话总结或上下文压缩，也不以压缩成功作为切换前提；切换前的生命周期只检查执行所有权（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`）。

CoreNode 切换的边界是：工具调用已经完成、工具结果已经持久化、下一轮模型请求尚未发起（`docs/core-node-space-binding-architecture.md:25`）。

Router 在比较写入前验证目标属于 Space 且路由可达（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1179`）。

`Binding` 的比较写入成功后，它就是新的唯一执行位置；后续持久化同步屏障或 continuation 失败必须返回明确错误，不自动把 `Binding` 改回源节点（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1260`）。

Agent 发起切换时，`Binding` 比较写入以当前 owner 为 expected；只有当前执行节点能够提交该切换，`chatId` 是其 key（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240`）。

旧节点观察到 Binding 已改变后不得继续下一轮模型请求（`docs/core-node-space-binding-architecture.md:27`）。

本机按 `chatId` 预留唯一执行 `generation`；进程内 active 表只记录正在执行的会话（`core/crates/persistence/store/src/ChatExecutionLease.rs:144`）。

assistant 消息带 `completedExecutionGeneration` 记录已完成代次；目标节点不得重复执行相同或更高代次（`core/crates/foundation/model/src/ChatMessage.rs:35`）。

正常完成时，业务变更与同步 payload 在同一个 SQL 事务内原子提交；执行门控按会话预留 generation（`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:827`）。

`Binding` Store 以不透明 key 存取记录，不读取任何 Chat 类型或表（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:18`）。

响应流属于一次用户发起的 execution，不属于执行 CoreNode；入口节点保持上游逻辑流，当前执行节点只产生该 execution 的后续事件（`docs/core-node-space-binding-architecture.md:38`）。

发生切换时，origin router 按新的 `Binding` 打开下一段 continuation，并把事件继续写入同一个上游 stream；多次切换不会形成 A -> B -> C 的永久转发链（`core/crates/node/runtime/src/CoreNodeRouter.rs:1390`）。

### 安全与成员边界

每一跳只接受已配对 Peer 的签名流量；收到 RoutedCoreRequest 后必须验证：当前节点属于 `spaceId`、上一跳属于 `spaceId`、`targetNodeId` 属于 `spaceId`、payload 类型允许在该 Peer Link 上转发（`core/crates/node/runtime/src/CoreNodeRouter.rs:818`）。

中间节点保留真实上一跳 `previousNodeId` 作为审计来源；目标 CoreNode 获得 origin nodeId，不能把所有多跳请求折叠成最后一个中继节点的控制者身份（`core/crates/node/runtime/src/CoreNodeRouter.rs:1897`）。

设备身份、配对 secret 和 Host 授权保持节点本地；`Space` 成员资格不授予其他节点直接读取本机文件或终端的能力，只有在该 CoreNode 上执行的 Agent 工具通过本机 HostManager 访问这些能力（`docs/core-node-space-binding-architecture.md:9`）。

### 必须保持的约束

一个 CoreNode 只有一个 `OperitApplication`（`core/crates/application/core/src/lib.rs:87`）和一个 `HostManager`（`core/crates/foundation/host-api/src/HostManager.rs:151`）。

`Binding` 只决定 chat 的下一步执行节点；`Binding` 改变不移动数据（`docs/core-node-space-binding-architecture.md:11`）。

工具结果持久化完成后才能交接下一轮模型调用（`docs/core-node-space-binding-architecture.md:25`）。

一个 chat 的同一执行轮次只有一个 CoreNode 可以推进（`docs/core-node-space-binding-architecture.md:3`）。

转发只复用已有 Link call/watch/push 身份：routed payload 保留原始请求，Push 使用 `pushId` 与有序 sequence（`core/crates/foundation/link/README.md:58`）。

两两配对仍是所有直接网络信任的基础（`docs/link-access-architecture.md:12`）。

路由解析完成后释放互斥锁，再等待网络响应（`core/crates/node/runtime/src/route_forwarding.rs:123`）。

`Binding` owner 不可达时，有效路由选本机执行但不改持久化归属；显式指定不可达设备仍返回明确错误（`core/crates/node/runtime/src/CoreNodeRouter.rs:461`）。

### 模块职责

| 模块 | 职责 |
| --- | --- |
| `operit-store` | 持久化层、DAO/repository、偏好存储与同步存储，包括 Binding 与各存储 owner 的提交（`core/CRATE_BOUNDARIES.md:15`） |
| `operit-link` | Core 值、请求、响应、事件与流的协议契约（`core/crates/foundation/link/README.md:3`） |
| node/peer-link | 只承载标准 Link 操作的传输契约，不做配对、授权、路由或持久化（`core/crates/foundation/link/README.md:47`） |
| `operit-node-runtime` | 路由、配对、已认证会话、Space 成员与对端连接生命周期（`core/crates/node/runtime/README.md:3`） |
| `operit-proxy-local` | 本机类型化代理与业务分发（`core/CRATE_BOUNDARIES.md:45`） |
| `operit-runtime` | 父编排 crate，装配 Host 能力、存储、工具、Provider、聊天服务与 UI 服务（`core/crates/runtime/application/README.md:3`） |
| `application` / core | 组装 runtime、proxy、node 成一棵 Core 树（`core/crates/README.md:21`） |

### Crate 边界

`operit-runtime` 是父编排 crate，拥有应用启动、服务装配、插件资产、偏好、工作区服务、聊天服务生命周期、Provider 支持实现和工具支持实现（`core/CRATE_BOUNDARIES.md:41`）。

子 crate 不得依赖 `operit-runtime`；`operit-runtime` 可以依赖全部子 crate（`core/CRATE_BOUNDARIES.md:66`）。

`operit-node-edge` 是轻量设备侧 Edge Core 节点，它不是架构文档定义的完整 `CoreNode` 组合（`core/CRATE_BOUNDARIES.md:51`）。

`HostManager` 拥有活动的宿主能力集和面向生命周期的宿主句柄；平台 crate 提供实现，运行时代码只看到显式 trait 与环境描述符（`core/CRATE_BOUNDARIES.md:140`）。

依赖方向是 `plugin-sdk/host-api` → `util` → `model` → `store` → `tools/local-models/providers/js-bridge` → `runtime` → `core-proxy/command-core`（`core/CRATE_BOUNDARIES.md:61`）。

`node` 域覆盖节点身份、配对、认证 peer link 及其传输、路由宏、节点路由、空间运行时与同步（`core/crates/README.md:15`）。

`application` 域是组装根，把 runtime、proxy、node 组装成一棵 Core 树（`core/crates/README.md:21`）。

## 关键符号

| 符号 | 职责 | 引用 |
| --- | --- | --- |
| `CoreNode` | 一个运行 Operit Core 的应用实例（架构概念，代码中无同名 struct） | `docs/core-node-space-binding-architecture.md:10` |
| `OperitApplication` | 单节点业务运行时 | `core/crates/runtime/application/src/core/application/OperitApplication.rs:110` |
| `LocalCoreProxy` | 本机类型化代理，包起 OperitApplication | `core/crates/proxy/local/src/lib.rs:38` |
| `HostManager` | 本节点宿主能力集 | `core/crates/foundation/host-api/src/HostManager.rs:151` |
| `CoreApplication` | 组装根，拥有一棵运行中的 Core 树 | `core/crates/application/core/src/lib.rs:70` |
| `CoreApplicationConfig` | 启动一棵 Core 树所需的宿主输入 | `core/crates/application/core/src/lib.rs:25` |
| `CoreNodeRouter` | 本机路由器，Binding 路由与 Space 路由的入口 | `core/crates/node/runtime/src/CoreNodeRouter.rs:69` |
| `CoreNodeLocalRuntime` | 本地 Core 能力容器，供服务端 Space 路由器使用 | `core/crates/node/runtime/src/CoreNodeRouter.rs:83` |
| `BindingRouteStatus` | 对话执行节点的状态提示 | `core/crates/node/runtime/src/CoreNodeRouter.rs:45` |
| `Binding` | 只决定一个业务 key 的下一次路由执行由哪个 CoreNode 完成 | `docs/core-node-space-binding-architecture.md:11` |
| `SpacePersistenceSyncService` | CoreNode 启动后长期运行的持久化同步服务 | `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237` |
| `RoutedCoreRequest<T>` | 经过 Peer Link 时附加的外层（旧文档称 RoutedLink） | `core/crates/foundation/link/src/protocol.rs:1075` |
| `RuntimeRemoteLinkService` | 加入与退出 Space 的普通 service call 所在服务 | `core/crates/application/core/src/lib.rs:283` |

## 调用链

### 组装一棵 Core 树

1. `CoreApplication` 的 `start` 从 `CoreApplicationConfig` 启动一棵 Core 树（`core/crates/application/core/src/lib.rs:84`）。
2. 先用 `config.hostManager` 创建 `OperitApplication` 并调用 `onCreate`，再由 `LocalCoreProxy::new` 包起它（`core/crates/application/core/src/lib.rs:87`）。
3. 从 `localClient` 取出 `coreNodeLocalRuntime`，据此新建 `CoreNodeRouter`，并把 `deviceToolService` 绑定到 `CoreNodeRouter`（`core/crates/application/core/src/lib.rs:175`）。
4. 用 `nodeRuntime` 与 `nodeRouter` 创建 `RuntimeRemoteLinkService` 作为访问服务（`core/crates/application/core/src/lib.rs:186`）。

### 请求进入 CoreNode

1. 本地 App 始终首先进入本机 `CoreNodeRouter`（`core/crates/application/core/src/lib.rs:266`）。
2. 普通请求走 `GeneratedCoreRoute::Local` 留在本机 Core 执行（`core/crates/node/runtime/src/CoreNodeRouter.rs:441`）。
3. 标注了 `Binding` 的请求经其 `key` 路由到目标 CoreNode（`core/crates/node/runtime/src/CoreNodeRouter.rs:443`）。
4. 传输定向的 `CoreNode` 请求直接发往目标 `CoreNode`（`core/crates/node/runtime/src/CoreNodeRouter.rs:833`）。

### 切换执行节点（10 步）

1. node-A 的模型产生 `switch_core` 目标标记（`core/crates/tool/services/src/ToolExecutionManager.rs:420`）。
2. node-A 验证 node-D 是可达的 Space 成员（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1179`）。
3. 工具结果持久化后才进入交接边界（`docs/core-node-space-binding-architecture.md:25`）。
4. 响应业务返回 `RouteChangeIntent`，只包含目标节点（`core/crates/tool/services/src/ToolExecutionManager.rs:429`）。
5. Router 比较写入 `Binding` 到 node-D，得到新的 generation 和 operation（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240`）。
6. Router 把提交的 `Binding` `operation` 安装到目标节点 node-D（`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1260`）。
7. node-D 应用 `Binding` operation 时不提前推进持久化同步时钟（`core/crates/persistence/store/src/CoreNodeBindingStore.rs:229`）。
8. node-D 等待本地副本覆盖交接要求的写入后再恢复执行（`docs/core-node-space-binding-architecture.md:28`）。
9. node-D 经 `afterChangeRoute` 加载已同步 assistant 消息并使用 switch_core 的工具结果发起下一轮模型请求（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1099`）。
10. node-D 的输出事件继续写入原来的逻辑响应流（`docs/core-node-space-binding-architecture.md:38`）。

## 来源

- docs/core-node-space-binding-architecture.md（50 行）
- docs/link-access-architecture.md（26 行）
- README.md（266 行）
- core/CRATE_BOUNDARIES.md（188 行）
- core/crates/README.md（26 行）
- core/crates/application/core/src/lib.rs（320 行，组装位置核实）
- core/crates/node/runtime/src/CoreNodeRouter.rs（6225 行，路由核实）
- core/crates/node/runtime/src/RuntimeRemoteLinkService.rs（1575 行，切换与成员核实）
- core/crates/node/runtime/src/SpacePersistenceSyncService.rs（2591 行，同步门控核实）
- core/crates/proxy/local/src/lib.rs（674 行）
- core/crates/foundation/host-api/src/HostManager.rs（711 行）
- core/crates/runtime/application/src/core/application/OperitApplication.rs（1859 行）
- core/crates/tool/services/src/tools/ToolRegistration.rs（1740 行，list_core_nodes 工具实现核实）
- core/crates/persistence/store/src/CoreNodeBindingStore.rs（414 行，Binding 记录核实）
- core/crates/foundation/link/src/protocol.rs（1295 行，RoutedCoreRequest 核实）
- core/crates/foundation/link/README.md（89 行）
