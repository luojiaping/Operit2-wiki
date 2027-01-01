---
title: 工作区文件同步与 .operit/sync.json
module: sync
platforms: [all]
sources: [11]
date: 2026-11-11
---

## 概述

- 同一 Space 内，应用管理的工作区、无工作区时的对话产出目录与兼容旧版的附件目录先交换文件状态元数据，启用文件同步后按各自的 `.operit/sync.json` 自动双向更新，实际落盘后的副本可离线使用。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:505` `core/crates/persistence/store/src/FileSyncPolicy.rs:11`
- 只有配对、尚未加入同一 Space 时不共享文件。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:592`
- 同步复用 `runtime_file` 域、SHA-256 Blob、原有向量时钟、成员校验与传输，不增加第二套同步协议。`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:17`
- 同步复制文件字节，不是 Git 或文本协同编辑。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1652`
- 同时修改同一文件时按现有同步操作的确定性顺序（时间、设备 ID、序号）决定最终版本，不做逐行合并。`core/crates/persistence/store/src/SyncOperationStore.rs:355`
- VFS 的 `/virtual` 入口挂到平台文件系统及授权资源后端，挂载与访问边界见 [[sync-vfs|VFS 挂载与文件访问边界]]。`core/crates/foundation/vfs/src/MountRegistry.rs:38`

## AI 速览

- `WorkspaceFileSyncStore` — 受管工作区文件的扫描、发布与接收。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:275`
- `FileSyncPolicy` — 一份 `.operit/sync.json` 策略，含 `version`、`ignoreFiles`、`exclude`、`maxFileBytes` 与 `maxTotalBytes` 五个字段。`core/crates/persistence/store/src/FileSyncPolicy.rs:20` `core/crates/persistence/store/src/FileSyncPolicy.rs:11`
- `FileReference` — 超限原件的定位文件，含 `nodeId`、`path`、`fileName`、`fileSize` 与可选的 `modifiedAt`。`core/crates/persistence/store/src/FileSyncPolicy.rs:259`
- `MANAGED_FILE_ROOTS` — 三个受管存储根与其 VFS 入口的配对：`workspaces`、产出目录与旧附件目录。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:108`
- `POLICY_PATH` — 策略文件相对路径 `.operit/sync.json`。`core/crates/persistence/store/src/FileSyncPolicy.rs:11`
- 主入口函数：WorkspaceInventory 的 `scan`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`
- 主入口函数：WorkspaceInventory 的 `trackPaths`，在写入前登记重扫意图，不直接扫描。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:682`
- 数据流向一句话：受管目录文件经扫描比对修改时间与大小，变化生成 `upsert` 或 `delete`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1024` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1433`
- 数据流向一句话：接收端按本地订阅与策略接受或推迟入站文件，推迟的文件进入 `deferred`，已订阅目录中符合策略的才重新变得可传输。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1493`

## 核心机制

