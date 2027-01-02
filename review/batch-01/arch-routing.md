---
title: 路由与转发
module: arch
platforms: [all]
sources: [docs/core-node-space-binding-architecture.md, docs/device-net-routing-distribution.md, docs/link-access-architecture.md, core/crates/node/runtime/src/CoreNodeRouter.rs, core/crates/node/runtime/src/route_forwarding.rs, core/crates/node/runtime/src/watch_distribution.rs, core/crates/node/runtime/src/RuntimeRemoteLinkService.rs, core/crates/tool/services/src/runtime_support.rs, core/crates/runtime/application/src/services/ChatServiceCore.rs, core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs, core/crates/foundation/link/src/protocol.rs, core/crates/node/runtime/src/peer/dispatch.rs, core/crates/persistence/store/src/CoreSpaceStore.rs, core/crates/foundation/link/README.md]
date: 2026-11-11
---

# 路由与转发

## 概述

一个设备空间（Space）里有多个地位对等的 CoreNode，监听、发起、保存与执行是不同角色。（docs/core-node-space-binding-architecture.md:13）
路由回答两个问题：一个聊天的下一步由哪个 CoreNode 执行，以及一条 Link 调用怎样逐跳到达那个节点。
分工是三层：[[arch-binding|Binding]] 决定执行节点，加权路由决定下一跳，转发层只给现有 Link 消息加一个 `RoutedCoreRequest<T>` 外层。
Space 定义成员和协作范围，加入空间不自动获得存储或系统权限。（docs/core-node-space-binding-architecture.md:9）
三个问题分开：Space 定协作范围，CoreNode 是运行 Core 的实例并使用所在设备的 Host 能力，Binding 定谁推进下一步。（docs/core-node-space-binding-architecture.md:10）

本页讲调用路由与 Binding。网络选路与实时分发的细节见 [[sync-routing|设备间路由与实时分发]]。

## AI 速览

- `RoutedCoreRequest<T>` — 转发外层，六字段：spaceId、originNodeId、targetNodeId、ttl、routeKind、payload；旧 RoutedLink 四字段图示已随架构文档缩减删除，新树无此类型
- `CoreNodeRouter` — 本地请求入口，选 Binding 目标并逐跳转发
- `WatchDistribution` — 已选路径上的共享 Watch 分发器，可共享的状态型 watch 同跳共用一条物理上游
- `CoreSpaceTopologyRecord` — 每节点发布的邻接与链路质量记录；旧 RouteTable 概念已不存在
- `CoreSpaceLinkAdvertisement` — 有向链路公告，含往返时延、丢包、拥塞
- `CoreSpaceRoutePlan` — 路由结果，只含 path 跳序列表；旧 RouteDecision 四字段已不存在
- `Binding` — 决定一个 chat 下一步在哪个 CoreNode 执行的不透明 key
- `CoreRouteResumeContext` — 交接时实际运输的运行上下文，含 runtimeChatHistory 等字段；旧 requiredClock 概念已不存在
- `effectiveBinding` — 本次请求的有效 Binding 解析，目标不可达时取本机且不改归属
- `resumeFromRouteContext` — 目标节点接收交接上下文并取得本地执行 lease 的入口
- `PeerRouter` — 认证会话到执行后端的共同边界
- `PeerLink` / `PeerConnection` — 认证连接承载；对外提供 connect/listen 与 send/receive/close
- `#[operit_core_route(...)]` — 真实 Core 方法上的路由声明
- `list_core_nodes` — 读取本机已同步 Space 成员视图的工具
- `switch_core` — 切换 Binding 目标节点的工具

主入口：本地 App 经本地 proxy 进入，Rust 路由调用进入本机 `CoreNodeRouter`。

数据流向：App → `CoreNodeRouter` → 普通请求走本地执行，Binding 请求按 key 到目标 CoreNode；跨节点时逐跳经 `RoutedCoreRequest<T>` 转发，响应沿原调用链返回。

## 核心机制

### 谁决定执行节点：Binding

`Binding` 把业务对象绑定到节点和执行代次，切换执行者只改变后续执行权，不搬迁副本。（docs/core-node-space-binding-architecture.md:11）
每个需要路由的业务 key 必须有一条 `Binding`；`Binding` 缺失时返回 `CORE_BINDING_NOT_FOUND`。（core/crates/node/runtime/src/CoreNodeRouter.rs:269）

