---
title: Binding
module: arch
platforms: [all]
sources: [docs/core-node-space-binding-architecture.md, docs/link-access-architecture.md, core/crates/persistence/store/src/CoreNodeBindingStore.rs, core/crates/persistence/store/src/SyncOperationStore.rs, core/crates/persistence/store/src/repository/ChatHistoryManager.rs, core/crates/persistence/store/src/sync/SqlChatSyncStore.rs, core/crates/persistence/store/src/ChatExecutionLease.rs, core/crates/node/runtime/src/RuntimeRemoteLinkService.rs, core/crates/node/runtime/src/CoreNodeRouter.rs, core/crates/node/route-macros/src/lib.rs, core/crates/node/runtime/build.rs, core/crates/runtime/application/src/services/ChatServiceCore.rs, core/crates/runtime/application/src/services/ChatModelBindingService.rs, core/crates/tool/services/src/runtime_support.rs, core/crates/tool/services/src/tools/ToolRegistration.rs, core/crates/tool/services/src/ToolExecutionManager.rs, core/crates/proxy/local/src/lib.rs, core/crates/foundation/model/src/ChatMessage.rs, core/crates/provider/services/src/chat/config/SystemToolPrompts.rs]
date: 2026-11-11
---

# Binding

## 概述

Binding 是一条记录：一个不透明的业务 key 对应的下一次路由执行由哪个 CoreNode 完成。`docs/core-node-space-binding-architecture.md:11`

Binding 由 `key`、`nodeId`、`generation` 三个字段组成。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`

Binding 层不知道 `key` 是否来自聊天、任务或其他业务对象；聊天路由直接使用现有 `chatId` 作为 `key`。`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:2441` `core/crates/runtime/application/src/services/ChatServiceCore.rs:962`

Binding 不表示业务数据位于目标节点。`docs/core-node-space-binding-architecture.md:11`

同一个 Agent 的不同聊天可以绑定不同 CoreNode；切换 Binding 不移动 Agent，也不移动其对话。`docs/core-node-space-binding-architecture.md:11`

Binding 是 [[arch-corenode|CoreNode]] 与 [[arch-space|Space]] 之间的执行指向：Space 把多个已配对 CoreNode 组成同一个持续同步网络，Binding 决定一个聊天的下一步在哪个 CoreNode 执行，实时转发层把调用送到该节点。

## AI 速览

核心符号：

- `CoreNodeBindingRecord` — Binding 的持久化记录：`key`、`nodeId`、`generation` 三个字段。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`
- `CoreNodeBindingStore` — 持久化 Binding 记录的存储，以公共同步日志为后盾。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:35`
- `CoreNodeBindingCommit` — 一次已提交的 Binding 变更：变更后的记录与持久化它的同步操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:28`
- `BINDING_SYNC_DOMAIN` — Binding 记录的同步域，值为 `binding`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:15`
- `create` — 为新业务 key 创建初始 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:76`
- `generation` — 初始 Binding 的 generation 为 1。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:96`
- `compareAndSet` — 以当前值比较写入的方式原子切换 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:131`
- `binding` — 读取一个 key 的当前 Binding 记录，不存在时报错。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:55`
- `delete` — 退役一个 key，即使其 Binding 尚未到达。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:117`
- `applySyncedOperation` — 应用已同步的 Binding 操作，不产生新的本地操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:201`
- `applyImmediateOperation` — 应用直接传输的 Binding 操作，不推进持久化同步时钟。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:212`
- `changeRoute` — 交接主线：校验目标；非离线接管时调用 BeforeChangeRoute 并确认目标聊天上下文完整，离线接管跳过这两步；比较写入提交 Binding、安装 Binding 到目标并异步调度聊天文件同步，有续接上下文时调用 AfterChangeRoute。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1151`
- `requestChangeRoute` — 提交 Binding 变更、在目标安装 Binding 并在目标恢复执行。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1128`
- `CoreRouteResumeContext` — 交接运输的上下文，包含 runtimeChatHistory 等字段。`core/crates/tool/services/src/runtime_support.rs:27`
- `resumeFromRouteContext` — 目标接收上下文并取得本地执行 lease。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1015`
- `beforeChangeRoute` — Binding 移动前校验执行归属。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`
- `effectiveBinding` — 目标不可达时选本机执行，不改动归属。`core/crates/node/runtime/src/CoreNodeRouter.rs:462`

