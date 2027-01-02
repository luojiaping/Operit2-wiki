---
title: 持久化同步（总览）
module: arch
platforms: [all]
sources: [docs/sync-architecture.md, docs/transaction-model.md, docs/transaction-sync-contract.md, core/crates/node/runtime/src/SyncConsistency.rs, core/crates/node/runtime/src/SpacePersistenceSyncService.rs, core/crates/persistence/store/src/SyncOperationStore.rs, core/crates/persistence/store/src/PreferenceMerge.rs, core/crates/persistence/store/src/Transaction.rs]
date: 2026-11-11
---

## 概述

持久化同步是同一 Space 内具备 `storage.provide` 且提供 Core 存储服务的节点之间交换持久化操作与 Blob 的机制（`core/crates/node/runtime/src/peer/sync_dispatch.rs:136`）。配对、成员资格、路由可达性和存储授权分别校验（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:847`）。

业务修改以事务为单位原子提交，由后来修改生效；最终同步后，两个文件一致（`docs/transaction-sync-contract.md:5`）。

本页是总览：只讲同步的职责分工、数据路径、事务模型与强制校正的判定条件。偏好重放、文件同步、发现配对、协议版本的机制细节见第 7 章多设备同步（[[sync-overview|同步总览]]、[[sync-transaction-model|事务模型与同步契约]]、[[sync-workspace-files|工作区文件同步与 .operit/sync.json]]、[[sync-protocol-version|协议版本与构建指纹]]）。

## AI 速览

`SpacePersistenceSyncService` — 授权、交换、分页、Blob 与调度（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）
`SyncOperationStore` — 原始操作、身份指纹、接收凭据与日志查询（`core/crates/persistence/store/src/SyncOperationStore.rs:624`）
`PreferenceMerge` — 偏好 owner 声明与物化协调（`core/crates/persistence/store/src/PreferenceMerge.rs:34`）
`PreferencesDataStore` — 单数据集工作副本与原子提交（`core/crates/persistence/store/src/PreferencesDataStore.rs:1343`）
`Transaction::compaction` — 公共合并函数，Preference 同步用它选择有效事务（`core/crates/persistence/store/src/PreferenceMerge.rs:709`）
`Transaction.rs` — 事务模型的实现入口（`core/crates/persistence/store/src/lib.rs:23`）

主入口：`SpacePersistenceSyncService`，负责授权、交换、分页、Blob 与调度（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）。

数据流向：本地业务变更 → 数据集原子提交 → 持久 outbox → 操作日志 → Router / PeerSync → 原始操作与接收凭据 → 数据集解码与重放计划 → 原子提交 → 通知（`core/crates/persistence/store/src/SyncOperationStore.rs:951`、`core/crates/persistence/store/src/transaction/Kernel.rs:303`）。

## 核心机制

### 谁参与、什么进同步

- 同一 Space 内具备 `storage.provide` 且提供 Core 存储服务的节点交换持久化操作与 Blob（`core/crates/node/runtime/src/peer/sync_dispatch.rs:136`）。配对、成员资格、路由可达性和存储授权分别校验（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:847`）。
- 同步目标分三类：`DataStore`、`SQL`、`File`（`docs/transaction-model.md:6`）。
- 每个偏好文件是独立数据集，一个数据集失败不能阻止独立数据集提交（`core/crates/persistence/store/src/PreferenceMerge.rs:272`）。跨文件业务操作不具备单次原子性（`docs/sync-architecture.md:7`）。
- 布局状态只属于本节点，不参与 Space 同步，也不能由远端版本推进（`core/crates/persistence/store/src/PreferenceLayout.rs:67`）。当前对话选择属于本机状态，各端独立保存（`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:299`）。

### 接收与应用是两件事

