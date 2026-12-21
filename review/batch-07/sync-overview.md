---
title: 同步总览：Space 持久化同步
module: sync
platforms: [all]
sources: [12]
date: 2026-11-11
---

## 概述

- 同一 Space 内具备 `storage.provide` 且提供 Core 存储服务的节点交换持久化操作与 Blob。`core/crates/node/runtime/src/peer/sync_dispatch.rs:129`
- 配对、成员资格、路由可达性和存储授权分别校验，配对见 [[sync-discovery-join|局域网发现、配对与加入 Space]]。`core/crates/node/runtime/src/CoreNodeRouter.rs:1914`
- `SpacePersistenceSyncService` 通过 Router 与可达的 Space 成员同步持久化数据，不拥有配对、发现或传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:177`
- 本地业务变更经数据集原子提交、持久 outbox 进入操作日志。`docs/sync-architecture.md:7`
- 操作日志经 `Router` / `PeerSync` 到达对端。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1510`
- 对端按原始操作与接收凭据经数据集解码与重放计划、原子提交后通知。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1213`
- `SpacePersistenceSyncService` 管授权、交换、分页、Blob 与调度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:177`
- `SyncOperationStore` 管原始操作、身份指纹、接收凭据与日志查询。`core/crates/persistence/store/src/SyncOperationStore.rs:502`
- `PreferenceMerge` 管偏好 owner 声明与物化协调。`core/crates/persistence/store/src/PreferenceMerge.rs:31`
- `PreferencesDataStore` 管单数据集工作副本与原子提交。`core/crates/persistence/store/src/PreferencesDataStore.rs:1773`
- 各业务 owner 管历史编码转换、业务验证与提交后运行时更新。`core/crates/persistence/store/src/transaction/Kernel.rs:78`
- `SPACE_SYNC_DOMAINS`（原 `SYNC_DOMAINS`）含 preferences、chat、binding、runtime_file、network_control、plugin_storage、usage 七个域，usage 为新纳入 Space 交换的域。`core/crates/persistence/store/src/sync/mod.rs:9`
- 同步收据不再声明独立版本，只传递业务数据；业务同步以 `requireCompatible` 判断协议兼容。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:595`
- Core/Edge 配对、路由与同步共用同一兼容身份；`requireCompatible` 只以 `VERSION` 判断兼容。`core/crates/node/runtime/src/PeerProtocol.rs:23`

## AI 速览

- `SpacePersistenceSyncService` — 通过 Router 与可达 Space 成员同步持久化数据的服务，不拥有配对、发现或传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:177`
- `SPACE_SYNC_DOMAINS` — 七个同步域：preferences、chat、binding、runtime_file、network_control、plugin_storage、usage（原 `SYNC_DOMAINS` 六域，usage 新纳入）。`core/crates/persistence/store/src/sync/mod.rs:9`
- `SyncOperationStore` — 原始操作、身份指纹、接收凭据与日志查询。`core/crates/persistence/store/src/SyncOperationStore.rs:502`
- `PreferenceMerge` — 偏好 owner 声明与物化协调。`core/crates/persistence/store/src/PreferenceMerge.rs:31`
- `PreferencesDataStore` — 单数据集工作副本与原子提交。`core/crates/persistence/store/src/PreferencesDataStore.rs:1773`
- `PeerSyncStatus` — 含 `local`、`remote`、`pending` 与 `progress` 四个字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:55`
- `storageReplicationAllowed` — 在 `requirePeerStorageProviders` 通过时返回 true，遇 `SPACE_STORAGE_PERMISSION_DENIED` 时返回 false。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:705`
- peerPassRequired — 退避未到期时不跑整轮同步，判定点为 `backoffElapsed`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:776`
- exchangePairedDeviceSpaceProjection — 远端快照交给 `observePeerSpaceSnapshot` 观察。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1101`
- `validateReachableDeviceSpace` — 业务复制前校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:661`
- `transferBlobBatch` — 按 `SYNC_BLOB_CHUNK_BYTES` 缓冲批量流式传输 Blob（承接已删除的 transferBlob）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1315` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1337`
- `scheduleSynchronization` — 调度原因合并进 `synchronizationReasons` 集合。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1373`
- synchronizeDomains — 每轮先交换两端时钟，调用 `validateSyncReceipt` 校验同步收据。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:944`
- `mergeSyncOperations` — 把两端操作按 `Transaction` 的 `ordered` 排成确定顺序。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1634`
- `syncPageChunks` — 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1672`
- `blobPresence` — 每端一次分发批量查询存在性，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1295`
- 主入口函数：SpacePersistenceSyncService 的 `start`，先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:230`
- 数据流向一句话：本地业务变更经数据集原子提交、持久 outbox 进入操作日志。`docs/sync-architecture.md:7`
- 数据流向一句话（对端）：对端按原始操作与接收凭据经数据集解码与重放计划、原子提交后通知。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1213`

## 核心机制

