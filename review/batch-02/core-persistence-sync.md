---
title: 持久化——同步存储
module: core
platforms: [all]
sources: [core/crates/persistence/store/src/SyncOperationStore.rs, core/crates/persistence/store/src/SyncBlobIo.rs, core/crates/persistence/store/src/SyncAppliedChanges.rs, core/crates/persistence/store/src/MergeRules.rs, core/crates/persistence/store/src/PreferenceMerge.rs, core/crates/persistence/store/src/WorkspaceFileSyncStore.rs, core/crates/persistence/store/src/RuntimeFileSyncStore.rs, core/crates/persistence/store/src/FileSyncPolicy.rs, core/crates/persistence/store/src/transaction/Journal.rs, core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs]
date: 2026-11-11
---

## 概述

持久化同步存储是 Space 内多设备同步落到磁盘的那一层，以 `SyncOperationStore` 为存储入口（`core/crates/persistence/store/src/SyncOperationStore.rs:624`）。本页只写“存什么、怎么存”；操作如何执行与重放，写在 [[core-node-runtime|节点——节点运行时]]。

## AI 速览

- `SyncOperation` — 一条同步操作，11 个字段（`core/crates/persistence/store/src/SyncOperationStore.rs:261`）
- `SyncOperationStore` — 操作日志、时钟、实体版本与导出下限的存储入口（`core/crates/persistence/store/src/SyncOperationStore.rs:624`）
- `SyncClock` — 按设备记录已知最后序列号的向量时钟（`core/crates/persistence/store/src/SyncOperationStore.rs:47`）
- `SyncReceipt` — 按来源记录确切已收区间的回执（`core/crates/persistence/store/src/SyncOperationStore.rs:123`）
- `SyncOperationOrder` — 并发实体操作的确定性冲突顺序（`core/crates/persistence/store/src/SyncOperationStore.rs:357`）
- `RuntimeFileSyncReference` — 内容哈希加大小的 blob 引用（`core/crates/persistence/store/src/SyncBlobIo.rs:9`）
- `RuntimeFileSyncStore` — 运行时文件的快照、blob 与删除 tombstone 存储（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:118`）
- `WorkspaceFileSyncStore` — 托管工作区文件的清单、延迟与待完成写入存储（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:275`）
- `FileSyncPolicy` — 工作区与会话文件的用户可编辑同步策略（`core/crates/persistence/store/src/FileSyncPolicy.rs:17`）
- `PreferenceMergeSchema` — 偏好合并声明所属存储的集合（`core/crates/persistence/store/src/PreferenceMerge.rs:63`）
- SyncAppliedChanges — 提交后通知订阅者的 post-commit 通知（`core/crates/persistence/store/src/SyncAppliedChanges.rs:47`）
- 主入口：SyncOperationStore 的 `appendLocalOperation` 追加本地操作（`core/crates/persistence/store/src/SyncOperationStore.rs:2511`）；SyncOperationStore 的 `operationsSinceWithInventory` 导出同步页（`core/crates/persistence/store/src/SyncOperationStore.rs:1061`）；RuntimeFileSyncStore 的 `recordSnapshot` 记录文件快照（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:374`）；WorkspaceInventory 的 `scan` 扫描工作区清单（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`）。
- 数据流向：本地写操作 → 追加操作日志并推进向量时钟 → 按导出下限与实体胜者裁剪同步页 → 内容寻址 blob 随页传输 → 对端非 SQL-owned 操作落库为 pending、SQL-owned 由 owner 提交收据，并记实体版本 → 偏好按声明合并、文件按清单与策略落盘。

## 核心机制

### 操作与操作日志