聊天路由使用现有 `chatId` 作为 key，注解写 `binding = chatId`。（core/crates/runtime/application/src/services/ChatServiceCore.rs:962）
切换工具只需要目标节点：`switch_core` 的参数是 `node_id`。（core/crates/tool/services/src/tools/ToolRegistration.rs:244）
list_core_nodes 返回 `currentNodeId` 与 `nodes`，每项含 `reachable`、`canExecute`，多跳成员另有 `relayHops` 与 `relayPath`。（core/crates/tool/services/src/tools/ToolRegistration.rs:185、core/crates/tool/services/src/tools/ToolRegistration.rs:193、core/crates/tool/services/src/tools/ToolRegistration.rs:199）
`switch_core` 在调用时按同一份路由视图校验目标：`resolveSwitchCoreTarget` 要求目标是 Space 成员、当前可达且能承载 Core 执行，否则工具直接返回失败，而不是让切换在回合结束后异步落空。（core/crates/tool/services/src/tools/ToolRegistration.rs:1508、core/crates/tool/services/src/tools/ToolRegistration.rs:1514）

比较写入成功后，新的 `Binding` 就是新的唯一执行位置。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240）
后续同步屏障或 continuation 失败必须显式可见，不自动把 Binding 改回源节点；直接让旧端重跑会使通信故障变成重复的外部操作。（docs/core-node-space-binding-architecture.md:30）

### 请求从哪里进入路由：CoreNodeRouter

本地 App 经 `CoreApplication.localClient` 进入本地 proxy，Rust 路由调用经 route macro wrapper 与共享 route runtime 进入 `CoreNodeRouter`。（core/crates/application/core/README.md:21）
组合根创建 `LocalCoreProxy` 与 `CoreNodeRouter`，Host 表面不自行拼装运行时与路由部件。（core/crates/application/core/README.md:10）

只有标注 binding 或 target 的方法进入节点路由；生成路由表未命中的方法默认 `GeneratedCoreRoute::Local`，留在本地 Core。（core/crates/node/runtime/build.rs:442）
生成路由分三类：`Local`、`Node`（带 `nodeId`）、`Binding`（带 `key`）。（core/crates/node/runtime/src/lib.rs:8）

请求类型由真实 Core 方法上的 `operit_core_route` 声明（binding 或 target 加 permission），宏生成 wrapper，不通过对象名、方法名或路径字符串猜测业务含义。（core/crates/node/route-macros/src/lib.rs:101）
Binding key 从请求 args 的声明字段读取：`bindingKey` 缺失、为空或非字符串时返回 `CORE_BINDING_KEY_REQUIRED` 或 `CORE_BINDING_KEY_INVALID`。（core/crates/node/runtime/src/lib.rs:46、core/crates/node/runtime/src/lib.rs:61）

### 转发外层：RoutedCoreRequest

现有 CoreCallRequest、CoreWatchRequest、CorePushRequest、CoreEvent 和 CorePushItem 保持不变，转发只在 args 中嵌入路由外层。（core/crates/node/runtime/src/peer/dispatch.rs:1）
实际序列化契约是六字段的 `RoutedCoreRequest<T>`，含 `spaceId`、`originNodeId`、`targetNodeId`、`ttl`、`routeKind`、`payload`。（core/crates/foundation/link/src/protocol.rs:1082` `core/crates/foundation/link/src/protocol.rs:1076）
peer/dispatch.rs 的 `encodeRouted` 用完整的 `RoutedCoreRequest<T>` 编码请求。（core/crates/node/runtime/src/peer/dispatch.rs:20）
`payload` 是原 Link 请求，外层不另带聊天 id、绑定键、环境 id、文件路径或 Host 配置。（core/crates/foundation/link/src/protocol.rs:1083）

请求路径是 origin → 下一跳 → … → 目标 CoreNode，每跳由 `forwardCall`、`forwardWatch` 或 `forwardPush` 向下一跳提交。（core/crates/node/runtime/src/route_forwarding.rs:134、core/crates/node/runtime/src/route_forwarding.rs:159、core/crates/node/runtime/src/route_forwarding.rs:170）
响应沿正在等待的逐跳调用链返回，Watch 生命周期消息用 `CoreRequestId`，Push 用 `pushId` 和有序 `sequence`，不建立第二套流身份。（core/crates/foundation/link/README.md:61）

routeKind 有四种：`Target` 使用目标节点的本地对象地址，`SpaceRoute` 使用注解生成的 Space 地址，`SpaceBinding` 由接入 Router 解析 Binding 后按 SpaceRoute 继续执行，`BindingWatch`（带 `generation`）标识已解析的 Binding watch 段并跨全部跳保留 Binding 代次。（core/crates/foundation/link/src/protocol.rs:1063、core/crates/foundation/link/src/protocol.rs:1065、core/crates/foundation/link/src/protocol.rs:1068、core/crates/foundation/link/src/protocol.rs:1070）
逐跳只递减 `ttl`，originNodeId、最终 targetNodeId 和 routeKind 保留，并处理成员资格与撤销校验。（core/crates/node/runtime/src/CoreNodeRouter.rs:757）
路由元数据只在创建操作时提交；已打开的流保持所属会话和路由。（core/crates/foundation/link/README.md:58）