- 配对、成员资格、路由可达性和存储授权分别校验。`core/crates/node/runtime/src/CoreNodeRouter.rs:1914`
- 同一对已授权存储节点仅由 CoreNode ID 字典序较小的一端协调完整双向交换。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:599`
- 另一端通过已鉴权的 `synchronizeRequestedPeer` 唤醒并等待协调端，排队请求取得设备对互斥锁后重新检查变更，显式请求仍可强制执行。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:848`
- 等待端仅在长同步期间查询并镜像协调端的真实进度，结束响应携带最终进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:622`
- 业务复制放行且本地 CoreNode ID 大于目标时，本端发 `SyncRequest` 唤醒协调端并等待。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:601`
- 等待端在长同步期间调用 `SyncProgress` 查询并 `mirror` 协调端的真实进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:612`
- 准入不是存储授权，业务复制要求两端都提供存储。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:668`
- `storageReplicationAllowed` 在 `requirePeerStorageProviders` 通过时返回 true，遇 `SPACE_STORAGE_PERMISSION_DENIED` 时返回 false。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:705`
- 未获存储授权时 `storageReplicationAllowed` 返回 false，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:660`
- 授权更新仍到达非存储成员，不推进业务复制时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:631`
- 业务复制前调用 `validateReachableDeviceSpace` 校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:661`
- 远端 Space 的 `members` 含目标节点时才通过可达设备校验。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1143`
- 远端 Space 的 `members` 含本节点时才通过可达设备校验。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1153`
- 两端 `spaceId` 不同时返回空间不匹配错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1162`
- 以两端 `spaceId` 是否相同作为业务同步是否放行的返回值。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1128`
- 投影协议协商只针对 `activePeerNodeIds` 中且 `hasAuthenticatedSpacePeer` 的直连对端，否则返回 None。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1537`
- 中继路由上的普通控制与业务同步不依赖投影协议协商。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1535`
- `synchronizePeer` 先调用 `nodeIsReachable` 校验目标节点，不可达时返回 `CORE_NODE_UNREACHABLE` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:587`
- 对 Space 成员调用 `nodeIsReachable` 校验，不可达的目标被移除进度并跳过。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:474`
- 配对对端不在 `membershipBeforeExchange` 内时，投影交换就是其整轮同步，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:463`
- `pairedPeers` 列出的配对对端中，只有活跃且未被连接策略断开的节点才交换配对 Space 投影。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:437`
- 本地业务变更经数据集原子提交、持久 outbox 进入操作日志。`docs/sync-architecture.md:7`
- 操作日志经 `Router` / `PeerSync` 到达对端。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1510`
- 对端按原始操作与接收凭据经数据集解码与重放计划、原子提交后通知。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1213`
- 偏好业务值与未完成的 `__operit_transaction_commit` 提交意图一起编码并原子写入。`core/crates/persistence/store/src/PreferencesDataStore.rs:2882`
- `FileCommit` 保存 `originals`、`retired`、`completed`、`covered` 等提交凭据，对外业务序列化只输出业务值。`core/crates/persistence/store/src/transaction/Kernel.rs:19`
- 业务提交后归档原始操作，归档可靠完成后清除 outbox。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:215`
- 归档失败保留同一操作供后续发布，业务提交失败不能产生可导出的操作。`core/crates/persistence/store/src/SyncOperationStore.rs:762`
- 数据集路径与加密策略登记在 SQL 日志的 `transaction_files`；旧 preference_outboxes.json 仅供遗留导入后清理，登记不代表业务提交成功。`core/crates/persistence/store/src/transaction/Journal.rs:449`
- 数据集锁覆盖历史收集、归档与 outbox 合并、解码、重放和提交。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:614`
- SQL 数据集使用其现有事务，具体同步应用记录与业务状态必须遵守该 owner 的提交边界。`core/crates/persistence/store/src/transaction/Kernel.rs:298`
- 一次接收与一次业务应用是不同事实，操作可靠保存后才能推进接收凭据。`docs/sync-architecture.md:9`
- 业务提交完成后才能标记已应用。`docs/sync-architecture.md:9`
- 相同操作身份必须携带相同内容，重复投递幂等，内容冲突明确报错。`docs/sync-architecture.md:13`
- 每个偏好文件是独立数据集，一个数据集失败不能阻止独立数据集提交。`core/crates/persistence/store/src/PreferenceMerge.rs:268`
- 普通稳定引用不组成跨文件事务，跨文件业务操作不具备单次原子性。`docs/sync-architecture.md:7`
- 本地存储 schema、逻辑操作契约版本和因果/来源顺序分别表达，互不替代。`core/crates/persistence/store/src/PreferencesDataStore.rs:1880`
- 本地 schema 升级只转换存储表示，不能据此丢弃历史操作或生成覆盖全部业务历史的快照。`docs/transaction-model.md:52`
- 已发布编码由对应 owner 显式解释，普通字符串保持原类型。`core/crates/persistence/store/src/PreferencesDataStore.rs:1729`
- 偏好操作包含完整赋值、完整删除、整数增量、字段修改和记录命名空间整体替换（ReplaceRecords）。`core/crates/persistence/store/src/Transaction.rs:156`
- 完整赋值或删除重置同一根条目此前的效果。`core/crates/persistence/store/src/transaction/Compaction.rs:127`
- 随后的字段修改和整数增量继续生效，并满足实际依赖。`core/crates/persistence/store/src/transaction/Compaction.rs:128`
- 同一原始事务中的其他根条目独立计算，仍在同一次数据集提交中发布。`docs/transaction-model.md:126`
- 原始操作身份、内容和归档记录完整保留，计算计划不改写历史。`docs/transaction-model.md:52`
- 有效操作依赖缺失时，整个数据集工作副本不提交。`core/crates/persistence/store/src/Transaction.rs:468`
- 实体身份合并只执行已明确记录的决定。`core/crates/persistence/store/src/PreferenceMerge.rs:453`
- 引用投影使用目标数据集已经提交的身份决定，传输分页或分块结束不能授予业务合并许可。`core/crates/persistence/store/src/transaction/Kernel.rs:227`
- 偏好布局由节点本地的 PreferenceLayout 管理，直接复用 DataStore 的 `withSchema` 执行逐版本迁移。`core/crates/persistence/store/src/PreferenceLayout.rs:42`
- 单文件 schema 管理文件内表示，布局 schema 管理文件的创建、设置所有权转移和旧路径退役。`core/crates/persistence/store/src/PreferenceLayout.rs:1`
- 跨文件迁移不宣称具有跨文件原子性，失败时布局版本不推进，同步保留原待处理操作。`core/crates/persistence/store/src/PreferenceLayout.rs:20`
- 布局状态只属于本节点，不参与 Space 同步，也不能由远端版本推进。`core/crates/persistence/store/src/PreferenceLayout.rs:33`
- 退役意味着旧来源不再拥有设置写入权，其迟到操作仅在原文归档成功后完成接收，不重建旧文件或覆盖当前实体。`core/crates/persistence/store/src/transaction/Kernel.rs:231`
- 首次打开 SQL 事务账本时导入旧 JSONL 和接收索引。`core/crates/persistence/store/src/SyncOperationStore.rs:1952`
- 旧账本导入失败时原子清空该事务账本并标记旧格式已处理，业务文件和业务 SQL 保留。`core/crates/persistence/store/src/transaction/Journal.rs:295`
- 各 owner 复用现有初始化流程从当前业务数据重建基线。`core/crates/persistence/store/src/SyncOperationStore.rs:1846`
- 导入保留作者序号下界，避免复用其他节点已持有的事务身份。`core/crates/persistence/store/src/transaction/Journal.rs:298`
- 重启不再导入该旧账本，重置本身无法提交时仍返回错误。`core/crates/persistence/store/src/SyncOperationStore.rs:1844`
- 整段会话删除使用保留的 SQL 事务操作，历史行删除、删除事实与接收凭据在同一事务提交。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:368`
- 删除操作载荷保留在 sync_sql_deletions，持久化生命周期查询使用随 SQL 快照传输的 `sync_sql_versions` 中的 `delete:chats`，不依赖 Space 成员或 Binding。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:361`
- 对同一会话 ID，删除是终态而非可被后续 upsert 撤销的普通字段，迟到写入仍保留原始操作并推进接收凭据，但不重建会话或子记录。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:1338`
- 同步提交后通过 Host 调度器停止该会话的本地执行并清理界面，不另建删除 RPC。`core/crates/runtime/application/src/core/application/OperitApplication.rs:1326`
- 数据库 28 → 29 为删除事实建立查询索引，并在同一升级事务内清除旧链路已删除却又被恢复的会话行。`core/crates/persistence/store/src/db/AppDatabase.rs:1446`
- 启动恢复当前会话时，持久化选中的会话仍存在才打开它；不存在则无条件清空持久化选择。`core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:1166`
- 生产日志位于 `transactions.sqlite`，聊天和插件 SQL 通过同一 source 接口导出各自的业务日志。`core/crates/persistence/store/src/transaction/Journal.rs:21`
- SQL 元数据索引先规划页面，再读取选中的载荷，旧 JSONL 与接收文件仅由兼容导入器读取。`core/crates/persistence/store/src/SyncOperationStore.rs:2263`
- 收据、domain、数据集和水位先筛选，调用者过滤先于实体状态压缩，偏好历史与事务不进行实体状态压缩。`core/crates/persistence/store/src/SyncOperationStore.rs:2281`
- 需要检查 payload 的记录逐条解码，页面按精确序列化字节数与记录数限制，单条超限记录由传输层处理。`core/crates/persistence/store/src/SyncOperationStore.rs:364`
- 归档和待应用记录在同一查询规划器内去重、排序与分页，应用层不能在分页之后追加完整待应用队列。`core/crates/persistence/store/src/transaction/Kernel.rs:323`
- 全局注册表持有弱引用，最后一个 Store owner 释放后，共享索引、账本和 Host 可以释放。`core/crates/persistence/store/src/SyncOperationStore.rs:1667`
- 锁顺序为接收账本在前、按设备顺序的日志锁在后。`core/crates/persistence/store/src/SyncOperationStore.rs:1841`
- 旧 `receive_state.json` 和 `pending` 仅供首次迁移读取，提交后清理。`core/crates/persistence/store/src/SyncOperationStore.rs:1878`
- `importLegacyJournal` 是已退休文件账本的唯一读取者，只在首次打开 SQL 事务账本时导入一次。`core/crates/persistence/store/src/SyncOperationStore.rs:1952`
- 生产接收由 `receiveOperations` 经 `storeOriginals` 保存非 SQL-owned 操作，SQL-owned 操作由其 owner 提交收据并随待处理集返回。`core/crates/persistence/store/src/SyncOperationStore.rs:2126`
- `storeOriginals` 在 SQL 事务内调 `Journal::put` 写原始操作，pending 时跳过 SQL-owned 操作。`core/crates/persistence/store/src/SyncOperationStore.rs:2026` `core/crates/persistence/store/src/SyncOperationStore.rs:2036`
- SQL 完整快照仍携带所有表列和原始覆盖凭据，用于条件导出、修复与提交校验。`core/crates/persistence/store/src/Transaction.rs:1378`
- 一致性清单只使用 `digest` 判断内容是否相同，由数据所属模块排除本地辅助信息后计算，不设置旧摘要回退或兼容字段。`core/crates/persistence/store/src/Transaction.rs:1445`
- 聊天 owner 比较时排除 SQLite 本地分配的 `messageId` 和 `variantId`，按去掉本地列后的内容重新排序。`core/crates/persistence/store/src/transaction/SqlState.rs:120`
- 消息正文、业务标识、消息部件、版本事实等仍参与比较。`core/crates/persistence/store/src/transaction/SqlState.rs:145`
- 插件 owner 排除对象存储的本地 CAS `version`，身份映射忽略记录映射的来源及“自身到自身”的无效映射，相同有效映射去重，真正的别名决定和业务值仍参与比较。`core/crates/persistence/store/src/transaction/SqlState.rs:123`
- 完整快照 token 不做这些投影，因此本地行号或 CAS token 改变仍会阻止使用过期快照覆盖。`core/crates/persistence/store/src/Transaction.rs:1390`
- 轻量探测和完整收据使用同一个本地创作时钟、投影计数及设备偏好修订摘要。`core/crates/persistence/store/src/SyncOperationStore.rs:1044`
- 完成基线只记录本轮空导出且内容校验通过的收据边界，不采纳轮前探测或轮后重新读取的状态，边界之后的写入仍会触发下一轮。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1011`
- 待处理和失败重试不受去重影响。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:778`
- Blob 引用按内容哈希和大小去重，每页每端一次批量存在性调用，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1212`
- 传输前后仍检查存储授权，落盘后仍验证完整哈希。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1322`
- 矫正日志保留 reason、选定来源、两端摘要前缀、内容字节与修订号，完成日志记录矫正数、完整性与耗时。`core/crates/node/runtime/src/SyncConsistency.rs:62`
- Blob 引用按 `contentHash` 与 `size` 去重。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1208`
- 对两端各调用一次 `blobPresence` 做批量存在性查询。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1212`
- `blobPresence` 每端一次分发批量查询存在性，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1295`
- Blob 存在性响应长度与引用数不符时返回错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1300`
- 两端都没有的 Blob 返回含 `contentHash` 的缺失错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1218`
- 从操作中调用 `requiredBlob` 提取所需 Blob 引用。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1184`
- `transferBlobBatch` 按 `SYNC_BLOB_CHUNK_BYTES` 缓冲批量流式传输 Blob。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1315` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1337`
- 批量 Blob 流在开始、每满一个缓冲发送前与收尾发送前调用 `requirePeerStorageProviders` 检查存储授权。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1322` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1353`
- transferBlobs 在批量传输后调用 `blobPresence` 验证两端 Blob 已持久化，未持久化时报错。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1278`
- 块为空时返回 `Invalid synchronization blob chunk: hash={} offset={offset} length={length} size={}` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1348`
- 块超出声明大小时返回 `Invalid synchronization blob chunk: hash={} offset={offset} length={length} size={}` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1348`
- `sync_cycle.start` 记录本轮合并的唤醒来源，包括服务启动、同步数据变更、连接变化、加入 Space、工作区扫描和上一轮运行期间的新变更。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1409`
- 周期开始不表示执行了全量快照传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:752`
- `sync_gate.required` 记录进入对端同步流程的条件，包括首次建立基线、本地状态变化、远端时钟变化、待处理工作、失败重试或仅交换授权。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:814`
- `sync_pass.start` 及 done/failed 记录目标节点、调用来源、排队与执行耗时、待处理状态及失败后的重试时间。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:535`
- 路由元数据变化以 `route_change_metadata` 为来源触发同步。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1288`
- `sync_consistency.correct` 以 `mode=full_snapshot` 决定完整文件快照修复，INFO 记录 reason、owner、选定来源、两端摘要前缀、内容字节、损坏标志与修订号。`core/crates/node/runtime/src/SyncConsistency.rs:62`
- 定位重复全量时先搜索 `mode=full_snapshot`，再按目标节点和时间对照 gate 与周期来源。`core/crates/node/runtime/src/SyncConsistency.rs:62`
- 完整快照矫正决策以 INFO 记录 `sync_consistency.correct`；空闲轮询来源保留在 V5 周期日志中。`core/crates/node/runtime/src/SyncConsistency.rs:62`
- 一轮同步记录 `sync_pass.start` 日志，含目标节点、触发原因、limit 与排队耗时。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:535`
- 一轮同步成功时记录 `sync_pass.done`，含业务复制是否放行、待处理状态与耗时。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:560`
- 一轮同步失败时记录 `sync_pass.failed`，含重试时间与错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:573`
- 同步任务开始时记录 `sync_cycle.start`，含本地节点、修订号与合并后的触发原因。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1409`
- 慢同步调用超过 250 毫秒时记 `sync_call.slow` 跟踪日志。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1579`
- 注册表明确声明消费域，偏好准备只处理偏好事务，不能将其他域误标为 skip。`core/crates/persistence/store/src/PreferenceMerge.rs:414`
- 普通文件的完整 upsert/delete 可以直接重试历史 skip，按已有业务顺序只物化同文件的最终胜者，缺 Blob、权限或写入失败仍保留重试，成功后才完成对应原文。`core/crates/runtime/application/src/core/application/SyncConsistency.rs:155`
- 确定的能力／数据失败记录日志并封存为 skip，在本次任务的最终检查中强制复制该 owner 的完整快照。`core/crates/persistence/store/src/transaction/Kernel.rs:180`
- 内容已经相同但有失败原件时仍重建该 owner 的初始化基线，健康 owner 不因其他文件失败而重导。`core/crates/node/runtime/src/SyncConsistency.rs:158`
- SQL 结构异常、损坏初始化和无效偏好文件仍生成带损坏证据的版本凭据，受损端只作为覆盖目标。`core/crates/persistence/store/src/Transaction.rs:1464`
- 只有结构化通信错误启动退避重试；确定无法取得完整来源或无法落盘时明确报错并记入 `correctionError`，不按未变化的状态锁死后续矫正。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:873`
- 矫正携带双方当次捕获的 pending／skip ID，与文件覆盖范围一起写入初始化事务，然后清理对应旧原文。`core/crates/node/runtime/src/SyncConsistency.rs:72`
- 后续事务从矫正后的共同基线正常重放，不再执行已封存的错误历史。`docs/transaction-model.md:164`
- 未声明同步归属的文件记录 INFO 并退出同步，原文件保留，已知旧路径通过 layout 退休。`core/crates/persistence/store/src/SyncOperationStore.rs:2189`
- 未覆盖的新到原件和权限检查继续生效，并发写入在本次任务内重新捕获和交换。`core/crates/node/runtime/src/SyncConsistency.rs:76`
- 退避未到期时不跑整轮同步，判定点为 `backoffElapsed`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:776`
- 有待处理工作时要求跑整轮同步，判定点为 `pendingWork`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:778`
- 上轮失败且退避已到期时要求重试，原因记为 `failure_retry`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:783`
- 非存储成员直接要求跑整轮同步，只交换授权，原因记为 `authority_only`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:791`
- 其余情况下调用 `probeRemoteClockSummary` 探测远端时钟摘要决定是否跑整轮同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:794`
- `probeRemoteClockSummary` 调用 `SyncClockDigest` 并取其中非空的 `digest` 字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:822`
- `recordPeerPassCompleted` 在完成时清零 `consecutiveFailures`，清除 `correctionError`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:839`
- 非业务复制的完成不保留本地与远端时钟基线，判定点为 `lastLocalStateSummary` 与 `lastRemoteClockSummary`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:840`
- 传输类失败调用 `recordPeerPassFailed` 计入重试退避。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:873`
- 非传输类失败把错误记入 `correctionError`，`pendingWork` 置真，`consecutiveFailures` 清零。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:877`
- `peerFullSyncBackoffMs` 按连续失败次数指数退避，倍增上限为 5 次。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:104`
- 退避延迟取基数乘以 2 的倍增次方与上限 60_000 毫秒中的较小值。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:104`
- 传输失败分类只认 `CORE_NODE_UNREACHABLE` 等传输错误码，应用错误不记为网络失败。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:149`
- `backoffElapsed` 在 `consecutiveFailures` 为 0 时返回 true。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:95`
- 本地 CoreNode ID 不小于目标时拒绝同步请求，错误为 `Synchronization request targets the wrong coordinator`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:850`
- 被唤醒的同步请求返回的 `PeerSyncStatus` 含本地与远端时钟摘要、待处理标志与进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:858`
- Preference 同步先按身份并集、定位并迁移到共同表示，再用公共事务压缩的 `superseded` 选择有效事务，最后重放。`core/crates/persistence/store/src/PreferenceMerge.rs:596`
- 合并结果中的删除 ID 随文件提交意图持久化，SQL 提交只执行这份清单，保留身份指纹和收据。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:222`
- 本地编辑复用相同合并函数，只查询当前格式的普通历史，不读取初始化载荷。`core/crates/persistence/store/src/transaction/PreferenceOwner.rs:151`
- 聊天和插件 SQL 继续在同库提交内维护范围索引。`core/crates/persistence/store/src/sync/SqlChatSyncStore.rs:141`
- 普通合并要求独立赋值及上下文无关的迁移，原子事务仍有部分效果有效时整笔保留，声明、增量、层级范围和业务 merge rule 保留原文。`core/crates/persistence/store/src/transaction/Compaction.rs:127`
- 强制矫正时两端保存同一条完整初始化事务，删除该 owner 已封存的旧日志。`docs/transaction-model.md:164`
- 初始化保留业务修订、范围版本、删除事实、别名和精确覆盖身份，接替旧独立基线。`docs/transaction-model.md:164`
- 离线节点安装初始化后重放其未覆盖修改，空节点直接恢复完整文件。`docs/transaction-model.md:175`
- 初始化事务参加正常分页、收据和转发，较大的内容使用现有校验 Blob 传输。`core/crates/persistence/store/src/transaction/Compaction.rs:49`
- 收据、覆盖判断和导出规划只查询 SQL 元数据，普通写入不解析初始化快照。`core/crates/persistence/store/src/transaction/Journal.rs:163`
- `mergeSyncOperations` 把两端操作按 `Transaction` 的 `ordered` 排成确定顺序。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1634`
- 用 `mergeSyncOperations` 合并两端操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:980`
- `new` 以 localRuntime、nodeRouter 与 spaceStore 创建一个持久化服务。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:183`
- 同节点已有服务状态在与新 localRuntime 共享应用时被复用，判定点为 `sharesApplicationWith`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:191`
- `start` 先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:230`
- `active` 已为 true 时直接返回。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:241`
- 同步变更订阅回调以 `sync_mutation` 为原因调度同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:252`
- 启动时同时启动工作区扫描器与对端变化监听器，任一启动失败只记警告。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:265`
- 启动完成时以 `service_start` 为原因调度一次同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:283`
- `stop` 把 `active` 置为 false 并停止工作区扫描。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:298`
- 停止时取走 `mutationSubscription`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:308`
- 停止时调用 `progress` 的 `clear` 清空进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:312`
- 工作区扫描器使用 Host 调度器，desktop、mobile 与 Web 共享同一生命周期与停止机制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:315`
- 工作区扫描有变更时回到 `WORKSPACE_SCAN_ACTIVE_INTERVAL_MS` 快轮询，无变更时翻倍直至 `WORKSPACE_SCAN_IDLE_INTERVAL_MS` 空闲上限。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:347`
- 工作区扫描失败时不发布缺失文件删除，扫描见 [[sync-workspace-files|工作区文件同步与 .operit/sync.json]]。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:336`
- 对端变化监听器只消费 runtime 的连接变化，不订阅发现端点，不读取或修改配对记录。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:362`
- 对端连接变化时以 `peer_connection_changed` 为原因调度同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:385`
- 调度原因合并进 `synchronizationReasons` 集合。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1374`
- 已有待执行任务时直接返回，不重复排队，判定点为 `synchronizationScheduled`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1378`
- 同步任务走 Host 阻塞异步任务 `core-node-space-persistence-sync`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1386`
- 同步任务结束时若仍有新变更请求或修订号变化，以 `changes_during_pass` 为原因重新调度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1448`
- 每轮先交换两端时钟，调用 `validateSyncReceipt` 校验同步收据。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:944`
- `validateSyncReceipt` 只校验收据区间与内容的有效性，不再检查协议版本。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1494`
- `validateSyncReceipt` 把时钟解析为 `SyncReceipt` 并调用其 `validate`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1494`
- `clockStateSummary` 取收据的非空 `stateSummary` 作为状态摘要，缺失时报错。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1504`
- `localStateSummary` 先调用 `publishPreferenceOutboxes` 发布偏好 outbox，再经 `syncClockDigest` 取同步摘要。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:716`
- synchronizeRequiredBlobs 经 `synchronizeBlobReferences` 同步本批操作所需的 Blob 引用。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1194`
- 用 `SyncOperationsSince` 按时钟取两端操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:962`
- 操作页为空时仍以空批量调用 `applySynchronizedOperationBatch`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:984`
- 分页循环以 `MAX_SYNC_PAGES_PER_PASS` 为上限逐页交换，单页未完成时继续下一页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:936`
- 页数达到 `MAX_SYNC_PAGES_PER_PASS` 上限后循环结束，进入最终一致性矫正。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:936`
- 应用批量前先调用 `synchronizeRequiredBlobs` 同步本批操作所需的 Blob。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1033`
- 用 `syncPageChunks` 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1040`
- 切分时操作保持完整，事务不被切分。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1668`
- 单条操作超过上限时返回 `SYNC_OPERATION_TOO_LARGE` 错误而不是发送。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1690`
- 同一分块同时发给远端与本地的 `SyncApplyOperations` 应用。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1046`
- 应用报告中的 `failedOperationIds` 记录失败操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1058`
- 失败操作按 `owners` 映射归集进 `failed` 表，供最终一致性矫正。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1067`
- 支持快照分页时按 `snapshotHeader` 与 `snapshotControlPage` 分页拉取控制快照。`core/crates/node/runtime/src/peer/space_projection.rs:294`
- 远端快照交给 `observePeerSpaceSnapshot` 观察。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1101`
- 引用条件满足时只回发 `observeSpaceProjection` 观察，否则回发完整 `observeSpaceSnapshot`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1114`
- `callLocal` 通过本进程 Core 调用 `application` 目标的方法。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1469`
- `callRemote` 通过 Router 向目标节点发 PeerSync 方法请求。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1510`

