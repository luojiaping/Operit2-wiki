---
title: 设备间路由与实时分发
module: sync
platforms: [all]
sources: [10]
date: 2026-11-11
---

## 概述

- 文档以概念层说明设备网络的路由与分发，并写明已选路径上的 Watch 分发：底层网络传数据，Operit 决定经过哪些已认证成员、实时数据从哪里复制。`docs/device-net-routing-distribution.md:3`
- 路由覆盖由已认证成员与当前有效邻接关系构成的有向图，两个方向的排队与丢包不假定对称。`docs/device-net-routing-distribution.md:7`
- 本页讲加权选路与共享上游的分发判据；调用路由与 Binding 由 [[arch-routing|路由与转发]] 讲，本页不展开。`docs/device-net-routing-distribution.md:3`
- 底层网络解决两个地址之间怎样传递数据，Operit 决定经过哪些已认证成员以及一份实时数据从哪里开始复制，两层决策独立。`docs/device-net-routing-distribution.md:3`
- 选择路径不能替代逐跳的身份与授权检查。`docs/device-net-routing-distribution.md:17`
- 直连未必代价最低：直连的额外延迟、丢包与拥塞代价超过绕行时，两个短跳优于直连。`docs/device-net-routing-distribution.md:15`
- 共享上游时一份更新在共同边上只传一次，再由共同中间节点分发。`docs/device-net-routing-distribution.md:21`
- 即使数据可共享，订阅身份、顺序、取消和失败仍然独立。`docs/device-net-routing-distribution.md:30`
- 慢消费者耗尽自己的队列时应结束该订阅并报告原因，不能让所有人一起等待，也不能静默丢掉中间事件。`docs/device-net-routing-distribution.md:30`
- 成员资格决定候选顶点，当前有效且获准承载流量的邻接关系决定边。`docs/device-net-routing-distribution.md:7`

## AI 速览

- `CoreSpaceLinkAdvertisement` — 一条有向活跃 Peer Link 的测量质量广告，含平滑往返时间与千分比指标。`core/crates/persistence/store/src/CoreSpaceStore.rs:64`
- `CoreSpaceRoutePlan` — 解析出的路由计划，只含从第一跳到目标的节点序列。`core/crates/persistence/store/src/CoreSpaceStore.rs:98`
- 共享上游判据 — 能否为新观察者提供完整起点（当前快照或完整回放）。`docs/link-access-architecture.md:17`
- 慢消费者隔离 — 耗尽自己的队列时结束该订阅并报告原因。`docs/device-net-routing-distribution.md:30`
- `routeTtl` — 以 Space 成员数作为初始跳数预算。`core/crates/node/runtime/src/CoreNodeRouter.rs:1836`
- `NODE_SYNC_TARGET` — 对端同步调用的目标，值为 `$node.sync`。`core/crates/node/runtime/src/PeerSync.rs:5`
- `PeerSyncMethod` — 对端同步的完整远程调用面枚举，含 25 个方法变体。`core/crates/node/runtime/src/PeerSync.rs:21`
- `PeerSyncPushMethod` — 对端同步推送方法枚举，含 `SyncReceiveBlob` 与 `SyncReceiveBlobs` 两个变体。`core/crates/node/runtime/src/PeerSync.rs:194`
- 主入口函数：选路走 `reachableNextHopThroughPeers`，对端同步调用由 PeerSyncMethod 的 `request` 构建。`core/crates/persistence/store/src/CoreSpaceStore.rs:1097` `core/crates/node/runtime/src/PeerSync.rs:66`
- 数据流向一句话：链路广告汇聚成有向图，Dijkstra 选出代价最小的下一跳，可共享的 Watch 在共同中间节点分发，持久同步经路由图交换。`docs/device-net-routing-distribution.md:17`

## 核心机制

