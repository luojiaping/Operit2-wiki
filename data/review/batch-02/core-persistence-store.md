---
title: 持久化——store 聚合 crate
module: core
platforms: [all]
sources: [core/crates/persistence/README.md, core/crates/persistence/store/src/lib.rs, core/crates/persistence/store/src/SqliteStore.rs, core/crates/persistence/store/src/CoreNodeIdentityStore.rs, core/crates/persistence/store/src/CoreNodeBindingStore.rs, core/crates/persistence/store/src/CoreSpaceStore.rs, core/crates/persistence/store/src/PreferencesDataStore.rs, core/crates/persistence/store/src/NodePreferencesStore.rs]
date: 2026-11-11
---

# 持久化——store 聚合 crate

## 概述

`store` 是当前聚合持久化 crate，包含 `database access`、`repositories`、`preferences`、`node identity stores`、`binding stores`、`space stores` 与 `sync stores`。`core/crates/persistence/README.md:9`

`Persistence` 域拥有 `durable state`、`repositories`、`identity data`、`bindings`、`space data` 与 `synchronization logs`。`core/crates/persistence/README.md:3`

`Persistence` 域不拥有 `realtime route selection`、`peer transport`、`business stream execution`、`provider execution` 与 `tool execution`。`core/crates/persistence/README.md:5`

`Target Split` 是目标布局计划：把聚合拆成 `core`、`preferences`、`chat`、`memory`、`workspace`、`node`、`sync` 七个 crate，不是已完成拆分。`core/crates/persistence/README.md:13`

本页只写存什么与入口；同步操作的执行与重放见 [[core-persistence-sync|持久化——同步存储]]。

## AI 速览

核心符号：

- `SqliteStore` — 共享 SQLite 连接包装器，连接由注册的 runtime host 提供。`core/crates/persistence/store/src/SqliteStore.rs:78`
- `SqliteTransaction` — 事务句柄，在事务内执行语句。`core/crates/persistence/store/src/SqliteStore.rs:563`
- `TransactionRollback` — 事务回滚也失败时同时携带 action 错误与 rollback 错误。`core/crates/persistence/store/src/SqliteStore.rs:25`
- `FromSqliteValue` — 把 host 的 SqliteValue 转成 Rust 强类型值。`core/crates/persistence/store/src/SqliteStore.rs:646`
- `ToSqliteValue` — 把 Rust 值转成 host 的 SqliteValue。`core/crates/persistence/store/src/SqliteStore.rs:699`
- sqliteParams! — 把值转成 SqliteValue 参数向量。`core/crates/persistence/store/src/SqliteStore.rs:769`
- `CoreNodeIdentity` — 只有一个字段 nodeId。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:17`
- `CoreNodeIdentityStore` — 节点身份存储，身份存在 RUNTIME_LINK_ACCESS_IDENTITY_PATH 的 CoreNodeStateStore，schema 版本为 2。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:44`
- `CoreNodeBindingRecord` — Binding 的持久化记录：key、nodeId、generation 三个字段。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`
- `CoreNodeBindingCommit` — 一次已提交的 Binding 变更：变更后的记录与持久化它的同步操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:28`
- `CoreNodeBindingStore` — Binding 记录由 RUNTIME_SYNC_DIR_PATH 上的 SyncOperationStore 持久化。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:40`
- `BINDING_SYNC_DOMAIN` — Binding 记录的同步域，值为 binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:15`
- `CoreSpace` — Space 的持久化记录：spaceId、spaceName、spaceRevision、members 四个字段。`core/crates/persistence/store/src/CoreSpaceStore.rs:26`
- `CoreSpaceStore` — new 创建的 store 记录同步操作。`core/crates/persistence/store/src/CoreSpaceStore.rs:180`
- `CoreSpaceDeviceProfile` — 设备档案，含 nodeId、displayName、userName、platform、model。`core/crates/persistence/store/src/CoreSpaceStore.rs:35`
- `CoreSpaceDevicePresence` — 设备在线状态，含 nodeId、active、baseUrl、version、updatedAt。`core/crates/persistence/store/src/CoreSpaceStore.rs:77`
- `CoreSpaceLinkAdvertisement` — 链路广告，含 targetNodeId、channelEpoch、sequence、measuredAt、expiresAt。`core/crates/persistence/store/src/CoreSpaceStore.rs:64`
- `CoreSpaceRoutePlan` — 选路计划，path 是从首跳到目标（含目标）的节点 id 列表。`core/crates/persistence/store/src/CoreSpaceStore.rs:98`
- `CORE_SPACE_RECORD_VERSION` — Space 记录的 schema 版本，值为 3。`core/crates/persistence/store/src/CoreSpaceStore.rs:19`
- `UNMEASURED_DIRECT_PEER_COST` — 无度量直连对端的选路代价，值为 1_000_000_000。`core/crates/persistence/store/src/CoreSpaceStore.rs:20`
- `COMPACT_TOPOLOGY_V1` — 拓扑紧凑编码名，值为 topologyV1。`core/crates/persistence/store/src/CoreSpaceStore.rs:142`
- `PreferencesDataStore` — 偏好存储，newWithStoragePath 创建同步偏好 store。`core/crates/persistence/store/src/PreferencesDataStore.rs:1901`
- `Preferences` — 偏好快照，PartialEq 只比较持久化值。`core/crates/persistence/store/src/PreferencesDataStore.rs:1077`
- `CoreNodeStateStore` — 节点本地状态存储，定义已由 PreferencesDataStore.rs 迁至 NodePreferencesStore.rs 并经 PreferencesDataStore 重导出；typedEntry 只解码请求的记录，不展开无关 JSON。`core/crates/persistence/store/src/NodePreferencesStore.rs:7` `core/crates/persistence/store/src/NodePreferencesStore.rs:80` `core/crates/persistence/store/src/PreferencesDataStore.rs:1365`
- `CoreNodeSecretStore` — 存节点本地凭证与密钥，接受旧版加密文件；定义已由 PreferencesDataStore.rs 迁至 NodePreferencesStore.rs 并经 PreferencesDataStore 重导出。`core/crates/persistence/store/src/NodePreferencesStore.rs:573` `core/crates/persistence/store/src/PreferencesDataStore.rs:1365`
- `PreferencesSyncDescriptor` — forStoragePath 由存储路径推导同步描述符。`core/crates/persistence/store/src/PreferencesDataStore.rs:1369`
- `PreferencesSyncedEntry` — fromOperation 要求同步操作的域为 preferences。`core/crates/persistence/store/src/PreferencesDataStore.rs:1526`
- `Flow` — subscribeWithCancellation 先发出当前值，再经共享观察源在源变化时发出新值（原 collectWithCancellation 与 waitChanged 阻塞收集路径已删除）。`core/crates/persistence/store/src/PreferencesDataStore.rs:314`
- `StateFlow` — set_value 在值不变时不通知订阅者。`core/crates/persistence/store/src/PreferencesDataStore.rs:472` `core/crates/persistence/store/src/PreferencesDataStore.rs:685`
- `combine2` — 把两个 StateFlow 合并为一个派生 StateFlow。`core/crates/persistence/store/src/PreferencesDataStore.rs:827`
- `combine5` — 最多合并五个 StateFlow。`core/crates/persistence/store/src/PreferencesDataStore.rs:893`
- `PREFERENCES_SCHEMA_VERSION_KEY_NAME` — 偏好 schema 版本键，值为 __operit_preferences_schema_version。`core/crates/persistence/store/src/PreferencesDataStore.rs:97`
- `PREFERENCES_REPLICATION_KEY` — 复制元数据键，值为 __operit_preferences_replication。`core/crates/persistence/store/src/PreferencesDataStore.rs:95`