- `SyncOperation` 由 `opId`、`originDeviceId`、`sequence`、`domain`、`entityType`、`entityId`、`operation`、`semantics`、`payload`、`createdAt`、`schemaVersion` 共 11 个字段组成（`core/crates/persistence/store/src/SyncOperationStore.rs:261``core/crates/persistence/store/src/SyncOperationStore.rs:272`）。
- `SyncOperationSemantics` 只有 `EntityState` 与 `Transaction` 两种语义：前者替换一个声明实体的状态，后者保留一条不可变的有序变更（`core/crates/persistence/store/src/SyncOperationStore.rs:231`）。
- `SyncOperationSemantics` 在 SQL 中的存储值是 `entity_state` 与 `transaction`（`core/crates/persistence/store/src/SyncOperationStore.rs:242`）。
- `verifySyncOperation` 用操作摘要比对同一 `opId` 的已有操作与传入操作，不一致即报错（`core/crates/persistence/store/src/SyncOperationStore.rs:314`）。
- 当前操作日志存在 `{root}/transactions.sqlite` 中，Journal 的 `open` 打开该库并建立 `originals` 等表（`core/crates/persistence/store/src/transaction/Journal.rs:39``core/crates/persistence/store/src/transaction/Journal.rs:49`）。
- `lockJournal` 是当前 Journal 的写打开入口，槽位为空时经 `initializeJournal` 与 `importLegacyJournal` 把已退休文件式 ledger 做一次原子导入，读路径走 readJournalTask 的私有 reader；未启用 `sqlite-journal` feature 时 `initializeJournal` 直接报错、不打开 Journal（原 withJournal 生产入口已由 `lockJournal`/`writeJournal` 取代）（`core/crates/persistence/store/src/SyncOperationStore.rs:2172``core/crates/persistence/store/src/SyncOperationStore.rs:2194``core/crates/persistence/store/src/SyncOperationStore.rs:2397` `core/crates/persistence/store/src/SyncOperationStore.rs:2089`）。
- `importLegacyJournal` 把预读好的遗留 ledger 计划在单个事务内原子导入，一次性门控在 readLegacyJournal 的 imported 检查（`core/crates/persistence/store/src/SyncOperationStore.rs:2397` `core/crates/persistence/store/src/SyncOperationStore.rs:2089`）。
- 已退休的文件式 ledger 按来源设备存在 {root}/operations/{safeId}.jsonl（`core/crates/persistence/store/src/SyncOperationStore.rs:1784`）。
- 遗留 JSONL 路径用的 `storageSafeId` 把设备标识中非字母数字且非连字符、下划线的字符替换为下划线（`core/crates/persistence/store/src/SyncOperationStore.rs:1933`）。
- `appendLocalOperation` 经 `commitLocalOperation` 与 `prepareLocalCommit` 把新操作写入当前 Journal；未启用 `sqlite-journal` feature 时 `prepareLocalCommit` 在 lockJournal 处经 `initializeJournal` 报错、不写操作（`core/crates/persistence/store/src/SyncOperationStore.rs:2511``core/crates/persistence/store/src/SyncOperationStore.rs:2595` `core/crates/persistence/store/src/SyncOperationStore.rs:2533` `core/crates/persistence/store/src/SyncOperationStore.rs:2189`）。
- `appendLocalOperation` 生成的 `opId` 是 `originDeviceId` 与序列号以冒号连接，序列号是本地时钟与日志最高值加一（`core/crates/persistence/store/src/SyncOperationStore.rs:2511``core/crates/persistence/store/src/SyncOperationStore.rs:2549`）。
- `appendLocalOperation` 生成的操作 `schemaVersion` 为 1，`createdAt` 取当前墙钟毫秒与 `highest_business_time` 加一的较大者（混合逻辑时钟下限）（`core/crates/persistence/store/src/SyncOperationStore.rs:2511``core/crates/persistence/store/src/SyncOperationStore.rs:2556`）。
- 本地设备标识格式是 core-{毫秒}-{UUID 简写}，首次生成后持久保存，启动期身份替换时可由 `replaceLocalDeviceId` 改写为新标识（历史操作保留原作者标识）（`core/crates/persistence/store/src/SyncOperationStore.rs:1014`）（`core/crates/persistence/store/src/SyncOperationStore.rs:1014`）。
- 本地设备标识存在 {root}/local_device_id 文件中（`core/crates/persistence/store/src/SyncOperationStore.rs:1765`）。
- 已注册设备清单的 {root}/devices.json 是遗留文件，仅迁移导入时读取，导入提交后由 `cleanLegacyJournal` 删除（`core/crates/persistence/store/src/SyncOperationStore.rs:1759`）（`core/crates/persistence/store/src/SyncOperationStore.rs:2266`）。
- 加密偏好同步载荷的存储格式标识是 `operit.sync.encrypted_payload`（`core/crates/persistence/store/src/SyncOperationStore.rs:511`）。
- `encryptedPreferenceSyncOperation` 只在 `domain` 为 `preferences`、操作为 `set` 或 `transaction`、且 `payload` 的 `encrypted` 为 `true` 时成立（`core/crates/persistence/store/src/SyncOperationStore.rs:1948`）。
- `scanOperationLog` 逐行把遗留 JSONL 操作日志分类为可解码或损坏，损坏内容只记入 `findings`，不导致扫描失败（`core/crates/persistence/store/src/SyncOperationStore.rs:1807``core/crates/persistence/store/src/SyncOperationStore.rs:1694`）。
- `quarantineOperationLines` 只处理遗留 JSONL 日志，把损坏行移入隔离边车，不删除任何内容，每行保留原始偏移、哈希与隔离时间戳（`core/crates/persistence/store/src/SyncOperationStore.rs:1809`）。
- 遗留 JSONL 日志的隔离边车路径是 {root}/operations/{safeId}.jsonl.quarantine（`core/crates/persistence/store/src/SyncOperationStore.rs:1794`）。

### 时钟、回执与导出下限