主入口：`CoreNodeBindingStore::compareAndSet`（比较写入切换 Binding）与 `CoreNodeBindingStore::create`（新建 Binding）。

数据流向：Binding 记录以 `upsert` 或 `delete` 操作写进公共同步日志的 `binding` 域，经 Space 持久化同步复制到获准成员，各节点按最新操作物化当前记录。

## 核心机制

### key 的含义

Binding 的 `key` 是业务方法声明的不透明 key，Binding 层不解释它的业务含义。聊天路由直接使用现有 `chatId` 作为 `key`，但该含义只存在于 Chat 业务代码和方法注解中。`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:2441` `core/crates/runtime/application/src/services/ChatServiceCore.rs:962`

Agent 在当前工具调用上下文中已经拥有 `chatId`，因此切换工具只需要目标设备引用 `node_id`。`core/crates/runtime/application/src/services/ChatServiceCore.rs:962` `core/crates/tool/services/src/tools/ToolRegistration.rs:224`

Binding 不表示业务数据位于目标节点；Agent、聊天、消息、记忆、工具结果、配置和 Binding 本身都由 Space 持久化同步服务复制到获准参与业务存储的成员。`docs/core-node-space-binding-architecture.md:13`

### generation 单调递增

创建可执行聊天时，Chat 仓库为新聊天单独写入以 chatId 为 key 的初始 Binding。`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:2441`

实际切换到不同目标并提交成功时，新记录的 `generation` 为当前记录的 `generation` 经 `checked_add(1)` 递增；溢出时返回 `Binding generation overflow` 错误，不提交新记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`

新文档把执行代次单调递增列为交接规则，generation 同时区分目标节点即将执行的续接。`docs/core-node-space-binding-architecture.md:27` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`

存储层印证这一规则：初始 Binding 的 `generation` 为 1。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:96`

校验规则要求 Binding 的 `generation` 必须为正数。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:394`

新文档要求目标不能重复执行已经完成的代次；已完成相同或更高代次时不重复调用模型或工具。`docs/core-node-space-binding-architecture.md:27`

### 比较写入与冲突

`compareAndSet` 以当前值比较写入的方式原子切换 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:131`

当前 `nodeId` 与 `expectedNodeId` 不一致时，比较写入返回 `Binding conflict` 错误。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:144`

目标与当前相同时，比较写入直接返回已发布路由快照中当前记录与其 `operation` 的克隆，不写入新记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:149` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:28`

Binding 的冲突顺序复用同步操作的确定性全序（createdAt、originDeviceId、sequence）；同步元数据不是 Binding 的业务字段，记录本身只有 key、nodeId、generation。`core/crates/persistence/store/src/SyncOperationStore.rs:357` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`

物化由 `loadBindings` 在一个日志回合内读取并发布（承接已删除的 materializeBindingRecords 与 bindingOperations）：每个 `entityId` 只取按 `bindingOperationOrder` 排序的最新操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:282` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:306`

只有 `operation` 为 `upsert` 的操作才成为当前 Binding 记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:373`

每个需要路由的业务 key 必须有一条 Binding。Binding 缺失时返回 Binding does not exist 错误，切换目标非 Space 成员时返回明确错误。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:55` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1167`

### 切换边界与续接

切换 CoreNode 直接携带当前运行上下文续接；压缩上下文与交接条件无关，不以会话总结或上下文压缩为前提。`docs/core-node-space-binding-architecture.md:25`