## 核心机制

### 聚合与 feature 门控

lib.rs 用 `pub use PreferencesDataStore::*` 把偏好存储的公开项重导出到 crate 根。`core/crates/persistence/store/src/lib.rs:54`

lib.rs 用 `pub use SqliteStore::*` 把该模块的公开项重导出到 crate 根。`core/crates/persistence/store/src/lib.rs:60`

lib.rs 的 `pub use SqliteStore::*;` 重导出本身也在 `#[cfg(feature = "full")]` 门控下。`core/crates/persistence/store/src/lib.rs:59`

lib.rs 的 `repository`、`dao`、`db`、`sync` 四个模块只在 feature full 下公开。`core/crates/persistence/store/src/lib.rs:67`

`SqliteStore` 模块只在 feature full 下公开。`core/crates/persistence/store/src/lib.rs:47`

`CoreNodeBindingStore` 模块只在 feature full 下公开。`core/crates/persistence/store/src/lib.rs:10`

`WorkspaceFileSyncStore` 与 `RuntimeFileSyncStore` 只在 feature full 下公开。`core/crates/persistence/store/src/lib.rs:40`

### SQLite 连接与事务

`SqliteStore` 是共享 SQLite 连接包装器，连接由注册的 runtime host 提供。`core/crates/persistence/store/src/SqliteStore.rs:78`


`SqliteStore` 的 `openWithHost` 打开连接后经 `fromConnection` 执行 `PRAGMA foreign_keys = ON` 与 `PRAGMA recursive_triggers = ON`。`core/crates/persistence/store/src/SqliteStore.rs:203` `core/crates/persistence/store/src/SqliteStore.rs:216`

`SqliteStore` 的 `executeBatch` 执行一段 SQL 批处理（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:390`

`SqliteStore` 的 `execute` 执行一条 SQL 语句并返回受影响行数（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:396`

`SqliteStore` 的 `queryRows` 运行查询并返回全部行（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:402`

`SqliteStore` 的 `queryOne` 运行查询并返回首行的 `Option`，不存在时为空（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:414`

`SqliteStore` 的 `queryScalar` 取首行首列并转换类型，无行时报错 sqlite query returned no rows（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:421`

`SqliteStore` 的 `getUserVersion` 读 `PRAGMA user_version`（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:434`

`SqliteStore` 的 `setUserVersion` 写 `PRAGMA user_version`（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:440`

`SqliteStore` 的 `tableExists` 查 `sqlite_master` 判断指定表是否存在（经 runConnection，要求 storage host 存在，缺失时在执行 SQL 前报错）。`core/crates/persistence/store/src/SqliteStore.rs:447`

`SqliteStore` 的 `addInvalidationObserver` 注册失效回调。`core/crates/persistence/store/src/SqliteStore.rs:457`
SqliteStore 的 `addInvalidationObserver` 把实时 store 传给失效回调，回调不必持有自己的 store。`core/crates/persistence/store/src/SqliteStore.rs:457`

`SqliteStore` 的 `notifyInvalidated` 依次调用全部已注册失效回调。`core/crates/persistence/store/src/SqliteStore.rs:512`

`SqliteStore` 的 `transaction` 在 action 成功时提交，失败时显式回滚；回滚也失败时返回同时携带 action 错误与 rollback 错误的 `TransactionRollback`。`core/crates/persistence/store/src/SqliteStore.rs:552`

测试 `failed_action_rolls_back_explicitly_without_destructor_cleanup` 要求失败的 action 恰好显式回滚一次，不依赖析构清理。`core/crates/persistence/store/src/SqliteStore.rs:1113`

`SqliteTransaction` 的 `execute` 在事务内执行语句。`core/crates/persistence/store/src/SqliteStore.rs:564`

SqliteTransaction::lastInsertRowId 返回事务内最后插入行的 id。`core/crates/persistence/store/src/SqliteStore.rs:597`

`FromSqliteValue` 把 host 的 `SqliteValue` 转成 Rust 强类型值。`core/crates/persistence/store/src/SqliteStore.rs:646`

`ToSqliteValue` 把 Rust 值转成 host 的 `SqliteValue`。`core/crates/persistence/store/src/SqliteStore.rs:699`

sqliteParams! 宏把值转成 `SqliteValue` 参数向量。`core/crates/persistence/store/src/SqliteStore.rs:769`

### 节点身份

`CoreNodeIdentity` 只有一个字段 `nodeId`。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:17`