- `SyncClock` 用 `BTreeMap<String, i64>` 按设备记录已知的最后序列号（`core/crates/persistence/store/src/SyncOperationStore.rs:47`）。
- SyncClock 的 `sequenceFor` 对未知设备返回 0（`core/crates/persistence/store/src/SyncOperationStore.rs:60`）。
- SyncClock 的 `includes` 要求本地时钟覆盖对方时钟的每一个设备序列（`core/crates/persistence/store/src/SyncOperationStore.rs:73`）。
- 向量时钟存在 {root}/clocks.json 文件中（`core/crates/persistence/store/src/SyncOperationStore.rs:1753`）。
- `SyncReceipt` 用 `BTreeMap<String, Vec<[i64; 2]>>` 按来源记录确切的已收区间（`core/crates/persistence/store/src/SyncOperationStore.rs:123`）。
- SyncReceipt 的 `validate` 拒绝空来源、超过 256 字符的来源、起始不大于 0、结束小于起始、起始不大于前一区间结束的区间（`core/crates/persistence/store/src/SyncOperationStore.rs:134`）。
- `localClock` 读本地时钟前先发布偏好 outbox（`core/crates/persistence/store/src/SyncOperationStore.rs:1262`）。
- `currentLocalClock` 只读缓存的本地时钟，不发布偏好 outbox（`core/crates/persistence/store/src/SyncOperationStore.rs:1271`）。
- `publishPreferenceOutboxes` 逐个发布已注册偏好数据集的 outbox（`core/crates/persistence/store/src/SyncOperationStore.rs:932`）。
- 单个数据集发布失败只记日志并记录错误，其余数据集继续发布（`core/crates/persistence/store/src/SyncOperationStore.rs:911`）。
- `observeOperations` 只在操作序列大于已知序列时推进本地时钟并写回（`core/crates/persistence/store/src/SyncOperationStore.rs:1520``core/crates/persistence/store/src/SyncOperationStore.rs:1520`）。
- `observeNetworkControlOperations` 只接受 `domain` 为 `network_control` 的操作（`core/crates/persistence/store/src/SyncOperationStore.rs:1567``core/crates/persistence/store/src/NetworkControlStore.rs:52`）。
- `observeNetworkControlOperations` 用 `{originDeviceId}:control` 作为独立时钟键确认，不推进业务序列（`core/crates/persistence/store/src/SyncOperationStore.rs:1567``core/crates/persistence/store/src/SyncOperationStore.rs:2048`）。
- `networkControlClockKey` 的格式是 `{originDeviceId}:control`（`core/crates/persistence/store/src/SyncOperationStore.rs:2048`）。
- 导出下限存在 {root}/export_floors.json 文件中（`core/crates/persistence/store/src/SyncOperationStore.rs:1777`）。
- `setExportFloor` 只提高导出下限不降低，已有值大于等于传入序列时直接返回（`core/crates/persistence/store/src/SyncOperationStore.rs:1331`）。
- `exportFloorFor` 未设下限的来源返回 0（`core/crates/persistence/store/src/SyncOperationStore.rs:1365`）。
- `markLocalOperationsUnexportable` 把本地设备及其 `preferences` 派生来源的当前序列设为导出下限（`core/crates/persistence/store/src/SyncOperationStore.rs:1319`）。
- `receiveOperations` 经 `prepareOriginals` 与 `writeJournal` 把接收到的非 SQL-owned 操作以 `pending` 状态存入当前 Journal，SQL-owned 操作随待处理集返回；未启用 `sqlite-journal` feature 时 `prepareOriginals` 的校验与编码先行、随后经 `initializeJournal` 报错（原 storeOriginals 已由 `prepareOriginals` 取代）（`core/crates/persistence/store/src/SyncOperationStore.rs:2642``core/crates/persistence/store/src/SyncOperationStore.rs:2439` `core/crates/persistence/store/src/SyncOperationStore.rs:2089` `core/crates/persistence/store/src/SyncOperationStore.rs:2189`）。
- `operationsSinceWithInventory` 在 `domains` 为空或包含 `preferences` 时先发布偏好 outbox 再读日志（`core/crates/persistence/store/src/SyncOperationStore.rs:1061`）。
- 导出时跳过序列号不大于导出下限的记录（`core/crates/persistence/store/src/SyncOperationStore.rs:2859`）。
- `DEFAULT_SYNC_PAGE_BYTES` 是 8 MiB，单个同步交换页的序列化字节预算，超预算时截断但首条操作除外（见下）（`core/crates/persistence/store/src/SyncOperationStore.rs:44`）。
- `boundSyncOperationPage` 按序列化字节预算截断同步操作页（`core/crates/persistence/store/src/SyncOperationStore.rs:1984`）。
- 截断超预算页面时始终保留第一条操作，单个超大记录不阻塞导出（`core/crates/persistence/store/src/SyncOperationStore.rs:1993`）。

### 实体版本与冲突顺序

- 已应用的实体版本存在 Journal 的 `entity_versions` 表中；旧 {root}/entity_versions.jsonl 只作一次性迁移来源，导入后清理（`core/crates/persistence/store/src/SyncOperationStore.rs:1378`）。
- `syncEntityVersionKey` 把操作身份编码为 `domain`、`entityType`、`entityId` 三元组的 JSON 字符串（`core/crates/persistence/store/src/SyncOperationStore.rs:2037`）。
- SyncOperationOrder 的 `fromOperation` 对 `contractVersion` 为 1 的 `preferences` 操作取 `payload` 的 `logicalTime`，对带 `initial` 标记的 `runtime_file` 操作取 1，其余操作取 `createdAt`（`core/crates/persistence/store/src/SyncOperationStore.rs:474``core/crates/persistence/store/src/SyncOperationStore.rs:483`）。
- `shouldApplyOperations` 比较新操作与已记录的实体版本（`core/crates/persistence/store/src/SyncOperationStore.rs:1471`）。
- 新操作只在顺序大于已记录版本时才应用，未知实体默认应用（`core/crates/persistence/store/src/SyncOperationStore.rs:1482`）。
- `recordAppliedOperations` 把已应用的操作批量写入 Journal 的 `entity_versions` 表（`core/crates/persistence/store/src/SyncOperationStore.rs:1500``core/crates/persistence/store/src/transaction/Journal.rs:156`）。
- 顺序不大于已记录版本的操作被跳过，不覆盖 `entity_versions` 表中的现值（`core/crates/persistence/store/src/SyncOperationStore.rs:1482`）。
- 导出时非 `preferences` 域的 `EntityState` 操作每实体只导出最新一条胜者，delivery 模式下 `binding` 域例外、完整历史一并导出（`core/crates/persistence/store/src/SyncOperationStore.rs:2868`）。
- `compactSyncOperations` 压缩同步操作页，保留 `preferences` 历史用于身份重放（`core/crates/persistence/store/src/SyncOperationStore.rs:2004``core/crates/persistence/store/src/SyncOperationStore.rs:2012`）。
- 压缩时保留全部 `preferences` 域操作与全部 `Transaction` 语义操作，`EntityState` 语义每实体只保留最新序列（`core/crates/persistence/store/src/SyncOperationStore.rs:2004``core/crates/persistence/store/src/SyncOperationStore.rs:2015`）。

### 内容寻址 blob

- `RuntimeFileSyncReference` 由 `contentHash` 与 `size` 两个字段组成（`core/crates/persistence/store/src/SyncBlobIo.rs:9`）。
- `validateContentHash` 要求内容哈希是 64 字符的小写十六进制 SHA-256（`core/crates/persistence/store/src/SyncBlobIo.rs:24`）。
- `verifyBlob` 校验引用声明的大小与内容的 SHA-256 哈希是否一致（`core/crates/persistence/store/src/SyncBlobIo.rs:32`）。
- `BUFFER_BYTES` 是 64 KiB，同步 blob 的流式读写按该大小分块（`core/crates/persistence/store/src/SyncBlobIo.rs:66`）。
- `write_json` 在引用大小不大于 64 KiB 时一次性原子写，否则走流式写入会话（`core/crates/persistence/store/src/SyncBlobIo.rs:137`）。
- `write_stream` 经写入会话流式写 blob，边写边算 SHA-256（`core/crates/persistence/store/src/SyncBlobIo.rs:167`）。
- `write_stream_with_flush` 流式写入完成后校验总字节数与哈希，不符时返回 `false` 且不提交写入会话，`write_stream` 把它转成报错（`core/crates/persistence/store/src/SyncBlobIo.rs:177`）。
- `read_json` 流式读取 blob 并在读完后校验哈希与大小（`core/crates/persistence/store/src/SyncBlobIo.rs:206`）。
- `transaction_reference` 从任意操作的 `payload` 的 `transactionBlob` 取引用，`payload` 非单键对象时报错（`core/crates/persistence/store/src/SyncBlobIo.rs:47`）。
- `verify_transaction` 在已下载事务 blob 的头部与信封不一致时报错，比较时把双方 `payload` 置空（`core/crates/persistence/store/src/SyncBlobIo.rs:56`）。