`target` 是稳定字符串地址，不是对象池下标。（core/crates/foundation/link/README.md:75）
本地 Proxy/SDK 使用 `core/<schema_key>`，Space route 使用 `space/<target_type>/<method>`；增删或重排声明不改变已有地址，改名是破坏性变更。（core/crates/foundation/link/README.md:76）

### 第一跳与路由失败

路由的第一跳从当前活跃直接 Peer 中选出：`nextActiveHopAvoiding` 取 `activePeerNodeIds` 并排除上一跳与已失败邻居，再取加权路由计划的第一跳。（core/crates/node/runtime/src/CoreNodeRouter.rs:769）
本机只发布自身邻接：`publishLocalAdjacency` 以当前活跃直连集替换本机拓扑记录，远端公告不能证明本机第一跳在线。（core/crates/persistence/store/src/CoreSpaceStore.rs:945）

`ttl` 每转发一次减一；`ttl` 为 0 时返回 `CORE_NODE_ROUTE_TTL_EXHAUSTED`，目标非 Space 成员或被撤销时返回明确成员错误。（core/crates/node/runtime/src/CoreNodeRouter.rs:747）
RoutedCoreRequest 的 ttl 初始值是 Space 成员数，允许遍历每个成员一次。（core/crates/node/runtime/src/CoreNodeRouter.rs:1836）
设备投影中非本机直连的连接状态标记为 `Announced`，表示由其所有者设备宣告、本机不能直接观察该链路。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:106）

转发先取得下一跳与转发后的请求，再等待下游响应，等待期间不持有路由锁。（core/crates/node/runtime/src/route_forwarding.rs:123）
`CoreNodeRouter` 的字段是 `bindingStore` 等句柄，没有全局 Core 互斥锁。（core/crates/node/runtime/src/CoreNodeRouter.rs:71）

### 加权路由：选代价最小的活跃路由

每个节点发布自己的邻接与链路质量到 `CoreSpaceTopologyRecord`（`peers` 与 `links`），路由据全部拓扑记录计算；旧 RouteTable 类型已不存在。（core/crates/persistence/store/src/CoreSpaceStore.rs:119）
路由表不是领域概念也不是持久实体：`routePlanInSpace` 在每次选路时对拓扑记录做运行时计算，结果是只含 path 的 `CoreSpaceRoutePlan`。（core/crates/persistence/store/src/CoreSpaceStore.rs:1124）
路由按有效边计算加权最短路径，等代价时先比第一跳、再比节点 id，取确定顺序。（core/crates/persistence/store/src/CoreSpaceStore.rs:1183）

每条活跃有向 Peer Link 发布一条 `CoreSpaceLinkAdvertisement`，含 `targetNodeId`、`channelEpoch`、`sequence`、`measuredAt`、`expiresAt`、`smoothedRttMs`、`lossPermille`、`congestionPermille`；源节点是拓扑记录的 nodeId，没有 sourceNodeId 字段。（core/crates/persistence/store/src/CoreSpaceStore.rs:69）
`channelEpoch` 取当前 channel 的 `generation`，`sequence` 随公告递增；当前发布时 `lossPermille` 与 `congestionPermille` 恒为 0，只有 `smoothedRttMs` 是实测。（core/crates/node/runtime/src/peer/mesh/topology.rs:95、core/crates/node/runtime/src/peer/mesh/topology.rs:101）

一条边参与选路当且仅当未过期、目标是当前 Space 成员、目标在发布者的 `peers` 中，且本地源端边还须是当前活跃直接 Peer。（core/crates/persistence/store/src/CoreSpaceStore.rs:1208）
路由器用 Dijkstra 在未过期的有向链路测量上求活跃第一跳与加权路由计划。（core/crates/persistence/store/src/CoreSpaceStore.rs:1095）
边代价 `linkCost` = 1000 + 10 * `smoothedRttMs` + 25 * `lossPermille` + 10 * `congestionPermille`。（core/crates/persistence/store/src/CoreSpaceStore.rs:1801）
边代价的系数是 `linkCost` 内的硬编码常量，不是协议字段。（core/crates/persistence/store/src/CoreSpaceStore.rs:1799）
等代价时保留字典序最小的第一跳（`candidateFirstHop` 小于既有第一跳才替换），使独立路由器收敛到同一条路径。（core/crates/persistence/store/src/CoreSpaceStore.rs:1230）
无可用计划时返回 `CORE_NODE_UNREACHABLE`，绝不凭成员关系或过期公告凭空造边。（core/crates/node/runtime/src/CoreNodeRouter.rs:794）

每次 call、Watch 打开或 Push 打开都重新计算下一跳；已打开的 Push session 固定在打开时解析的路由上。（core/crates/node/runtime/src/route_forwarding.rs:109）