CoreNode 切换必须发生在工具调用已经完成、工具结果已经持久化、下一轮模型请求尚未发起的边界。`docs/core-node-space-binding-architecture.md:25`

运行时切换流程：changeRoute 先校验目标属 Space、具备执行能力且可达，非离线接管且目标不同于原归属时先确认目标聊天上下文完整，再比较写入得到新的 `generation` 和操作，把 Binding operation 安装到目标并异步调度聊天文件同步，最后在目标恢复执行。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1151` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`

新文档以数据进度表述同步屏障（旧 requiredClock 表述已删）：目标须等本地副本覆盖交接要求的写入再恢复，收到交接消息本身不能推进同步时钟；执行代次来自 Binding 条件更新，不复用模型进程内部的执行或轮次身份。`docs/core-node-space-binding-architecture.md:28`

运行时交接不靠 requiredClock 字段：交接运输的 `CoreRouteResumeContext` 包含 `runtimeChatHistory` 等字段，不含 requiredClock 或 execution generation 参数，数据进度由交接前的聊天上下文完整性确认把关。`core/crates/tool/services/src/runtime_support.rs:27` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:663`

changeRoute 在比较写入前验证目标属于 Space、具备 runtime.execute 且 Link 路由可达；比较写入成功后目标就是新的唯一执行位置，后续安装或恢复失败不自动把 Binding 改回源节点。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1209`

原节点离线时，用户可以把后续执行交给可达且有资格的成员做离线接管；接管只用已有副本，不自动续跑旧任务。`docs/core-node-space-binding-architecture.md:34`

当前实现与该规定不一致：目标不可达时 `effectiveBinding` 只把所读记录副本的 `nodeId` 改为本机，不提交 CAS、不持久化新归属、不递增 generation。`core/crates/node/runtime/src/CoreNodeRouter.rs:462`

该行为与 link-access 文档的禁止回退约束不一致：本次请求的有效执行节点被静默替换。`core/crates/node/runtime/src/CoreNodeRouter.rs:462`

link-access-architecture.md 要求指定设备不可达时不能把请求改成本地执行，必须保持目标语义。`docs/link-access-architecture.md:24`

### 单一执行者

执行代次区分先后执行：旧执行者观察到代次变化后不能再发起下一轮，目标不能重复执行已完成代次；本机同一聊天同时只允许一个执行 lease，只有当前执行节点能够提交 Agent 发起的切换。`docs/core-node-space-binding-architecture.md:27` `core/crates/persistence/store/src/ChatExecutionLease.rs:59`

assistant 消息段、结构化 parts、chat metadata 与同步操作在同一个 SQLite 事务内提交，消息记录带 `completedExecutionGeneration`；Binding Store 只处理不透明 key，不读取 Chat 类型或表。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:1631` `core/crates/foundation/model/src/ChatMessage.rs:35`

### 哪些请求走 Binding 路由

Binding 路由覆盖面由方法注解决定：除发送、取消与实时执行状态外，聊天消息流、消息编辑删除与聊天配置等带 `binding = chatId` 注解的方法也经 Binding 路由，未注解的方法在本地 Core 执行。`core/crates/runtime/application/src/services/ChatServiceCore.rs:2814` `core/crates/runtime/application/src/services/ChatServiceCore.rs:1482`

整段会话删除在本地 Core 执行，不要求执行节点在线；删除范围是所选会话及其后代组成的整棵子树，删除成功后逐个退役子树内各会话的 Binding，Binding 尚未到达也可退役。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1613`

请求类型由真实 Core 方法上的 `operit_core_route` 注解声明，经宏展开与 typed Core codegen 生成路由目录。`core/crates/node/route-macros/src/lib.rs:101` `core/crates/node/runtime/build.rs:10`

### Agent 的切换工具