- 一次接收与一次业务应用是不同事实：操作可靠保存后才能推进接收凭据，业务提交完成后才能标记已应用（`docs/sync-architecture.md:9`）。相同操作身份必须携带相同内容，重复投递幂等，内容冲突明确报错（`core/crates/persistence/store/src/Transaction.rs:64`）。
- 远端保存原文后登记接收，业务原子提交后登记已应用（`docs/sync-architecture.md:9`）。

### 偏好重放计划

- 偏好操作包含完整赋值、完整删除、整数增量和字段修改（`core/crates/persistence/store/src/Transaction.rs:177`）。
- 完整赋值或删除重置同一根条目此前的效果（`core/crates/persistence/store/src/transaction/Compaction.rs:153`）；随后的字段修改和整数增量继续生效，并满足实际依赖（`core/crates/persistence/store/src/transaction/Compaction.rs:236`）。
- 计算计划不改写存续历史；整笔效果被完整覆盖后载荷才可回收，保存期封存另保留覆盖与指纹（`core/crates/persistence/store/src/transaction/Compaction.rs:1`）。有效操作依赖缺失时，整个数据集工作副本不提交（`core/crates/persistence/store/src/PreferencesDataStore.rs:3072`）。
- 实体身份合并只执行已明确记录的决定，传输分页或分块结束不能授予业务合并许可（`core/crates/persistence/store/src/PreferenceMerge.rs:565`）。

### 布局与迁移

- 偏好布局由节点本地的 `PreferenceLayout` 管理，迁移步骤必须可重入：先提交目标数据，再登记退役路径，最后由 DataStore 原子提交布局版本与退役声明（`core/crates/persistence/store/src/PreferenceLayout.rs:26`）。
- 跨文件迁移不宣称具有跨文件原子性，失败时布局版本不推进，同步保留原待处理操作（`docs/sync-architecture.md:7`、`core/crates/persistence/store/src/PreferenceLayout.rs:25`）。
- 迁移等价式要求同一规则作用于状态和事务的结果一致，存续事务保持原文（`docs/transaction-model.md:48`）。
- 收到未来格式时，原文进入待处理，升级就绪后应用（`docs/transaction-sync-contract.md:48`）。旧路径事务晚到时，按 layout 映射交给当前归属（`docs/transaction-sync-contract.md:49`）。

### 提交、outbox 与锁

- 偏好业务值和内部 `__operit_preferences_replication` 字段经 Host 原子写入一起提交（`core/crates/persistence/store/src/PreferencesDataStore.rs:97`）。
- 业务提交后归档原始操作，归档可靠完成后清除 outbox；归档失败保留同一操作供后续发布，业务提交失败不能产生可导出的操作（`core/crates/persistence/store/src/SyncOperationStore.rs:951`）。
- 数据集锁覆盖历史收集、归档与 outbox 合并、解码、重放和提交（`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:717`）。

### 会话删除是终态

- 整段会话删除删除所选会话及其后代组成的整棵子树，使用保留的 SQL 事务操作，子树内每个会话的历史行删除、删除事实与接收凭据在同一事务提交（`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:456`）。
- 删除操作载荷保留在 `sync_sql_deletions`，持久化生命周期查询使用随 SQL 快照传输的 `sync_sql_versions` 中的 `delete:chats`，不依赖 Space 成员或 Binding；对同一会话 ID，删除是终态而非可被后续 upsert 撤销的普通字段（`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:429`、`core/crates/persistence/store/src/db/AppDatabase.rs:1461`）。
- 数据库 28 → 29 为删除事实建立查询索引，并在同一升级事务内清除旧链路已删除却又被恢复的会话行（`core/crates/persistence/store/src/db/AppDatabase.rs:1509`）。
- 退出后删除、重新加入也遵守删除规则（`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:426`）。

### 日志、待应用记录与内存边界