承载层与 Operit 路由是两个独立的决策：底层网络解决两个地址之间怎样传递数据，Operit 决定经过哪些已认证成员、以及一份实时数据从哪里开始复制。（docs/device-net-routing-distribution.md:3）
device-net-routing-distribution.md 只讲设备网络的路由与分发，不定义设备角色、执行位置、身份或承载层使用的 NAT 穿透算法。（docs/device-net-routing-distribution.md:1）

### Call、Watch、Push 的转发规则

Call：每一跳向下一跳发起一个下游 call 并等待结果，目标节点校验入站路由后把原始 `CoreCallRequest` 交给本地执行，响应沿原调用栈逐跳返回。（core/crates/node/runtime/src/route_forwarding.rs:134）

Watch：每一跳经 `forwardWatch` 把订阅交给本跳 `WatchDistribution` 分发器，下游 `CoreEvent` 流返回给上游；未到达目标节点时继续 `forwardWatch`。（core/crates/node/runtime/src/route_forwarding.rs:159、core/crates/node/runtime/src/watch_distribution.rs:26）
普通 routed watch 按目标节点逐跳转发，不经 Binding；Binding watch 走 `watchBindingFlow`，按当前 owner 分段打开物理订阅，已解析段的 routeKind 为 `BindingWatch`（带 `generation`）。（core/crates/node/runtime/src/CoreNodeRouter.rs:1354、core/crates/foundation/link/src/protocol.rs:1070）

Push：路由在打开时固定目标 session（`CoreNodePushTarget`），同一 `pushId` 内 `nextSequence` 必须连续递增，关闭时关闭下游 session。（core/crates/node/runtime/src/CoreNodeRouter.rs:62）

### 分发与共享 Watch

新树没有 Unicast 或 SnapshotShared 分发类声明；共享上游成立与否看能否为新观察者提供完整起点（当前快照或完整回放）。（docs/link-access-architecture.md:17）
终端输出、工具执行事件、显式事件流和纯增量日志缺少完整起点，晚加入者只收到最后一个片段无法还原前面内容，这类序列须独立上游流，不共用上游。（docs/device-net-routing-distribution.md:38）
状态投影可共享上游：如当前设备列表，中继保留一份当前值并顺序应用 Delta，晚加入者先收到新的完整当前快照，再按顺序接收后续更新。（docs/device-net-routing-distribution.md:36）
状态型 watch 由 build.rs 生成的 `generated_space_state_watch` 按声明 kind 判定（`StateFlow` 的 watch 为状态型，显式 event 流不是，见 docs/device-net-routing-distribution.md:36）；两个请求参数相同不能推出它们拥有相同的订阅语义，空间、目标、下一跳及连接代次、路由种类及 Binding 代次、对象、属性和完整参数须兼容才可共享。（core/crates/node/runtime/build.rs:427）

共享 Watch 已落地为 watch_distribution.rs 的 `WatchDistribution`（`CoreNodeRouter` 的 `watches` 字段）：`forwardWatch` 交分发器 `open`，只合并已选路径上的公共段，不把两条独立直连强制改道；同键消费者共用一条物理上游，后续观察者先经 `node.space.watch` 的 `authorize` Call 由目标按其原始身份授权才获得事件，事件复制到各观察者独立的队列与请求编号，取消互不影响，最后一个离开才释放上游。（core/crates/node/runtime/src/watch_distribution.rs:26、core/crates/node/runtime/src/watch_distribution.rs:181、core/crates/node/runtime/src/CoreNodeRouter.rs:69、core/crates/node/runtime/src/route_forwarding.rs:159、core/crates/node/runtime/src/watch_distribution.rs:15、core/crates/node/runtime/src/watch_distribution.rs:146）
共享组以 `Group` 与 `Replay` 维护回放：State 保留一份当前快照，Prefix 保留内嵌流完整事件序列（上限 1024 个事件或 4 MiB，达限后释放回放缓存、新订阅从生产者重新取得完整起点）。（core/crates/node/runtime/src/watch_distribution.rs:35、core/crates/node/runtime/src/watch_distribution.rs:301）
Watch 的快照读取是单独的 `watchSnapshot` 操作，与打开订阅分开。（core/crates/foundation/link/README.md:23）
新树没有 PEER_WATCH_CONSUMER_SLOW 错误码；慢消费者耗尽自己的队列时分发器只关闭该观察者并记录原因，不让所有人一起等待，也不静默丢中间事件，链路中断不伪造 `Completed`。（core/crates/node/runtime/src/watch_distribution.rs:339、core/crates/node/runtime/src/watch_distribution.rs:356）

### 工具边界切换 CoreNode