`list_core_nodes` 读取本机 `coreNodeRouteState` 返回的 Space 成员与当前路由可达性，不直接查询远端节点。`core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:816` `core/crates/node/runtime/src/CoreNodeRouter.rs:1673`

成员 `reachable` 与路由器同一实时视图：本机或当前 Peer Link 图能解析出路由计划（含直连的 1 跳）即为可达。`core/crates/node/runtime/src/CoreNodeRouter.rs:1688`

`switch_core` 在调用时按同一份路由视图校验目标：目标不是 Space 成员、当前不可达或不具备执行能力时，工具直接返回失败。`core/crates/tool/services/src/tools/ToolRegistration.rs:1529`

目标引用按精确 ID、精确名称、大小写不敏感名称、唯一前缀的顺序解析，重名或前缀歧义时返回候选列表而不猜测。`core/crates/tool/services/src/runtime_support.rs:209`

`BindingRouteStatus` 同时报告持久化归属（ownerNodeId、ownerReachable）与当前路由选中设备（activeNodeId）和 generation。`core/crates/node/runtime/src/CoreNodeRouter.rs:45`

### 存储操作与校验

`createLocal` 创建以本机 CoreNode 为初始目标的 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:102`

`delete` 退役一个 key，即使其 Binding 尚未到达，也不需要其执行节点。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:117`

`applyBootstrapOperation` 应用 Space 启动引导的 Binding 操作且不做本地冲突过滤。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:207`

`validateBindingOperation` 要求 `domain` 为 binding、`entityType` 为 binding、`operation` 为 `upsert` 或 `delete`、`semantics` 为 `EntityState`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:373`

`delete` 操作的 `payload` 必须为 null。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:383`

upsert 操作的 `payload` 中 `binding.key` 必须与 `entityId` 一致。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:390`

`validateBindingKey` 要求 `key` 去空白后非空。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:401`

`validateBindingNodeId` 要求 `nodeId` 去空白后非空。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:409`

## 关键符号