- 每条活跃有向 Peer Link 发布一个 `CoreSpaceLinkAdvertisement`，字段为 `targetNodeId`、`channelEpoch`、`sequence`、`measuredAt`、`expiresAt`、`smoothedRttMs`、`lossPermille`、`congestionPermille`。`core/crates/persistence/store/src/CoreSpaceStore.rs:67`
- 发布广告时 `channelEpoch` 取通道 generation 的字符串，`sequence` 取当前毫秒数加一。`core/crates/node/runtime/src/peer/mesh/topology.rs:96`
- 同一目标的本地广告只保留一条新记录，选路时跳过已过期的广告。`core/crates/persistence/store/src/CoreSpaceStore.rs:924`
- 心跳同一时刻只保留一个未决探针，只测当前探针的回显，平滑往返时间按 (7*旧值+样本)/8 更新。`core/crates/node/runtime/src/peer/heartbeat.rs:44`
- 当前发布广告时 `lossPermille` 与 `congestionPermille` 固定写 0，尚未实测填充。`core/crates/node/runtime/src/peer/mesh/topology.rs:100`
- 拓扑发布间隔为 15 秒，邻接与链路广告有效期为 45 秒，邻接刷新余量为 20 秒。`core/crates/node/runtime/src/peer/mesh/topology.rs:36`
- 拓扑记录经现有活跃邻居交换传播，不等待 blob 或持久化收据。`core/crates/node/runtime/src/peer/mesh/topology.rs:141`
- 边合格的条件之一是目标是当前 Space 成员。`core/crates/persistence/store/src/CoreSpaceStore.rs:1209`
- 边合格的条件之一是广告未过期。`core/crates/persistence/store/src/CoreSpaceStore.rs:1208`
- 边合格的条件之一是本地源端点的边指向活跃直连 Peer。`core/crates/persistence/store/src/CoreSpaceStore.rs:1214`
- 广告校验要求 `channelEpoch` 非空、`sequence` 为正、过期时间晚于测量时间。`core/crates/persistence/store/src/CoreSpaceStore.rs:1785`
- 每跳转发前重新检查 Space、目标成员资格与剩余跳数预算。`core/crates/node/runtime/src/CoreNodeRouter.rs:743`
- 路由器用 Dijkstra 在未过期的有向链路测量上求活跃第一跳。`core/crates/persistence/store/src/CoreSpaceStore.rs:1095`
- 边代价是整数，用饱和加法与饱和乘法计算。`core/crates/persistence/store/src/CoreSpaceStore.rs:1800`
- 边代价公式为 1000 + 10 * `smoothedRttMs` + 25 * `lossPermille` + 10 * `congestionPermille`。`core/crates/persistence/store/src/CoreSpaceStore.rs:1802`
- 每跳固定代价防止代价近似时无谓增加中继。`docs/device-net-routing-distribution.md:15`
- 代价系数写死在 `linkCost` 中，不是协议字段。`core/crates/persistence/store/src/CoreSpaceStore.rs:1799`
- 总代价相等时按第一跳标识的字典序打破平局。`core/crates/persistence/store/src/CoreSpaceStore.rs:1186`
- 无合格路径时返回 `CORE_NODE_UNREACHABLE`，不凭成员关系凭空造边。`core/crates/node/runtime/src/CoreNodeRouter.rs:795`
- 初始跳数预算为 Space 成员数，每转发一跳减一，耗尽时报错。`core/crates/node/runtime/src/CoreNodeRouter.rs:1836` `core/crates/node/runtime/src/CoreNodeRouter.rs:757`
- Call、Watch、Push 转发时逐跳重新解析下一跳，失败的相邻设备会被排除后重试其他第一跳。`core/crates/node/runtime/src/route_forwarding.rs:123`
- 共享上游的判据是能否为新观察者提供完整起点（当前快照或完整回放）。`docs/link-access-architecture.md:17`
- 终端输出、工具执行事件和纯增量日志缺少快照替代性质，不能只给晚加入者最后一个片段。`docs/device-net-routing-distribution.md:28`
- 可共享的状态从完整快照开始，再按顺序接收后续替换。`docs/device-net-routing-distribution.md:28`
- 两个请求的参数相同，不能推出它们拥有相同的订阅语义。`docs/device-net-routing-distribution.md:28`
- 数据可以共用，订阅身份、顺序、取消和失败仍然独立。`docs/device-net-routing-distribution.md:30`
- C 和 D 都经 B 订阅 A 时，若 B 能提供完整当前状态，更新在 A 到 B 上只需传一次。`docs/device-net-routing-distribution.md:21`
- 即使可共享，目标、授权范围、参数和路由代次也必须兼容。`docs/device-net-routing-distribution.md:30`
- 晚加入者由共同中间节点提供完整的当前状态，再接收后续变化。`docs/device-net-routing-distribution.md:21`
- 一个消费者取消时其他消费者应继续接收，最后一个消费者离开才释放上游。`docs/device-net-routing-distribution.md:30`
- 慢消费者耗尽自己的队列时结束该订阅并报告原因，不拖慢其他消费者。`docs/device-net-routing-distribution.md:30`
- 概念模型把队列占用计入边代价，但当前发布的 `congestionPermille` 固定为 0。`core/crates/node/runtime/src/peer/mesh/topology.rs:101`
- 共享上游构成以源为根的分发：A 到 B 只传一次，B 再分发给 C 与 D。`docs/device-net-routing-distribution.md:21`
- `CoreLinkWatchRequest` 的变体含 `Snapshot`、`Open` 与 `Close`。`core/crates/foundation/link/src/protocol.rs:1005`
- `CoreEventKind` 的变体含 `Snapshot`、`Changed`、`Delta` 与 `Completed`。`core/crates/foundation/link/src/protocol.rs:1119`
- 共享数据时每个订阅者的身份与顺序仍独立保留。`docs/device-net-routing-distribution.md:30`
- 测试验证加权路由偏好低延迟两跳路径而非慢速直连。`core/crates/persistence/store/src/CoreSpaceStore.rs:2390`
- 过期广告与非成员目标在选路时被跳过，不产生合格边。`core/crates/persistence/store/src/CoreSpaceStore.rs:1208`
- 已选路径上的分发只合并已有公共路径：C 与 D 经 B 订阅 A 时，A 到 B 每份更新只传一次。`docs/device-net-routing-distribution.md:34`
- 分发中队列溢出只关闭该慢观察者并记录原因，不让其他消费者一起等待。`docs/device-net-routing-distribution.md:38`
- 链路断开后过期公告不能让已经断开的边重新可用。`docs/device-net-routing-distribution.md:7`
- 持久同步先与直连配对对端交换 Space 投影，再枚举当前 Space 成员，对可达成员做同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:533`
- 多跳成员经路由路径参与持久同步，不要求与源设备直连配对。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:619`
- 拓扑记录同时含直连对端集合与链路广告，移除对端时其广告一并剪除。`core/crates/persistence/store/src/CoreSpaceStore.rs:121`
- 心跳探针与平滑往返时间测量在 peer 心跳模块，拓扑发布在 mesh 拓扑模块。`core/crates/node/runtime/src/peer/heartbeat.rs:19`
- `reachableNextHopThroughPeers` 用 Dijkstra 在未过期有向测量上解析活跃第一跳。`core/crates/persistence/store/src/CoreSpaceStore.rs:1097`
- `nextActiveHopAvoiding` 排除上一跳与已失败相邻设备后解析下一跳。`core/crates/node/runtime/src/CoreNodeRouter.rs:765`
- Watch 生命周期在 Link 协议层区分为快照、打开与关闭三种请求。`core/crates/foundation/link/src/protocol.rs:1004`
- PeerSync.rs 实现类型化的对端同步协议，本地管理目标永不暴露。`core/crates/node/runtime/src/PeerSync.rs:1`
- PeerSyncMethod 枚举包含 `SyncReadSnapshot`、`SyncReadCoverage`、`SyncRepairSnapshot`、`SyncStageInitialization`、`SyncOperationsSince`、`SyncApplyOperations`、`SyncBlobExists`、`SyncOfferBlobs`、`SyncReadBlobChunk`、`SyncSendBlobs`、`SyncApplyImmediateBindingOperation`、`SyncPrepareChatFiles`、`SyncChatContext`、`SyncChatReceipt`、`SyncChatOperations`、`SyncApplyChatOperations`。`core/crates/node/runtime/src/PeerSync.rs:34` `core/crates/node/runtime/src/PeerSync.rs:43`
- 设备空间检查与即时执行绑定是控制面调用，不是复制持久业务数据的邀请。`core/crates/node/runtime/src/PeerSync.rs:50`
- `SyncApplyOperations` 要求操作数组，参数无效时以 `PEER_SYNC_INVALID_OPERATIONS` 失败。`core/crates/node/runtime/src/PeerSync.rs:83`
- `SyncReadSnapshot` 与 `SyncReadCoverage` 校验 ReadSnapshot 参数（Initialization 来源须校验初始化操作，coverage 不得带 superseded），`SyncStageInitialization` 校验 StageInitialization 参数，`SyncRepairSnapshot` 校验 RepairSnapshot 参数，快照参数无效时以 `PEER_SYNC_INVALID_SNAPSHOT` 失败。`core/crates/node/runtime/src/PeerSync.rs:119` `core/crates/node/runtime/src/PeerSync.rs:134`
- 测试断言 `PeerSyncMethod` 经 `request` 与 `fromRequest` 往返后相等，且请求目标为 `NODE_SYNC_TARGET`。`core/crates/node/runtime/src/PeerSync.rs:239`
- 测试断言 `startPairing` 不是对端同步操作，`PeerSyncMethod` 的 `fromRequest` 对其返回错误。`core/crates/node/runtime/src/PeerSync.rs:275`
- 测试断言 `SyncApplyOperations` 拒绝含 `complete`、`forceApply`、`spaceMerge`、`firstJoin` 的参数。`core/crates/node/runtime/src/PeerSync.rs:280`
- 测试断言对端同步推送接受 `syncReceiveBlob`，`startListening` 被拒绝。`core/crates/node/runtime/src/PeerSync.rs:296`