身份记录的键是 `record`。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:13`

`IdentityRecord` 只从共享记录解码 `deviceId` 字段。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:23`

新身份的 `nodeId` 格式是 core-{毫秒时间戳}-{uuid}。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:86`

CoreNodeIdentityStore::identity 在身份未初始化时报错 `CoreNode identity is not initialized`。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:59`


CoreNodeIdentityStore::writeNodeId 先校验 `nodeId` 非空，再重写共享记录的 deviceId，同时保留 Link Access 展示元数据。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:94`

CoreNodeIdentityStore::dataStore 把身份存在 `RUNTIME_LINK_ACCESS_IDENTITY_PATH` 的 `CoreNodeStateStore`，schema 版本为 2。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:112`

身份 schema 的 v1 迁移接受 JSON 字符串与已解码对象两种旧记录形态。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:122`

`validateNodeId` 只要求 `nodeId` 去空白后非空。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:140`

### Binding

Binding 的同步域是 `binding`，实体类型是 `binding`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:15`

`CoreNodeBindingRecord` 含 `key`、`nodeId`、`generation` 三个字段。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`

`CoreNodeBindingCommit` 含 `binding` 记录与持久化它的 `SyncOperation`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:28`

`CoreNodeBindingStore` 的 `new` 先经 `CoreNodeIdentityStore` 初始化本地节点身份。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:43`

Binding 记录由 `RUNTIME_SYNC_DIR_PATH` 上的 `SyncOperationStore` 持久化。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:47`

CoreNodeBindingStore::create 为新 key 创建 `generation` 为 1 的初始 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:96`

CoreNodeBindingStore::create 在 key 已存在时报错 `Binding already exists`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:94`

CoreNodeBindingStore::createLocal 以本地节点为初始目标创建 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:156`

CoreNodeBindingStore::compareAndSet 在当前节点与 `expectedNodeId` 不一致时返回 `Binding conflict` 错误。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:144`

CoreNodeBindingStore::compareAndSet 切换到不同目标并提交成功时 `generation` 加 1。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`

CoreNodeBindingStore::compareAndSet 在目标与当前相同时直接返回当前记录与最新操作，不写新记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:184`

CoreNodeBindingStore::delete 追加 `delete` 操作并清进程缓存，不要求目标执行节点在场。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:117`

CoreNodeBindingStore::applySyncedOperation 应用已同步的 Binding 操作，不产生新的本地操作。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:248`

CoreNodeBindingStore::applyBootstrapOperation 应用 Space 引导的 Binding 操作，跳过本地冲突过滤。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:254`

CoreNodeBindingStore::applyImmediateOperation 经 `applyOperation` 以 observe=false 落库直接传输的操作，不推进持久化时钟（原 appendUnobservedOperation 路径已删除）。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:213`

`loadBindings` 按 `bindingOperationOrder` 取每个实体的最新操作（原 materializeBindingRecords 已并入 `loadBindings`）。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:282``core/crates/persistence/store/src/CoreNodeBindingStore.rs:305`

只有 `upsert` 操作能成为当前 Binding 记录，delete 操作不产生记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:361`

`validateBindingOperation` 要求域、实体类型、操作名与 `EntityState` 语义四者一致。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:373`

Binding 的 `delete` 操作载荷必须为 `null`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:382`

Binding 的 `generation` 必须为正数。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:394`

同一 storage host 与同步根路径上的 Binding store 共享一份进程内缓存。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:54`

本地 compare-and-set 语义由 `prepareSelection` 在 journal writer 内校验选择并生成载荷、再由 publishSelection 发布保持（原 commitSelection 已拆为 `prepareSelection` 与 publishSelection，原 coreNodeBindingMutationLock 进程内互斥锁已删除）。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:320`

### Space 成员与投影

`CoreSpace` 含 `spaceId`、`spaceName`、`spaceRevision`、`members` 四个字段。`core/crates/persistence/store/src/CoreSpaceStore.rs:26`

Space 记录的 schema 版本是 3。`core/crates/persistence/store/src/CoreSpaceStore.rs:19`

CoreSpaceStore::new 创建的 store 记录同步操作。`core/crates/persistence/store/src/CoreSpaceStore.rs:180`

CoreSpaceStore::newNodeLocal 创建的端点 store 不记录同步操作、业务复制时钟与日志。`core/crates/persistence/store/src/CoreSpaceStore.rs:192`

新 Space 的初始显示名是 `Operit`。`core/crates/persistence/store/src/CoreSpaceStore.rs:1705`

新 Space 的 id 格式是 space-{uuid}。`core/crates/persistence/store/src/CoreSpaceStore.rs:1711`