切换 CoreNode 直接携带当前运行上下文续接；压缩上下文与交接两条件无关，不以压缩成功作为切换前提。（docs/core-node-space-binding-architecture.md:25）
切换必须位于工具结果持久化之后、下一轮模型请求开始之前。（docs/core-node-space-binding-architecture.md:25）

实际交接按提交调用链进行：先确认目标聊天上下文完整，再比较写入 Binding，安装 Binding operation 并异步调度聊天文件同步，最后调用 AfterChangeRoute。

先确认目标聊天上下文：非离线接管且目标不同于原归属时，RuntimeRemoteLinkService 在比较写入前调用 `prepareChatHandoff` 比较原归属与目标的物化聊天上下文，不一致时按原归属、目标顺序交换该聊天缺失的原始操作直至一致，源聊天缺失或目标上下文不完整则中止且不改变归属；聊天文件订阅改到 Binding 安装后异步调度，不阻塞接管。手动选择执行设备且原 owner 为不可达远端节点的离线接管跳过这一步。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1234、core/crates/node/runtime/src/SpacePersistenceSyncService.rs:663）
比较写入 Binding：`bindingStore.compareAndSet` 比较写入，提交后校验新归属等于目标节点。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240）
安装 Binding operation：`installRouteBindingOnTarget` 把 Binding operation 安装到目标节点，随后 `scheduleChatFiles` 异步调度目标的聊天文件订阅，失败只记日志、不撤销归属。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1259、core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1264）
调用 AfterChangeRoute：`callChatCoreLifecycle` 触发目标节点的 `AfterChangeRoute` 生命周期回调，传入交接上下文。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1286）
目标接收上下文：`resumeFromRouteContext` 接收 `CoreRouteResumeContext`。（core/crates/runtime/application/src/services/ChatServiceCore.rs:1015）
取得本地执行 lease：目标节点打开聊天历史，并通过 `beginChatExecution` 取得本地执行 lease。（core/crates/runtime/application/src/services/ChatModelBindingService.rs:24）
交给续接：目标节点把执行 lease 和交接上下文交给 `sendRoutedContinuation` 续接。（core/crates/runtime/application/src/services/ChatServiceCore.rs:1070）
续接使用上下文历史：目标节点续接时使用交接上下文中的 `runtimeChatHistory` 作为聊天历史发起下一轮。（core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:598）
续接前校验配置身份：配置身份校验只在 `extensionOwner` 不是 `MODEL_CONFIGURATION_OWNER` 时执行，要求 `extensionOwner` 及 `profile.id` 与交接上下文身份一致，否则返回错误。（core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:575）
`MODEL_CONFIGURATION_OWNER` 的值是 host.chat.model。（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:65）

实际运输的上下文：`CoreRouteResumeContext` 包含 `runtimeChatHistory`、`workspacePath`、`promptFunctionType`、`participantId` 等字段，没有 requiredClock 或 execution generation 参数。（core/crates/tool/services/src/runtime_support.rs:28）

交接需要两种证据：执行代次回答谁能继续，每次交接以原绑定为条件更新目标并递增代次；数据进度回答能否继续，目标须等本地副本覆盖交接要求的写入，收到交接消息本身不能推进同步时钟。（docs/core-node-space-binding-architecture.md:27）
assistant 消息带 `completedExecutionGeneration`；目标不能重复执行已经完成的代次，只比较节点名不足以区分 A 到 B 到 A 前后的两次执行。（core/crates/foundation/model/src/ChatMessage.rs:35）
旧执行者观察到代次变化就不能再发起下一轮；Binding watch 用 `bindingStillCurrent` 复查 `nodeId` 与 `generation` 仍为当前段。（core/crates/node/runtime/src/CoreNodeRouter.rs:1653）

用户订阅的是一次任务的结果；入口节点保持这条逻辑流，按新绑定接入下一段执行，多次交接不让旧执行者成为永久依赖。（docs/core-node-space-binding-architecture.md:38）

当前行为：Binding 目标不可达时，`effectiveBinding` 只把本次请求所读记录副本的 `nodeId` 改为本机，不提交 CAS、不持久化新归属、不递增 generation，所有权仍在原目标节点。（core/crates/node/runtime/src/CoreNodeRouter.rs:462）
持久化归属 `ownerNodeId` 与本次有效执行节点 `activeNodeId` 是两个字段，目标不可达时 `activeNodeId` 为本机，`ownerNodeId` 仍为原目标。（core/crates/node/runtime/src/CoreNodeRouter.rs:479）
设计约束：指定设备不可达时不能把请求改成本地执行，换路与换执行节点后果不同。（docs/link-access-architecture.md:24）
原节点离线时用户可把后续执行交给可达且有资格的成员；接管只能用已有副本、不自动续跑旧任务。（docs/core-node-space-binding-architecture.md:34）
当前行为与上述约束的偏差见“当前实现的偏差”一节。

