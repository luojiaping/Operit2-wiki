---
title: Space
module: arch
platforms: [all]
sources: [docs/core-node-space-binding-architecture.md, docs/sync-architecture.md, core/crates/persistence/store/src/CoreSpaceStore.rs, core/crates/persistence/store/src/sync/mod.rs, core/crates/node/runtime/src/SpacePersistenceSyncService.rs, core/crates/node/runtime/src/peer/space_join.rs, core/crates/node/runtime/src/peer/space_reconcile.rs]
date: 2026-11-11
---

# Space

## 概述

Space 是节点成员、路由和持久化同步的范围：它把多个已配对的 `CoreNode` 组成同一个持续同步网络。它不是执行容器，不拥有 Agent、聊天或运行时。`docs/core-node-space-binding-architecture.md:9`

Space 定义成员和协作范围，加入空间不自动获得存储或系统权限；空间中获准提供存储的成员复制业务数据。`docs/core-node-space-binding-architecture.md:9`

Space 不表达执行位置，也不表达数据归属；业务副本由具备 `storage.provide` 且实际提供 Core 存储服务的成员保存和同步。执行位置的决定属于 [[arch-binding|Binding]]。`core/crates/node/runtime/src/peer/sync_dispatch.rs:136`

一句话定位：Space 是协作范围，不是执行位置、不是数据归属、不是执行容器。`docs/core-node-space-binding-architecture.md:9`

## AI 速览

- `Space` — 节点成员、路由和持久化同步的范围；不是执行容器，不拥有 Agent、聊天或运行时。`docs/core-node-space-binding-architecture.md:9`
- `spaceId` — Space 的标识。`core/crates/persistence/store/src/CoreSpaceStore.rs:27`
- `members` — Space 的成员集合，元素为 `nodeId`。`core/crates/persistence/store/src/CoreSpaceStore.rs:30` `core/crates/persistence/store/src/CoreSpaceStore.rs:91`
- `CoreNode` — 运行 Operit Core 的应用实例；Space 的成员。`docs/core-node-space-binding-architecture.md:10`
- `Binding` — 把业务对象绑定到节点和执行代次；切换执行者只改变后续执行权，不搬迁副本。`docs/core-node-space-binding-architecture.md:11`
- `Peer Link` — 一个经过配对凭证或空间连接凭证认证的直接通道；多个 Peer Link 组成 Space 的实际网络拓扑。`core/crates/node/runtime/src/CoreNodeRouter.rs:632`
- `CoreSpaceRoutePlan` — 多跳路由计划（旧文档称 RouteTable）；是运行时实现，不是领域概念。`core/crates/persistence/store/src/CoreSpaceStore.rs:98`
- `SpacePersistenceSyncService` — 通过 Router 与可达成员同步持久化数据，含分页、Blob 与调度；CoreNode 启动后长期运行。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`
- `RuntimeRemoteLinkService` — 加入和退出走的普通 service call 宿主。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:146`
- `node.space` / `reconcileSharedSpace` — 成员表分裂收敛的共享空间对账入口（target 与 method 分开）。`core/crates/node/runtime/src/NodeSpaceService.rs:15` `core/crates/node/runtime/src/NodeSpaceService.rs:390`
- `storage.provide` — 参与业务副本同步所需的授权；内置 admin、user、relay 角色均具有该授权。`core/crates/persistence/store/src/NetworkControlStore.rs:1311` `core/crates/persistence/store/src/NetworkControlStore.rs:1322`
- `syncClockDigest` — 常量大小探针，本机写出操作的时钟摘要；只有具备存储复制授权、处于正常变更门控状态的可达成员才用它判断是否需要完整交换。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:69` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1031`

主入口：加入 Space 没有单独的协议入口，加入和退出是 `RuntimeRemoteLinkService` 上的普通 service call。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:146` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:946`

成员表对账入口是 `node.space` target 上的 `reconcileSharedSpace` method。`core/crates/node/runtime/src/NodeSpaceService.rs:15` `core/crates/node/runtime/src/NodeSpaceService.rs:390`