CoreSpaceStore::initializeNamed 在成员记录不存在时创建 `spaceRevision` 为 1 的成员记录，记录已存在时不覆盖、直接返回已有记录。`core/crates/persistence/store/src/CoreSpaceStore.rs:208` `core/crates/persistence/store/src/CoreSpaceStore.rs:219`

`mergedProjection` 把本地与对端成员合并，新 revision 取两者最大值加 1；本地未初始化时直接报错、不自动建单例（merge 先初始化再调用它）。`core/crates/persistence/store/src/CoreSpaceStore.rs:271`

`adoptAt` 拒绝 revision 更旧的加入投影。`core/crates/persistence/store/src/CoreSpaceStore.rs:294`

adoptAt 在同 revision 但 `spaceId` 或 `spaceName` 不同时报错。`core/crates/persistence/store/src/CoreSpaceStore.rs:300`

CoreSpaceStore::rename 把 Space 的 revision 加 1。`core/crates/persistence/store/src/CoreSpaceStore.rs:398`

CoreSpaceStore::leave 创建新单例 Space，成员只有本设备；损坏的对端记录与缺失的本地 profile 不阻止退出。`core/crates/persistence/store/src/CoreSpaceStore.rs:414`

CoreSpaceStore::removeRemoteMember 拒绝移除本设备，本设备退出须用 `leave`。`core/crates/persistence/store/src/CoreSpaceStore.rs:523`

CoreSpaceStore::removeRemoteMember 把被移除成员重写为 revision 为 1 的独立 Space。`core/crates/persistence/store/src/CoreSpaceStore.rs:555`

CoreSpaceStore::removeRemoteMember 把其余成员投影的 revision 加 1。`core/crates/persistence/store/src/CoreSpaceStore.rs:562`

CoreSpaceStore::alignRemoteMemberRecord 对本地设备拒绝，本地成员只能经 `leave` 退出。`core/crates/persistence/store/src/CoreSpaceStore.rs:589`

CoreSpaceStore::admitRemoteMember 先写设备 profile 再把成员加入投影，不要求对端提供业务存储。`core/crates/persistence/store/src/CoreSpaceStore.rs:626`

CoreSpaceStore::writeLocalProtocol 只刷新协议身份，不把软件版本当作兼容性变化。`core/crates/persistence/store/src/CoreSpaceStore.rs:672`

CoreSpaceStore::writeLocalDeviceProfile 在展示字段不变时直接返回已有 profile，不重写；展示字段变化时新 profile 的 updatedAt 取当前时间与旧 updatedAt 加 1 的较大者，保证严格递增。`core/crates/persistence/store/src/CoreSpaceStore.rs:716` `core/crates/persistence/store/src/CoreSpaceStore.rs:729`

CoreSpaceStore::writeLocalDeviceProfile 写本地设备档案时，若 Space 仍是 revision 1 的初始单成员 Space 且名仍为默认名，则把 Space 重命名为设备显示名。`core/crates/persistence/store/src/CoreSpaceStore.rs:699`

CoreSpaceStore::importDeviceProfiles 跳过 `updatedAt` 不比已有记录新的 profile。`core/crates/persistence/store/src/CoreSpaceStore.rs:825`

CoreSpaceStore::deviceProfilesForCurrentSpace 在成员缺少 profile 时报错。`core/crates/persistence/store/src/CoreSpaceStore.rs:791`

readRecords 读坏的非本地记录时只记警告并跳过，读坏的本地记录时返回错误。`core/crates/persistence/store/src/CoreSpaceStore.rs:1265`

`coreSpaceFromRecords` 的记录为空时报错 `Device space is not initialized`。`core/crates/persistence/store/src/CoreSpaceStore.rs:1564`

`coreSpaceFromRecords` 在本地身份无成员记录时报错。`core/crates/persistence/store/src/CoreSpaceStore.rs:1566`

coreSpaceFromRecords 只取与本地身份同一 `spaceId` 的记录作为成员。`core/crates/persistence/store/src/CoreSpaceStore.rs:1571`

`hasSameMembershipAs` 比较除 updatedAt 外的全部成员字段。`core/crates/persistence/store/src/CoreSpaceStore.rs:1551`

`writeSpaceProjectionAt` 拒绝 revision 小于等于 0 的投影。`core/crates/persistence/store/src/CoreSpaceStore.rs:1325`

`writeMemberRecord` 经 `replaceRecord` 写成员记录，写入范围由构造器决定：new 走同步替换、newNodeLocal 走节点本地替换（原统一经 `replaceRecoverably`）。`core/crates/persistence/store/src/CoreSpaceStore.rs:1300` `core/crates/persistence/store/src/CoreSpaceStore.rs:1307` `core/crates/persistence/store/src/CoreSpaceStore.rs:1483` `core/crates/persistence/store/src/PreferencesDataStore.rs:2571`

`importTopologyRecords` 跳过本地记录与 `updatedAt` 不比已有记录新的公告。`core/crates/persistence/store/src/CoreSpaceStore.rs:1357`

导入的拓扑记录不产生本地同步操作。`core/crates/persistence/store/src/CoreSpaceStore.rs:1352` `core/crates/persistence/store/src/CoreSpaceStore.rs:1360`

### 链路、拓扑与选路

`CoreSpaceDeviceProfile` 含 `nodeId`、`displayName`、`userName`、`platform`、`model`。`core/crates/persistence/store/src/CoreSpaceStore.rs:35`

其余字段为 `coreVersion`、`protocolVersion`、`pairingIncarnation`、`updatedAt`。`core/crates/persistence/store/src/CoreSpaceStore.rs:47`