- 工作区 VFS 入口 `/operitapp/workspaces/<目录>` 对应存储位置 `workspaces/<目录>`。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:109`
- 产出目录 VFS 入口 `/operitapp/outputs/<父对话创建时间>` 对应存储位置 `runtime/data/chat_outputs/<父对话创建时间>`。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:110`
- 旧附件 VFS 入口 `/operitapp/data/data/chat_attachments/<chatId>` 对应存储位置 `runtime/data/chat_attachments/<chatId>`。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:111`
- `MANAGED_FILE_ROOTS` 由 `workspaces`、`RUNTIME_CHAT_OUTPUTS_DIR_PATH` 与 `LEGACY_CHAT_ATTACHMENTS_DIR_PATH` 三个受管存储根与其 VFS 入口配对组成。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:108`
- WorkspaceFileSyncStore 的 `manages` 在路径以受管根加斜杠开头时返回真。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:467`
- WorkspaceFileSyncStore 的 `affectedBy` 覆盖受管路径与其祖先路径。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:473`
- WorkspaceFileSyncStore 的 `owns` 在操作域为 `RUNTIME_FILE_SYNC_DOMAIN` 且 `manages` 覆盖 `entityId` 时判定归属。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:461`
- 策略经 `WorkspacePolicyBatch` 每批每受管目录只经 FileSyncPolicy 的 `loadForScan` 加载一次（含无效策略缓存）。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:210` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:222`
- `managedDirectory` 取受管根下第一段作为拥有该文件的受管目录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1727`
- `MANAGED_FILE_ROOTS` 把 `VFS_WORKSPACE_ROOT` 与 `WORKSPACE_DIR_PATH` 配对。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:109`
- `MANAGED_FILE_ROOTS` 把 `VFS_OUTPUT_ROOT` 与 `RUNTIME_CHAT_OUTPUTS_DIR_PATH` 配对。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:110`
- `MANAGED_FILE_ROOTS` 把 `/operitapp/data/data/chat_attachments` 与 `LEGACY_CHAT_ATTACHMENTS_DIR_PATH` 配对。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:111`
- `validatePath` 要求路径属于受管路径且所有权为 `Space`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1742`
- `validateFilePath` 要求受管文件属于某个受管目录，不接受目录本身作为文件路径。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1748`
- FileSyncPolicy 的默认 `version` 为 1。`core/crates/persistence/store/src/FileSyncPolicy.rs:27`
- FileSyncPolicy 的默认 `ignoreFiles` 为 [`.gitignore`]。`core/crates/persistence/store/src/FileSyncPolicy.rs:28`
- FileSyncPolicy 的默认 `exclude` 含 `.git/`、`node_modules/`、`target/` 与 `build/`。`core/crates/persistence/store/src/FileSyncPolicy.rs:30`
- FileSyncPolicy 的默认 `exclude` 含 `dist/`、`.dart_tool/`、`.gradle/` 与 `__pycache__/`。`core/crates/persistence/store/src/FileSyncPolicy.rs:34`
- FileSyncPolicy 的默认 `maxFileBytes` 为 `DEFAULT_AUTO_SYNC_FILE_BYTES`。`core/crates/persistence/store/src/FileSyncPolicy.rs:42`
- FileSyncPolicy 的默认 `maxTotalBytes` 为 `DEFAULT_AUTO_SYNC_TOTAL_BYTES`。`core/crates/persistence/store/src/FileSyncPolicy.rs:43`
- 默认策略的 `maxFileBytes` 为 16777216，`maxTotalBytes` 为 268435456。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:378` `core/crates/persistence/store/src/FileSyncPolicy.rs:42`
- 默认单文件 16 MiB，每个受管理目录自动同步总量 256 MiB。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:378`
- `maxFileBytes` 与 `maxTotalBytes` 只控制自动复制，不限制本地原件大小，也不是设备总磁盘配额。`core/crates/persistence/store/src/FileSyncPolicy.rs:42`
- `.operit/sync.json` 本身始终参与同步。`core/crates/persistence/store/src/FileSyncPolicy.rs:143` `core/crates/persistence/store/src/FileSyncPolicy.rs:11`
- FileSyncPolicy 的 `ensure` 只在策略文件不存在时写入默认策略，已有配置保留。`core/crates/persistence/store/src/FileSyncPolicy.rs:90`
- 策略文件缺失时 `loadForScan` 返回默认策略。`core/crates/persistence/store/src/FileSyncPolicy.rs:57`
- 策略 `version` 不为 1 时 loadForScan 报错 `Unsupported sync policy version`。`core/crates/persistence/store/src/FileSyncPolicy.rs:68`
- `MAX_POLICY_BYTES` 为 256 * 1024，限制策略文件与忽略文件的读取长度。`core/crates/persistence/store/src/FileSyncPolicy.rs:13`
- 读取超出限额时 readLimitedForScan 报错 `exceeds the allowed`。`core/crates/persistence/store/src/FileSyncPolicy.rs:194`
- `validateRelative` 拒绝空串、斜杠开头、含反斜杠、冒号或 NUL，以及含空段、`.` 段或 `..` 段的 ignoreFiles 条目。`core/crates/persistence/store/src/FileSyncPolicy.rs:205`
- `rulesForScan` 把 `exclude` 的每条规则加入 `GitignoreBuilder`。`core/crates/persistence/store/src/FileSyncPolicy.rs:116`
- rulesForScan 再读取 `ignoreFiles` 指定的忽略文件并追加规则。`core/crates/persistence/store/src/FileSyncPolicy.rs:125`
- `includesForScan` 对控制路径直接返回真，即控制路径始终计入同步。`core/crates/persistence/store/src/FileSyncPolicy.rs:148`
- `ignoreFiles` 含 `.gitignore` 时，includesForScan 沿路径的各级父目录读取 `.gitignore` 并追加规则。`core/crates/persistence/store/src/FileSyncPolicy.rs:154`
- `ignored` 按规则顺序求值，后出现的白名单反选推翻前面的忽略。`core/crates/persistence/store/src/FileSyncPolicy.rs:239`
- `isControl` 判定路径等于受管目录下的 .operit/sync.json 或 `.operit` 目录本身。`core/crates/persistence/store/src/FileSyncPolicy.rs:248`
- discoverBatch 中控制路径与定位文件不计入单文件限额与总量预算，直接进入待同步清单。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:930`
- prepareScan 在扫描开始时从文件清单、定位文件清单与推迟清单中剔除非便携路径。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:804` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:793`
- 被排除的目录在遍历前剪枝，不复制内容，也不逐文件生成定位索引。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1219`
- 整体排除 .operit/ 也不能排除 .operit 目录本身与 .operit/sync.json；二者是控制路径。`core/crates/persistence/store/src/FileSyncPolicy.rs:248`
- 外部挂载目录 /virtual/... 与 /data/... 不会被扫描。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:587`
- WorkspaceInventory 的 `scan` 只扫描受管根，不查挂载的 VFS 目录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`
- 软链接、链接目录、失效链接与 Windows junction/reparse point 在任何目录列表中都跳过、不跟随目标；非普通文件在受管工作区跳过。`hosts/common/operit-host-native-storage/src/lib.rs:823`
- 接收端也不通过已有链接读写文件。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1685`
- 所有平台共用文件名兼容规则：任一目录名或文件名含禁用字符、设备保留名、末尾空格/句点或超过 255 UTF-8 字节时，整个路径直接排除，不上传、下载或落盘；旧同步记录和待写入状态也忽略，不改名、不迁移引用、不生成删除通知。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:802`
- 目标路径上某组件已存在但不在目录列表中时，接收端报错 `Workspace synchronization will not follow a link`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1697`
- checkDestination 在目标路径出现文件与目录类型冲突时报错 `Workspace file/directory conflict`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1694`
- 排除文件继续保留在原设备，已有副本不会因为策略收紧而自动删除。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1059`
- 新增忽略规则、文件变大或超过总量预算只会停止自动复制，不会作为删除广播，也不清理其他设备已有副本。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:955`
- 取消忽略或放宽限额后，保留的远端最新状态可重新应用。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1492`
- 无效 JSON、超大的规则文件或非法规则只使该目录树本次扫描被跳过并保留先前清单，不发布一批错误删除。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1151`
- 超限原件保留在本机，分享 `<原文件名>.operit-ref.json` 定位文件。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:949`
- FileReference 的 `format` 为 `operit_file_reference`，`version` 为 1。`core/crates/persistence/store/src/FileSyncPolicy.rs:276`
- FileReference 的 `validate` 要求 `path` 以 `/app/`、`/operitapp/`、`/mnt/`、`/virtual/` 之一开头。`core/crates/persistence/store/src/FileSyncPolicy.rs:290`
- `wantsBlob` 在申请 Blob 之前检查本地订阅与策略，避免先下载大文件再排除。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1486`
- `wantsBlob` 对非便携路径直接返回假，不申请 Blob。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1486`
- 被策略推迟的文件进入 `deferred`，`deferredBlobs` 只为已订阅目录返回符合本地策略的待传输文件。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1493`
- `acceptsPolicyForScan` 对待接收文件用本地策略的 `maxFileBytes` 核对单文件上限。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1555` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1561`
- acceptsPolicyForScan 按同目录已用总量（扣除本路径旧大小）加待接收文件大小后与 `maxTotalBytes` 比较。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1570`
- `acceptsPolicyForScan` 对非便携路径直接返回假，不核对本地策略限额。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1555`
- materializeOperations 对非便携操作记为未应用，不校验路径、不落盘。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1252`
- captureReference 在定位文件路径已被占用且内容与新定位不符时报错 `Reference path is occupied`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1183`
- `removeLocalReference` 只删除本节点自己生成的定位文件。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1193`
- 文件只按修改时间和大小判同，没有创建时间或定期内容哈希检查。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:33`
- 未变化的文件不读内容，文件有变化时只读取一次。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:996`
- 文件快照携带源文件修改时间（Unix 微秒），接收端写入字节后恢复该时间。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1652`
- `writePending` 写入字节后按快照的 `modifiedAt` 调用 `setModifiedAt` 恢复修改时间。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1649` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1654`
- 文件内容改变生成 `upsert`，消失生成 `delete`，重命名表示旧路径删除、新路径写入。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1024` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1433`
- 删除优先于新增，以支持文件与目录之间切换。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1024`
- 扫描时先为被替换路径记 `tombstone` 再发布 `upsert`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1025`
- 收到文件后更新清单，不把远端内容当成新本地修改再次广播。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1232`
- 接收前先持久化待应用内容，异常退出后重放待应用写入。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1312`
- 扫描失败不发布缺失文件删除。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:399`
- 受管根不可用且清单中仍有该根下文件时，prepareScan 报错拒绝批量删除。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:827`
- `scanRead` 经 `FileScan::read` 对 NotFound 与 PermissionDenied 跳过该路径并保留先前清单。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1165`
- 首次加入 Space 后重新登记设备已有的本体文件，避免旧操作日志不再导出而使本地文件无法分享。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:656`
- `trackPaths` 在写入前登记重扫意图，不直接扫描；应用写入由定时扫描发现。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:682`
- 定时扫描按需选择受管目录分批扫描（打开/脏根优先，空闲已订阅与未订阅根轮转），2 秒起、空闲退避上限 5 秒，发现变更回到 2 秒；应用写入、终端与外部编辑器的修改由定时扫描统一发现。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:419`
- 关闭 Core 后不后台运行，重新启动时补扫。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:302`
- 停止 Space 同步服务时停止定时扫描。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:368`
- 本地清单保存在 runtime/sync/`workspace_inventory.json`，记录已观察到的文件修改时间和大小，不同步给其他设备。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:736`
- 目录随文件创建。`hosts/common/operit-host-native-storage/src/lib.rs:516`
- 删除后清理空的子目录，保留工作区根目录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1668`
- 独立空目录、文件权限和执行位不作为同步对象。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1208`
- 同一文件的一组待处理状态只落盘最终胜者。`core/crates/runtime/application/src/core/application/SyncConsistency.rs:188`
- 每个接收批次只按涉及的受管目录扫一次，应用整批操作后才推进同步时钟。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1280`
- 产出目录绑定保存在 `runtime/data/chat_output_bindings/<chatId>.json`，随 Space 同步。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:647`
- 产出目录名采用首次父对话创建时间格式化为 `%Y-%m-%d_%H-%M-%S-%3f`（YYYY-MM-DD_HH-mm-ss-SSS），绑定保存后不按当天重算。`core/crates/persistence/store/src/ChatOutputStore.rs:84`
- 子孙对话和消息分支继承已保存的产出目录绑定。`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:646`
- 提升子对话、删除父对话、切换工作区不会改变已有产出目录。`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:1067`
- 创建时间相同允许共用同一产出目录。`core/crates/persistence/store/src/ChatOutputStore.rs:84`
- 产出区域不会被当作用户绑定的工作区。`core/crates/persistence/store/src/repository/ChatHistoryManager.rs:662`
- 聊天文件变更快照保存在对应工作区的 `.operit/backups/<聊天作用域>/`，`state.json` 记录最近编辑轮次的文件变更，`objects` 保存按内容哈希寻址的文件字节。`core/crates/runtime/application/src/ui/features/chat/webview/workspace/WorkspaceBackupManager.rs:19`
- 每个聊天只保留最近一次涉及文件修改的轮次。`core/crates/runtime/application/src/ui/features/chat/webview/workspace/WorkspaceBackupManager.rs:56`
- `.operit` 被快照捕获规则排除，避免备份把自身再次备份。`core/crates/runtime/application/src/ui/features/chat/webview/workspace/process/GitIgnoreFilter.rs:3`
- 工作区本体中的备份文件按普通文件同步规则处理，外部挂载内的备份仍遵循外部挂载不参与同步的边界。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:587`

## 关键符号

- `WorkspaceFileSyncStore` — 受管工作区文件的扫描、发布与接收。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:275`
- `MANAGED_FILE_ROOTS` — 三个受管存储根与其 VFS 入口的配对：`workspaces`、产出目录与旧附件目录。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:108`
- WorkspaceFileSyncStore 的 `manages` — 判断路径是否属于受管根。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:467`
- WorkspaceFileSyncStore 的 `affectedBy` — 覆盖受管路径与其祖先路径。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:473`
- WorkspaceFileSyncStore 的 `owns` — 操作域为 `RUNTIME_FILE_SYNC_DOMAIN` 且 `manages` 覆盖 `entityId` 时判定归属。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:461`
- WorkspaceInventory 的 `scan` — 只扫描受管根，不查挂载的 VFS 目录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`
- WorkspaceInventory 的 `scan` — 执行一次完整扫描并返回变化数（内部经 prepareScan/discoverBatch/commitScan 分批推进）。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588`
- WorkspaceFileSyncStore 的 `collectDirectory` — 逐目录收集文件并把子目录排队遍历。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1208`
- WorkspaceInventory 的 `trackPaths` — 在写入前登记重扫意图，不直接扫描；应用写入由定时扫描发现。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:682`
- WorkspaceInventory 的 `applyOperation` — 落盘操作并追加操作记录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1234`
- WorkspaceInventory 的 `materializeOperations` — 按批应用操作。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1252`
- WorkspaceFileSyncStore 的 `applyUnlocked` — 按 `upsert` 或 `delete` 落盘待应用状态。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1394` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1433`
- WorkspaceFileSyncStore 的 `wantsBlob` — 在申请 Blob 之前检查本地订阅与策略。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1486`
- WorkspaceFileSyncStore 的 `deferredBlobs` — 只为已订阅目录返回符合本地策略的待传输文件。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1493`
- WorkspaceFileSyncStore 的 `acceptsForScan` — 未订阅目录直接拒绝，已订阅时核对单文件上限与总量上限。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1547`
- WorkspaceFileSyncStore 的 `finishPending` — 完成待应用写入并提交清单。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1612`
- WorkspaceFileSyncStore 的 `writePending` — 写入字节后按快照的 `modifiedAt` 恢复修改时间。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1649` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1654`
- WorkspaceFileSyncStore 的 `removeEmptyParents` — 删除后清理空的父目录，保留工作区根目录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1668`
- WorkspaceFileSyncStore 的 `checkDestination` — 在目标路径出现文件与目录类型冲突时报错。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1685`
- WorkspaceFileSyncStore 的 `captureReference` — 在定位文件路径被占用且内容不符时报错。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1175`
- WorkspaceFileSyncStore 的 `removeLocalReference` — 只删除本节点自己生成的定位文件。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1193`
- `managedDirectory` — 取受管根下第一段作为拥有该文件的受管目录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1727`
- `managedVfsPath` — 把受管存储路径映射为 VFS 路径。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1736`
- `validatePath` — 要求路径属于受管路径且所有权为 `Space`。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1742`
- `validateFilePath` — 要求受管文件属于某个受管目录，不接受目录本身作为文件路径。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1748`
- `isPortableFileName` — 判定单个文件名是否便携：非空、不超 255 字节、不以空格或句点结尾、不含禁用字符且词干不是设备保留名。`core/crates/foundation/util/src/FileUtils.rs:7`
- `isPortableFilePath` — 要求路径每一段都通过 `isPortableFileName` 检查。`core/crates/foundation/util/src/FileUtils.rs:12`
- `FileSyncPolicy` — 一份 `.operit/sync.json` 策略，含 `version`、`ignoreFiles`、`exclude`、`maxFileBytes` 与 `maxTotalBytes` 五个字段。`core/crates/persistence/store/src/FileSyncPolicy.rs:20` `core/crates/persistence/store/src/FileSyncPolicy.rs:11`
- FileSyncPolicy 的 `ensure` — 只在策略文件不存在时写入默认策略。`core/crates/persistence/store/src/FileSyncPolicy.rs:90`
- FileSyncPolicy 的 `loadForScan` — 策略文件缺失时返回默认策略。`core/crates/persistence/store/src/FileSyncPolicy.rs:57`
- FileSyncPolicy 的 loadForScan — 策略 `version` 不为 1 时报错。`core/crates/persistence/store/src/FileSyncPolicy.rs:68`
- FileSyncPolicy 的 `rulesForScan` — 把 `exclude` 的每条规则加入 `GitignoreBuilder`。`core/crates/persistence/store/src/FileSyncPolicy.rs:116`
- FileSyncPolicy 的 rulesForScan — 再读取 `ignoreFiles` 指定的忽略文件并追加规则。`core/crates/persistence/store/src/FileSyncPolicy.rs:125`
- FileSyncPolicy 的 `includesForScan` — 对控制路径直接返回真，即控制路径始终计入同步。`core/crates/persistence/store/src/FileSyncPolicy.rs:148`
- FileSyncPolicy 的 includesForScan — 含 `.gitignore` 时沿路径的各级父目录读取 `.gitignore` 并追加规则。`core/crates/persistence/store/src/FileSyncPolicy.rs:154`
- `POLICY_PATH` — 策略文件相对路径 `.operit/sync.json`。`core/crates/persistence/store/src/FileSyncPolicy.rs:11`
- `REFERENCE_SUFFIX` — 定位文件后缀 `.operit-ref.json`。`core/crates/persistence/store/src/FileSyncPolicy.rs:12`
- `MAX_POLICY_BYTES` — 策略文件与忽略文件的读取上限 256 * 1024。`core/crates/persistence/store/src/FileSyncPolicy.rs:13`
- `ignored` — 按规则顺序求值，后出现的白名单反选推翻前面的忽略。`core/crates/persistence/store/src/FileSyncPolicy.rs:239`
- `isControl` — 判定路径等于受管目录下的 .operit/sync.json 或 `.operit` 目录本身。`core/crates/persistence/store/src/FileSyncPolicy.rs:248`
- `validateRelative` — 拒绝非法 ignoreFiles 条目。`core/crates/persistence/store/src/FileSyncPolicy.rs:205`
- readLimitedForScan — 读取超出限额时报错 `exceeds the allowed`。`core/crates/persistence/store/src/FileSyncPolicy.rs:194`
- `FileReference` — 超限原件的定位文件，含 `nodeId`、`path`、`fileName`、`fileSize` 与可选的 `modifiedAt`。`core/crates/persistence/store/src/FileSyncPolicy.rs:259`
- FileReference 的 `validate` — 要求 `path` 以 `/app/`、`/operitapp/`、`/mnt/`、`/virtual/` 之一开头。`core/crates/persistence/store/src/FileSyncPolicy.rs:290`