发现入口是局域网 mDNS 查询 `_operit-link._tcp.local.`。`core/crates/node/runtime/src/peer/discovery.rs:276`

数据流向：本地业务变更 → 业务效果与待发布意图一起持久化（数据集原子提交与持久 outbox）→ 操作日志 → Router / PeerSync → 对端解码与重放 → 原子提交 → 通知。`docs/sync-architecture.md:7` `core/crates/persistence/store/src/SyncOperationStore.rs:916`

## 核心机制

### Space 是什么，不是什么

执行模型只包含 `CoreNode` 和 `Binding` 两个概念。`docs/core-node-space-binding-architecture.md:10`

`Space` 是节点成员、路由和持久化同步的范围。`docs/core-node-space-binding-architecture.md:9`

架构把三个问题分开：哪些设备协作（Space）、能在哪里执行（CoreNode）、谁推进下一步（Binding）；监听连接、发起调用、保存数据和执行任务是不同角色，不能由其中一个推出其余三个。`docs/core-node-space-binding-architecture.md:9`

`Binding` 把业务对象绑定到节点和执行代次；切换执行者只改变后续执行权，不搬迁副本。`docs/core-node-space-binding-architecture.md:11`

### 身份在 Space 之上

每个身份独立拥有设备身份、直接配对记录、设备空间成员关系、聊天、配置和工作区。`docs/core-node-space-binding-architecture.md:13`

身份是本地隔离边界，不进入设备空间同步，也不通过 Link 传播。`docs/core-node-space-binding-architecture.md:13`

每个身份首次启动时创建一个单设备空间，初始名称使用该设备的显示名称；用户可以独立重命名设备空间，退出共享空间后新建的单设备空间同样使用本机设备显示名称。`core/crates/persistence/store/src/CoreSpaceStore.rs:208` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:906` `core/crates/persistence/store/src/CoreSpaceStore.rs:434`

### 发现、配对、加入

发现查询 `_operit-link._tcp.local.`，不枚举 IP 地址。`core/crates/node/runtime/src/peer/discovery.rs:276`

设备只在已配置的网络监听器运行且 `discoveryEnabled` 启用时才广播；默认监听器是 HTTP 和 WebSocket，使用操作系统分配的端口，绑定 `0.0.0.0`。`core/crates/node/runtime/src/PeerStateStore.rs:181` `core/crates/node/runtime/src/HostRuntimePeerService.rs:1551`

TXT 元数据必须包含 `nodeId`、`displayName` 和 `transports`；不完整广播会被拒绝并给出诊断，不会编造协议数据。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1759`

添加设备对话框执行 5 秒主动扫描（后台刷新为 3 秒）；手动扫描重启与可用性 worker 共享的同一 Host 浏览器查询，订阅随 worker 存续。`apps/flutter/app/lib/ui/common/DeviceSpaceDiscoveryPanel.dart:287` `core/crates/node/runtime/src/peer/availability.rs:231`