## 关键符号

- `CoreSpaceLinkAdvertisement` — 一条有向活跃 Peer Link 的测量质量广告。`core/crates/persistence/store/src/CoreSpaceStore.rs:64`
- `CoreSpaceRoutePlan` — 路由计划，含 `path`，并提供 `firstHop` 与 `hops`。`core/crates/persistence/store/src/CoreSpaceStore.rs:106` `core/crates/persistence/store/src/CoreSpaceStore.rs:112`
- `reachableNextHopThroughPeers` — 用 Dijkstra 解析活跃第一跳。`core/crates/persistence/store/src/CoreSpaceStore.rs:1097`
- `linkCost` — 计算一条有向链路的整数代价。`core/crates/persistence/store/src/CoreSpaceStore.rs:1799`
- `routeTtl` — 以 Space 成员数作为初始跳数预算。`core/crates/node/runtime/src/CoreNodeRouter.rs:1836`
- `CORE_NODE_UNREACHABLE` — 无合格路径时的错误码。`core/crates/node/runtime/src/CoreNodeRouter.rs:795`
- `CoreLinkWatchRequest` — Watch 生命周期请求，含 `Snapshot`、`Open`、`Close`。`core/crates/foundation/link/src/protocol.rs:1005`
- `CoreEventKind` — 事件种类，含 `Snapshot`、`Changed`、`Delta`、`Completed`。`core/crates/foundation/link/src/protocol.rs:1119`
- `NODE_SYNC_TARGET` — 对端同步调用的目标，值为 `$node.sync`。`core/crates/node/runtime/src/PeerSync.rs:5`
- `PeerSyncMethod` — 对端同步的完整远程调用面枚举。`core/crates/node/runtime/src/PeerSync.rs:21`
- `PeerSyncMethod` 的 `requiresStorageProvider` — 判断一个同步方法是否需要存储提供者。`core/crates/node/runtime/src/PeerSync.rs:52`
- PeerSyncMethod 的 `request` — 用目标与序列化方法名构建 `CoreCallRequest`。`core/crates/node/runtime/src/PeerSync.rs:66`
- PeerSyncMethod 的 `fromRequest` — 校验确切的对端方法与类型化操作信封。`core/crates/node/runtime/src/PeerSync.rs:78`
- `SyncRequest` — 同步请求的信封，字段只有 `limit`（旧 force 已删除）。`core/crates/node/runtime/src/PeerSync.rs:9`
- `ReadSnapshot` — 快照读取参数，字段为 `source`（SnapshotSource）与 `superseded`（`Option<RuntimeFileSyncReference>`）。`core/crates/node/runtime/src/PeerSync.rs:157`
- `RepairSnapshot` — 快照修复参数，字段为 `owner`、`expected` 与 `reference`。`core/crates/node/runtime/src/PeerSync.rs:183`
- `ApplyOperations` — 操作应用参数，字段 `operations` 的类型为 `Vec<SyncOperation>`。`core/crates/node/runtime/src/PeerSync.rs:188`
- `PeerSyncPushMethod` — 对端同步推送方法枚举，含 `SyncReceiveBlob` 与 `SyncReceiveBlobs` 两个变体。`core/crates/node/runtime/src/PeerSync.rs:194`
- `PeerSyncPushMethod` 的 `fromRequest` — 只接受 blob 推送变体（syncReceiveBlob 与 syncReceiveBlobs）。`core/crates/node/runtime/src/PeerSync.rs:200`