- 生产日志位于 `transactions.sqlite`，聊天和插件 SQL 通过同一 source 接口导出各自的业务日志（`core/crates/persistence/store/src/transaction/Journal.rs:40`、`core/crates/persistence/store/src/transaction/Kernel.rs:194`）。
- 收据、domain、数据集和水位先筛选；偏好域不进行实体状态压缩，delivery 模式下 binding 亦发送完整历史（`core/crates/persistence/store/src/SyncOperationStore.rs:2923`）。
- 页面按精确序列化字节数与记录数限制；单条超限记录由传输层处理（`core/crates/persistence/store/src/SyncOperationStore.rs:392`）。
- 待应用原件、收据和指纹保存在 `transactions.sqlite`，应用完成后更新 SQL 状态（`core/crates/persistence/store/src/transaction/Journal.rs:40`）。
- 旧 `receive_state.json` 和 `pending` 目录 仅供首次迁移读取，提交后清理（`core/crates/persistence/store/src/SyncOperationStore.rs:2305`、`core/crates/persistence/store/src/SyncOperationStore.rs:2312`）。

### 一致性比较

- 一致性清单只使用 `digest` 判断内容是否相同（`core/crates/persistence/store/src/Transaction.rs:1525`）；连接与业务同步统一使用 `PeerProtocol::VERSION` 判断兼容性，同步收据没有独立版本（`core/crates/node/runtime/src/NodeSpaceService.rs:533`）。
- 聊天 owner 比较时排除 SQLite 本地分配的 `messageId` 和 `variantId`，插件 owner 排除对象存储的本地 CAS version（`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:97`）。
- 比较范围由各端自己的本轮导出收据确定，无需两端同时采样（`core/crates/node/runtime/src/SyncConsistency.rs:237`）。

### 设备对调度与 Blob

- 同一对已授权存储节点仅由 CoreNode ID 字典序较小的一端协调完整双向交换（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:849`）。
- 轻量探测和完整收据使用同一个本地创作时钟、投影计数及设备偏好修订摘要（`core/crates/persistence/store/src/SyncOperationStore.rs:1326`）。
- Blob 引用按内容哈希和大小去重，每页每端一次批量存在性调用；传输前后仍检查存储授权，落盘后仍验证完整哈希（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1617`、`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1714`）。

### 诊断日志