本地设备和已配对设备有意排除在添加设备结果之外，包括当前离线的已配对设备；已解析的端点仍可供连接层使用。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1741` `core/crates/node/runtime/src/peer/discovery.rs:297`

发现的宿主实现按平台划分：Windows、Linux、Android 和 OHOS 的 Host 均安装共享原生 mDNS 提供方，守护进程及其浏览器工作线程归 Host 所有；Android 在守护进程打开套接字前获取 Wi-Fi 组播锁，关闭后释放。`hosts/windows/src/lib.rs:84` `hosts/linux/src/lib.rs:94` `hosts/android/src/lib.rs:111` `hosts/ohos/src/lib.rs:105` `hosts/android/src/service_discovery.rs:13` `hosts/android/src/service_discovery.rs:53`

iOS 和 macOS 使用系统 Bonjour DNS-SD 守护进程，不使用应用自有的 UDP 组播套接字；浏览、SRV/TXT 解析、地址监听、注册与取消都留在 Apple Host 内。`hosts/apple/src/service_discovery.rs:1` `hosts/apple/src/service_discovery/ffi.rs:1`

两端都必须允许本地组播 DNS 流量（UDP 5353 到 224.0.0.251 / ff02::fb）以及到广播监听端口的入站连接；AP 隔离、组播过滤和防火墙策略是网络配置问题，不由另一套发现协议绕过。`hosts/common/operit-host-native-common/src/ServiceDiscovery.rs:1`

发现、配对和加入设备空间按以下顺序进行：发现一个可连接的 Operit，使用现有配对握手建立直接信任，用户明确选择是否加入对方设备空间，双方通过普通 Link call 采用同一个 Space 投影，双方开始交换成员可达信息和持久化同步操作。`core/crates/node/runtime/src/peer/discovery.rs:272` `core/crates/node/runtime/src/RuntimePeerService.rs:114` `core/crates/node/runtime/src/NodeSpaceService.rs:310` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:914` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`

配对不授予 Space 成员资格，配对完成后不会自动加入设备空间。`core/crates/node/runtime/src/RuntimePeerService.rs:114`

加入和退出不是新的 Link 协议族，也没有 space/join-request 一类协议路径；它们是 `RuntimeRemoteLinkService` 上的普通 service call，直接 join 调用会被拒绝并要求先提交加入审批。配对只建立两个节点之间的直接可信连接。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:146` `core/crates/node/runtime/src/NodeSpaceService.rs:391`

Space 成员关系使请求可以经过其他成员逐跳到达目标节点，路由信封保留原始调用者身份，不会把中间节点与目标节点伪装成直接配对关系。`core/crates/node/runtime/src/CoreNodeRouter.rs:646` `core/crates/node/runtime/src/CoreNodeRouter.rs:694`

加入申请只允许合并一个与目标不同的源空间。`core/crates/node/runtime/src/peer/space_join.rs:872`

申请人发现目标与其本地 `spaceId` 相同时不按普通加入提交：成员一致说明已经是成员，成员不一致则是成员表分裂，先对账合并控制日志，收敛后仍被排除时退休旧成员记录、再以单设备源空间重新提交，而不是直接走全新的 `AdmitSpace` 审批。网关侧同样拒绝 sourceSpaceId 与目标相同的提交，存量记录仍可取消。`core/crates/node/runtime/src/peer/space_join.rs:583` `core/crates/persistence/store/src/NetworkControlStore.rs:107` `core/crates/node/runtime/src/peer/space_join.rs:872`

### 成员表分裂与收敛

成员表分裂通过共享空间对账（`node.space` target 上的 `reconcileSharedSpace` method）收敛。`core/crates/node/runtime/src/NodeSpaceService.rs:15` `core/crates/node/runtime/src/NodeSpaceService.rs:390`

控制日志是唯一权威：双方交换各自持有的该空间控制操作，只接受对方自源（`originDeviceId` 为对端）且属于该空间的操作，去重后并入本地日志，再各自重放合并日志得到一致的策略状态。`core/crates/node/runtime/src/peer/space_reconcile.rs:2` `core/crates/node/runtime/src/peer/space_reconcile.rs:212`

收敛后网关侧把调用方的成员记录改写到与策略一致，且不因网络消息改写自己的成员身份；发起方在策略排除自己时按显式退出处理，保留配对、策略审计与业务数据。`core/crates/node/runtime/src/peer/space_reconcile.rs:224` `core/crates/node/runtime/src/peer/space_reconcile.rs:293`

之后正常流程即可继续：策略仍承认该设备时它已是成员、无需任何新审批；策略已排除时设备退休旧成员记录后以单设备源空间重新走标准加入流程。`core/crates/node/runtime/src/peer/space_join.rs:583`

### 退出

