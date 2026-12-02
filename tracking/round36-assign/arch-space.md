# arch-space（batch-01）

事实总数：51，初测坏项：6，盲区 A 14 / B 1 / C 0（C 不动），纯中文无反引号 9。

## 初测坏项（机械核验 ±5 窗口未命中）
- arch-space.md:128 `RouteTable` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:126']
- arch-space.md:159 `backoffElapsed` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775']
- arch-space.md:159 `pendingWork` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775']
- arch-space.md:159 `consecutiveFailures` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775']
- arch-space.md:160 `probeRemoteClockSummary` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:793']
- arch-space.md:160 `authority_only` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:793']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #14 docs/core-node-space-binding-architecture.md:97 -> mapped 101 :: 申请人发现目标与其本地 spaceId 相同时不再提交申请，成员一致说明已经是成员，成员不一致则是成员表分裂，走对账而不是全新的 AdmitSpace 审批。 | terms: ['AdmitSpace', 'spaceId']
- #15 docs/core-node-space-binding-architecture.md:104 -> mapped 108 :: 成员表分裂通过共享空间对账（node.space/reconcileSharedSpace）收敛。 | terms: ['node.space', 'reconcileSharedSpace']
- #16 docs/core-node-space-binding-architecture.md:104 -> mapped 108 :: 控制日志是唯一权威，双方交换各自持有的该空间控制操作，只接受对方自源（originDeviceId 为对端）且属于该空间的操作，去重后并入本地日志，再各自重放合并日志得到一致的策略状态。 | terms: ['originDeviceId']
- #18 docs/core-node-space-binding-architecture.md:112 -> mapped 116 :: 直接配对设备先双向交换设备空间投影，只有双方 spaceId 相同，才继续交换聊天、配置、Binding 和文件操作。 | terms: ['Binding', 'spaceId']
- #22 docs/core-node-space-binding-architecture.md:127 -> mapped 132 :: RouteTable 是运行时实现，不是领域概念。 | terms: ['RouteTable']
- #24 docs/core-node-space-binding-architecture.md:185 -> mapped 190 :: 内置 admin、user 和 relay 角色均具有 storage.provide，新成员采用默认 user 角色后即可参与业务副本同步。 | terms: ['admin', 'relay', 'storage.provide', 'user']
- #25 docs/core-node-space-binding-architecture.md:186 -> mapped 191 :: 业务副本同步只在双方都具备 storage.provide 且实际提供 Core 存储服务时运行，后台任务和接收端均检查当前授权。 | terms: ['Core', 'storage.provide']
- #26 docs/core-node-space-binding-architecture.md:202 -> mapped 207 :: SpacePersistenceSyncService 是 CoreNode 启动后长期运行的服务，它经认证路由与可达成员持续交换本地操作日志和向量时钟。 | terms: ['CoreNode', 'SpacePersistenceSyncService']
- #44 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775 -> mapped 760 :: 退避未到期时不执行完整同步，退避由 backoffElapsed 判断。 | terms: ['backoffElapsed']
- #45 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:777 -> mapped 762 :: 待处理工作（pendingWork）存在时直接判定需要完整同步，不经过摘要探针。 | terms: ['pendingWork']
- #46 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:780 -> mapped 765 :: 存在连续失败（consecutiveFailures）且退避已到期时直接判定需要完整同步重试，不经过摘要探针。 | terms: ['consecutiveFailures']
- #47 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:790 -> mapped 775 :: 未获存储复制授权的成员走 authority_only 分支，直接判定需要完整交换而不发送摘要探针。 | terms: ['authority_only']
- #48 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:793 -> mapped 778 :: 只有正常存储复制门控分支才调用 probeRemoteClockSummary 发送时钟摘要探针。 | terms: ['probeRemoteClockSummary']
- #49 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:825 -> mapped 810 :: probeRemoteClockSummary 以 PeerSyncMethod::SyncClockDigest 调用对端，读取对端时钟摘要。 | terms: ['PeerSyncMethod', 'SyncClockDigest', 'probeRemoteClockSummary']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）
- #20 docs/core-node-space-binding-architecture.md:118 -> mapped None :: 一个直接配对连接称为 Peer Link，多个 Peer Link 组成 Space 的实际网络拓扑。 | terms: ['Link', 'Peer', 'Space']

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #7 docs/core-node-space-binding-architecture.md:16 :: 每个身份独立拥有设备身份、直接配对记录、设备空间成员关系、聊天、配置和工作区。
- #9 docs/core-node-space-binding-architecture.md:93 :: 配对完成后不会自动加入设备空间。
- #11 docs/core-node-space-binding-architecture.md:95 :: 配对只建立两个节点之间的直接可信连接。
- #13 docs/core-node-space-binding-architecture.md:97 :: 加入申请只允许合并一个与目标不同的源空间。
- #17 docs/core-node-space-binding-architecture.md:111 :: 退出设备空间只重写本机成员记录，保留完整业务数据和直接配对记录，并创建新的单设备空间。
- #19 docs/core-node-space-binding-architecture.md:115 :: 每个身份首次启动时创建一个单设备空间，初始名称使用该设备的显示名称。
- #23 docs/core-node-space-binding-architecture.md:185 :: 成员资格、网络可达性和存储授权是三件不同的事。
- #27 docs/core-node-space-binding-architecture.md:214 :: 节点断开后保留自己的操作日志，重新连接时从双方时钟差异继续同步。
- #50 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:630 :: 授权更新仍须到达非存储成员，控制交换不依赖业务存储授权。