- `sync_cycle.start` 记录本轮合并的唤醒来源，周期开始不表示执行了全量快照传输（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1878`）。
- `sync_gate.required` 记录进入对端同步流程的条件（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1068`）。
- `sync_pass.start`、`sync_pass.done`、`sync_pass.failed` 记录目标节点、调用来源、排队与执行耗时及失败后的重试时间（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:752`、`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:780`、`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:794`）。
- `sync_consistency.correct` 日志输出 `target`、`mode=snapshot`、`owner`、`reason`、`source`、`localDigest`、`remoteDigest`、`localContentBytes`、`remoteContentBytes`、`damaged`、`localRevision`、`remoteRevision` 字段；`reason` 取 `local-missing`、`remote-missing`、`damaged`、`restored-baseline`、`content-size`、`equal-revision-drift`、`revision-drift` 七值（`core/crates/node/runtime/src/SyncConsistency.rs:76` `core/crates/node/runtime/src/SyncConsistency.rs:87`）。
- 同步架构文档现只讲完成条件，不再列诊断日志的 reason 取值（`docs/sync-architecture.md:1`）。
- 实际输出的 `reason` 取 `local-missing`、`remote-missing`、`damaged`、`restored-baseline`、`content-size`、`equal-revision-drift`、`revision-drift` 七值（`core/crates/node/runtime/src/SyncConsistency.rs:76`）。
- `sync_consistency.snapshot` 日志输出 `target`、`owner`、`kind`、`localSource`、`coverageBytes`、`bytes`、`hash` 字段（`core/crates/node/runtime/src/SyncConsistency.rs:165`）。
- `kind` 区分 correction 与 initialization，`coverageBytes` 是接收端覆盖凭据大小（无覆盖时为 0），`bytes` 是导出的 Blob 大小（`core/crates/node/runtime/src/SyncConsistency.rs:165`）。
- `sync_consistency.applied` 日志输出 `target`、`mode=snapshot`、`owner`、`source` 字段（`core/crates/node/runtime/src/SyncConsistency.rs:114`）。
- `sync_consistency.done` 日志输出 `target`、`mode=snapshot`、`corrections`、`complete`、`elapsedMs` 字段（`core/crates/node/runtime/src/SyncConsistency.rs:135`）。
- 快照导出期间文件变化时，`snapshotChanged` 判定为版本竞争，校正返回 Stale 并记 `sync_consistency.recapture`（stage=export），不输出 deferred 日志（`core/crates/node/runtime/src/SyncConsistency.rs:120` `core/crates/node/runtime/src/SyncConsistency.rs:230`）。
- 定位重复快照矫正时先搜索 `mode=snapshot`，再按目标节点和时间对照 gate 与周期来源（`core/crates/node/runtime/src/SyncConsistency.rs:87`）。

### 事务模型与合并

- 完整状态由归属与版本、值、业务修订、删除事实、身份映射、各修改范围的优先级、尚需保留的增量贡献构成；检查点另保存精确的历史覆盖集合 K（`docs/transaction-model.md:29`）。
- 普通文件以路径为原子边界，操作是带源修改时间的完整 upsert 或 delete；修改时间和大小决定文件判同（`docs/transaction-model.md:31`）。
- 字段范围独立比较优先级：父级删除 @30 后字段写入 @20 保持删除，字段写入 @50 只重建该字段需要的对象或 ID 记录容器（`docs/transaction-model.md:33`）。
- 同一归属、同一字段的绝对赋值按后来修改生效（`docs/transaction-model.md:274`）。
- 合并以整个原子事务为单位：旧事务同时修改 x、y，新事务仅覆盖 x 时，y 仍有效，旧事务整体保留（`docs/transaction-model.md:284`）。
- 两种迁移均须满足合并相容性，同时转换基线、事务和归属覆盖凭据（`docs/transaction-model.md:286`）。
- 离线端通过基线接续，已覆盖历史按空效果确认，其余修改继续按原顺序合并（`docs/transaction-model.md:293`）。
- 历史覆盖信息差异本身不触发全量（`docs/transaction-model.md:301`）。

### 强制校正

- 正常内容差异校正的前提为两端导出范围都未过期且最终内容仍不同（`docs/transaction-model.md:298`）。
- 内容相同时仍会生成完整校正计划：correctionPlans 在 `Source::Equal` 且该 owner 在失败清单中，或任一端仍有该 owner 的 `pending` 或 `skipped` 原文时，按内容字节数、业务修订与节点优先序选权威端（`core/crates/node/runtime/src/SyncConsistency.rs:266`）。
- 确定的能力／数据失败记录日志并封存为 `skip`，在本次任务的最终检查中强制复制该 `owner` 的完整快照；内容已经相同但有失败原件时仍重建该 owner 的初始化基线，健康 owner 不因其他文件失败而重导（`core/crates/persistence/store/src/transaction/Kernel.rs:294`）。
- 内容已经相同但仍有 `skip` 时也完成封存，矫正携带双方当次捕获的 `pending`／`skip` ID 与文件覆盖范围写入初始化事务，然后清理对应旧原文（`core/crates/node/runtime/src/SyncConsistency.rs:99`、`core/crates/node/runtime/src/SyncConsistency.rs:265`）。
- 一致性校正由失败操作清单驱动：本轮失败操作 ID 收集进 `failed` 映射，传入 `synchronizeConsistency` 并以本轮持久收据边界校验（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1381`）。
- 交换中出现待处理操作或错误时，`recordPendingWork` 置对端 gate 的 `pendingWork` 为真（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1147` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1396`）；整轮同步 Complete 时 `pendingWork` 只按 `pendingBodies` 重算（有待传输文件体时为真）且 `streamWait` 清空；无持久边界时不完成、不推进基线（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1395`）。
- 权威内容先排除损坏端，restoration 不同时取较新的恢复基线，其余按同步业务内容字节数 `contentBytes`、业务修订、节点优先序依次比较选出（`core/crates/persistence/store/src/Transaction.rs:1530`）。
- 直接复制权威方的完整同步文件，并在两端保存相同初始化事务（`docs/transaction-model.md:304`、`docs/transaction-model.md:308`）。
- 校正后的覆盖集合取双方已处理身份的并集，校正结果以事务合并封存（`docs/transaction-model.md:311`、`docs/transaction-model.md:318`）。
- 故障恢复是人为规定的权威替换，允许权威内容不同于损坏历史的重放结果（`docs/transaction-model.md:324`、`docs/transaction-model.md:331`）。
- 本轮完成蕴含两端迁移、事务处理及对应校验协议均就绪且内容相等；全量校正后两端具有同一条初始化事务（`docs/transaction-model.md:336`、`docs/transaction-model.md:342`）。
- 内容仍不一致说明事务链路已有损坏，对每个 owner 选完整且未损坏、同步业务内容字节数更大的一方，复制其完整同步文件及检查点，沿用源业务修订；缺失文件一并补齐（`docs/transaction-sync-contract.md:15`）。
- 校正落地时两端保存相同的整文件初始化事务，覆盖范围取双方已处理身份的并集，并删除已封存的旧载荷（`docs/transaction-model.md:331`）。

## 关键符号

- `SpacePersistenceSyncService` — 授权、交换、分页、Blob 与调度（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`）
- `SyncOperationStore` — 原始操作、身份指纹、接收凭据与日志查询（`core/crates/persistence/store/src/SyncOperationStore.rs:624`）
- `PreferenceMerge` — 偏好 owner 声明与物化协调（`core/crates/persistence/store/src/PreferenceMerge.rs:34`）
- `PreferencesDataStore` — 单数据集工作副本与原子提交（`core/crates/persistence/store/src/PreferencesDataStore.rs:1343`）
- `PreferenceLayout` — 节点本地的偏好布局管理，管文件的创建、设置所有权转移和旧路径退役（`core/crates/persistence/store/src/PreferenceLayout.rs:26`）
- `Transaction::compaction` — 公共合并函数，Preference 同步用它选择有效事务（`core/crates/persistence/store/src/PreferenceMerge.rs:709`）
- `Transaction.rs` — 事务模型的实现入口（`core/crates/persistence/store/src/lib.rs:23`）
- `receive_state.json` — 已退休的待应用记录账本，旧文件与 `pending` 目录 仅供首次迁移读取，提交后清理（`core/crates/persistence/store/src/SyncOperationStore.rs:2305`、`core/crates/persistence/store/src/SyncOperationStore.rs:2312`）
- `transactions.sqlite` — 生产日志数据库（`core/crates/persistence/store/src/transaction/Journal.rs:40`）
- `sync_sql_deletions` — 删除操作载荷的保留表（`core/crates/persistence/store/src/db/AppDatabase.rs:1461`）
- `__operit_preferences_replication` — 偏好内部复制字段，保存初始值导入标记、来源 epoch/序号、逻辑时间、已应用指纹及待归档 outbox（`core/crates/persistence/store/src/PreferencesDataStore.rs:97`）
- `PeerProtocol::VERSION` — 连接与业务同步统一使用它判断兼容性；同步收据没有独立版本（`core/crates/node/runtime/src/NodeSpaceService.rs:533`）
- `correctionPlans` — 生成完整校正计划，内容相同时失败清单、`pending` 或 `skipped` 原文仍触发（`core/crates/node/runtime/src/SyncConsistency.rs:242` `core/crates/node/runtime/src/SyncConsistency.rs:265`）
- `synchronizeConsistency` — 执行一致性校正并返回 Complete/Stale/Unresolved，输出 correct、snapshot、applied、recapture、done 日志（`core/crates/node/runtime/src/SyncConsistency.rs:56`）

