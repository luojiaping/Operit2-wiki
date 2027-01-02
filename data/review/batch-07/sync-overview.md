---
title: 同步总览：Space 持久化同步
module: sync
platforms: [all]
sources: [12]
date: 2026-11-11
---

## 概述

- 同一 Space 内具备 `storage.provide` 且提供 Core 存储服务的节点交换持久化操作与 Blob。`core/crates/node/runtime/src/peer/sync_dispatch.rs:136`
- 配对、成员资格、路由可达性和存储授权分别校验，配对见 [[sync-discovery-join|局域网发现、配对与加入 Space]]。`core/crates/node/runtime/src/CoreNodeRouter.rs:1929`
- `SpacePersistenceSyncService` 通过 Router 与可达的 Space 成员同步持久化数据，不拥有配对、发现或传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`
- 本地业务变更经数据集原子提交、持久 outbox 进入操作日志。`docs/sync-architecture.md:7`
- 操作日志经 `Router` / `PeerSync` 到达对端。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1995`
- 对端按原始操作与接收凭据经数据集解码与重放计划、原子提交后通知。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1414`
- `SpacePersistenceSyncService` 管授权、交换、分页、Blob 与调度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`
- `SyncOperationStore` 管原始操作、身份指纹、接收凭据与日志查询。`core/crates/persistence/store/src/SyncOperationStore.rs:624`
- `PreferenceMerge` 管偏好 owner 声明与物化协调。`core/crates/persistence/store/src/PreferenceMerge.rs:34`
- `PreferencesDataStore` 管单数据集工作副本与原子提交。`core/crates/persistence/store/src/PreferencesDataStore.rs:1343`
- 各业务 owner 管历史编码转换、业务验证与提交后运行时更新。`core/crates/persistence/store/src/transaction/Kernel.rs:177`
- `SPACE_SYNC_DOMAINS`（原 `SYNC_DOMAINS`）含 preferences、chat、binding、runtime_file、network_control、plugin_storage、usage 七个域，usage 为新纳入 Space 交换的域。`core/crates/persistence/store/src/sync/mod.rs:9`
- 同步收据不再声明独立版本，只传递业务数据；业务同步以 `requireCompatible` 判断协议兼容。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:811`
- Core/Edge 配对、路由与同步共用同一兼容身份；`requireCompatible` 只以 `VERSION` 判断兼容。`core/crates/node/runtime/src/PeerProtocol.rs:23`

## AI 速览

- `SpacePersistenceSyncService` — 通过 Router 与可达 Space 成员同步持久化数据的服务，不拥有配对、发现或传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`
- `SPACE_SYNC_DOMAINS` — 七个同步域：preferences、chat、binding、runtime_file、network_control、plugin_storage、usage（原 `SYNC_DOMAINS` 六域，usage 新纳入）。`core/crates/persistence/store/src/sync/mod.rs:9`
- `SyncOperationStore` — 原始操作、身份指纹、接收凭据与日志查询。`core/crates/persistence/store/src/SyncOperationStore.rs:624`
- `PreferenceMerge` — 偏好 owner 声明与物化协调。`core/crates/persistence/store/src/PreferenceMerge.rs:34`
- `PreferencesDataStore` — 单数据集工作副本与原子提交。`core/crates/persistence/store/src/PreferencesDataStore.rs:1343`
- `PeerSyncStatus` — 含 `local`、`remote`、`pending`、`streamWait` 与 `progress` 五个字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:58`
- `storageReplicationAllowed` — 在 `requirePeerStorageProviders` 通过时返回 true，遇 `SPACE_STORAGE_PERMISSION_DENIED` 时返回 false。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:937`
- peerPassRequired — 退避未到期时不跑整轮同步，判定点为 `backoffElapsed`；`pendingWork` 只在无 `streamWait` 时直接触发，有等待时须等探针输入变化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1016`
- exchangePairedDeviceSpaceProjection — 远端快照交给 `observePeerSpaceSnapshot` 观察。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1495`
- `validateReachableDeviceSpace` — 业务复制前校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:890`
- `transferBlobBatch` — 只做分发：本端持有时以 `SyncOfferBlobs` 把引用清单 offer 给接收端调度，实际流式传输由 `sendBlobsTo` 按接收端选定的已落盘偏移断点续传。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1724` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1729` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1782`
- `scheduleSynchronization` — 服务运行中时调度原因合并进 `synchronizationReasons` 集合，未启动时直接返回不记录。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1836`
- synchronizeDomains — 新鲜边界页先经 exchangeClocks 交换两端持久时钟并以 `validateSyncReceipt` 校验；游标续页复用已确认页的收据游标，不重复交换时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1175`
- `mergeSyncOperations` — 把两端操作按 `orderForDelivery` 排成确定顺序（SQL 初始化基线优先，其余按因果与业务顺序）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2202`
- `syncPageChunks` — 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2238`
- `blobPresence` — 每端一次分发批量查询存在性，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1715`
- 主入口函数：SpacePersistenceSyncService 的 `start`，先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:313`
- 数据流向一句话：本地业务变更经数据集原子提交、持久 outbox 进入操作日志。`docs/sync-architecture.md:7`
- 数据流向一句话（对端）：对端按原始操作与接收凭据经数据集解码与重放计划、原子提交后通知。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1414`

## 核心机制

- 配对、成员资格、路由可达性和存储授权分别校验。`core/crates/node/runtime/src/CoreNodeRouter.rs:1929`
- 同一对已授权存储节点仅由 CoreNode ID 字典序较小的一端协调完整双向交换。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:849`
- 另一端通过已鉴权的 `synchronizeRequestedPeer` 唤醒协调端；SyncRequest 已去掉 force 字段，请求不再强制整轮，协调端在对端执行槽内重新检查变更（peerPassRequired）后才决定是否交换。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1104`
- 等待端仅在长同步期间查询并镜像协调端的真实进度，结束响应携带最终进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:833`
- 业务复制放行且本地 CoreNode ID 大于目标时，本端经 requestCoordinator 发 `SyncRequest` 唤醒协调端并等待。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:817`
- 等待端在长同步期间调用 `SyncProgress` 查询并 `mirror` 协调端的真实进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:833`
- 准入不是存储授权，业务复制要求两端都提供存储。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:900`
- `storageReplicationAllowed` 在 `requirePeerStorageProviders` 通过时返回 true，遇 `SPACE_STORAGE_PERMISSION_DENIED` 时返回 false。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:937`
- 未获存储授权时 `storageReplicationAllowed` 返回 false，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:889`
- 授权更新仍到达非存储成员，不推进业务复制时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:860`
- 业务复制前调用 `validateReachableDeviceSpace` 校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:890`
- 远端 Space 的 `members` 含目标节点时才通过可达设备校验。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1537`
- 远端 Space 的 `members` 含本节点时才通过可达设备校验。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1547`
- 两端 `spaceId` 不同时返回空间不匹配错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1556`
- 以两端 `spaceId` 是否相同作为业务同步是否放行的返回值。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1522`
- 投影协议协商只针对 `activePeerNodeIds` 中且 `hasAuthenticatedSpacePeer` 的直连对端，否则返回 None。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2022`
- 中继路由上的普通控制与业务同步不依赖投影协议协商。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2020`
- `synchronizePeer` 先调用 `nodeIsReachable` 校验目标节点，不可达时返回 `CORE_NODE_UNREACHABLE` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:841`
- 对 Space 成员调用 `nodeIsReachable` 校验，不可达的目标经 `disconnected` 保留进度会话（同步中降为等待）并跳过；若门内留有 `carrier`，先经 `disconnect` 清除连接作用域信任。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:623`
- 配对对端不在 `membershipBeforeExchange` 内时，投影交换就是其整轮同步，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:608`
- `pairedPeers` 列出的配对对端中，只有活跃且未被连接策略断开的节点才交换配对 Space 投影。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:582`
- 本地业务变更经数据集原子提交、持久 outbox 进入操作日志。`docs/sync-architecture.md:7`
- 操作日志经 `Router` / `PeerSync` 到达对端。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1995`
- 对端按原始操作与接收凭据经数据集解码与重放计划、原子提交后通知。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1414`
- 偏好业务值与未完成的 `__operit_transaction_commit` 提交意图一起编码并原子写入。`core/crates/persistence/store/src/PreferencesDataStore.rs:2619`
- `FileCommit` 保存 `originals`、`retired`、`completed`、`covered` 等提交凭据，对外业务序列化只输出业务值。`core/crates/persistence/store/src/transaction/Kernel.rs:36`
- 业务提交后归档原始操作，归档可靠完成后清除 outbox。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:262`
- 归档失败保留同一操作供后续发布，业务提交失败不能产生可导出的操作。`core/crates/persistence/store/src/SyncOperationStore.rs:951`
- 数据集路径与加密策略登记在 SQL 日志的 `transaction_files`；旧 preference_outboxes.json 仅供遗留导入后清理，登记不代表业务提交成功。`core/crates/persistence/store/src/transaction/Journal.rs:804`
- 数据集重放先在锁内捕获基线，历史收集、解码与重放计算在写者锁外进行，提交前复验基线未变，冲突重试至多 2 次后报错并留待下次投递。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:1122`
- SQL 数据集使用其现有事务，具体同步应用记录与业务状态必须遵守该 owner 的提交边界。`core/crates/persistence/store/src/transaction/Kernel.rs:424`
- 一次接收与一次业务应用是不同事实，操作可靠保存后才能推进接收凭据。`docs/sync-architecture.md:9`
- 业务提交完成后才能标记已应用。`docs/sync-architecture.md:9`
- 相同操作身份必须携带相同内容，重复投递幂等，内容冲突明确报错。`docs/sync-architecture.md:13`
- 每个偏好文件是独立数据集，一个数据集失败不能阻止独立数据集提交。`core/crates/persistence/store/src/PreferenceMerge.rs:272`
- 普通稳定引用不组成跨文件事务，跨文件业务操作不具备单次原子性。`docs/sync-architecture.md:7`
- 本地存储 schema、逻辑操作契约版本和因果/来源顺序分别表达，互不替代。`core/crates/persistence/store/src/PreferencesDataStore.rs:1450`
- 本地 schema 升级只转换存储表示，不能据此丢弃历史操作或生成覆盖全部业务历史的快照。`docs/transaction-model.md:52`
- 已发布编码由对应 owner 显式解释，普通字符串保持原类型。`core/crates/persistence/store/src/PreferencesDataStore.rs:1299`
- 偏好操作包含完整赋值、完整删除、整数增量、字段修改和记录命名空间整体替换（ReplaceRecords）。`core/crates/persistence/store/src/Transaction.rs:177`
- 完整赋值或删除重置同一根条目此前的效果。`core/crates/persistence/store/src/transaction/Compaction.rs:153`
- 随后的字段修改和整数增量继续生效，并满足实际依赖。`core/crates/persistence/store/src/transaction/Compaction.rs:154`
- 同一原始事务中的其他根条目独立计算，仍在同一次数据集提交中发布。`docs/transaction-model.md:284`
- 计算计划不改写存续历史；已应用、无未决依赖且由完整初始化与精确覆盖承接的历史，按空间保存期（默认 7 天）对齐的时间块选候选（保留当前块与上一个完整块）后可封存退出增量历史，保留判重、冲突与合并所需信息。`docs/transaction-model.md:238`
- 有效操作依赖缺失时，整个数据集工作副本不提交。`core/crates/persistence/store/src/Transaction.rs:489`
- 实体身份合并只执行已明确记录的决定。`core/crates/persistence/store/src/PreferenceMerge.rs:565`
- 引用投影使用目标数据集已经提交的身份决定，传输分页或分块结束不能授予业务合并许可。`core/crates/persistence/store/src/transaction/Kernel.rs:341`
- 偏好布局由节点本地的 PreferenceLayout 管理，其 `withSchema` 只登记版本与迁移回调，自有迁移在事务内逐版本收集操作后依次执行，全部成功才写布局版本。`core/crates/persistence/store/src/PreferenceLayout.rs:77`
- 单文件 schema 管理文件内表示，布局 schema 管理文件的创建、设置所有权转移和旧路径退役。`core/crates/persistence/store/src/PreferenceLayout.rs:1`
- 跨文件迁移不宣称具有跨文件原子性，失败时布局版本不推进，同步保留原待处理操作。`core/crates/persistence/store/src/PreferenceLayout.rs:25`
- 布局状态只属于本节点，不参与 Space 同步，也不能由远端版本推进。`core/crates/persistence/store/src/PreferenceLayout.rs:67`
- 退役意味着旧来源不再拥有设置写入权，其迟到操作仅在原文归档成功后完成接收，不重建旧文件或覆盖当前实体。`core/crates/persistence/store/src/transaction/Kernel.rs:251`
- 首次打开 SQL 事务账本时导入旧 JSONL 和接收索引。`core/crates/persistence/store/src/SyncOperationStore.rs:2150`
- 旧账本导入失败时原子清空该事务账本并标记旧格式已处理，业务文件和业务 SQL 保留。`core/crates/persistence/store/src/transaction/Journal.rs:598`
- 各 owner 复用现有初始化流程从当前业务数据重建基线。`core/crates/persistence/store/src/SyncOperationStore.rs:2024`
- 导入保留作者序号下界，避免复用其他节点已持有的事务身份。`core/crates/persistence/store/src/transaction/Journal.rs:601`
- 重启不再导入该旧账本，重置本身无法提交时仍返回错误。`core/crates/persistence/store/src/SyncOperationStore.rs:2022`
- 整段会话删除使用保留的 SQL 事务操作：删除范围是所选会话及其后代组成的整棵子树（任一节点锁定则整树不删），子树内每个会话的历史行删除、删除事实与接收凭据在同一事务提交。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:456`
- 删除操作载荷保留在 sync_sql_deletions，持久化生命周期查询使用随 SQL 快照传输的 `sync_sql_versions` 中的 `delete:chats`，不依赖 Space 成员或 Binding。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:429`
- 对同一会话 ID，删除是终态而非可被后续 upsert 撤销的普通字段，迟到写入仍保留原始操作并推进接收凭据，但不重建会话或子记录。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:1663`
- 同步提交后通过 Host 调度器停止该会话的本地执行并清理界面，不另建删除 RPC。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1419`
- 数据库 28 → 29 为删除事实建立查询索引，并在同一升级事务内清除旧链路已删除却又被恢复的会话行。`core/crates/persistence/store/src/db/AppDatabase.rs:1509`
- 启动恢复当前会话时，持久化选中的会话仍存在才打开它；不存在则无条件清空持久化选择。`core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:1107`
- 生产日志位于 `transactions.sqlite`，聊天和插件 SQL 通过同一 source 接口导出各自的业务日志。`core/crates/persistence/store/src/transaction/Journal.rs:40`
- SQL 元数据索引先规划页面，再读取选中的载荷，旧 JSONL 与接收文件仅由兼容导入器读取。`core/crates/persistence/store/src/SyncOperationStore.rs:2890`
- 收据、domain、数据集和水位先筛选，调用者过滤先于实体状态压缩；偏好域不进行实体状态压缩，delivery 模式下 binding 亦发送完整历史。`core/crates/persistence/store/src/SyncOperationStore.rs:2923`
- 需要检查 payload 的记录逐条解码，页面按精确序列化字节数与记录数限制，单条超限记录由传输层处理。`core/crates/persistence/store/src/SyncOperationStore.rs:388`
- 归档和待应用记录在同一查询规划器内去重、排序与分页，应用层不能在分页之后追加完整待应用队列。`core/crates/persistence/store/src/transaction/Kernel.rs:451`
- 全局注册表持有弱引用，最后一个 Store owner 释放后，共享索引、账本和 Host 可以释放。`core/crates/persistence/store/src/SyncOperationStore.rs:1878`
- 锁顺序为接收账本在前、按设备顺序的日志锁在后。`core/crates/persistence/store/src/SyncOperationStore.rs:2210`
- 旧 `receive_state.json` 和 `pending` 仅供首次迁移读取，提交后清理。`core/crates/persistence/store/src/SyncOperationStore.rs:2308`
- `importLegacyJournal` 是已退休文件账本的唯一读取者，只在首次打开 SQL 事务账本时导入一次。`core/crates/persistence/store/src/SyncOperationStore.rs:2450`
- 生产接收由 receiveOperations 分流：非 SQL-owned 操作经 `prepareOriginals` 准备后写入日志，SQL-owned 操作由其 owner 提交收据并随待处理集返回。`core/crates/persistence/store/src/SyncOperationStore.rs:2718`
- `prepareOriginals` 先校验并编码原始操作，返回的发布闭包在 SQL 事务内写入：pending 时经 Journal::put_received 保存，非 pending 时逐条经 Journal::put_prepared 保存。`core/crates/persistence/store/src/SyncOperationStore.rs:2492` `core/crates/persistence/store/src/SyncOperationStore.rs:2522`
- SQL 完整快照仍携带所有表列和原始覆盖凭据，用于条件导出、修复与提交校验。`core/crates/persistence/store/src/Transaction.rs:1424`
- 一致性清单只使用 `digest` 判断内容是否相同，由数据所属模块排除本地辅助信息后计算，不设置旧摘要回退或兼容字段。`core/crates/persistence/store/src/Transaction.rs:1497`
- 聊天 owner 比较时排除 SQLite 本地分配的 `messageId` 和 `variantId`，按去掉本地列后的内容重新排序。`core/crates/persistence/store/src/transaction/SqlState.rs:128`
- 消息正文、业务标识、消息部件、版本事实等仍参与比较。`core/crates/persistence/store/src/transaction/SqlState.rs:200`
- 插件 owner 排除对象存储的本地 CAS `version`，身份映射忽略记录映射的来源及“自身到自身”的无效映射，相同有效映射去重，真正的别名决定和业务值仍参与比较。`core/crates/persistence/store/src/transaction/SqlState.rs:131`
- 完整快照 token 不做这些投影，因此本地行号或 CAS token 改变仍会阻止使用过期快照覆盖。`core/crates/persistence/store/src/Transaction.rs:1436`
- 轻量探测与完整收据的 stateSummary 同出 `syncProbe`：本地创作时钟、投影计数、设备偏好修订与插件存储索引一并摘要；连续流式检查点尾巴只在调度摘要里合并，收据的持久范围不合并。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1303`
- 完成基线只记录内容校验 Complete 时的持久收据边界并清空 `streamWait`；过期（Stale）或延后的比较不推进基线，边界之后的写入仍会触发下一轮。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1393`
- 周期内决策去重（cycleDecisions）不吞掉待处理、传输失败重试与校正失败后输入变化；但带 `streamWait` 的 `pendingWork` 须等探针输入变化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1018`
- Blob 引用按内容哈希和大小去重，每页每端一次批量存在性调用，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1623`
- 传输前后仍检查存储授权，落盘后仍验证完整哈希。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1694`
- 矫正日志保留 reason、选定来源、两端摘要前缀、内容字节与修订号，完成日志记录矫正数、完整性与耗时。`core/crates/node/runtime/src/SyncConsistency.rs:73`
- Blob 引用按 `contentHash` 与 `size` 去重。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1617`
- 对两端各调用一次 `blobPresence` 做批量存在性查询。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1623`
- `blobPresence` 每端一次分发批量查询存在性，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1715`
- Blob 存在性响应长度与引用数不符时返回错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1719`
- 两端都没有的 Blob 返回含 `contentHash` 的缺失错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1630`
- 从操作中调用 `requiredBlob` 提取所需 Blob 引用，解析错误直接上抛。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1587`
- `transferBlobBatch` 只做分发：本端持有时以 `SyncOfferBlobs` 把引用清单 offer 给接收端调度，实际流式传输由 `sendBlobsTo` 按接收端选定的已落盘偏移断点续传。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1724` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1729` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1782`
- `sendBlobsTo` 流式发送时每满一个缓冲与收尾发送前调用 `requirePeerStorageProviders` 检查存储授权。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1782` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1817`
- transferBlobs 在批量传输后调用 `blobPresence` 验证两端 Blob 已持久化，未持久化时报错。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1696`
- 块为空时返回 `Invalid synchronization blob chunk: hash={} offset={offset} length={length} size={}` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1812`
- 块超出声明大小时返回 `Invalid synchronization blob chunk: hash={} offset={offset} length={length} size={}` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1812`
- `sync_cycle.start` 记录本轮合并的唤醒来源，包括服务启动、同步数据变更、连接变化、加入 Space、工作区扫描和上一轮运行期间的新变更。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1878`
- 周期开始不表示执行了全量快照传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1003`
- `sync_gate.required` 记录进入对端同步流程的条件，包括首次建立基线、本地状态变化、远端时钟变化、待处理工作、流式等待输入变化、传输失败重试、校正失败后输入变化或仅交换授权。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1068`
- `sync_pass.start` 及 done/failed 记录目标节点、调用来源、排队与执行耗时、待处理状态及失败后的重试时间。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:752`
- 路由切换交接不再走整轮同步队列：非离线接管且目标不同于原归属时，先以 `prepareChatHandoff` 比较原归属与目标的物化聊天上下文，不一致时经 `exchangeChatIncrements` 只交换该聊天缺失的原始操作直至一致（旧 synchronizeForHandoff、prepareRouteMetadata 已删除）；聊天文件订阅改到 Binding 安装后由 `scheduleChatFiles` 异步调度，失败只记日志、不阻塞接管也不撤销归属。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:663` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:686` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:715` `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1234`
- `sync_consistency.correct` 以 `mode=snapshot` 记录快照修复（可为分区增量），INFO 记录 reason、owner、选定来源、两端摘要前缀、内容字节、损坏标志与修订号。`core/crates/node/runtime/src/SyncConsistency.rs:87`
- 定位重复快照矫正时先搜索 `mode=snapshot`，再按目标节点和时间对照 gate 与周期来源。`core/crates/node/runtime/src/SyncConsistency.rs:87`
- 快照矫正决策以 INFO 记录 `sync_consistency.correct`；空闲轮询来源保留在 V5 周期日志中。`core/crates/node/runtime/src/SyncConsistency.rs:87`
- 一轮同步记录 `sync_pass.start` 日志，含目标节点、触发原因、limit 与排队耗时。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:752`
- 一轮同步成功时记录 `sync_pass.done`，含业务复制是否放行、待处理状态与耗时。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:780`
- 一轮同步失败时记录 `sync_pass.failed`，含重试时间与错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:794`
- 同步任务开始时记录 `sync_cycle.start`，含本地节点、修订号与合并后的触发原因。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1878`
- 慢同步调用达到 250 毫秒时记 `sync_call.slow` 跟踪日志。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2064`
- 注册表明确声明消费域，偏好准备只处理偏好事务，不能将其他域误标为 skip。`core/crates/persistence/store/src/PreferenceMerge.rs:526`
- 普通文件的完整 upsert/delete 可以直接重试历史 skip，按已有业务顺序只物化同文件的最终胜者，缺 Blob、权限或写入失败仍保留重试，成功后才完成对应原文。`core/crates/runtime/application/src/core/application/SyncConsistency.rs:188`
- 确定的能力／数据失败记录日志并封存为 skip，在本次任务的最终检查中强制复制该 owner 的完整快照。`core/crates/persistence/store/src/transaction/Kernel.rs:199`
- 内容已经相同但有失败原件时仍重建该 owner 的初始化基线，健康 owner 不因其他文件失败而重导。`core/crates/node/runtime/src/SyncConsistency.rs:265`
- SQL 结构异常、损坏初始化和无效偏好文件仍生成带损坏证据的版本凭据，受损端只作为覆盖目标。`core/crates/persistence/store/src/Transaction.rs:1516`
- 只有结构化通信错误启动退避重试；确定无法取得完整来源或无法落盘时明确报错并记入 `correctionError`，`pendingWork` 置假且 `streamWait` 清空，不直接重试，待本地/远端输入变化或手动 synchronizeOnce 后再矫正。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1132`
- 矫正携带双方当次捕获的 pending／skip ID，与文件覆盖范围一起写入初始化事务，然后清理对应旧原文。`core/crates/node/runtime/src/SyncConsistency.rs:99`
- 后续事务从矫正后的共同基线正常重放，不再执行已封存的错误历史。`docs/transaction-model.md:322`
- 未声明同步归属的文件记录 INFO 并退出同步，原文件保留，已知旧路径通过 layout 退休。`core/crates/persistence/store/src/SyncOperationStore.rs:2789`
- 并发写入使比较过期时返回 Stale 并重新捕获持久边界交换（非强制且干净时可延后），权限检查继续生效。`core/crates/node/runtime/src/SyncConsistency.rs:120`
- 退避未到期时不跑整轮同步，判定点为 `backoffElapsed`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1016`
- 有待处理工作且无 `streamWait`（流式检查点等待）时要求跑整轮同步，判定点为 `pendingWork`；有 `streamWait` 时须等探针输入变化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1018`
- 上轮传输失败、退避已到期且无 `correctionError` 时要求重试，原因记为 `failure_retry`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1023`
- 非存储成员直接要求跑整轮同步，只交换授权，原因记为 `authority_only`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1028`
- 其余情况下调用 `probeRemoteClockSummary` 探测远端时钟摘要决定是否跑整轮同步；有 `streamWait` 时先比对等待输入、变化才重开（`stream_inputs_changed`），否则有 `correctionError` 时只比对 `attemptedState` 记录的输入是否变化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1035`
- `probeRemoteClockSummary` 调用 `SyncClockDigest` 并取其中非空的 `digest` 字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1076`
- `recordPeerPassCompleted` 在完成时清零 `consecutiveFailures`，清除 `correctionError` 与 `attemptedState`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1095`
- 非业务复制的完成经 `disconnect` 不保留 `carrier`、本地与远端时钟基线及 `streamWait`，判定点为 `lastLocalStateSummary` 与 `lastRemoteClockSummary`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:133`
- 传输类失败调用 `recordPeerPassFailed` 计入重试退避。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1129`
- 非传输类失败把错误记入 `correctionError`，`streamWait` 清空，`pendingWork` 置假，`consecutiveFailures` 清零，不直接重试。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1132`
- `peerFullSyncBackoffMs` 按连续失败次数指数退避，倍增上限为 5 次。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:150`
- 退避延迟取基数乘以 2 的倍增次方与上限 60_000 毫秒中的较小值。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:150`
- 传输失败分类只认 `CORE_NODE_UNREACHABLE` 等传输错误码，应用错误不记为网络失败。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:203`
- `backoffElapsed` 在 `consecutiveFailures` 为 0 时返回 true。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:141`
- 本地 CoreNode ID 不小于目标时拒绝同步请求，错误为 `Synchronization request targets the wrong coordinator`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1106`
- 被唤醒的同步请求返回的 `PeerSyncStatus` 含本地与远端时钟摘要、待处理标志、`streamWait` 与进度；等待端把 `streamWait` 两端顺序对调后记入门内。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1114`
- Preference 同步先按身份并集、定位并迁移到共同表示，再重放并收集事务足迹，最后用公共事务压缩的 `superseded` 计算退役事务。`core/crates/persistence/store/src/PreferenceMerge.rs:705`
- 合并结果中的删除 ID 随文件提交意图持久化，SQL 提交只执行这份清单，保留身份指纹和收据。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:273`
- 本地编辑复用相同合并函数，只查询当前格式的普通历史，不读取初始化载荷。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:151`
- 聊天和插件 SQL 继续在同库提交内维护范围索引。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:168`
- 普通合并要求独立赋值及上下文无关的迁移，原子事务仍有部分效果有效时整笔保留，声明、增量、层级范围和业务 merge rule 保留原文。`core/crates/persistence/store/src/transaction/Compaction.rs:153`
- 强制矫正时两端保存同一条完整初始化事务，删除该 owner 已封存的旧日志。`docs/transaction-model.md:322`
- 初始化保留业务修订、范围版本、删除事实、别名和精确覆盖身份，接替旧独立基线。`docs/transaction-model.md:322`
- 离线节点安装初始化后重放其未覆盖修改，空节点直接恢复完整文件。`docs/transaction-model.md:333`
- 初始化事务参加正常分页、收据和转发，较大的内容使用现有校验 Blob 传输。`core/crates/persistence/store/src/transaction/Compaction.rs:57`
- 收据、覆盖判断和导出规划只查询 SQL 元数据，普通写入不解析初始化快照。`core/crates/persistence/store/src/transaction/Journal.rs:425`
- `mergeSyncOperations` 把两端操作按 `orderForDelivery` 排成确定顺序（SQL 初始化基线优先，其余按因果与业务顺序）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2202`
- 用 `mergeSyncOperations` 合并两端操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1282`
- `new` 以 localRuntime、nodeRouter 与 spaceStore 创建一个持久化服务。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:243`
- 同节点已有服务状态在与新 localRuntime 共享应用时被复用，判定点为 `sharesApplicationWith`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:262`
- `start` 先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:313`
- `active` 已持有运行对象时直接返回，不重复启动。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:325`
- 同步变更订阅回调以 `sync_mutation` 为原因调度同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:338`
- 启动时同时启动工作区扫描器与对端变化监听器，任一启动失败只记警告。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:346`
- 启动完成时以 `service_start` 为原因调度一次同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:364`
- `stop` 清空 `active` 中的运行对象，对每个对端门调用 `disconnect` 清除连接作用域信任，连带停止工作区扫描与对端变化监听。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:379`
- 停止时运行对象被丢弃，其 `subscription` 随之分离，同步变更订阅不再回调。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:163` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:379`
- 停止时调用 `progress` 的 `clear` 清空进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:386`
- 工作区扫描器使用 Host 调度器，desktop、mobile 与 Web 共享同一生命周期与停止机制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:389`
- 工作区扫描有变更时回到 `WORKSPACE_SCAN_ACTIVE_INTERVAL_MS` 快轮询，无变更时翻倍直至 `WORKSPACE_SCAN_IDLE_INTERVAL_MS` 空闲上限。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:436`
- 工作区扫描失败时不发布缺失文件删除，扫描见 [[sync-workspace-files|工作区文件同步与 .operit/sync.json]]。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:415`
- 对端变化监听器只消费 runtime 的连接变化，不订阅发现端点，不读取或修改配对记录。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:500`
- 对端连接变化时以 `peer_connection_changed` 为原因调度同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:522`
- 服务运行中时调度原因合并进 `synchronizationReasons` 集合，未启动时直接返回不记录。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1838`
- 已有待执行任务时直接返回，不重复排队，判定点为 `synchronizationScheduled`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1845`
- 同步任务走 Host 阻塞异步任务 `core-node-space-persistence-sync`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1853`
- 同步任务结束时若仍有新变更请求或修订号变化，以 `changes_during_pass` 为原因重新调度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1916`
- 新鲜边界页先经 exchangeClocks 交换两端持久时钟并以 `validateSyncReceipt` 校验；游标续页复用已确认页的收据游标，不重复交换时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1175`
- `validateSyncReceipt` 只校验收据区间与内容的有效性，不再检查协议版本。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1980`
- `validateSyncReceipt` 把时钟解析为 `SyncReceipt` 并调用其 `validate`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1980`
- `clockStateSummary` 取收据的非空 `stateSummary` 作为状态摘要，缺失时报错。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1989`
- `localStateSummary` 先调用 `publishPreferenceOutboxes` 发布偏好 outbox，再经 `syncClockDigest` 取同步摘要。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:948`
- `synchronizeRequiredBlobs` 同步本批操作所需的 Blob 引用；SQL 初始化先尝试分区增量暂存，但 chat 域 schemaVersion 为 1 时跳过 prepareInitialization，直接复用已封存的 V1 聊天 Blob 跨对端与重试，新编辑另走独立操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1566`
- 用 `SyncOperationsSince` 按时钟或已确认页游标取两端操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1245`
- 无导出错误时，新鲜空页仍以空批量调用 `applySynchronizedOperationBatch` 重放待处理日志；游标续页的未覆盖空页直接继续下一页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1309`
- 分页以 `MAX_SYNC_PAGES_PER_PASS`（64）为单轮页预算逐页交换，未完成时继续下一页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1360`
- 页预算耗尽不做一致性判定，而是延后到下一轮（`pendingWork` 置真并重新调度）；延后时若带 `streamWait` 则不立即重排同步、等探针输入变化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1405`
- 应用批量前先调用 `synchronizeRequiredBlobs` 同步本批操作所需的 Blob。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1299`
- 用 `syncPageChunks` 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1432`
- 切分时操作保持完整，事务不被切分。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2234`
- 单条操作超过上限时返回 `SYNC_OPERATION_TOO_LARGE` 错误而不是发送。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2256`
- 分块按导出归属分别发给远端与本地的 `SyncApplyOperations` 应用。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1440`
- 应用报告中的 `failedOperationIds` 记录失败操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1452`
- 失败操作按 `owners` 映射归集进 `failed` 表，供最终一致性矫正。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1461`
- 支持快照分页时按 `snapshotHeader` 与 `snapshotControlPage` 分页拉取控制快照。`core/crates/node/runtime/src/peer/space_projection.rs:294`
- 远端快照交给 `observePeerSpaceSnapshot` 观察。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1495`
- 引用条件满足时只回发 `observeSpaceProjection` 观察，否则回发完整 `observeSpaceSnapshot`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1508`
- `callLocal` 通过本进程 Core 调用 `application` 目标的方法。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1944`
- `callRemote` 通过 Router 向目标节点发 PeerSync 方法请求。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1995`

## 关键符号

- `SpacePersistenceSyncService` — 通过 Router 与可达的 Space 成员同步持久化数据，不拥有配对、发现或传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:237`
- SpacePersistenceSyncService 的 `new` — 以 localRuntime、nodeRouter 与 spaceStore 创建一个持久化服务。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:243`
- SpacePersistenceSyncService 的 `start` — 先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:313`
- SpacePersistenceSyncService 的 `stop` — 清空 `active` 中的运行对象，连带停止工作区扫描与对端变化监听。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:379`
- SpacePersistenceSyncService 的 `synchronizeCycle` — 先初始化 spaceStore 并保留当前 Space 的成员进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:545`
- SpacePersistenceSyncService 的 synchronizeReachablePeerForReason — 同一对端的 `execution`（`Arc<tokio::sync::Mutex<()>>`，旧 PeerQueue 已删）把本地与转发的后台轮次串行化，handoff 不再优先排队、也不再走该执行槽。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:83`
- SpacePersistenceSyncService 的 `synchronizePeer` — 先调用 `nodeIsReachable` 校验目标节点，不可达时返回 `CORE_NODE_UNREACHABLE` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:841`
- SpacePersistenceSyncService 的 `storageReplicationAllowed` — 在 `requirePeerStorageProviders` 通过时返回 true，遇 `SPACE_STORAGE_PERMISSION_DENIED` 时返回 false。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:937`
- SpacePersistenceSyncService 的 `localStateSummary` — 先调用 `publishPreferenceOutboxes` 发布偏好 outbox，再经 `syncClockDigest` 取同步摘要。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:948`
- SpacePersistenceSyncService 的 peerPassRequired — 退避未到期时不跑整轮同步，判定点为 `backoffElapsed`；`pendingWork` 只在无 `streamWait` 时直接触发，有等待时须等探针输入变化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1016`
- SpacePersistenceSyncService 的 `probeRemoteClockSummary` — 调用 `SyncClockDigest` 并取其中非空的 `digest` 字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1076`
- SpacePersistenceSyncService 的 `recordPeerPassCompleted` — 在完成时清零 `consecutiveFailures`，清除 `correctionError` 与 `attemptedState`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1091` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1098`
- SpacePersistenceSyncService 的 `synchronizeRequestedPeer` — 本地 CoreNode ID 不小于目标时拒绝同步请求，错误为 `Synchronization request targets the wrong coordinator`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1104`
- SpacePersistenceSyncService 的 synchronizeDomains — 新鲜边界页先经 exchangeClocks 交换两端持久时钟并以 `validateSyncReceipt` 校验；游标续页复用已确认页的收据游标，不重复交换时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1175`
- SpacePersistenceSyncService 的 applySynchronizedOperationBatch — 应用批量前先调用 `synchronizeRequiredBlobs` 同步本批操作所需的 Blob。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1299`
- SpacePersistenceSyncService 的 exchangePairedDeviceSpaceProjection — 远端快照交给 `observePeerSpaceSnapshot` 观察。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1495`
- SpacePersistenceSyncService 的 `validateReachableDeviceSpace` — 业务复制前校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:890`
- SpacePersistenceSyncService 的 `synchronizeBlobReferences` — 同步给定 Blob 引用到缺失的一端。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1609`
- SpacePersistenceSyncService 的 `blobPresence` — 每端一次分发批量查询存在性，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1715`
- SpacePersistenceSyncService 的 `transferBlobBatch` — 只做分发：本端持有时以 `SyncOfferBlobs` 把引用清单 offer 给接收端调度，实际流式传输由 `sendBlobsTo` 按接收端选定的已落盘偏移断点续传。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1724` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1729` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1782`
- SpacePersistenceSyncService 的 `scheduleSynchronization` — 服务运行中时调度原因合并进 `synchronizationReasons` 集合，未启动时直接返回不记录。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1836`
- `projectionProtocol` — 投影协议协商只针对 `activePeerNodeIds` 中且 `hasAuthenticatedSpacePeer` 的直连对端，否则返回 None。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2022`
- `mergeSyncOperations` — 把两端操作按 `orderForDelivery` 排成确定顺序（SQL 初始化基线优先，其余按因果与业务顺序）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2202`
- `syncPageChunks` — 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:2238`
- `validateSyncReceipt` — 只校验收据区间与内容的有效性，不再检查协议版本。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1980`
- `clockStateSummary` — 取收据的非空 `stateSummary` 作为状态摘要，缺失时报错。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1989`
- `callLocal` — 通过本进程 Core 调用 `application` 目标的方法。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1944`
- `callRemote` — 通过 Router 向目标节点发 PeerSync 方法请求。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1995`
- `peerFullSyncBackoffMs` — 按连续失败次数指数退避，倍增上限为 5 次。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:150`
- `backoffElapsed` — 在 `consecutiveFailures` 为 0 时返回 true。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:141`
- `recordPeerPassFailed` — 传输类失败调用它计入重试退避。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1119`
- `sendBlobsTo` — 块为空或超出声明大小时返回 `Invalid synchronization blob chunk: hash={} offset={offset} length={length} size={}` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1782` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1812`
- `PeerSyncStatus` — 含 `local`、`remote`、`pending`、`streamWait` 与 `progress` 五个字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:58`
- `SPACE_SYNC_DOMAINS` — 含 preferences、chat、binding、runtime_file、network_control、plugin_storage、usage 七个域（原 `SYNC_DOMAINS` 六域，usage 新纳入 Space 交换）。`core/crates/persistence/store/src/sync/mod.rs:9`
- `SYNC_BLOB_CHUNK_BYTES` — 为 1024 * 1024（定义已迁至 RuntimeFileSyncStore）。`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:83`
- `SYNC_PAGE_ENVELOPE_BYTES` — 为 4 * 1024。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:35`
- `SYNC_PAGE_HEADROOM_BYTES` — 为 64 * 1024。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:38`
- `MAX_SYNC_PAGES_PER_PASS` — 为 64。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:41`
- `PEER_FULL_SYNC_BACKOFF_BASE_MS` — 为 2_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:45`
- `PEER_FULL_SYNC_BACKOFF_MAX_MS` — 为 60_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:47`
- `WORKSPACE_SCAN_ACTIVE_INTERVAL_MS` — 为 2_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:49`
- `WORKSPACE_SCAN_IDLE_INTERVAL_MS` — 为 5_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:52`
- `SyncOperationStore` — 原始操作、身份指纹、接收凭据与日志查询。`core/crates/persistence/store/src/SyncOperationStore.rs:624`
- `PreferenceMerge` — 偏好 owner 声明与物化协调。`core/crates/persistence/store/src/PreferenceMerge.rs:34`
- `PreferencesDataStore` — 单数据集工作副本与原子提交。`core/crates/persistence/store/src/PreferencesDataStore.rs:1343`

## 调用链

1. `start` 先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:313`
2. 启动完成时以 `service_start` 为原因调度一次同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:364`
3. 服务运行中时调度原因合并进 `synchronizationReasons` 集合，未启动时直接返回不记录。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1838`
4. 已有待执行任务时直接返回，不重复排队，判定点为 `synchronizationScheduled`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1845`
5. 同步任务走 Host 阻塞异步任务 `core-node-space-persistence-sync`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1853`
6. 同步任务开始时记录 `sync_cycle.start`，含本地节点、修订号与合并后的触发原因。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1878`
7. `synchronizeOnce` 先初始化 spaceStore 并保留当前 Space 的成员进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:534`
8. 交换前调用 `retireRemovedDevice` 检查被移除设备并令其自行退役，重复投递同一命令是空操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:556`
9. 调度周期仅在 space_joined 时做 Full 工作区发现、service_start 时做 Due 发现，其余唤醒不重复扫描文件系统（扫描器另按定时做 Due 扫描）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1866`
10. 随后调用 `activePeerNodeIds` 取活跃对端节点 ID。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:570`
11. `publishConnectionState` 在快照交换前发布本设备实时连接状态。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:572`
12. 连接状态发布失败时 `publishConnectionState` 的错误向上返回，不再只记警告继续。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:572`
13. 随后调用 `space_departure` 的 `synchronize` 交付 Space 离开信息。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:576`
14. `pairedPeers` 列出的配对对端中，只有活跃且未被连接策略断开的节点才交换配对 Space 投影。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:582`
15. 配对对端不在 `membershipBeforeExchange` 内时，投影交换就是其整轮同步，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:608`
16. 对 Space 成员调用 `nodeIsReachable` 校验，不可达的目标经 `disconnected` 保留进度会话（同步中降为等待）并跳过；若门内留有 `carrier`，先经 `disconnect` 清除连接作用域信任。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:623`
17. 可达成员以 `MAX_SYNC_PAGE_OPERATIONS`（8192）为 limit、以非强制触发（诊断标签 change_gate）执行同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:636`
18. 可达对端同步在 limit 为 0 时返回 `sync limit must be greater than 0` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:739`
19. 目标节点等于 `localNodeId` 时直接返回成功。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:740`
20. 同一对端的 `execution`（`Arc<tokio::sync::Mutex<()>>`，旧 PeerQueue 已删）把本地与转发的后台轮次串行化，handoff 不再优先排队、也不再走该执行槽。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:83`
21. 进入执行槽后，非强制触发（change_gate/peer_request）重查 `peerPassRequired`，不通过直接返回、判定出错时错误上抛；只有内部强制触发（direct_request）跳过该 gate，但仍经 connectionGate 绑定当前认证路由。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:746`
22. 一轮同步记录 `sync_pass.start` 日志，含目标节点、触发原因、limit 与排队耗时。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:752`
23. `synchronizePeer` 先调用 `nodeIsReachable` 校验目标节点，不可达时返回 `CORE_NODE_UNREACHABLE` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:841`
24. 业务复制放行时先调用 `Protocol` 协商协议，再调用 `requireCompatible` 要求兼容。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:808`
25. 业务复制放行且本地 CoreNode ID 大于目标时，本端经 requestCoordinator 发 `SyncRequest` 唤醒协调端并等待。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:817`
26. 等待端在长同步期间调用 `SyncProgress` 查询并 `mirror` 协调端的真实进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:833`
27. 授权更新仍到达非存储成员，不推进业务复制时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:843`
28. 偏好交换时每个成员都收到自己的配置，存储提供方之间还交换本设备的配置作备份。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:901`
29. 偏好响应作用域变化时返回 `Device preference response scope changed` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:918`
30. 未获存储授权时 `storageReplicationAllowed` 返回 false，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:889`
31. 业务复制前调用 `validateReachableDeviceSpace` 校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:890`
32. 新鲜边界页先经 exchangeClocks 交换两端持久时钟并以 `validateSyncReceipt` 校验；游标续页复用已确认页的收据游标，不重复交换时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1175`
33. `synchronizeRequiredBlobs` 同步本批操作所需的 Blob 引用；SQL 初始化先尝试分区增量暂存，但 chat 域 schemaVersion 为 1 时跳过 prepareInitialization，直接复用已封存的 V1 聊天 Blob 跨对端与重试，新编辑另走独立操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1566`
34. 用 `SyncOperationsSince` 按时钟或已确认页游标取两端操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1245`
35. 用 `mergeSyncOperations` 合并两端操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1282`
36. 应用批量前先调用 `synchronizeRequiredBlobs` 同步本批操作所需的 Blob。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1299`
37. 用 `syncPageChunks` 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1432`
38. 分块按导出归属分别发给远端与本地的 `SyncApplyOperations` 应用。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1440`
39. 分页以 `MAX_SYNC_PAGES_PER_PASS`（64）为单轮页预算逐页交换，未完成时继续下一页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1360`
40. 一轮同步结束时调用 `retain`，进度只保留当前成员。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:803`
41. 各对端错误汇总后以 ` | ` 连接返回。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:645`
42. 同步任务结束时若仍有新变更请求或修订号变化，以 `changes_during_pass` 为原因重新调度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1916`

## 来源

- `docs/sync-architecture.md`（23 行）
- `docs/transaction-model.md`（345 行）
- `docs/transaction-sync-contract.md`（64 行）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（2591 行）
- `core/crates/node/runtime/src/SyncConsistency.rs`（405 行）
- `core/crates/persistence/store/src/SyncOperationStore.rs`（2996 行）
- `core/crates/persistence/store/src/PreferencesDataStore.rs`（3144 行）
- `core/crates/persistence/store/src/PreferenceMerge.rs`（998 行）
- `core/crates/persistence/store/src/Transaction.rs`（2521 行）
- `core/crates/persistence/store/src/transaction/Kernel.rs`（642 行）
- `core/crates/persistence/store/src/transaction/Journal.rs`（871 行）
- `core/crates/runtime/application/src/core/application/OperitApplication.rs`（1859 行）