### 安全与审计

每一跳校验入站路由：`spaceId` 须与本机一致，上一跳、origin 与 target 都须是 Space 成员且未被撤销，并判断本机是否为目标。（core/crates/node/runtime/src/CoreNodeRouter.rs:812）
`previousNodeId` 必须来自运行时认证、不能来自 peer endpoint 元数据或请求参数；目标同时获得 origin，不把多跳请求折叠成最后一个中继的身份。（core/crates/node/runtime/src/CoreNodeRouter.rs:1897）
身份是本地隔离边界，不同身份各自持有节点身份、配对关系、空间和业务数据。（docs/core-node-space-binding-architecture.md:13）
配对建立直接信任、加入空间决定协作范围，两者都不代替业务授权。（docs/link-access-architecture.md:12）

指定设备不可达时不能把请求改成本地执行。（docs/link-access-architecture.md:24）
通信层不能替用户重放一个结果未知的操作；对话执行权的改变必须遵守交接规则。（docs/link-access-architecture.md:24）

### 传输层：五种 transport 共用 Link 消息层

Link 的三个基础操作族是 Call、Watch、Push，生命周期消息不增加操作族。（core/crates/foundation/link/README.md:9）
五种 transport 是 HTTP、WebSocket、TCP、Serial、Bluetooth，都承载 PeerMessage 的标准 Link 信封；差别只在字节承载，不改变 Call、Watch、Push 的业务消息。（core/crates/foundation/link/README.md:47）
五种 transport 共用 `FramedPeerConnection` 的消息边界处理。（core/crates/node/peer-link/src/transport/stream.rs:32）
MessagePack 是产品 Link 的统一编码，没有编码协商、JSON 或 CBOR 传输。（core/crates/foundation/link/README.md:27）
PeerConnection 对外提供 `send`、`receive`、`close`。（core/crates/node/peer-link/src/lib.rs:113）
PeerLink 提供 `connect` 与 `listen`。（core/crates/node/peer-link/src/lib.rs:164、core/crates/node/peer-link/src/lib.rs:173）

Transport 只回答怎样传递字节，Peer 回答会话认证了哪个相邻节点，Router 回答操作应发往哪里、是否允许转发，目标业务与 Host 回答主体能否对资源执行动作。（docs/link-access-architecture.md:7）
`PeerRouter` 是认证会话到执行后端的共同边界：完整 Core 使用 `CoreNodeRouter`，设备 Edge 使用 `EdgePeerRouter`，两者使用同一个 Peer runtime，不另建 Edge 配对流程。（core/crates/node/runtime/README.md:96）

Binding 和持久化同步使用 `$node.sync` 的标准 Call 或 Push，经 Router 校验（同 Space 认证成员、storage-provider 权限）后交给 `validatePeerSyncRoute` 所在的分发模块。（core/crates/node/runtime/src/PeerSync.rs:5、core/crates/node/runtime/src/peer/sync_dispatch.rs:22）
Space 回连准入由 `spaceChannelScope` 集中判断。（core/crates/node/runtime/src/space_policy.rs:8）
`RoutingPolicy` 从控制日志读取成员、断开节点与中继权限。（core/crates/node/runtime/src/space_policy.rs:31）

监听能力由安装的 Host API 能力决定：`listenerCapabilities` 按 Host 的 httpServer、tcp、serial、bluetooth 能力拼装。（core/crates/node/peer-link/src/transport/mod.rs:48）
HTTP、WebSocket、TCP 监听共用同一 `networkServers` 注册表。（core/crates/node/peer-link/src/transport/mod.rs:133）

### 当前实现的偏差

旧 link-access-architecture.md 的待清理项清单已随文档缩减删除；当前偏差直接以源码为准，Transport 与共享 Link 客户端已覆盖 Call、Watch、Push 三个操作族。（core/crates/foundation/link/README.md:9）

| 问题 | 源码位置 | 影响 |
| --- | --- | --- |
| 不可达 Binding 改成本机 | `effectiveBinding`（core/crates/node/runtime/src/CoreNodeRouter.rs:462） | 本次请求的有效执行节点被静默替换；不符合指定设备不可达不得改本地执行的约束 |
| 部分路由失败后更换下一跳重发 | `forwardOperation`（core/crates/node/runtime/src/route_forwarding.rs:109） | 普通 target 可重提交；设备工具和 edge. 前缀 target 被排除，仍与禁止重放未知结果操作的约束有偏差 |
| 串口地址规范化包含平台判断 | `endpointKey`（core/crates/node/peer-link/src/transport/serial.rs:13） | Windows 端口规范化仍位于 transport，Host 边界未完全收敛 |

## 关键符号