## 调用链

1. 本地业务变更 → 数据集原子提交 → 持久 outbox → 操作日志（`core/crates/persistence/store/src/SyncOperationStore.rs:951`）
2. 操作日志经 Router / PeerSync 到达对端（`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:734`）
3. 对端按原始操作与接收凭据解码并计算重放计划 → 原子提交 → 通知（`core/crates/persistence/store/src/transaction/Kernel.rs:303`）
4. 待应用原件保存在 `transactions.sqlite`，应用完成后更新 SQL 状态；旧 `receive_state.json` 仅供首次迁移读取（`core/crates/persistence/store/src/transaction/Journal.rs:40`、`core/crates/persistence/store/src/SyncOperationStore.rs:2312`）
5. 业务提交后归档原始操作，归档可靠完成后清除 outbox（`core/crates/persistence/store/src/SyncOperationStore.rs:951`）
6. 两端完成迁移和本轮增量交换后比较最终同步内容；内容仍有差异时，对每个 owner 优先以同步业务内容字节数更大的一方为权威，大小相同时按业务修订、节点优先序决定，强制校正并保存同一条初始化事务，再比较确认一致（`docs/transaction-sync-contract.md:15`）
7. 内容相同但该 owner 在失败清单中，或任一端仍有该 owner 的 `pending` 或 `skipped` 原文时，同样生成完整校正计划，按内容字节数、业务修订与节点优先序选权威端重建初始化基线（`core/crates/node/runtime/src/SyncConsistency.rs:266`）
8. 断开重连后，离线端通过基线接续，已覆盖历史按空效果确认，其余修改继续按原顺序合并（`docs/transaction-model.md:293`）