## 关键符号

- `SpacePersistenceSyncService` — 通过 Router 与可达的 Space 成员同步持久化数据，不拥有配对、发现或传输。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:177`
- SpacePersistenceSyncService 的 `new` — 以 localRuntime、nodeRouter 与 spaceStore 创建一个持久化服务。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:183`
- SpacePersistenceSyncService 的 `start` — 先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:230`
- SpacePersistenceSyncService 的 `stop` — 把 `active` 置为 false 并停止工作区扫描。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:298`
- SpacePersistenceSyncService 的 `synchronizeCycle` — 先初始化 spaceStore 并保留当前 Space 的成员进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:401`
- SpacePersistenceSyncService 的 synchronizeReachablePeerForReason — 同一对端的 `execution` 互斥锁把一轮同步串行化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:525`
- SpacePersistenceSyncService 的 `synchronizePeer` — 先调用 `nodeIsReachable` 校验目标节点，不可达时返回 `CORE_NODE_UNREACHABLE` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:587`
- SpacePersistenceSyncService 的 `storageReplicationAllowed` — 在 `requirePeerStorageProviders` 通过时返回 true，遇 `SPACE_STORAGE_PERMISSION_DENIED` 时返回 false。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:705`
- SpacePersistenceSyncService 的 `localStateSummary` — 先调用 `publishPreferenceOutboxes` 发布偏好 outbox，再经 `syncClockDigest` 取同步摘要。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:716`
- SpacePersistenceSyncService 的 peerPassRequired — 退避未到期时不跑整轮同步，判定点为 `backoffElapsed`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:776`
- SpacePersistenceSyncService 的 `probeRemoteClockSummary` — 调用 `SyncClockDigest` 并取其中非空的 `digest` 字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:822`
- SpacePersistenceSyncService 的 `recordPeerPassCompleted` — 在完成时清零 `consecutiveFailures`，清除 `correctionError`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:837` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:843`
- SpacePersistenceSyncService 的 `synchronizeRequestedPeer` — 本地 CoreNode ID 不小于目标时拒绝同步请求，错误为 `Synchronization request targets the wrong coordinator`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:848`
- SpacePersistenceSyncService 的 synchronizeDomains — 每轮先交换两端时钟，调用 `validateSyncReceipt` 校验同步收据。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:944`
- SpacePersistenceSyncService 的 applySynchronizedOperationBatch — 应用批量前先调用 `synchronizeRequiredBlobs` 同步本批操作所需的 Blob。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1033`
- SpacePersistenceSyncService 的 exchangePairedDeviceSpaceProjection — 远端快照交给 `observePeerSpaceSnapshot` 观察。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1101`
- SpacePersistenceSyncService 的 `validateReachableDeviceSpace` — 业务复制前校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:661`
- SpacePersistenceSyncService 的 `synchronizeBlobReferences` — 同步给定 Blob 引用到缺失的一端。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1201`
- SpacePersistenceSyncService 的 `blobPresence` — 每端一次分发批量查询存在性，逐项保留错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1295`
- SpacePersistenceSyncService 的 `transferBlobBatch` — 按 `SYNC_BLOB_CHUNK_BYTES` 缓冲批量流式传输 Blob（承接已删除的 transferBlob）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1315` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1337`
- SpacePersistenceSyncService 的 `scheduleSynchronization` — 调度原因合并进 `synchronizationReasons` 集合。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1373`
- `projectionProtocol` — 投影协议协商只针对 `activePeerNodeIds` 中且 `hasAuthenticatedSpacePeer` 的直连对端，否则返回 None。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1537`
- `mergeSyncOperations` — 把两端操作按 `Transaction` 的 `ordered` 排成确定顺序。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1634`
- `syncPageChunks` — 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1672`
- `validateSyncReceipt` — 只校验收据区间与内容的有效性，不再检查协议版本。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1494`
- `clockStateSummary` — 取收据的非空 `stateSummary` 作为状态摘要，缺失时报错。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1504`
- `callLocal` — 通过本进程 Core 调用 `application` 目标的方法。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1469`
- `callRemote` — 通过 Router 向目标节点发 PeerSync 方法请求。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1510`
- `peerFullSyncBackoffMs` — 按连续失败次数指数退避，倍增上限为 5 次。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:104`
- `backoffElapsed` — 在 `consecutiveFailures` 为 0 时返回 true。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:95`
- `recordPeerPassFailed` — 传输类失败调用它计入重试退避。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:863`
- `transferBlobBatch` — 块为空或超出声明大小时返回 `Invalid synchronization blob chunk: hash={} offset={offset} length={length} size={}` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1315` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1348`
- `PeerSyncStatus` — 含 `local`、`remote`、`pending` 与 `progress` 四个字段。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:55`
- `SPACE_SYNC_DOMAINS` — 含 preferences、chat、binding、runtime_file、network_control、plugin_storage、usage 七个域（原 `SYNC_DOMAINS` 六域，usage 新纳入 Space 交换）。`core/crates/persistence/store/src/sync/mod.rs:9`
- `SYNC_BLOB_CHUNK_BYTES` — 为 1024 * 1024。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:27`
- `SYNC_PAGE_ENVELOPE_BYTES` — 为 4 * 1024。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:32`
- `SYNC_PAGE_HEADROOM_BYTES` — 为 64 * 1024。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:35`
- `MAX_SYNC_PAGES_PER_PASS` — 为 64。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:38`
- `PEER_FULL_SYNC_BACKOFF_BASE_MS` — 为 2_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:42`
- `PEER_FULL_SYNC_BACKOFF_MAX_MS` — 为 60_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:44`
- `WORKSPACE_SCAN_ACTIVE_INTERVAL_MS` — 为 2_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:46`
- `WORKSPACE_SCAN_IDLE_INTERVAL_MS` — 为 5_000 毫秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:49`
- `SyncOperationStore` — 原始操作、身份指纹、接收凭据与日志查询。`core/crates/persistence/store/src/SyncOperationStore.rs:502`
- `PreferenceMerge` — 偏好 owner 声明与物化协调。`core/crates/persistence/store/src/PreferenceMerge.rs:31`
- `PreferencesDataStore` — 单数据集工作副本与原子提交。`core/crates/persistence/store/src/PreferencesDataStore.rs:1773`