- `Binding` — 记录：key 对应的下一次路由执行由哪个 CoreNode 完成；字段为 `key`、`nodeId`、`generation`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`
- `CoreNodeBindingStore` — 持久化 Binding 记录的存储，以公共同步日志为后盾。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:35`
- `CoreNodeBindingRecord` — Binding 的持久化记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`
- `CoreNodeBindingCommit` — 一次已提交的 Binding 变更。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:28`
- `BINDING_SYNC_DOMAIN` — 同步域常量，值为 `binding`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:15`
- `create` — 为新业务 key 创建初始 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:76`
- `createLocal` — 创建以本机 CoreNode 为初始目标的 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:102`
- `binding` — 读取一个 key 的当前 Binding 记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:55`
- `bindingOptional` — 初始化路由快照后读取一个 key 最新已发布的 Binding 记录，不等待进行中的日志写入，不存在时返回空。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:66`
- `contains` — 报告一个 key 是否已有持久化的当前记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:71`
- `compareAndSet` — 以当前值比较写入的方式原子切换 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:131`
- `delete` — 退役一个 key。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:117`
- `applySyncedOperation` — 应用已同步的 Binding 操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:201`
- `applyBootstrapOperation` — 应用 Space 启动引导的 Binding 操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:207`
- `applyImmediateOperation` — 应用直接传输的 Binding 操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:212`
- `loadBindings` — 在一个日志回合内从公共同步日志读取并发布全部当前 Binding（承接已删除的 materializeBindingRecords 与 bindingOperations）。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:282` `core/crates/persistence/store/src/CoreNodeBindingStore.rs:306`
- `validateBindingOperation` — 校验 Binding 操作的完整契约。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:373`
- `list_core_nodes` — Agent 获取精确节点 ID 的工具，读本机成员与可达性视图。`core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:816` `core/crates/node/runtime/src/CoreNodeRouter.rs:1673`
- `switch_core` — Agent 切换执行节点的工具，调用时校验目标。`core/crates/tool/services/src/tools/ToolRegistration.rs:1529`
- `BindingRouteStatus` — 持久化归属与当前路由选中设备的状态。`core/crates/node/runtime/src/CoreNodeRouter.rs:45`
- 数据进度屏障 — 新文档表述：目标等本地副本覆盖交接要求的写入再恢复；旧 requiredClock 符号在新树源码与文档中已不存在。`docs/core-node-space-binding-architecture.md:28`
- `changeRoute` — 交接主线：校验目标；非离线接管时调用 BeforeChangeRoute 并确认目标聊天上下文完整，离线接管跳过这两步；比较写入提交 Binding、安装 Binding 到目标并异步调度聊天文件同步，有续接上下文时调用 AfterChangeRoute。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1151`
- `requestChangeRoute` — 提交 Binding 变更、在目标安装 Binding 并在目标恢复执行。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1128`
- `CoreRouteResumeContext` — 交接运输的上下文，包含 runtimeChatHistory 等字段。`core/crates/tool/services/src/runtime_support.rs:27`
- `resumeFromRouteContext` — 目标接收上下文并取得本地执行 lease。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1015`
- `beforeChangeRoute` — Binding 移动前校验执行归属。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`
- `effectiveBinding` — 目标不可达时把记录副本的 nodeId 改为本机，不改动归属。`core/crates/node/runtime/src/CoreNodeRouter.rs:462`

## 调用链

本地请求经本机 CoreNodeRouter 分发：普通请求走 `LocalCoreProxy`；带注解的 Binding 请求按 key 路由到目标 CoreNode。`core/crates/proxy/local/src/lib.rs:38` `core/crates/node/runtime/src/CoreNodeRouter.rs:439`

一次 switch_core 交接的流程（chat-1 的 Binding 从 node-A 切到 node-D）。第 1–4 步为工具调用与意图生成，第 5 步起为运行时 changeRoute 的实际调用链：

1. node-A 的模型产生 switch_core 工具调用，参数为目标设备引用 `node_id`。`core/crates/tool/services/src/tools/ToolRegistration.rs:224`
2. `switch_core` 调用时验证 node-D 是可达且可执行的 Space 成员，未知或歧义引用直接失败。`core/crates/tool/services/src/tools/ToolRegistration.rs:1529`
3. 本轮工具结果持久化、下一轮模型请求尚未发起的边界上才移动 Binding，实际移动在本轮结束后进行。`docs/core-node-space-binding-architecture.md:25` `core/crates/tool/services/src/tools/ToolRegistration.rs:248`
4. 运行时从成功的 `switch_core` 结果构建只包含目标 nodeId 的 `RouteChangeIntent`。`core/crates/tool/services/src/ToolExecutionManager.rs:422`
5. changeRoute 校验 node-D 属于当前 Space 的成员列表。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1165`
6. changeRoute 校验 node-D 具备 `runtime.execute` 能力。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1172`
7. changeRoute 校验 node-D 可达，目标不是本机且 Link 不可达时返回错误。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1180`
8. 非离线接管时，changeRoute 在比较写入前调用 `BeforeChangeRoute` 生命周期回调；离线接管（无续接上下文、原归属非本机且不可达，`offlineTakeover`）跳过该回调。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1186` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1192`
9. 非离线接管且目标不同于原归属时，changeRoute 先以 60 秒上限（`CORE_ROUTE_SYNC_TIMEOUT`）调用 `prepareChatHandoff`：比较原归属与目标的物化聊天上下文，不一致时按原归属、目标的顺序交换该聊天缺失的原始操作直至一致，源聊天缺失、目标上下文不完整或超时都不改变归属；聊天文件订阅不在这一步做，改到 Binding 安装后异步调度，不阻塞接管。离线接管跳过这一步。随后提交比较写入。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1234` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:50` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:663`
10. changeRoute 通过 `bindingStore.compareAndSet` 提交切换，得到新的 generation 和 operation。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240`
11. changeRoute 调用 `installRouteBindingOnTarget`，把已提交的 Binding operation 安装到 node-D，随后以 `scheduleChatFiles` 异步调度 node-D 的聊天文件订阅，调度或订阅失败只记日志、不撤销已安装的归属。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1259` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1264`
12. `installRouteBindingOnTarget` 在目标安装该操作，不推进持久化同步时钟。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1313`
13. changeRoute 调用 `AfterChangeRoute` 生命周期回调，把 CoreRouteResumeContext 送到 node-D。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1288`
14. node-D 的 `afterChangeRoute` 接收 `CoreRouteResumeContext`。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1100`
15. afterChangeRoute 调用 `resumeFromRouteContext`，由目标恢复聊天。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1109`
16. resumeFromRouteContext 经 `ChatModelBindingService::beginExecution` 先校验已存模型选择、再调 `beginChatExecution` 取得本地执行 lease。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1049` `core/crates/runtime/application/src/services/ChatModelBindingService.rs:25` `core/crates/runtime/application/src/services/ChatModelBindingService.rs:25`
17. resumeFromRouteContext 经 `sendRoutedContinuation` 发送路由续接。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1070`