`pairingIncarnation` 标记设备加入时声明的配对代次，移除只撤销该代次的配对。`core/crates/persistence/store/src/CoreSpaceStore.rs:49`

`CoreSpaceLinkAdvertisement` 含 `targetNodeId`、`channelEpoch`、`sequence`、`measuredAt`、`expiresAt`。`core/crates/persistence/store/src/CoreSpaceStore.rs:64`

其余字段为 `smoothedRttMs`、`lossPermille`、`congestionPermille` 三个链路质量字段。`core/crates/persistence/store/src/CoreSpaceStore.rs:70`

`CoreSpaceDevicePresence` 含 `nodeId`、`active`、`baseUrl`、`version`、`updatedAt`。`core/crates/persistence/store/src/CoreSpaceStore.rs:77`

`CoreSpaceRoutePlan` 的 `path` 是从首跳到目标（含目标）的节点 id 列表。`core/crates/persistence/store/src/CoreSpaceStore.rs:98`

`CoreSpaceRoutePlan` 的 `firstHop` 返回计划的首跳。`core/crates/persistence/store/src/CoreSpaceStore.rs:106`

`CoreSpaceRoutePlan` 的 `hops` 返回路径的跳数。`core/crates/persistence/store/src/CoreSpaceStore.rs:108`

CoreSpaceStore::setDirectPeers 拒绝把本设备登记为直接对端。`core/crates/persistence/store/src/CoreSpaceStore.rs:876`

CoreSpaceStore::publishLocalLinkAdvertisement 拒绝向非活跃直接对端发布链路广告。`core/crates/persistence/store/src/CoreSpaceStore.rs:893`

CoreSpaceStore::publishLocalAdjacency 在对端集合与未过期链路都未变时返回 `false`，不写记录。`core/crates/persistence/store/src/CoreSpaceStore.rs:983`

新对端的初始链路广告 `sequence` 为 1，`channelEpoch` 为 direct-adjacency。`core/crates/persistence/store/src/CoreSpaceStore.rs:1011`

`reachableNextHopThroughPeers` 用 Dijkstra 在未过期的有向链路度量上解析首跳。`core/crates/persistence/store/src/CoreSpaceStore.rs:1097`

无度量的直连对端在选路时代价为 `1_000_000_000`。`core/crates/persistence/store/src/CoreSpaceStore.rs:20`

`UNMEASURED_DIRECT_PEER_COST` 的值是 `1_000_000_000`。`core/crates/persistence/store/src/CoreSpaceStore.rs:20`

`linkCost` 等于 1000 加 `smoothedRttMs` 乘 10、`lossPermille` 乘 25、`congestionPermille` 乘 10。`core/crates/persistence/store/src/CoreSpaceStore.rs:1798`

routePlanThroughPeers 拒绝以本设备为目标、拒绝非成员目标。`core/crates/persistence/store/src/CoreSpaceStore.rs:1082`

`deviceConnections` 只返回当前 Space 成员之间的有向直连。`core/crates/persistence/store/src/CoreSpaceStore.rs:1053`

拓扑记录不允许重复对端。`core/crates/persistence/store/src/CoreSpaceStore.rs:1745`

拓扑记录不允许自环。`core/crates/persistence/store/src/CoreSpaceStore.rs:1759`

链路广告的目标必须是直接对端。`core/crates/persistence/store/src/CoreSpaceStore.rs:1769`

拓扑记录不允许重复有向链路。`core/crates/persistence/store/src/CoreSpaceStore.rs:1772`

链路广告要求 `sequence` 为正、`expiresAt` 大于 `measuredAt`、`loss` 与 `congestion` 各不超过 1000。`core/crates/persistence/store/src/CoreSpaceStore.rs:1787`

`migrateRecord` 把 schema 2 下以字符串存放的记录解码为对象。`core/crates/persistence/store/src/CoreSpaceStore.rs:1525`

`migrateRecord` 在记录版本已不低于 3 时返回 `SchemaVersionTooNew`。`core/crates/persistence/store/src/CoreSpaceStore.rs:1527`

节点本地端点在 `nodeLocalApplicationHistoryLimit` 存在时用 topologyV1 紧凑编码存拓扑。`core/crates/persistence/store/src/CoreSpaceStore.rs:1423`

`COMPACT_TOPOLOGY_V1` 的值是 `topologyV1`。`core/crates/persistence/store/src/CoreSpaceStore.rs:142`

### 校验规则

`validateSpaceName` 要求名非空、不超过 80 字符、不含控制字符。`core/crates/persistence/store/src/CoreSpaceStore.rs:1731`

`validateDeviceProfileField` 要求字段非空、不超过 160 字符、不含控制字符。`core/crates/persistence/store/src/CoreSpaceStore.rs:1688`

`validateDeviceUserName` 要求用户名不超过 80 字符、不含控制字符。`core/crates/persistence/store/src/CoreSpaceStore.rs:1673`

`validateDevicePresence` 只在 `active` 为 true 时要求 `baseUrl` 与 `version` 非空。`core/crates/persistence/store/src/CoreSpaceStore.rs:1637`

### 偏好存储的两种形态

`PreferencesDataStore` 的字段含 `path`、`storagePath`、`storageHost`、`encryption`、`syncOperationStore`、`syncDescriptor`。`core/crates/persistence/store/src/PreferencesDataStore.rs:1343`

`PreferencesDataStore` 的字段含 `changeSignal`、`sharedState`、`schema`。`core/crates/persistence/store/src/PreferencesDataStore.rs:1348`