## 调用链

1. `start` 先调用 `nodeServices` 与 spaceStore 的 `initialize`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:230`
2. 启动完成时以 `service_start` 为原因调度一次同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:283`
3. 调度原因合并进 `synchronizationReasons` 集合。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1374`
4. 已有待执行任务时直接返回，不重复排队，判定点为 `synchronizationScheduled`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1378`
5. 同步任务走 Host 阻塞异步任务 `core-node-space-persistence-sync`。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1386`
6. 同步任务开始时记录 `sync_cycle.start`，含本地节点、修订号与合并后的触发原因。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1409`
7. `synchronizeOnce` 先初始化 spaceStore 并保留当前 Space 的成员进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:397`
8. 交换前调用 `retireRemovedDevice` 检查被移除设备并令其自行退役，重复投递同一命令是空操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:410`
9. 非工作区唤醒的一轮同步先调用 `workspaceFiles` 的 `scan` 扫描工作区文件；工作区唤醒（`workspace_changed`/`workspace_retry_poll`）时跳过该扫描。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:50` `core/crates/node/runtime/src/SpacePersistenceSyncService.rs:419`
10. 随后调用 `activePeerNodeIds` 取活跃对端节点 ID。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:424`
11. `publishConnectionState` 在快照交换前发布本设备实时连接状态。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:427`
12. 连接状态发布失败时 `publishConnectionState` 的错误向上返回，不再只记警告继续。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:427`
13. 随后调用 `space_departure` 的 `synchronize` 交付 Space 离开信息。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:431`
14. `pairedPeers` 列出的配对对端中，只有活跃且未被连接策略断开的节点才交换配对 Space 投影。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:437`
15. 配对对端不在 `membershipBeforeExchange` 内时，投影交换就是其整轮同步，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:463`
16. 对 Space 成员调用 `nodeIsReachable` 校验，不可达的目标被移除进度并跳过。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:474`
17. 可达成员以 `MAX_SYNC_PAGE_OPERATIONS`（4096）为 limit、`change_gate` 为原因执行同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:489`
18. 可达对端同步在 limit 为 0 时返回 `sync limit must be greater than 0` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:523`
19. 目标节点等于 `localNodeId` 时直接返回成功。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:524`
20. 同一对端的 `execution` 互斥锁把一轮同步串行化。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:525`
21. 取锁后对 `change_gate` / `peer_request` 触发重查 `peerPassRequired`，不通过直接返回。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:529`
22. 一轮同步记录 `sync_pass.start` 日志，含目标节点、触发原因、limit 与排队耗时。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:535`
23. `synchronizePeer` 先调用 `nodeIsReachable` 校验目标节点，不可达时返回 `CORE_NODE_UNREACHABLE` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:587`
24. 业务复制放行时先调用 `Protocol` 协商协议，再调用 `requireCompatible` 要求兼容。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:595`
25. 业务复制放行且本地 CoreNode ID 大于目标时，本端发 `SyncRequest` 唤醒协调端并等待。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:601`
26. 等待端在长同步期间调用 `SyncProgress` 查询并 `mirror` 协调端的真实进度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:612`
27. 授权更新仍到达非存储成员，不推进业务复制时钟。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:623`
28. 偏好交换时每个成员都收到自己的配置，存储提供方之间还交换本设备的配置作备份。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:669`
29. 偏好响应作用域变化时返回 `Device preference response scope changed` 错误。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:686`
30. 未获存储授权时 `storageReplicationAllowed` 返回 false，不做业务复制。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:660`
31. 业务复制前调用 `validateReachableDeviceSpace` 校验可达设备属于同一 Space。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:661`
32. 每轮先交换两端时钟，调用 `validateSyncReceipt` 校验同步收据。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:944`
33. synchronizeRequiredBlobs 经 `synchronizeBlobReferences` 同步本批操作所需的 Blob 引用。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1194`
34. 用 `SyncOperationsSince` 按时钟取两端操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:962`
35. 用 `mergeSyncOperations` 合并两端操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:980`
36. 应用批量前先调用 `synchronizeRequiredBlobs` 同步本批操作所需的 Blob。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1033`
37. 用 `syncPageChunks` 按连接上限切分操作页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1040`
38. 同一分块同时发给远端与本地的 `SyncApplyOperations` 应用。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1046`
39. 分页循环以 `MAX_SYNC_PAGES_PER_PASS` 为上限逐页交换，单页未完成时继续下一页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:936`
40. 一轮同步结束时调用 `retain`，进度只保留当前成员。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:582`
41. 各对端错误汇总后以 ` | ` 连接返回。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:498`
42. 同步任务结束时若仍有新变更请求或修订号变化，以 `changes_during_pass` 为原因重新调度。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1448`

## 来源

- `docs/sync-architecture.md`（23 行）
- `docs/transaction-model.md`（187 行）
- `docs/transaction-sync-contract.md`（56 行）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（1976 行）
- `core/crates/node/runtime/src/SyncConsistency.rs`（282 行）
- `core/crates/persistence/store/src/SyncOperationStore.rs`（2340 行）
- `core/crates/persistence/store/src/PreferencesDataStore.rs`（3393 行）
- `core/crates/persistence/store/src/PreferenceMerge.rs`（901 行）
- `core/crates/persistence/store/src/Transaction.rs`（2040 行）
- `core/crates/persistence/store/src/transaction/Kernel.rs`（455 行）
- `core/crates/persistence/store/src/transaction/Journal.rs`（506 行）
- `core/crates/runtime/application/src/core/application/OperitApplication.rs`（1595 行）