## 来源

- `docs/core-node-space-binding-architecture.md`（50 行，100% 已读）
- `docs/link-access-architecture.md`（26 行，100% 已读）
- `core/crates/persistence/store/src/CoreNodeBindingStore.rs`（414 行，100% 已读）
- `core/crates/persistence/store/src/SyncOperationStore.rs`（2996 行；`SyncOperationOrder` :357 已读）
- `core/crates/persistence/store/src/repository/ChatHistoryManager.rs`（2518 行；`createBinding` :2441、`deleteChatHistory` :1859 已读）
- `core/crates/persistence/store/src/sync/SqlChatSyncStore.rs`（1938 行；`commitAssistantMessageSegment` :312 已读）
- `core/crates/persistence/store/src/ChatExecutionLease.rs`（244 行；`admit` :59 已读）
- `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs`（1575 行；交接路径节选已读：`changeRoute` :1151、`installRouteBindingOnTarget` :1313）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（2591 行；`prepareChatHandoff` :663、`scheduleChatFiles` :715 已读）
- `core/crates/node/runtime/src/CoreNodeRouter.rs`（6225 行；`BindingRouteStatus` :45、`routeNodeId` :439、`effectiveBinding` :462、`coreNodeRouteState` :1673 已读）
- `core/crates/node/route-macros/src/lib.rs`（1035 行；`operit_core_route` :101 已读）
- `core/crates/node/runtime/build.rs`（712 行；路由注解扫描 :10 已读）
- `core/crates/runtime/application/src/services/ChatServiceCore.rs`（4782 行；`resume` 注解 :962、`resumeFromRouteContext` :1015、`beforeChangeRoute` :1084、`deleteChatHistory` :1613、`chatMessagesFlow` :2814 已读）
- `core/crates/runtime/application/src/services/ChatModelBindingService.rs`（156 行；`beginExecution` :18 已读）
- `core/crates/tool/services/src/runtime_support.rs`（920 行；`CoreRouteResumeContext` :27、`resolveNodeReference` :209 已读）
- `core/crates/tool/services/src/tools/ToolRegistration.rs`（1740 行；`ListCoreNodes` :170、`SwitchCore` :217、`resolveSwitchCoreTarget` :1514 已读）
- `core/crates/tool/services/src/ToolExecutionManager.rs`（750 行；`routeChangeIntentForResult` :422 已读）
- `core/crates/proxy/local/src/lib.rs`（674 行；`LocalCoreProxy` :38 已读）
- `core/crates/foundation/model/src/ChatMessage.rs`（146 行；`completedExecutionGeneration` :35 已读）
- `core/crates/provider/services/src/chat/config/SystemToolPrompts.rs`（915 行；`list_core_nodes` :816 已读）