PreferencesDataStore::newWithStoragePath 创建同步偏好 store。`core/crates/persistence/store/src/PreferencesDataStore.rs:1901`


PreferencesDataStore::newWithStorage 创建同步偏好 store。`core/crates/persistence/store/src/PreferencesDataStore.rs:1912`

PreferencesDataStore::newEncryptedWithStorage 创建加密的同步偏好 store。`core/crates/persistence/store/src/PreferencesDataStore.rs:1923`

PreferencesDataStore::newNodeLocalWithStorage 创建节点本地 store。`core/crates/persistence/store/src/PreferencesDataStore.rs:1950`

同步 store 的 `syncOperationStore` 与 `syncDescriptor` 均存在。`core/crates/persistence/store/src/PreferencesDataStore.rs:1943`

节点本地 store 的 `syncOperationStore` 与 `syncDescriptor` 均为 `None`。`core/crates/persistence/store/src/PreferencesDataStore.rs:1968`

PreferencesSyncDescriptor::forStoragePath 由存储路径推导同步描述符。`core/crates/persistence/store/src/PreferencesDataStore.rs:1389`

同步描述符的域固定为 `preferences`，实体类型取自文件名去掉 `.preferences.json` 与 `.json` 后缀。`core/crates/persistence/store/src/PreferencesDataStore.rs:1400`

`preferenceSyncStore` 只认 members、profiles、presence 三个目录下的 `.preferences.json` 记录，topology 目录不再认。`core/crates/persistence/store/src/CoreSpaceStore.rs:1513`

CoreNodeStateStore::typedEntry 只解码请求的记录，不展开无关 JSON。`core/crates/persistence/store/src/NodePreferencesStore.rs:80`

CoreNodeStateStore::delete 同时删除文件与共享快照，避免后续相同导入被缓存跳过。`core/crates/persistence/store/src/NodePreferencesStore.rs:325`

`CoreNodeSecretStore` 存节点本地凭证与密钥，接受旧版加密文件；定义已由 PreferencesDataStore.rs 迁至 NodePreferencesStore.rs 并经 PreferencesDataStore 重导出。`core/crates/persistence/store/src/NodePreferencesStore.rs:573` `core/crates/persistence/store/src/PreferencesDataStore.rs:1365`

encodeStoredPreferences 的 `bounded` 模式指无同步描述符且存储宿主不保留偏好缓存。`core/crates/persistence/store/src/PreferencesDataStore.rs:2624`

encodeStoredPreferences 在 `bounded` 模式下写紧凑 JSON，否则写 pretty JSON。`core/crates/persistence/store/src/PreferencesDataStore.rs:2630`

读取偏好文件不改写文件，不创建新解密密钥。`core/crates/persistence/store/src/PreferencesDataStore.rs:2263`

加密偏好文件以 `format` 字段 `operit.preferences.encrypted` 标识。`core/crates/persistence/store/src/PreferencesDataStore.rs:2703`

### 偏好条目与变更

`Preferences` 的 `set` 在值不变时直接返回，不记变更。`core/crates/persistence/store/src/PreferencesDataStore.rs:1134`

`Preferences` 的 `set` 把每次写记为一条 `set` 变更。`core/crates/persistence/store/src/PreferencesDataStore.rs:1134`

增量写记为 `increment` 操作，存增量而非绝对值。`core/crates/persistence/store/src/PreferencesDataStore.rs:1181`

`Preferences` 的 `setObjectField` 只改对象的一个字段。`core/crates/persistence/store/src/PreferencesDataStore.rs:1216`

对象字段的变更记为 `patch_object` 操作。`core/crates/persistence/store/src/PreferencesDataStore.rs:1252`

`Preferences` 的 `PartialEq` 只比较持久化值，不比较待提交变更。`core/crates/persistence/store/src/PreferencesDataStore.rs:1077`

### Schema 与迁移

偏好 schema 版本键是 `__operit_preferences_schema_version`，复制元数据键是 `__operit_preferences_replication`。`core/crates/persistence/store/src/PreferencesDataStore.rs:97`

`PreferencesDataStore` 的 `withSchema` 声明当前 schema 版本与逐版本迁移回调。`core/crates/persistence/store/src/PreferencesDataStore.rs:1974`

`readSchemaVersion` 把缺失的版本键当作 0。`core/crates/persistence/store/src/PreferencesDataStore.rs:2241`

`readSchemaVersion` 接受字符串与数字两种版本写法。`core/crates/persistence/store/src/PreferencesDataStore.rs:2239`

存储版本高于声明版本时迁移返回 `SchemaVersionTooNew`。`core/crates/persistence/store/src/PreferencesDataStore.rs:2221`

迁移按版本逐级应用，每级迁移一次，完成后把 schema 版本键写为当前版本。`core/crates/persistence/store/src/PreferencesDataStore.rs:2229`

### 偏好读写与观察

`data` 在同步 store 或宿主保留偏好缓存的前提下，已缓存快照无待恢复的 durable intent 且 schema 已是最新时直接返回缓存，带 intent 的缓存进文件事务队列恢复。`core/crates/persistence/store/src/PreferencesDataStore.rs:2076`

`PreferencesDataStore` 的 `edit` 在内存中改偏好并持久化。`core/crates/persistence/store/src/PreferencesDataStore.rs:2380`

PreferencesDataStore::migrate 应用本地迁移或修复，不产生同步操作。`core/crates/persistence/store/src/PreferencesDataStore.rs:2281`

`PreferencesDataStore` 的 `replace` 整体替换快照并通知观察者。`core/crates/persistence/store/src/PreferencesDataStore.rs:2510`