## 来源

- docs/sync-architecture.md（23 行，全文已读）
- docs/transaction-model.md（345 行，全文已读）
- docs/transaction-sync-contract.md（64 行，全文已读）
- core/crates/node/runtime/src/SyncConsistency.rs（405 行，全文已读）
- core/crates/node/runtime/src/SpacePersistenceSyncService.rs（2591 行，节选已读）
- core/crates/node/runtime/src/peer/sync_dispatch.rs（143 行，节选已读）
- core/crates/node/runtime/src/NodeSpaceService.rs（918 行，节选已读）
- core/crates/persistence/store/src/SyncOperationStore.rs（2996 行，节选已读）
- core/crates/persistence/store/src/PreferenceMerge.rs（998 行，节选已读）
- core/crates/persistence/store/src/PreferencesDataStore.rs（3144 行，节选已读）
- core/crates/persistence/store/src/PreferenceLayout.rs（198 行，节选已读）
- core/crates/persistence/store/src/Transaction.rs（2521 行，节选已读）
- core/crates/persistence/store/src/transaction/Compaction.rs（932 行，节选已读）
- core/crates/persistence/store/src/transaction/Kernel.rs（642 行，节选已读）
- core/crates/persistence/store/src/transaction/Journal.rs（871 行，节选已读）
- core/crates/persistence/store/src/transaction/PreferenceOwner.rs（1257 行，节选已读）
- core/crates/persistence/store/src/sync/SqlChatSyncStore.rs（1938 行，节选已读）
- core/crates/persistence/store/src/db/AppDatabase.rs（1820 行，节选已读）
- core/crates/persistence/store/src/repository/ChatHistoryManager.rs（2518 行，节选已读）
- core/crates/persistence/store/src/lib.rs（93 行，全文已读）

注：新版 docs/sync-architecture.md 已缩减为完成条件短文，不再引用 docs/edge-architecture.md（该文件在新基线亦不存在）；原文档中的机制细节已改锚到上述源码证据行。