退出设备空间只重写本机成员记录，保留完整业务数据和直接配对记录，并创建新的单设备空间。`core/crates/persistence/store/src/CoreSpaceStore.rs:415` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:940`

直接配对设备先双向交换设备空间投影；只有双方 `spaceId` 相同且同属成员表，才继续交换聊天、配置、Binding 和文件操作。因此退出状态可以传播，但退出后不会继续跨空间同步业务数据。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:606` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1522`

### 同步：三件不同的事

成员资格、网络可达性和存储授权是三件不同的事，分别校验。`core/crates/node/runtime/src/NodeServices.rs:47` `core/crates/node/runtime/src/peer/sync_dispatch.rs:125`

内置 `admin`（通过 `*`）、`user` 和 `relay` 角色均具有 `storage.provide`；加入审批给有 coreVersion 的源成员赋 `user` 角色（无则 edge），前者即可参与业务副本同步。`core/crates/persistence/store/src/NetworkControlStore.rs:1311` `core/crates/persistence/store/src/NetworkControlStore.rs:1322` `core/crates/node/runtime/src/peer/space_join.rs:1301`

业务副本同步（`SPACE_SYNC_DOMAINS` 七个域：preferences、chat、binding、runtime_file、network_control、plugin_storage、usage）只在双方都具备 `storage.provide` 且实际提供 Core 存储服务时运行；后台任务和接收端均检查当前授权。中继同样保存业务副本，撤权后不能继续接收业务副本或 blob。`core/crates/persistence/store/src/sync/mod.rs:9` `core/crates/node/runtime/src/peer/sync_dispatch.rs:136` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:889`

授权变更通过独立的同空间控制交换传播，不依赖业务存储授权，也不推进业务同步时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:860`

`SpacePersistenceSyncService` 是 CoreNode 启动后长期运行的服务；它通过 Router 与可达成员持续交换本地操作日志和向量时钟，交换域为 `SPACE_SYNC_DOMAINS` 七个域（preferences、chat、binding、runtime_file、network_control、plugin_storage、usage）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237` `core/crates/persistence/store/src/sync/mod.rs:9`

