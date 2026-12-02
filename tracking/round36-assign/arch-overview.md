# arch-overview（batch-01）

事实总数：110，初测坏项：13，盲区 A 15 / B 0 / C 0（C 不动），纯中文无反引号 2。

## 初测坏项（机械核验 ±5 窗口未命中）
- arch-overview.md:61 `CoreNode` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:141']
- arch-overview.md:83 `authority_only` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:790']
- arch-overview.md:83 `probeRemoteClockSummary` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:790']
- arch-overview.md:85 `probeRemoteClockSummary` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:821']
- arch-overview.md:85 `PeerSyncMethod::SyncClockDigest` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:821']
- arch-overview.md:89 `HostManager` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:258']
- arch-overview.md:101 `chatId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:294']
- arch-overview.md:101 `Binding` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:294']
- arch-overview.md:101 `envId` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:294']
- arch-overview.md:155 `writeProvider` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108']
- arch-overview.md:155 `ProviderProfile` not within ±5 of any ref ['core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108']
- arch-overview.md:163 `publishPreferenceOutboxes` not within ±5 of any ref ['core/crates/node/runtime/src/SpacePersistenceSyncService.rs:718']
- arch-overview.md:249 `Binding(key)` not within ±5 of any ref ['docs/core-node-space-binding-architecture.md:354']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #25 core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2108 -> mapped 2101 :: writeProvider 把完整 ProviderProfile 作为同步偏好值写入 provider_<id> 键 | terms: ['ProviderProfile', 'provider_', 'writeProvider']
- #29 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:718 -> mapped 701 :: localStateSummary 调用 publishPreferenceOutboxes 发布偏好同步 outbox | terms: ['localStateSummary', 'outbox', 'publishPreferenceOutboxes']
- #44 docs/core-node-space-binding-architecture.md:146 -> mapped 151 :: 聊天路由直接使用现有 chatId 作为 key；Binding 不表示业务数据位于目标节点 | terms: ['Binding', 'chatId']
- #45 docs/core-node-space-binding-architecture.md:171 -> mapped 176 :: 每次比较写入成功后 generation 单调递增，同时标识目标节点即将执行的 continuation | terms: ['continuation', 'generation']
- #48 docs/core-node-space-binding-architecture.md:185 -> mapped 190 :: 内置 admin、user、relay 角色均具有 storage.provide；业务副本同步只在双方具备 storage.provide 且实际提供 Core 存储服务时运行 | terms: ['Core', 'admin', 'relay', 'storage.provide', 'user']
- #49 docs/core-node-space-binding-architecture.md:202 -> mapped 207 :: SpacePersistenceSyncService 是 CoreNode 启动后长期运行的服务，经认证路由与可达成员持续交换本地操作日志和向量时钟 | terms: ['CoreNode', 'SpacePersistenceSyncService']
- #50 docs/core-node-space-binding-architecture.md:218 -> mapped 223 :: 具备存储复制授权、处于正常变更门控状态的可达成员在每个同步周期使用 syncClockDigest 探针判断是否需要完整交换 | terms: ['syncClockDigest']
- #52 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:790 -> mapped 775 :: 未获存储复制授权的成员走 authority_only 分支，不调用 probeRemoteClockSummary，直接继续控制交换 | terms: ['authority_only', 'probeRemoteClockSummary']
- #53 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:821 -> mapped 806 :: probeRemoteClockSummary 经 PeerSyncMethod::SyncClockDigest 读取对端时钟摘要 | terms: ['PeerSyncMethod', 'SyncClockDigest', 'probeRemoteClockSummary']
- #54 docs/core-node-space-binding-architecture.md:233 -> mapped 238 :: 同步页单侧一页最多 DEFAULT_SYNC_PAGE_BYTES（4 MiB） | terms: ['DEFAULT_SYNC_PAGE_BYTES']
- #60 docs/core-node-space-binding-architecture.md:321 -> mapped 326 :: ttl 每转发一次减一；无有效路径、TTL 用尽或目标不属于 Space 时属于路由失败 | terms: ['Space']
- #61 docs/core-node-space-binding-architecture.md:348 -> mapped 353 :: 本地 App 始终首先进入本机 CoreNodeRouter | terms: ['CoreNodeRouter']
- #63 docs/core-node-space-binding-architecture.md:371 -> mapped 376 :: 请求类型由真实 Core 方法上的 #[operit_core_route(...)] 声明，经 typed Core codegen 生成；未标注的方法始终留在本地 Core | terms: ['Core', 'codegen', 'operit_core_route', 'typed']
- #70 docs/core-node-space-binding-architecture.md:443 -> mapped 448 :: operit-link 负责 Call、Watch、Push、事件、错误和流的协议契约 | terms: ['Call', 'Push', 'Watch', 'link', 'operit']
- #71 docs/core-node-space-binding-architecture.md:444 -> mapped 449 :: 架构文档 §8 表格中的 node/peer-link 负责认证连接承载、心跳、请求关联和连接生命周期 | terms: ['link', 'node', 'peer']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #42 docs/core-node-space-binding-architecture.md:93 :: 配对完成后不会自动加入设备空间
- #51 core/crates/node/runtime/src/SpacePersistenceSyncService.rs:775 :: 同步门控先处理退避、待处理工作与失败重试，退避未到期时本轮跳过