## 调用链

1. 链路度量：心跳探针测往返时间，平滑值按 (7*旧值+样本)/8 更新。`core/crates/node/runtime/src/peer/heartbeat.rs:44`
2. 广告发布：每 15 秒发布邻接与链路广告，有效期 45 秒。`core/crates/node/runtime/src/peer/mesh/topology.rs:36`
3. 广告汇聚：拓扑记录经现有活跃邻居交换传播。`core/crates/node/runtime/src/peer/mesh/topology.rs:141`
4. 边过滤：目标是当前成员、广告未过期、本地边指向活跃直连 Peer，边才合格。`core/crates/persistence/store/src/CoreSpaceStore.rs:1208`
5. 代价计算：边代价按 1000 + 10 * `smoothedRttMs` + 25 * `lossPermille` + 10 * `congestionPermille` 计算。`core/crates/persistence/store/src/CoreSpaceStore.rs:1802`
6. 选路：用 Dijkstra 在合格边构成的有向图上求活跃第一跳。`core/crates/persistence/store/src/CoreSpaceStore.rs:1095`
7. 平局处理：总代价相等时按第一跳标识的字典序打破平局。`core/crates/persistence/store/src/CoreSpaceStore.rs:1186`
8. 循环保护：初始跳数预算为 Space 成员数，每转发一跳减一。`core/crates/node/runtime/src/CoreNodeRouter.rs:1836` `core/crates/node/runtime/src/CoreNodeRouter.rs:757`
9. 分发判据：能否为新观察者提供完整起点（当前快照或完整回放），决定能否共享上游。`docs/link-access-architecture.md:17`
10. 共享打开：C 和 D 经 B 订阅 A 时，B 提供完整当前状态，A 到 B 只传一次。`docs/device-net-routing-distribution.md:21`
11. 快照分发：晚加入者先收到完整当前状态，再按顺序接收后续替换。`docs/device-net-routing-distribution.md:28`
12. 事件独立：订阅身份、顺序、取消和失败各自独立。`docs/device-net-routing-distribution.md:30`
13. 慢消费者隔离：耗尽自己的队列时结束该订阅并报告原因。`docs/device-net-routing-distribution.md:30`
14. 结束：一个消费者取消时其他继续，最后一个离开才释放上游。`docs/device-net-routing-distribution.md:30`
15. 持久同步：先与直连配对对端交换 Space 投影，再枚举当前成员对可达者做同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:615`
16. 对端同步调用：PeerSyncMethod 的 `request` 用 `NODE_SYNC_TARGET` 与序列化后的方法名构建 `CoreCallRequest`。`core/crates/node/runtime/src/PeerSync.rs:66`
17. 对端同步校验：PeerSyncMethod 的 `fromRequest` 校验确切的对端方法与类型化操作信封，未知方法以 `PEER_SYNC_METHOD_DENIED` 失败。`core/crates/node/runtime/src/PeerSync.rs:78` `core/crates/node/runtime/src/PeerSync.rs:78`
18. 对端同步推送：`PeerSyncPushMethod` 的 `fromRequest` 只接受 blob 推送变体（syncReceiveBlob 与 syncReceiveBlobs）。`core/crates/node/runtime/src/PeerSync.rs:200`

## 来源

- `docs/device-net-routing-distribution.md`（40 行，概念文档：有向图与边代价、Dijkstra 与平局、共享上游判据、已选路径上的分发、慢消费者隔离；只讲概念，不定义具体类型）
- `docs/link-access-architecture.md`（26 行，概念文档：Transport/Peer/Router/业务四层判断、Call/Watch/Push 生命周期、协议版本独立性）
- `core/crates/persistence/store/src/CoreSpaceStore.rs`（3190 行，拓扑记录与链路广告、过期与成员过滤、Dijkstra 选路与整数代价、路由计划）
- `core/crates/node/runtime/src/peer/mesh/topology.rs`（211 行，邻接与链路广告发布、拓扑交换传播）
- `core/crates/node/runtime/src/peer/heartbeat.rs`（139 行，心跳探针与平滑往返时间）
- `core/crates/node/runtime/src/CoreNodeRouter.rs`（6225 行，逐跳成员与跳数检查、下一跳解析、不可达错误）
- `core/crates/node/runtime/src/route_forwarding.rs`（180 行，Call/Watch/Push 转发与失败相邻设备排除）
- `core/crates/foundation/link/src/protocol.rs`（1295 行，Watch 生命周期请求与事件种类）
- `core/crates/node/runtime/src/PeerSync.rs`（316 行，对端同步的类型化调用面）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（2591 行，持久同步扇出：投影交换后枚举成员对可达者同步）
- 否定性结论核验方法：旧设计文档中的共享 Watch 中枢、路由决策与分发类等命名在新树 Rust 源码中零命中，本页已改写为概念表述或现存符号。核验命令为 grep -rn 'SharedWatchHub|RouteDecision|SnapshotShared|PEER_WATCH_CONSUMER_SLOW' --include='*.rs' core edge（2026-12-17，对新基线 4a0a1cd）：四者均零命中；链路广告的现存类型为 CoreSpaceLinkAdvertisement。