- `RoutedCoreRequest<T>` — 实际序列化类型，六字段：spaceId、originNodeId、targetNodeId、ttl、routeKind、payload（core/crates/foundation/link/src/protocol.rs:1082）
- `CoreNodeRouter` — 本地请求入口与逐跳转发器（core/crates/node/runtime/src/CoreNodeRouter.rs:69）
- `WatchDistribution` — 已选路径上的共享 Watch 分发器，`forwardWatch` 的下游打开入口（core/crates/node/runtime/src/watch_distribution.rs:26、core/crates/node/runtime/src/route_forwarding.rs:159）
- `CoreSpaceTopologyRecord` — 每节点发布的邻接与链路质量记录（core/crates/persistence/store/src/CoreSpaceStore.rs:119）
- `CoreSpaceLinkAdvertisement` — 有向链路公告，含往返时延、丢包、拥塞（core/crates/persistence/store/src/CoreSpaceStore.rs:64）
- `CoreSpaceRoutePlan` — 路由结果，只含 `path` 跳序列表（core/crates/persistence/store/src/CoreSpaceStore.rs:98）
- `Binding` — 决定一个 chat 下一步在哪个 CoreNode 执行（docs/core-node-space-binding-architecture.md:11）
- `CoreRouteResumeContext` — 交接时实际运输的运行上下文，含 runtimeChatHistory 等字段（core/crates/tool/services/src/runtime_support.rs:27）
- `effectiveBinding` — 本次请求的有效 Binding 解析，目标不可达时取本机且不改归属（core/crates/node/runtime/src/CoreNodeRouter.rs:462）
- `resumeFromRouteContext` — 目标节点接收交接上下文并取得本地执行 lease（core/crates/runtime/application/src/services/ChatServiceCore.rs:1015）
- `PeerRouter` — 认证会话到执行后端的共同边界（core/crates/node/runtime/src/PeerRouter.rs:31）
- `PeerLink` / `PeerConnection` — 认证连接承载（core/crates/node/peer-link/src/lib.rs:100、core/crates/node/peer-link/src/lib.rs:134）
- `operit_core_route` — 真实 Core 方法上的路由声明宏（core/crates/node/route-macros/src/lib.rs:101）
- `coreNodeRouteState` — list_core_nodes 与 switch_core 共用的路由视图（core/crates/tool/services/src/runtime_support.rs:370）
- `resolveSwitchCoreTarget` — switch_core 目标校验（core/crates/tool/services/src/tools/ToolRegistration.rs:1514）
- `operit-store` — 共享存储原语、同步操作日志、Binding 与拓扑/路由计算（core/crates/persistence/store/README.md:1）
- node/runtime — 路由、配对、认证会话、Space 成员与 peer 连接生命周期（core/crates/node/runtime/README.md:3）
- `spaceChannelScope` — Space 回连准入的集中判断入口（core/crates/node/runtime/src/space_policy.rs:8）
- `RoutingPolicy` — 从控制日志读取成员、断开节点与中继权限（core/crates/node/runtime/src/space_policy.rs:31）

## 调用链

### 一次 Binding 路由的 Call

1. 本地 App 把请求交给本机 `CoreNodeRouter`。（core/crates/application/core/README.md:21）
2. 生成路由表按注解声明判断请求类型：未命中为 `GeneratedCoreRoute::Local`，标注 Binding 的请求读取 key 得到目标 CoreNode。（core/crates/node/runtime/build.rs:442）
3. CoreNodeRouter 用 Dijkstra 加权路由选出第一跳。（core/crates/persistence/store/src/CoreSpaceStore.rs:1095）
4. CoreNodeRouter 把请求包进 `RoutedCoreRequest<T>` 外层发往第一跳。（core/crates/foundation/link/src/protocol.rs:1082）
5. 每一跳校验 `spaceId` 与上一跳、origin、target 的成员资格。（core/crates/node/runtime/src/CoreNodeRouter.rs:812）
6. 每一跳向下一跳发起下游 call 并等待结果。（core/crates/node/runtime/src/route_forwarding.rs:134）
7. 目标节点校验入站路由后，把原始 CoreCallRequest 交给本地执行。（core/crates/node/runtime/src/CoreNodeRouter.rs:2037）
8. 响应沿正在等待的逐跳调用链返回，`CoreRequestId` 全程标识这次逻辑调用。（core/crates/foundation/link/README.md:61）

### 一次工具边界切换（switch_core）