## 调用链

1. 应用内写入：WorkspaceInventory 的 `trackPaths` 在写入前登记重扫意图，不直接扫描；应用写入由定时扫描发现。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:682`
2. 定时扫描：Core 定时扫描按需选择受管目录分批扫描，统一发现应用写入、终端和外部编辑器的修改，2 秒起、空闲退避上限 5 秒，发现变更回到 2 秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:419`
3. 扫描执行：WorkspaceInventory 的 `scan` 执行一次完整扫描并返回变化数，`prepareScan` 开始时先剔除非便携路径的清单记录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:588` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:804` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:793`
4. 策略加载：策略经 `WorkspacePolicyBatch` 每批每受管目录只经 FileSyncPolicy 的 `loadForScan` 加载一次（含无效策略缓存）。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:210` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:222`
5. 收集文件：WorkspaceFileSyncStore 的 `collectDirectory` 逐目录收集文件并把子目录排队遍历。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1208`
6. 预算判定：控制路径与定位文件直接进入待同步清单，其余文件按单文件限额与总量预算分流。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:930`
7. 发布变化：文件内容改变生成 `upsert`，消失生成 `delete`，重命名表示旧路径删除、新路径写入。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1024` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1433`
8. 接收检查：`wantsBlob` 在申请 Blob 之前检查本地订阅与策略，避免先下载大文件再排除。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1486`
9. 接收落盘：WorkspaceInventory 的 `applyOperation` 落盘操作并追加操作记录。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1234`
10. 写入恢复：`writePending` 写入字节后按快照的 `modifiedAt` 调用 `setModifiedAt` 恢复修改时间。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1649` `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1654`
11. 清单提交：`finishPending` 完成待应用写入并提交清单。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:1612`
12. 首次加入：首次加入 Space 后重新登记设备已有的本体文件，避免旧操作日志不再导出而使本地文件无法分享。`core/crates/persistence/store/src/WorkspaceFileSyncStore.rs:656`

## 来源

- `core/crates/persistence/store/src/WorkspaceFileSyncStore.rs`（1752 行）
- `core/crates/persistence/store/src/FileSyncPolicy.rs`（305 行）
- `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs`（806 行）
- `core/crates/foundation/util/src/FileUtils.rs`（233 行）
- `core/crates/persistence/store/src/ChatOutputStore.rs`（170 行）
- `core/crates/persistence/store/src/repository/ChatHistoryManager.rs`（2294 行）
- `core/crates/runtime/application/src/ui/features/chat/webview/workspace/WorkspaceBackupManager.rs`（1463 行）
- `core/crates/foundation/vfs/src/MountRegistry.rs`（330 行）
- `hosts/common/operit-host-native-storage/src/lib.rs`（2018 行）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（2519 行）
- `core/crates/persistence/store/src/SyncOperationStore.rs`（2949 行）