### 运行时文件同步存储

- `RUNTIME_FILE_SYNC_DOMAIN` 的值是 `runtime_file`（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:17`）。
- `isCompleteState` 要求 `domain` 为 `runtime_file`、`entityType` 为 `file`、`semantics` 为 `EntityState`、操作为 `upsert` 或 `delete`（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:209``core/crates/persistence/store/src/RuntimeFileSyncStore.rs:17`）。
- `RuntimeFileSnapshot` 由扁平化的 blob 引用与可选的 `modifiedAt` 组成（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:108`）。
- `FileCoverage` 由 `owner`、`covered` 集合与可选的 `partitions`、`frozen` 组成，失败方只提供覆盖证明而不重发业务内容（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:135``core/crates/persistence/store/src/RuntimeFileSyncStore.rs:142`）。
- `FileCorrectionReference` 由 `source`、`superseded` 与 `skipped` 集合组成，`skipped` 只记录确切失败的原始文件（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:148`）。
- `recordSnapshot` 的 content 为 Some 时由传入内容算引用，为 None 时按 1 MiB 分块从存储读回边读边算 SHA-256，再以本地设备号追加本地操作，`initial` 时设备号加 `:initial` 后缀（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:374`）（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:394`）。
- `recordDeletion` 只追加 `payload` 为 null 的 `delete` 操作，不动本地文件（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:493` `core/crates/persistence/store/src/RuntimeFileSyncStore.rs:506`）。
- `writeBlob` 先校验引用再写 blob（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1110`）。
- `readBlob` 读完 blob 后校验哈希与大小（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1227`）。
- `storeBlob` 计算内容的 SHA-256 并写入 blobs/{hash}，返回引用（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1146`）。
- `blobPath` 校验哈希后返回 {syncRoot}/blobs/{hash}（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1369`）。
- `hasBlob` 校验引用并取得传输租约后查 blob 是否存在，不存在时再查 live 文件源是否能提供；blob 存在或 live 源修改时间未变时不读内容，修改时间不一致时读内容做 SHA-256 校验（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1086`）。
- `readBlobChunk` 在 `offset` 或 `length` 为负时报错（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1099`）。
- `requiredBlob` 对任意操作先取 `transaction_reference`，无引用时非 runtime_file 域或非 Space 所有权返回 `None`，`upsert` 从 `payload` 解析引用，`delete` 返回 `None`（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:781`）（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:792`）。
- 非 `file` 的 `entityType` 在取 blob 引用时报错（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:789`）。
- `prepareTransactionForTransport` 对无 `transaction_reference` 且序列化后大于 32 KiB 的操作，把载荷换成 `transactionBlob` 信封；chat block manifest 操作原样返回、不封信封（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:845`）（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:851` `core/crates/persistence/store/src/RuntimeFileSyncStore.rs:836`）。
- 操作大小超过 32 KiB 时 `payload` 换成只含 `transactionBlob` 引用的小信封，chat block manifest 操作除外（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:851` `core/crates/persistence/store/src/RuntimeFileSyncStore.rs:836`）。
- `hydrateTransaction` 对无 `transaction_reference` 的操作原样返回，`initialize`/`initialization` 且 `isSqlOwned` 的操作不读 blob，其余带引用的操作从 blob 还原并校验头部（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:863`）。
- `requireSpaceFile` 拒绝未注册为 Space 同步的文件进入运行时文件同步（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1387`）。
- `upsert` 操作读 blob 后经 `writeSyncedFile` 写文件、恢复 `modifiedAt` 并 flush 文件（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:752``core/crates/persistence/store/src/RuntimeFileSyncStore.rs:771`）。
- `delete` 操作只在文件存在时删除，其他操作报错（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:758`）。
- `writeSnapshot` 把普通文件的显式变更与初始种子走同一文件同步路径，托管文件则报错、要求经工作区准入写入（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:289``core/crates/persistence/store/src/RuntimeFileSyncStore.rs:292`）。
- `writeSnapshot` 先校验 Space 文件与托管路径、再在 `initial` 且已有快照时直接返回，不重复写；托管或非 Space 路径即使 `initial` 且已有快照也报错（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:289`）。
- 插件数据库文件拒绝进入文件同步，要求用记录级存储操作（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:283`）。
- `trackChanges` 在变更前后各抓一次文件快照（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:524`）。
- 变化的文件记录新快照，消失的文件记录删除（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:557`）。
- `resetTransactions` 重新发布当前字节与删除 `tombstone`（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:409`）。
- 重新发布后收回已被替换的文件历史（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:441`）。

### 工作区文件同步存储

- `MANAGED_FILE_ROOTS` 是 `workspaces`、聊天输出目录与旧版聊天附件目录三个托管根，VFS 路径与存储路径成对（`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:108`）。
- WorkspaceFileSyncStore 的 `owns` 要求 `domain` 为 `runtime_file` 且路径被 `manages` 覆盖（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:461``core/crates/persistence/store/src/RuntimeFileSyncStore.rs:17`）。
- WorkspaceFileSyncStore 的 `manages` 要求路径以托管根加斜杠开头（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:467`）。
- `affectedBy` 覆盖托管路径及其祖先与后代路径（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:473`）。
- 工作区清单存在 {root}/workspace_inventory.json 文件中（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:736`）。
- `ScanState` 由 `files`、`references`、`deferred`、`pending`、`pendingBatch` 五部分组成（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:119``core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:127`）。
- `scan` 只遍历托管根，不查挂载的 VFS 目录（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`）。
- `prepareSpaceJoin` 在加入 Space 前恢复未完成写入（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:658`）。
- 加入 Space 时本地文件保留，只重新清点清单，避免本设备独有的文件被 `stranded`（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:658`）。
- 加入 Space 时工作区清单重置为 `ScanState::default()`（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:666`）。
- `trackPaths` 在变更前校验路径属于托管范围并提交重扫意图，不再在变更前后各扫描一次工作区（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:682`）。
- `applyOperation` 在落库后把操作追加到操作日志（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1227`）。
- `materializeOperations` 对非 `file` 实体或非本页拥有的操作报错（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1245`）（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1249`）。
- `materializeOperations` 在 `bootstrap` 时跳过 `shouldApplyOperations` 判断（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1276``core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1277` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1245`）。
- `applyUnlocked` 先标记恢复状态，再经 `applyToState` 把 `upsert` 解释为快照、`delete` 解释为空，其他操作报错（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1387` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1423`）。
- 策略拒绝、目标检查失败或本地尚缺 blob 的传入状态存入 `deferred`，不丢弃（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1434`）。
- `wantsBlob` 按策略与订阅判断一个 `upsert` 操作是否需要其 blob（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1475`）。
- `deferredBlobs` 经 `plannedDownloads` 只返回已订阅托管目录中、策略符合且本地尚缺 blob 的已延迟文件引用（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1482`）。
- `recoverPending` 在任何扫描前先完成中断的传入写入（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1572`）。
- `finishPending` 先写已验证的字节，再提交清单（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1601`）。
- `writePending` 的 upsert 写字节、恢复 `modifiedAt`，`checkpoint` 时 `flushFile`（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1638``core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1645`）。
- `writePending` 的 `delete` 只在文件存在时删除（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1638``core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1649`）。
- `checkDestination` 拒绝目标路径上的符号链接与文件/目录类型冲突（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1674`）。
- `managedDirectory` 取托管根下的第一段目录作为文件所属目录（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1716`）。
- `managedVfsPath` 按 `MANAGED_FILE_ROOTS` 的 VFS/存储路径对映射托管路径，旧版聊天附件目录映射为 `/operitapp/data/data/chat_attachments`（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1725``core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:108`）。
- `validatePath` 要求托管路径属于 Space 所有权（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1731`）。
- `captureReference` 为超限文件写 `.operit-ref.json` 边车保存 `FileReference`（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1169``core/crates/persistence/store/src/FileSyncPolicy.rs:12`）。
- 超限大文件只同步边车引用，原始大文件留在来源节点（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:949`）。

### 文件同步策略

- `POLICY_PATH` 是 `.operit/sync.json`（`core/crates/persistence/store/src/FileSyncPolicy.rs:11`）。
- `REFERENCE_SUFFIX` 是 `.operit-ref.json`（`core/crates/persistence/store/src/FileSyncPolicy.rs:12`）。
- `MAX_POLICY_BYTES` 是 256 KiB，策略文件与忽略文件读取不超过该上限（`core/crates/persistence/store/src/FileSyncPolicy.rs:13`）。
- 默认策略的 `exclude` 含 `.git/`、`node_modules/`、`target/`、`build/`、`dist/`、`.dart_tool/`、`.gradle/`、`__pycache__/`（`core/crates/persistence/store/src/FileSyncPolicy.rs:33`）。
- 默认策略的 `maxFileBytes` 与 `maxTotalBytes` 取布局默认值（`core/crates/persistence/store/src/FileSyncPolicy.rs:43`）。
- 策略文件不存在时 `load` 返回默认策略（`core/crates/persistence/store/src/FileSyncPolicy.rs:49`）。
- 策略 `version` 不是 1 时 `load` 报错（`core/crates/persistence/store/src/FileSyncPolicy.rs:49``core/crates/persistence/store/src/FileSyncPolicy.rs:68`）。
- `ensure` 只在策略文件不存在时写入默认策略，已存在不覆盖（`core/crates/persistence/store/src/FileSyncPolicy.rs:92`）。
- `readLimited` 分块读取并在超过上限时报错（`core/crates/persistence/store/src/FileSyncPolicy.rs:172`）。
- `validateRelative` 拒绝空路径、绝对路径、反斜杠、冒号、NUL、空段、单点与双点段（`core/crates/persistence/store/src/FileSyncPolicy.rs:202`）。
- `isControl` 把策略文件本身与 `.operit` 目录判定为控制路径，恒被包含（`core/crates/persistence/store/src/FileSyncPolicy.rs:248`）。
- `FileReference` 含 `nodeId`、`path`、`fileName`、`fileSize` 与可选的 `modifiedAt`（`core/crates/persistence/store/src/FileSyncPolicy.rs:259`）。
- `FileReference` 的 `format` 是 `operit_file_reference`，`version` 是 1（`core/crates/persistence/store/src/FileSyncPolicy.rs:254``core/crates/persistence/store/src/FileSyncPolicy.rs:285`）。
- FileReference 的 `validate` 要求路径以 `/app/`、`/operitapp/`、`/mnt/`、`/virtual/` 之一开头（`core/crates/persistence/store/src/FileSyncPolicy.rs:285`）。

### 偏好合并声明与规则

- `isMergeMetadata` 要求 `domain` 为 `preferences`，且操作为 `alias`，或 `payload` 或 `entries` 中含合并声明键或插件偏好 schema 键（`core/crates/persistence/store/src/PreferenceMerge.rs:23`）。
- PreferenceMergeStore 的 `values` 声明 `version` 为 1，无 `catalog`、无 `references`、无 `projection`（`core/crates/persistence/store/src/PreferenceMerge.rs:47``core/crates/persistence/store/src/PreferenceMerge.rs:54`）。
- PreferenceMergeSchema 的 `owner` 先查原生注册，再查 `CoreSpaceStore`，再查插件偏好路径（`core/crates/persistence/store/src/PreferenceMerge.rs:74`）。
- `validateDeclaration` 要求声明 `version` 为 1，`references` 不超过 256 条（`core/crates/persistence/store/src/PreferenceMerge.rs:121`）。
- `catalog` 声明要求 `key_prefix`、`identity_field`、`name_field` 非空，`identity_field` 不等于 `name_field`，`ignored_fields` 不含 `name_field` 且不超过 64，`retired_keys` 不超过 64（`core/crates/persistence/store/src/PreferenceMerge.rs:130`）。
- `reference` 声明要求 `target` 以 `.preferences.json` 结尾、以 `runtime/` 开头，`path` 不超过 32 段（`core/crates/persistence/store/src/PreferenceMerge.rs:139`）。
- 偏好合并 `schema` 的聚合上限是 `catalogs` 不超过 64、`references` 不超过 256、`projectionCount` 不超过 64（`core/crates/persistence/store/src/PreferenceMerge.rs:191`）。
- 同一偏好合并 `schema` 中重复的存储路径被拒绝（`core/crates/persistence/store/src/PreferenceMerge.rs:181`）。
- `combineDeclarations` 只在版本、`catalog`、`projection` 相同且较长声明的 `references` 以较短声明开头时合并，取较长者（`core/crates/persistence/store/src/PreferenceMerge.rs:247`）。
- `applyIndependentOperations` 让每个数据集独立提交与独立失败，不共享提交或失败边界（`core/crates/persistence/store/src/PreferenceMerge.rs:272`）。
- `PreferenceMergeOutcome` 由 `paths`、`operations`、`skipped`、`result` 四个字段组成（`core/crates/persistence/store/src/PreferenceMerge.rs:263`）。
- `declaredAliases` 只解析已记录的别名决策，不从内容推断身份（`core/crates/persistence/store/src/PreferenceMerge.rs:530`）。
- `resolveIdentity` 沿别名链传递解析，遇到循环报错（`core/crates/persistence/store/src/PreferenceMerge.rs:943`）。
- `referenceKey` 的格式是路径加分隔符加身份（`core/crates/persistence/store/src/PreferenceMerge.rs:960`）。
- `rewriteReferenceValue` 按 `Field`、`ObjectValues`、`ArrayValues`、`Variant`、`Identity` 路径段逐级改写引用（`core/crates/persistence/store/src/PreferenceMerge.rs:884``core/crates/persistence/store/src/PreferenceMerge.rs:904``core/crates/persistence/store/src/PreferenceMerge.rs:914``core/crates/persistence/store/src/PreferenceMerge.rs:923`）。
- `Identity` 路径段必须在路径末尾（`core/crates/persistence/store/src/PreferenceMerge.rs:928`）。
- `keyMatches` 排除 `retired_keys`，要求身份非空（`core/crates/persistence/store/src/PreferenceMerge.rs:874`）。
- `nameRecords` 用 `uniqueNames` 分配确定性显示名，只把改名的记录写回 `preferences`，保留稳定的实体身份（`core/crates/persistence/store/src/PreferenceMerge.rs:834``core/crates/persistence/store/src/PreferenceMerge.rs:852`）。
- `currentRecords` 读取属于一个声明配置目录的当前记录（`core/crates/persistence/store/src/PreferenceMerge.rs:798`）。
- 记录的身份字段必须与键名一致（`core/crates/persistence/store/src/PreferenceMerge.rs:816`）。
- `retiredKeys` 收集不保留与 catalog `retired_keys` 的键并逐个删除，规范记录的显示名由 `nameRecords` 写回（`core/crates/persistence/store/src/PreferenceMerge.rs:714``core/crates/persistence/store/src/PreferenceMerge.rs:834`）。
- `canonicalContent` 排除身份字段与声明的忽略字段后比较完整的 JSON 内容（`core/crates/persistence/store/src/MergeRules.rs:6`）。
- `canonicalValue` 把对象键按 `BTreeMap` 排序，保留数组顺序作为业务数据（`core/crates/persistence/store/src/MergeRules.rs:18`）。
- `uniqueNames` 在名字冲突时加全角括号数字后缀，并跳过已被保留的名字（`core/crates/persistence/store/src/MergeRules.rs:33`）。

### 应用后通知

- SyncAppliedChanges 的订阅按存储 host 身份过滤，只接收同一 host 的变更（`core/crates/persistence/store/src/SyncAppliedChanges.rs:28`）。
- SyncAppliedChanges 的 `publish` 在变更为空时直接返回，且只在数据与同步时钟提交后、在 `store` 锁之外调用（`core/crates/persistence/store/src/SyncAppliedChanges.rs:47`）。
- 监听器 `panic` 被捕获并记日志，已提交的数据不受影响（`core/crates/persistence/store/src/SyncAppliedChanges.rs:53`）。

## 关键符号

- `SyncOperation` — 一条同步操作，11 个字段（`core/crates/persistence/store/src/SyncOperationStore.rs:261`）
- `SyncOperationSemantics` — `EntityState` 或 `Transaction` 两种操作语义（`core/crates/persistence/store/src/SyncOperationStore.rs:231`）
- `SyncOperationStore` — 操作日志、时钟、实体版本与导出下限的存储入口（`core/crates/persistence/store/src/SyncOperationStore.rs:624`）
- `SyncClock` — 按设备记录已知最后序列号的向量时钟（`core/crates/persistence/store/src/SyncOperationStore.rs:47`）
- `SyncReceipt` — 按来源记录确切已收区间的回执（`core/crates/persistence/store/src/SyncOperationStore.rs:123`）
- `SyncOperationOrder` — 并发实体操作的确定性冲突顺序（`core/crates/persistence/store/src/SyncOperationStore.rs:357`）
- `NewSyncOperation` — 新建本地操作时提交的域、实体与载荷（`core/crates/persistence/store/src/SyncOperationStore.rs:496`）
- SyncOperationStore 的 `appendLocalOperation` — 追加本地操作并分配序列号（`core/crates/persistence/store/src/SyncOperationStore.rs:2511`）
- SyncOperationStore 的 `operationsSinceWithInventory` — 按导出下限与实体胜者裁剪同步页（`core/crates/persistence/store/src/SyncOperationStore.rs:1061`）
- SyncOperationStore 的 `receiveOperations` — 非 SQL-owned 操作以 pending 状态存入日志，并返回待处理集（`core/crates/persistence/store/src/SyncOperationStore.rs:2642`）
- SyncOperationStore 的 `localDeviceId` — 生成或读取本地设备标识（`core/crates/persistence/store/src/SyncOperationStore.rs:978`）
- SyncOperationStore 的 `scanOperationLog` — 逐行分类遗留 JSONL 操作日志的可解码与损坏行（`core/crates/persistence/store/src/SyncOperationStore.rs:1668`）
- SyncOperationStore 的 `quarantineOperationLines` — 只处理遗留 JSONL 日志，把损坏行移入隔离边车（`core/crates/persistence/store/src/SyncOperationStore.rs:1809`）
- SyncOperationStore 的 `preferenceDatasets` — 列出已注册的偏好数据集（`core/crates/persistence/store/src/SyncOperationStore.rs:1193`）
- SyncOperationStore 的 `preferenceMergeHistory` — 只读跨数据集的合并声明与身份决策（`core/crates/persistence/store/src/SyncOperationStore.rs:1128`）
- SyncOperationStore 的 `preferenceHistory` — 返回偏好域的穷尽历史（`core/crates/persistence/store/src/SyncOperationStore.rs:1112`）
- `RuntimeFileSyncReference` — 内容哈希加大小的 blob 引用（`core/crates/persistence/store/src/SyncBlobIo.rs:9`）
- SyncBlobIo 的 `validateContentHash` — 校验 64 字符小写十六进制 SHA-256（`core/crates/persistence/store/src/SyncBlobIo.rs:24`）
- SyncBlobIo 的 `verifyBlob` — 校验引用声明的大小与内容的 SHA-256（`core/crates/persistence/store/src/SyncBlobIo.rs:32`）
- SyncBlobIo 的 `write_json` — 小 blob 原子写、大 blob 流式写（`core/crates/persistence/store/src/SyncBlobIo.rs:137`）
- SyncBlobIo 的 `read_json` — 流式读取 blob 并校验哈希与大小（`core/crates/persistence/store/src/SyncBlobIo.rs:206`）
- SyncBlobIo 的 `transaction_reference` — 从任意操作的 `transactionBlob` 取引用（`core/crates/persistence/store/src/SyncBlobIo.rs:47`）。
- SyncBlobIo 的 `verify_transaction` — 校验已下载事务 blob 的头部与信封一致（`core/crates/persistence/store/src/SyncBlobIo.rs:56`）。
- SyncAppliedChanges 的 `subscribe` — 按存储 host 身份订阅提交后通知（`core/crates/persistence/store/src/SyncAppliedChanges.rs:28`）
- SyncAppliedChanges 的 `publish` — 数据与时钟提交后通知监听器（`core/crates/persistence/store/src/SyncAppliedChanges.rs:47`）
- MergeRules 的 `canonicalContent` — 排除身份与忽略字段后比较完整 JSON 内容（`core/crates/persistence/store/src/MergeRules.rs:6`）
- MergeRules 的 `canonicalValue` — 对象键排序、数组顺序保留的规范化 JSON（`core/crates/persistence/store/src/MergeRules.rs:18`）
- MergeRules 的 `uniqueNames` — 冲突时加全角括号数字后缀分配显示名（`core/crates/persistence/store/src/MergeRules.rs:33`）
- `RuntimeFileSyncStore` — 运行时文件的快照、blob 与删除 tombstone 存储（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:118`）
- `RuntimeFileSnapshot` — 扁平化 blob 引用加可选 `modifiedAt` 的文件快照（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:108`）
- `FileCoverage` — 失败方提供的覆盖证明（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:135`）
- `FileCorrectionReference` — 胜出文件与其取代的历史覆盖（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:148`）
- RuntimeFileSyncStore 的 `recordSnapshot` — 由传入内容算引用，`content` 为 None 时分块读回存储边读边算 SHA-256，再以本地设备号追加本地操作（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:374`）。
- RuntimeFileSyncStore 的 `recordDeletion` — 追加 `payload` 为 null 的 `delete` 操作（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:493` `core/crates/persistence/store/src/RuntimeFileSyncStore.rs:506`）
- RuntimeFileSyncStore 的 `storeBlob` — 计算 SHA-256 并写入 blobs/{hash}（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1146`）
- RuntimeFileSyncStore 的 `readBlob` — 读完 blob 后校验哈希与大小（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1227`）
- RuntimeFileSyncStore 的 `hasBlob` — 查 blob 是否存在，不存在时查 live 文件源（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:1086`）。
- RuntimeFileSyncStore 的 `requiredBlob` — 取一个操作所需的 blob 引用（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:781`）
- RuntimeFileSyncStore 的 `prepareTransactionForTransport` — 大操作改走 blob 传输（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:836`）。
- RuntimeFileSyncStore 的 `hydrateTransaction` — 从 blob 还原带引用的操作（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:863`）。
- RuntimeFileSyncStore 的 `applySyncedOperation` — 落库一个已验证的运行时文件操作（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:630`）
- `WorkspaceFileSyncStore` — 托管工作区文件的清单、延迟与待完成写入存储（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:275`）
- WorkspaceInventory 的 `scan` — 只遍历托管根的清单扫描（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`）
- WorkspaceInventory 的 `prepareSpaceJoin` — 加入 Space 前恢复未完成写入并重置清单（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:658`）
- WorkspaceInventory 的 `materializeOperations` — 批量落库工作区文件操作（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1245`）
- WorkspaceFileSyncStore 的 `deferredBlobs` — 返回已订阅目录中尚缺 blob 的已延迟文件引用（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1482`）
- WorkspaceFileSyncStore 的 `managedDirectory` — 取托管根下的第一段目录（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1716`）
- WorkspaceFileSyncStore 的 `managedVfsPath` — 托管路径到 VFS 路径的映射（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1725`）
- `FileSyncPolicy` — 工作区与会话文件的用户可编辑同步策略（`core/crates/persistence/store/src/FileSyncPolicy.rs:17`）
- FileSyncPolicy 的 `load` — 读策略文件，不存在返回默认（`core/crates/persistence/store/src/FileSyncPolicy.rs:49`）
- FileSyncPolicy 的 `ensure` — 只在策略文件不存在时写入默认策略（`core/crates/persistence/store/src/FileSyncPolicy.rs:92`）
- `FileReference` — 超限大文件的定位引用（`core/crates/persistence/store/src/FileSyncPolicy.rs:259`）
- `PreferenceMergeStore` — 一个偏好数据集的合并声明持有者（`core/crates/persistence/store/src/PreferenceMerge.rs:33`）
- `PreferenceMergeSchema` — 偏好合并声明所属存储的集合（`core/crates/persistence/store/src/PreferenceMerge.rs:63`）
- PreferenceMergeSchema 的 `owner` — 解析一个偏好路径的归属声明（`core/crates/persistence/store/src/PreferenceMerge.rs:74`）
- PreferenceMerge 的 `applyIndependentOperations` — 每个数据集独立提交与独立失败（`core/crates/persistence/store/src/PreferenceMerge.rs:272`）
- `PreferenceMergeOutcome` — 一个数据集的合并结果（`core/crates/persistence/store/src/PreferenceMerge.rs:263`）
- PreferenceMerge 的 `declaredAliases` — 只解析已记录的别名决策（`core/crates/persistence/store/src/PreferenceMerge.rs:530`）
- PreferenceMerge 的 `resolveIdentity` — 沿别名链传递解析身份（`core/crates/persistence/store/src/PreferenceMerge.rs:943`）
- PreferenceMerge 的 `referenceKey` — 路径加分隔符加身份的命名空间键（`core/crates/persistence/store/src/PreferenceMerge.rs:960`）

## 调用链

1. 本地写操作：`appendLocalOperation` 分配序列号并把操作追加到当前 Journal，`opId` 是 `originDeviceId` 与序列号以冒号连接（`core/crates/persistence/store/src/SyncOperationStore.rs:2511``core/crates/persistence/store/src/SyncOperationStore.rs:2549`）。
2. 时钟推进：`observeOperations` 只在操作序列大于已知序列时推进本地时钟并写回 `clocks.json`（`core/crates/persistence/store/src/SyncOperationStore.rs:1520``core/crates/persistence/store/src/SyncOperationStore.rs:1520``core/crates/persistence/store/src/SyncOperationStore.rs:1753`）。
3. 导出裁剪：`operationsSinceWithInventory` 在 `domains` 为空或包含 `preferences` 时先发布偏好 outbox 再读日志（`core/crates/persistence/store/src/SyncOperationStore.rs:1061`）。
4. 导出裁剪：导出时跳过序列号不大于导出下限的记录（`core/crates/persistence/store/src/SyncOperationStore.rs:2859`）。
5. 导出裁剪：非 `preferences` 域的 `EntityState` 操作每实体只导出最新一条胜者，delivery 模式下 `binding` 域例外、完整历史一并导出（`core/crates/persistence/store/src/SyncOperationStore.rs:2868`）。
6. 大操作传输：操作大小超过 32 KiB 时 `payload` 换成只含 `transactionBlob` 引用的小信封，chat block manifest 操作除外（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:851` `core/crates/persistence/store/src/RuntimeFileSyncStore.rs:836`）。
7. 接收落库：`receiveOperations` 把接收到的非 SQL-owned 操作以 pending 状态存入当前 Journal，SQL-owned 操作随待处理集返回（`core/crates/persistence/store/src/SyncOperationStore.rs:2642`）（`core/crates/persistence/store/src/SyncOperationStore.rs:2642`）。
8. 实体版本记录：`recordAppliedOperations` 把已应用的操作批量写入 Journal 的 `entity_versions` 表（`core/crates/persistence/store/src/SyncOperationStore.rs:1500``core/crates/persistence/store/src/transaction/Journal.rs:156`）。
9. 文件快照：`recordSnapshot` 的 content 为 Some 时由传入内容算引用，为 None 时按 1 MiB 分块从存储读回边读边算 SHA-256，再以本地设备号追加本地操作，`initial` 时设备号加 `:initial` 后缀（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:374`）（`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:394`）。
10. 工作区扫描：`scan` 只遍历托管根，不查挂载的 VFS 目录（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`）。
11. 工作区落库：`finishPending` 先写已验证的字节，再提交清单（`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1601`）。
12. 提交后通知：SyncAppliedChanges 的 `publish` 在变更为空时直接返回，且只在数据与同步时钟提交后、在 `store` 锁之外调用（`core/crates/persistence/store/src/SyncAppliedChanges.rs:47`）。

## 来源

- `core/crates/persistence/store/src/SyncOperationStore.rs`
- `core/crates/persistence/store/src/SyncBlobIo.rs`
- `core/crates/persistence/store/src/SyncAppliedChanges.rs`
- `core/crates/persistence/store/src/MergeRules.rs`
- `core/crates/persistence/store/src/PreferenceMerge.rs`
- `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs`
- `core/crates/persistence/store/src/RuntimeFileSyncStore.rs`
- `core/crates/persistence/store/src/FileSyncPolicy.rs`
- `core/crates/persistence/store/src/transaction/Journal.rs`
- `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs`