`PreferencesDataStore` 的 `replace` 在内容不变且格式匹配时不写文件。`core/crates/persistence/store/src/PreferencesDataStore.rs:2510` `core/crates/persistence/store/src/PreferencesDataStore.rs:2571`

`PreferencesDataStore` 的 `replaceRecoverably` 与 `replace` 是同一替换路径。`core/crates/persistence/store/src/PreferencesDataStore.rs:2571`

`PreferencesDataStore` 的 `dataFlow` 返回带观察的 `Flow<Preferences>`。`core/crates/persistence/store/src/PreferencesDataStore.rs:1341` `core/crates/persistence/store/src/PreferencesDataStore.rs:2371`

### Flow 与 StateFlow

Flow 的 `subscribeWithCancellation` 先发出当前值，再经共享观察源在源变化时发出新值（原 collectWithCancellation 与 waitChanged 阻塞收集路径已删除）。`core/crates/persistence/store/src/PreferencesDataStore.rs:314`

StateFlow::set_value 在值不变时不通知订阅者。`core/crates/persistence/store/src/PreferencesDataStore.rs:685`

StateFlow::compare_and_set 只在当前值等于 `expect` 时替换。`core/crates/persistence/store/src/PreferencesDataStore.rs:691`

`combine2` 把两个 `StateFlow` 合并为一个派生 `StateFlow`。`core/crates/persistence/store/src/PreferencesDataStore.rs:827`

`combine5` 最多合并五个 `StateFlow`。`core/crates/persistence/store/src/PreferencesDataStore.rs:893`

### 偏好同步载荷

`PreferencesSyncedEntry` 的 `fromOperation` 要求同步操作的域为 `preferences`。`core/crates/persistence/store/src/PreferencesDataStore.rs:1526`

偏好事务要求 `formatVersion` 为 2 且至少含 2 条。`core/crates/persistence/store/src/PreferencesDataStore.rs:1559`

偏好事务的条目键必须唯一。`core/crates/persistence/store/src/PreferencesDataStore.rs:1577`

偏好同步载荷的 `formatVersion` 只接受 1 与 2。`core/crates/persistence/store/src/PreferencesDataStore.rs:1613`

复制元数据键不许作为业务条目同步。`core/crates/persistence/store/src/PreferencesDataStore.rs:1549`

schema 元数据键不许作为业务条目同步。`core/crates/persistence/store/src/PreferencesDataStore.rs:1623`

`increment`、`patch_object`、`alias` 操作要求 `Transaction` 语义。`core/crates/persistence/store/src/PreferencesDataStore.rs:1645`

PreferencesSyncedEntry::requireSchemaVersion 在远端 schema 版本高于本地时返回 `SchemaVersionTooNew`。`core/crates/persistence/store/src/PreferencesDataStore.rs:1704`

`prepareSync`、`isSyncPrepared`、`syncSnapshot`、`repairSyncedSnapshot` 四个同步入口委托给 `Transaction::preference`。`core/crates/persistence/store/src/PreferencesDataStore.rs:3018`

同步的插件偏好路径必须以 `.preferences.json` 结尾。`core/crates/persistence/store/src/PreferencesDataStore.rs:2813`

同步的插件偏好路径必须归 Space 所有，节点本地与临时存储不许同步偏好。`core/crates/persistence/store/src/PreferencesDataStore.rs:2818`

同一 storage host 与路径的偏好 store 共享同一份 shared state。`core/crates/persistence/store/src/PreferencesDataStore.rs:2892`

同一 storage host 与路径的偏好 store 共享同一个 change signal。`core/crates/persistence/store/src/PreferencesDataStore.rs:2925`

`notifyChanged` 递增版本号、唤醒等待者并调度订阅者回调。`core/crates/persistence/store/src/PreferencesDataStore.rs:2687`

## 关键符号

`SqliteStore` — 共享 SQLite 连接包装器。`core/crates/persistence/store/src/SqliteStore.rs:78`

`SqliteTransaction` — 事务内执行语句。`core/crates/persistence/store/src/SqliteStore.rs:563`

`SqliteStoreError` — 含 `TransactionRollback`，回滚失败时同时保留 action 错误与 rollback 错误。`core/crates/persistence/store/src/SqliteStore.rs:552`

`FromSqliteValue` — host 值转 Rust 强类型。`core/crates/persistence/store/src/SqliteStore.rs:646`

`ToSqliteValue` — Rust 值转 host 值。`core/crates/persistence/store/src/SqliteStore.rs:699`

sqliteParams! — 值转 `SqliteValue` 参数向量。`core/crates/persistence/store/src/SqliteStore.rs:769`

`CoreNodeIdentity` — 只有一个字段 `nodeId`。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:17`

`CoreNodeIdentityStore` — 节点身份存储，schema 版本为 2。`core/crates/persistence/store/src/CoreNodeIdentityStore.rs:44`

`CoreNodeBindingRecord` — Binding 的持久化记录。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:20`

`CoreNodeBindingCommit` — 已提交的 Binding 变更。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:28`

`CoreNodeBindingStore` — Binding 记录的持久化存储。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:40`