1. node-A 的模型产生 switch_core 调用，参数为目标 `node_id`。（core/crates/tool/services/src/tools/ToolRegistration.rs:244）
2. node-A 用 `resolveSwitchCoreTarget` 验证目标是可达的 Space 成员且能承载执行。（core/crates/tool/services/src/tools/ToolRegistration.rs:1514）
3. 切换位于工具结果持久化之后、下一轮模型请求开始之前。（docs/core-node-space-binding-architecture.md:25）
4. Router 先调用 `prepareChatHandoff` 确认目标的物化聊天上下文与原归属一致（不一致时先交换该聊天缺失的原始操作），确认后才提交；聊天文件订阅在安装后异步调度，不阻塞接管。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1234、core/crates/node/runtime/src/SpacePersistenceSyncService.rs:663）
5. Router 用 `bindingStore.compareAndSet` 比较写入 Binding，提交成功后得到新的 generation 和 operation。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240）
6. Router 把 Binding operation 安装到目标节点，并以 `scheduleChatFiles` 异步调度目标的聊天文件订阅。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1259、core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1264）
7. Router 调用 `callChatCoreLifecycle` 触发 `AfterChangeRoute`，把交接上下文交给目标节点。（core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1286）
8. 目标节点的 `resumeFromRouteContext` 接收 `CoreRouteResumeContext`。（core/crates/runtime/application/src/services/ChatServiceCore.rs:1015）
9. 目标节点打开聊天历史，并通过 `beginChatExecution` 取得本地执行 lease。（core/crates/runtime/application/src/services/ChatModelBindingService.rs:24）
10. 目标节点把执行 lease 和交接上下文交给 `sendRoutedContinuation` 续接。（core/crates/runtime/application/src/services/ChatServiceCore.rs:1070）
11. 续接用交接上下文中的 `runtimeChatHistory` 作为聊天历史发起下一轮模型请求。（core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:598）
12. 目标节点的输出事件继续写入入口节点保持的逻辑响应流。（docs/core-node-space-binding-architecture.md:38）

### 一次共享 Watch 的打开

1. 共享上游成立与否看能否为新观察者提供完整起点（当前快照或完整回放），没有 Unicast/SnapshotShared 分发类声明。（docs/link-access-architecture.md:17）
2. 路由先照常校验成员、扣减 ttl 并选下一跳，再把 Watch 交 `WatchDistribution`；首位观察者向下一跳打开物理下游订阅，后续同键观察者加入共享组。（core/crates/node/runtime/src/watch_distribution.rs:181）
3. 后续观察者经 `node.space.watch` 的 `authorize` Call 由目标按其原始身份授权，授权通过才获得事件。（docs/device-net-routing-distribution.md:34）
4. 状态型晚加入者先收到中继保留的当前快照，之后与原观察者接收相同的更新；事件复制到各观察者独立的队列与请求编号。（docs/device-net-routing-distribution.md:36）
5. 慢消费者耗尽自己的队列时只关闭该观察者并记录原因，不让所有人一起等待；最后一个消费者离开才释放上游。（docs/device-net-routing-distribution.md:30）

## 来源

- `docs/core-node-space-binding-architecture.md`（50 行）
- `docs/device-net-routing-distribution.md`（40 行）
- `docs/link-access-architecture.md`（26 行）
- `core/crates/node/runtime/src/CoreNodeRouter.rs`（6225 行）
- `core/crates/node/runtime/src/route_forwarding.rs`（180 行）
- `core/crates/node/runtime/src/watch_distribution.rs`（422 行）
- `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs`（1575 行）
- `core/crates/tool/services/src/runtime_support.rs`（920 行）
- `core/crates/runtime/application/src/services/ChatServiceCore.rs`（4782 行）
- `core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs`（1669 行）
- `core/crates/foundation/link/src/protocol.rs`（1295 行）
- `core/crates/node/runtime/src/peer/dispatch.rs`（464 行）
- `core/crates/persistence/store/src/CoreSpaceStore.rs`（3190 行）
- `core/crates/foundation/link/README.md`（89 行）
- `core/crates/tool/services/src/tools/ToolRegistration.rs`（1740 行）
- `core/crates/node/runtime/src/lib.rs`（219 行）
- `core/crates/node/route-macros/src/lib.rs`（1035 行）
- `core/crates/node/runtime/build.rs`（712 行）
- `core/crates/node/peer-link/src/lib.rs`（298 行）
- `core/crates/node/peer-link/src/transport/mod.rs`（216 行）
- `core/crates/node/runtime/src/space_policy.rs`（61 行）
- `core/crates/node/runtime/src/peer/sync_dispatch.rs`（143 行）
- `core/crates/node/runtime/src/peer/mesh/topology.rs`（211 行）
- `core/crates/application/core/README.md`（28 行）
- `core/crates/application/core/src/lib.rs`（320 行）
- `core/crates/node/runtime/README.md`（198 行）
- `core/crates/persistence/store/README.md`（120 行）
- `core/crates/foundation/model/src/ChatMessage.rs`（146 行）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（2591 行）
- `core/crates/node/peer-link/src/transport/serial.rs`（244 行）
- `core/crates/node/peer-link/src/transport/stream.rs`（821 行）