节点断开后保留自己的操作日志；重新连接时从双方时钟差异继续同步。同步由变更触发、不是由用户触发的一次事务，也不依赖当前 `Binding`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:69` `docs/core-node-space-binding-architecture.md:11`

同一 Space 内，具备 `storage.provide` 且提供 Core 存储服务的节点交换持久化操作与 Blob；配对、成员资格、路由可达性和存储授权分别校验。`core/crates/node/runtime/src/peer/sync_dispatch.rs:136` `core/crates/node/runtime/src/peer/sync_dispatch.rs:29`

一次接收与一次业务应用是不同事实：原始操作可靠保存后才算已接收，业务效果原子提交后才算已应用；去重依据是原始事务身份，相同身份出现不同内容是矛盾、不能用到达顺序裁决，重复投递不重复计数。`docs/sync-architecture.md:9` `docs/sync-architecture.md:13`

Space 持久化同步只交换 `SPACE_SYNC_DOMAINS` 七个域（旧基线为服务内 `SYNC_DOMAINS` 六个域，本轮常量移至 store 并新增 usage 用量域，用量记录与重置随业务副本复制）；下列数据不在其中、保持节点本地：CoreNode 身份私钥、两两配对密钥和 session、HostManager 平台状态、本机监听地址、应用界面缩放、本机平台能力和临时交互句柄。`core/crates/persistence/store/src/sync/mod.rs:9`

### Peer Link 与路由表

一个经过配对凭证或空间连接凭证认证的直接通道称为 `Peer Link`；多个 Peer Link 组成 Space 的实际网络拓扑。`core/crates/node/runtime/src/CoreNodeRouter.rs:632`

节点发布自己活跃的直接 Peer Link 邻居与链路质量拓扑；请求方据此解析多跳 `CoreSpaceRoutePlan`（旧文档称 RouteTable）。`core/crates/persistence/store/src/CoreSpaceStore.rs:870` `core/crates/persistence/store/src/CoreSpaceStore.rs:98`

`CoreSpaceRoutePlan`（旧文档称 RouteTable）是运行时路由计划实现，不是领域概念。`core/crates/persistence/store/src/CoreSpaceStore.rs:98`

路由与转发的完整机制见 [[arch-routing|路由与转发]]；持久化同步的机制细节见 [[sync-overview|同步总览：Space 持久化同步]]；CoreNode 的组成见 [[arch-corenode|CoreNode]]。

## 关键符号

- `Space` — 节点成员、路由和持久化同步的范围。`docs/core-node-space-binding-architecture.md:9`
- `spaceId` — Space 的标识。`core/crates/persistence/store/src/CoreSpaceStore.rs:27`
- `members` — Space 的成员集合，元素为 `nodeId`。`core/crates/persistence/store/src/CoreSpaceStore.rs:30` `core/crates/persistence/store/src/CoreSpaceStore.rs:91`
- `CoreNode` — 运行 Operit Core 的应用实例。`docs/core-node-space-binding-architecture.md:10`
- `Binding` — 把业务对象绑定到节点和执行代次。`docs/core-node-space-binding-architecture.md:11`
- `Peer Link` — 一个经过配对凭证或空间连接凭证认证的直接通道。`core/crates/node/runtime/src/CoreNodeRouter.rs:632`
- `CoreSpaceRoutePlan` — 多跳路由计划（旧文档称 RouteTable）；运行时实现，不是领域概念。`core/crates/persistence/store/src/CoreSpaceStore.rs:98`
- `SpacePersistenceSyncService` — 通过 Router 与可达成员同步持久化数据，含分页、Blob 与调度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`
- `SyncOperationStore` — 原始操作、接收凭据与日志查询。`core/crates/persistence/store/src/SyncOperationStore.rs:624`
- `PreferenceMergeStore` — 偏好 owner 声明与物化协调（PreferenceMerge 模块）。`core/crates/persistence/store/src/PreferenceMerge.rs:34`
- `PreferencesDataStore` — 单数据集工作副本与原子提交。`core/crates/persistence/store/src/PreferencesDataStore.rs:1343`
- `RuntimeRemoteLinkService` — 加入和退出走的普通 service call 宿主。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:146`
- `node.space` / `reconcileSharedSpace` — 成员表分裂收敛的共享空间对账入口。`core/crates/node/runtime/src/NodeSpaceService.rs:15` `core/crates/node/runtime/src/NodeSpaceService.rs:390`
- `syncClockDigest` — 常量大小探针，本机写出操作的时钟摘要；只有具备存储复制授权、处于正常变更门控状态的可达成员才用它判断是否需要完整交换。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:69` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1031`
- `storage.provide` — 参与业务副本同步所需的授权。`core/crates/persistence/store/src/NetworkControlStore.rs:1319`

## 调用链

1. 发现：查询 `_operit-link._tcp.local.`；TXT 元数据必须包含 `nodeId`、`displayName` 和 `transports`。`core/crates/node/runtime/src/peer/discovery.rs:276` `core/crates/node/runtime/src/HostRuntimePeerService.rs:1759`
2. 配对：使用现有配对握手建立直接信任，配对不授予 Space 成员资格。`core/crates/node/runtime/src/RuntimePeerService.rs:114`
3. 加入：用户明确选择是否加入对方设备空间，加入审批与配对、同步成员关系分开。`core/crates/node/runtime/src/NodeSpaceService.rs:310`
4. 采用同一个 Space 投影：双方通过普通 Link call 采用同一个 Space 投影。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:914`
5. 开始交换：双方开始交换成员可达信息和持久化同步操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`
6. 同步门控：`backoffElapsed` 未到期时不执行完整同步；`pendingWork` 存在且无 `streamWait`，或 `consecutiveFailures` 大于 0 且无 `correctionError` 时，直接判定需要完整同步，不经过摘要探针；有 `streamWait`（流式检查点等待）时须等探针输入变化，有校正错误时须等同步输入变化或手动同步复查。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1018`
7. 摘要探针：只有正常存储复制门控分支才调用 `probeRemoteClockSummary` 探针判断是否需要完整交换；未获授权的成员走 `authority_only` 分支直接继续控制交换。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1031`
8. 同步业务数据：本地业务变更 → 业务效果与待发布意图一起持久化 → 操作日志 → Router / PeerSync → 对端解码与重放 → 原子提交 → 通知。`docs/sync-architecture.md:7`
9. 成员表分裂时：双方交换各自持有的该空间控制操作 → 只接受对方自源且属于该空间的操作 → 去重后并入本地日志 → 各自重放合并日志得到一致的策略状态。`core/crates/node/runtime/src/peer/space_reconcile.rs:2`
10. 退出时：只重写本机成员记录 → 保留完整业务数据和直接配对记录 → 创建新的单设备空间。`core/crates/persistence/store/src/CoreSpaceStore.rs:415`

## 来源

- `docs/core-node-space-binding-architecture.md`（50 行，100% 已读）
- `docs/sync-architecture.md`（23 行，100% 已读）
- `core/crates/persistence/store/src/CoreSpaceStore.rs`（3190 行，成员投影、拓扑、退出与路由计划区段已读）
- `core/crates/persistence/store/src/NetworkControlStore.rs`（1966 行，内置角色与 AdmitSpace 区段已读）
- `core/crates/persistence/store/src/SyncOperationStore.rs`（2996 行，outbox 区段已读）
- `core/crates/persistence/store/src/PreferencesDataStore.rs`（3144 行，定义区段已读）
- `core/crates/persistence/store/src/PreferenceMerge.rs`（998 行，定义区段已读）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（2591 行，门控、同步域与投影交换区段已读）
- `core/crates/node/runtime/src/CoreNodeRouter.rs`（6225 行，Peer Link 图与多跳路由区段已读）
- `core/crates/node/runtime/src/NodeSpaceService.rs`（918 行，Space 协议分发区段已读）
- `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs`（1575 行，加入、退出与重命名区段已读）
- `core/crates/node/runtime/src/RuntimePeerService.rs`（242 行，配对与发现契约区段已读）
- `core/crates/node/runtime/src/NodeServices.rs`（413 行，配对方向区段已读）
- `core/crates/node/runtime/src/HostRuntimePeerService.rs`（2625 行，广播与发现过滤区段已读）
- `core/crates/node/runtime/src/PeerStateStore.rs`（2123 行，监听器默认值区段已读）
- `core/crates/node/runtime/src/peer/discovery.rs`（357 行，查询与订阅区段已读）
- `core/crates/node/runtime/src/peer/availability.rs`（260 行，共享浏览器刷新区段已读）
- `core/crates/node/runtime/src/peer/space_join.rs`（1583 行，加入申请与审批区段已读）
- `core/crates/node/runtime/src/peer/space_reconcile.rs`（399 行，100% 已读）
- `core/crates/node/runtime/src/peer/sync_dispatch.rs`（143 行，100% 已读）
- `hosts/common/operit-host-native-common/src/ServiceDiscovery.rs`（632 行，共享 mDNS 提供方区段已读）
- `hosts/apple/src/service_discovery.rs`（878 行，Bonjour 区段已读）
- `hosts/apple/src/service_discovery/ffi.rs`（132 行，100% 已读）
- `hosts/android/src/service_discovery.rs`（68 行，100% 已读）
- `hosts/windows/src/lib.rs`（90 行，发现 Host 安装区段已读）
- `hosts/linux/src/lib.rs`（97 行，发现 Host 安装区段已读）
- `hosts/android/src/lib.rs`（180 行，发现 Host 安装区段已读）
- `hosts/ohos/src/lib.rs`（108 行，发现 Host 安装区段已读）
- `apps/flutter/app/lib/ui/common/DeviceSpaceDiscoveryPanel.dart`（1163 行，扫描超时区段已读）