`BINDING_SYNC_DOMAIN` — Binding 的同步域，值为 `binding`。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:15`

`CoreSpace` — Space 的持久化记录。`core/crates/persistence/store/src/CoreSpaceStore.rs:26`

`CoreSpaceStore` — Space 成员、profile、presence、拓扑与链路的存储。`core/crates/persistence/store/src/CoreSpaceStore.rs:169`

`CoreSpaceDeviceProfile` — 设备档案。`core/crates/persistence/store/src/CoreSpaceStore.rs:35`

`CoreSpaceDevicePresence` — 设备在线状态。`core/crates/persistence/store/src/CoreSpaceStore.rs:77`

`CoreSpaceLinkAdvertisement` — 链路广告。`core/crates/persistence/store/src/CoreSpaceStore.rs:64`

`CoreSpaceRoutePlan` — 选路计划。`core/crates/persistence/store/src/CoreSpaceStore.rs:98`

`CORE_SPACE_RECORD_VERSION` — Space 记录的 schema 版本，值为 3。`core/crates/persistence/store/src/CoreSpaceStore.rs:19`

`UNMEASURED_DIRECT_PEER_COST` — 无度量直连对端的选路代价。`core/crates/persistence/store/src/CoreSpaceStore.rs:20`

`COMPACT_TOPOLOGY_V1` — 拓扑紧凑编码名。`core/crates/persistence/store/src/CoreSpaceStore.rs:142`

`PreferencesDataStore` — 偏好存储，同步与节点本地两种形态。`core/crates/persistence/store/src/PreferencesDataStore.rs:1341`

`Preferences` — 偏好快照。`core/crates/persistence/store/src/PreferencesDataStore.rs:1077`

`CoreNodeStateStore` — 节点本地状态存储，定义在 NodePreferencesStore.rs。`core/crates/persistence/store/src/NodePreferencesStore.rs:7`

`CoreNodeSecretStore` — 节点本地凭证与密钥存储，定义在 NodePreferencesStore.rs。`core/crates/persistence/store/src/NodePreferencesStore.rs:573`

`PreferencesSyncDescriptor` — 偏好同步描述符。`core/crates/persistence/store/src/PreferencesDataStore.rs:1369`

`PreferencesSyncedEntry` — 已同步的偏好条目。`core/crates/persistence/store/src/PreferencesDataStore.rs:1526`

`Flow` — 可观察的值流。`core/crates/persistence/store/src/PreferencesDataStore.rs:141`

`StateFlow` — 带当前值的可观察状态。`core/crates/persistence/store/src/PreferencesDataStore.rs:472`

`combine2` — 合并两个 `StateFlow`。`core/crates/persistence/store/src/PreferencesDataStore.rs:827`

`combine5` — 合并五个 `StateFlow`。`core/crates/persistence/store/src/PreferencesDataStore.rs:893`

## 调用链

`CoreNodeBindingStore` 的 `new` 先经 `CoreNodeIdentityStore` 初始化本地节点身份。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:43`

Binding 记录由 `RUNTIME_SYNC_DIR_PATH` 上的 `SyncOperationStore` 持久化。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:47`

CoreNodeBindingStore::create 为新 key 创建 `generation` 为 1 的初始 Binding。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:96`

CoreNodeBindingStore::compareAndSet 切换到不同目标并提交成功时 `generation` 加 1。`core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`

CoreSpaceStore::initializeNamed 在成员记录不存在时创建 `spaceRevision` 为 1 的成员记录，记录已存在时不覆盖、直接返回已有记录。`core/crates/persistence/store/src/CoreSpaceStore.rs:208` `core/crates/persistence/store/src/CoreSpaceStore.rs:219`

merge 先初始化、再经 `mergedProjection` 合并本地与对端成员，新 revision 取两者最大值加 1。`core/crates/persistence/store/src/CoreSpaceStore.rs:261`

`adoptAt` 拒绝 revision 更旧的加入投影。`core/crates/persistence/store/src/CoreSpaceStore.rs:294`

`writeMemberRecord` 经 `replaceRecord` 写成员记录，写入范围由构造器决定：new 走同步替换、newNodeLocal 走节点本地替换（原统一经 `replaceRecoverably`）。`core/crates/persistence/store/src/CoreSpaceStore.rs:1300` `core/crates/persistence/store/src/CoreSpaceStore.rs:1307` `core/crates/persistence/store/src/CoreSpaceStore.rs:1483` `core/crates/persistence/store/src/PreferencesDataStore.rs:2571`

`PreferencesDataStore` 的 `edit` 在内存中改偏好并持久化。`core/crates/persistence/store/src/PreferencesDataStore.rs:2380`

`data` 在同步 store 或宿主保留偏好缓存的前提下，已缓存快照无待恢复的 durable intent 且 schema 已是最新时直接返回缓存，带 intent 的缓存进文件事务队列恢复。`core/crates/persistence/store/src/PreferencesDataStore.rs:2076`

`prepareSync`、`isSyncPrepared`、`syncSnapshot`、`repairSyncedSnapshot` 四个同步入口委托给 `Transaction::preference`。`core/crates/persistence/store/src/PreferencesDataStore.rs:3018`

`notifyChanged` 递增版本号、唤醒等待者并调度订阅者回调。`core/crates/persistence/store/src/PreferencesDataStore.rs:2687`

## 来源

- `core/crates/persistence/README.md`（13 行，100% 已读）
- `core/crates/persistence/store/src/lib.rs`（93 行，100% 已读）
- `core/crates/persistence/store/src/SqliteStore.rs`（1159 行，100% 已读）
- `core/crates/persistence/store/src/CoreNodeIdentityStore.rs`（147 行，100% 已读）
- `core/crates/persistence/store/src/CoreNodeBindingStore.rs`（414 行，100% 已读）
- `core/crates/persistence/store/src/CoreSpaceStore.rs`（3190 行，100% 已读）
- `core/crates/persistence/store/src/PreferencesDataStore.rs`（3152 行，100% 已读）
- `core/crates/persistence/store/src/NodePreferencesStore.rs`（612 行，100% 已读）
