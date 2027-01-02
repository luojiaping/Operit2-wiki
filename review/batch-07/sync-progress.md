---
title: 大同步进度与联调记录
module: sync
platforms: [all]
sources: [3]
date: 2026-11-11
---

## 概述

- 首次加入、离线后积累的大批增量、路由切换和失败恢复走同一条同步链路，唤醒原因合并进同一 worker（`scheduleSynchronization`）；服务未启动时该调度直接返回 Ok、不记录唤醒原因；展示条件不依赖是否首次加入。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1836`
- 加入完成只唤醒后台调度（`scheduleSynchronization`），不等待业务数据全部同步后才向界面返回。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1572`
- 接收成功不等于业务应用成功；receipt 中的 `pending`、`errors` 和缺失文件留给后续轮次。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1148`
- 一个 `CoreNode` 共享一个同步服务状态；后台同步、加入后的唤醒及路由切换前的同步使用相同 gate，同一对端串行执行。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:243`
- 同步进度用 `SpaceSyncProgress` 记录本地执行进度，与成员关系和同步 receipt 独立。`core/crates/node/runtime/src/SpaceSyncProgress.rs:32`
- 同步进度流 `spaceSyncProgressFlow` 独立于拓扑流，避免进度更新触发拓扑和权限重新加载。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:410`
- 业务同步要求两端都是获授权的存储提供者（`storageReplicationAllowed`），完整同步机制见 [[sync-overview|同步总览：Space 持久化同步]]。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:937`
- 加入刷新校验审批结果并导入成员、身份和拓扑，发布 `Joined` 状态；配对与加入的完整机制见 [[sync-discovery-join|局域网发现、配对与加入 Space]]。`core/crates/node/runtime/src/peer/space_join.rs:1350`

## AI 速览

- `SpaceSyncProgress` — 一次同步任务的本地执行进度，与成员关系和同步 receipt 独立。`core/crates/node/runtime/src/SpaceSyncProgress.rs:32`
- `SpaceSyncStatus` — `Syncing` / `Waiting` / `Completed`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:8`
- `SpaceSyncStage` — 十二个阶段：检查、收据、库存、文件清单、聊天历史、准备基线、基线文件、安装、记录、文件、校验、偏好。`core/crates/node/runtime/src/SpaceSyncProgress.rs:15`
- `SyncProgressTracker` — 会话表与可见性门禁。`core/crates/node/runtime/src/SpaceSyncProgress.rs:104`
- `SyncProgressSession` — 一次会话的进度、可见标志与待处理/错误账本。`core/crates/node/runtime/src/SpaceSyncProgress.rs:89`
- `LARGE_SYNC_DELAY_MS` / `LARGE_SYNC_RECORDS` / `LARGE_SYNC_BYTES` — 3 秒 / 256 条 / 1 MiB 门槛。`core/crates/node/runtime/src/SpaceSyncProgress.rs:75`
- `RuntimeActivityOverlay` — 根部包加载浮层；大同步状态由 DeviceSpaceState 订阅。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:16`
- 主入口函数：`begin`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:198`
- 数据流向一句话：同步执行直接产生进度状态，经可见性门禁后由 `flow` 向界面发布，隐藏会话不越过代理。`core/crates/node/runtime/src/SpaceSyncProgress.rs:124`

## 核心机制

### 同一条链路：首次加入与离线增量

- 此链路同时覆盖首次加入、离线后积累的大批增量、路由切换和失败恢复，唤醒原因合并进同一 worker（`scheduleSynchronization`）；服务未启动时该调度直接返回 Ok、不记录唤醒原因；展示条件不依赖是否首次加入。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1836`
- 离线成员继续通过可达性检查跳过，传输失败遵循指数退避（`peerFullSyncBackoffMs`，2 秒起、上限 60 秒）；校正失败不直接重试，待输入变化或手动同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:150`
- 一个 `CoreNode` 共享一个同步服务状态；后台同步、加入后的唤醒及路由切换前的同步使用相同 gate，同一对端串行执行。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:243`
- 加入完成只唤醒后台调度（`scheduleSynchronization`），不等待业务数据全部同步后才向界面返回。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1572`
- 修复前，Full Core 的 afterJoined 直接等待 `synchronizeReachablePeer`，失败只写日志；现在只调度后台同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:654`
- 常驻同步服务由持久化变更、连接变化和工作区文件扫描唤醒；扫描活跃间隔 `WORKSPACE_SCAN_ACTIVE_INTERVAL_MS` 为 2 秒，空闲退避至 5 秒。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:49`
- 常驻服务 `synchronizeOnce` 先交换空间投影，再通过 change gate 对可达成员执行权限交换、设备偏好交换、版本检查和业务同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:534`
- 业务同步要求两端都是获授权的存储提供者（`storageReplicationAllowed`）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:937`
- `synchronizeDomains` 比较两端 receipt，合并双向差异，按操作数和传输字节分页；先补齐引用文件，再向两端提交操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1198`
- 文件 blob 按 `SYNC_BLOB_CHUNK_BYTES` 分块（当前 1 MiB），接收端每对端最多 8 路并发下载；传输后再次检查两端是否落盘。`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:83`
- 每轮分页上限 `MAX_SYNC_PAGES_PER_PASS` 当前 64 页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:41`
- UI 的 `deviceSpaceSnapshotFlow` 只有成员和拓扑，没有同步执行信息。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:473`
- 修复前，独立创建的 facade 会创建独立的同步状态，首次同步与常驻同步没有共用 gate；现在同一节点复用共享状态。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:243`
- 同步状态为 `Syncing` / `Waiting` / `Completed`，阶段共十二个（检查、收据、库存、文件清单、聊天历史、准备基线、基线文件、安装、记录、文件、校验、偏好）。`core/crates/node/runtime/src/SpaceSyncProgress.rs:8`
- 同步进度流 `spaceSyncProgressFlow` 独立于拓扑流，避免进度更新触发拓扑和权限重新加载。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:410`
- 隐藏任务只保留本地计数；等待同步结果的同时竞争一个揭示延时（`revealDelayMs`），快任务完成即取消延时。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:764`
- 一次任务跨多个分页轮次及失败重试；到达页数上限、重复页、业务 pending 或错误均不能标记完成，仍有 `pendingRecords` 则置为等待。`core/crates/node/runtime/src/SpaceSyncProgress.rs:481`

### 进度何时向界面发布

- 已建立基线时，服务仅在任务持续 3 秒（`LARGE_SYNC_DELAY_MS`）且达到 256 条交换记录、总量 256 条、1 MiB 实际传输量或当前文件大小后发布可见进度；新连接尚无已验证基线时立即可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:75`
- 可见进度门槛常量为 `LARGE_SYNC_DELAY_MS` 3000 毫秒、`LARGE_SYNC_RECORDS` 256 条、`LARGE_SYNC_BYTES` 1024×1024 字节。`core/crates/node/runtime/src/SpaceSyncProgress.rs:75`
- `hasSubstantialWork` 在 `exchangedRecords` 达到 256 条、`totalRecords` 达到 256 条、`transferredBytes` 达到 1 MiB 或 `fileSize` 达到 1 MiB 时返回真。`core/crates/node/runtime/src/SpaceSyncProgress.rs:80`
- 仅在会话已有实质工作量（`hasSubstantialWork`）时把会话置为可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:296`
- `reveal` 仅在会话已有实质工作量时把会话置为可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:290`
- 进度更新后，会话在已有实质工作量（`hasSubstantialWork`）且已满 3 秒、或出现 `error` 时变为可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:315`
- `revealDelayMs` 返回某对端隐藏会话的剩余揭示延迟毫秒数。`core/crates/node/runtime/src/SpaceSyncProgress.rs:275`
- 剩余延迟等于 `LARGE_SYNC_DELAY_MS` 减去自 `startedAt` 经过的时间，夹在 0 到 3000 之间。`core/crates/node/runtime/src/SpaceSyncProgress.rs:285`
- `flow` 只返回 `visible` 为真的会话进度，隐藏会话不越过代理、不重建界面。`core/crates/node/runtime/src/SpaceSyncProgress.rs:124`
- `peer` 只返回已可见的会话进度，不把隐藏会话或已完成旧会话暴露给调用方。`core/crates/node/runtime/src/SpaceSyncProgress.rs:118`
- 已建立基线的小同步开始、批次和完成均不产生界面事件（`flow` 只发布可见会话），也不额外统计全部待同步数据。`core/crates/node/runtime/src/SpaceSyncProgress.rs:124`
- 进度显示后跨轮次保留，完成后保留约 3 秒；界面由 DeviceSpaceState 订阅 `spaceSyncProgressFlow`，页面 attach/detach 管理订阅。`apps/flutter/app/lib/ui/common/device/DeviceSpaceState.dart:148`
- 权限撤销、成员退出或空间切换时，`retain` 清除不再属于当前空间与成员的进度。`core/crates/node/runtime/src/SpaceSyncProgress.rs:164`
- 结束时，在 `pending` 为真、有 `error` 或 `pendingRecords` 大于 0 时状态置为 `Waiting`，否则置为 `Completed`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:481`
- 结束时状态为 `Completed` 的会话清除 `error`，并把 `totalRecords` 置为 `completedRecords`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:491`
- 快速成功的不可见已完成会话在结束后从会话列表中移除，不产生可观察的生命周期；结束时若仍 pending 但无待处理记录、无错误且无实质工作量，会话先置回不可见，移动的边界本身不让短暂的初始检查在轮次之间留可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:501`
- 测试：连续 20 次小同步只收到 1 次初始空快照事件，`flow` 为空。`core/crates/node/runtime/src/SpaceSyncProgress.rs:595`
- 测试：慢小同步在延迟届满后调用 `reveal` 仍不产生可见进度，`flow` 为空。`core/crates/node/runtime/src/SpaceSyncProgress.rs:610`
- 测试：大库存同步在延迟届满前不揭示，延迟届满后 `reveal` 才让进度可见，`flow` 长度为 1。`core/crates/node/runtime/src/SpaceSyncProgress.rs:628`
- 测试：延迟届满后，记录数、当前文件大小或累计传输量任一跨过门槛，`flow` 长度变为 1。`core/crates/node/runtime/src/SpaceSyncProgress.rs:661`
- 测试：待处理轮次与重试共用同一会话，`startedAt` 不变，`exchangedRecords` 跨轮次累加到 522。`core/crates/node/runtime/src/SpaceSyncProgress.rs:679`

### 接收成功为什么不等于业务应用成功

- 接收成功不等于业务应用成功；receipt 中的 `pending`、`errors` 和缺失文件留给后续轮次。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1148`
- `synchronizeDomains` 比较两端 receipt，合并双向差异，按操作数和传输字节分页；先补齐引用文件，再向两端提交操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1198`
- 一次任务跨多个分页轮次及失败重试；到达页数上限、重复页、业务 pending 或错误均不能标记完成，仍有 `pendingRecords` 则置为等待。`core/crates/node/runtime/src/SpaceSyncProgress.rs:481`
- `report` 按端（`side`）记录未应用标识与错误。`core/crates/node/runtime/src/SpaceSyncProgress.rs:331`
- `pendingRecords` 取各端待处理标识集合的并集大小；错误非空时会话置为可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:338`
- `confirmRecords` 只在两端都不再把某条原始记录报为未应用后才计入 `completedRecords`，每条原始记录只计一次。`core/crates/node/runtime/src/SpaceSyncProgress.rs:353`
- 计入已完成记录后，`totalRecords` 取原值与已见原始记录数（`workIds` 长度）的较大值。`core/crates/node/runtime/src/SpaceSyncProgress.rs:355`
- `backlog` 从实际导出清单刷新总量：`totalRecords` 等于 `completedRecords` 加剩余数再加共享待处理数。`core/crates/node/runtime/src/SpaceSyncProgress.rs:322`
- 测试：同一失败在两端各报一次只计 1 条 `pendingRecords`；512 条原始记录中有 1 条失败时 `completedRecords` 为 511、`totalRecords` 为 10000、`pendingRecords` 为 1。`core/crates/node/runtime/src/SpaceSyncProgress.rs:552`
- 测试：结束时 `pending` 为真则状态为 `Waiting`，并保留应用错误。`core/crates/node/runtime/src/SpaceSyncProgress.rs:555`
- 测试：缺失清单时 `totalRecords` 为 `None`，不凭页面大小编造总量；小错误仍可见，结束时状态为 `Waiting`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:575`
- 测试：失败的原始记录在后续轮次重新上报为空后，`completedRecords` 升到 512，`pendingRecords` 归零。`core/crates/node/runtime/src/SpaceSyncProgress.rs:564`
- 2026-10-25 验证范围要求 Rust 检查共享服务、任务跨轮次与重试、真实批次和文件统计、分页退出的 pending 语义。`core/crates/node/runtime/src/SpaceSyncProgress.rs:516`

### 文件传输与字节统计

- 双向文件传输共用 `transferBlobs` 分批循环，逐批检查存储权限，传输后校验落盘。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1671`
- 统计已确认交换的记录（`exchangedRecords`）与实际发送的文件字节（`transferredBytes`）；当前文件有真实大小才能显示比例，没有总量时不构造总体百分比。`core/crates/node/runtime/src/SpaceSyncProgress.rs:30`
- 字节统计 `transferredBytes` 表示传输量，重传也计入。`core/crates/node/runtime/src/SpaceSyncProgress.rs:32`
- `records` 累加 `exchangedRecords`；不在文件或基线文件传输阶段时把阶段切到 `Records`，且不清当前文件进度。`core/crates/node/runtime/src/SpaceSyncProgress.rs:382`
- `beginFile` 按批次清单开始文件传输：新批次时 `fileBytes` 清零（同批次重试保留已报偏移），当前文件大小记为传入大小，阶段切到文件或基线文件阶段。`core/crates/node/runtime/src/SpaceSyncProgress.rs:393`
- `fileOffset` 每秒最多发布 5 次文件偏移更新（200 毫秒节流），但始终发布最终偏移。`core/crates/node/runtime/src/SpaceSyncProgress.rs:449`
- `fileOffset` 以实际流量与复用前缀之和为偏移，夹在已报偏移与 `fileSize` 之间（新批次首报可回退到接收端实际前缀），`transferredBytes` 取原值与本批起点加实际流量的较大者。`core/crates/node/runtime/src/SpaceSyncProgress.rs:454`
- 测试：1024 字节批次传完后换 4096 字节批次，实际流量 1024 加复用前缀 3072 使 `fileBytes` 与 `fileSize` 均为 4096，`transferredBytes` 为 2048。`core/crates/node/runtime/src/SpaceSyncProgress.rs:712`
- 测试：文件经确认落盘后收到一条新记录，`fileSize` 为 0。`core/crates/node/runtime/src/SpaceSyncProgress.rs:716`

### 全局任务浮层与代理复用

- OperitTheme 根部保留一个 `RuntimeActivityOverlay` 消费包加载状态；大同步状态改由 DeviceSpaceState 订阅，不再进全局浮层。`apps/flutter/app/lib/ui/theme/OperitTheme.dart:565`
- 原 PluginLoadingOverlay 与设置页的 SpaceSyncProgressCard、同步订阅一起移除；当前浮层为 `RuntimeActivityOverlay`。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:16`
- 当前包加载浮层折叠态宽 156、高 36（展开 360 宽），只展示包加载任务，不再展示同步任务。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:127`
- 点击展开后在可滚动面板中查看包启动详情；卡片支持拖动并约束在安全区域内；跳过包加载调用 `skipPluginLoading`，不中断同步。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:205`
- 生成代理每次调用都会重建 facade；原 `localApplicationSharedClient()` 每次创建新的 `Arc`，导致同步服务注册表无法把后台 worker 与进度订阅识别为同一应用。`core/crates/proxy/local/src/lib.rs:276`
- `LocalCoreProxy` 现在通过 ArcSwap 共享 `Weak` 缓存以 CAS 复用仍存活的应用客户端，避免强引用环，同时保留不同应用实例的隔离；原生双端测试实际经过这条代理链路。`core/crates/proxy/local/src/lib.rs:43`
- `mirror` 把协调方的实际进度镜像到本端会话，并保留原 `startedAt`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:181`
- 镜像后的会话置为可见（`visible` 为 `true`）。`core/crates/node/runtime/src/SpaceSyncProgress.rs:193`
- 测试：镜像到不同空间的会话不进入 `flow`，`flow` 为空。`core/crates/node/runtime/src/SpaceSyncProgress.rs:785`
- 测试：`retain` 以空成员列表清理后，`flow` 为空。`core/crates/node/runtime/src/SpaceSyncProgress.rs:799`
- `retain` 只保留属于指定 `spaceId` 且对端在给定成员列表中的会话。`core/crates/node/runtime/src/SpaceSyncProgress.rs:164`
- 测试协调器仅负责阶段屏障与系统截图（`capture`），不提供业务响应或注入同步进度。`apps/flutter/app/integration_test/device_space_sync_coordinator.py:48`
- 包加载预览单独使用示例包状态，截图名为 package-collapsed-preview / package-expanded-preview；同步进度与拓扑订阅始终使用原生 Core。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:351`
- 2026-10-25 验证范围要求 Flutter 检查小同步静默、慢同步显示、文件进度、完成收起、重试、空间切换及与包加载共用的展开/折叠界面；客户端契约通过真实代理生成工具更新。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:16`

### 2026-10-25 验证记录

- 2026-10-25 验证：cargo check -p operit-proxy-local 通过，使用原有生成器生成代理契约。`core/crates/proxy/local/Cargo.toml:2`
- 2026-10-25 验证：先前设置页方案通过 50 项 Flutter 测试；当前已替换为全局任务浮层，下方记录最终全局方案的验证结果。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 验证：Rust 进度状态 4 项、原同步服务 8 项测试全部通过；连续 20 次小同步只收到初始空快照，没有进度事件。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 验证：设备空间行为回归 97 项中 95 项通过、2 项失败；最终全局方案已改为即使超过三秒仍保持静默，重建 facade 复用同一个 gate。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 验证：两项失败为 `doctor_detects_quarantines_and_selfchecks_damaged_lines` 和 target_space_change_does_not_block_withdrawal_of_an_old_request。`core/crates/node/runtime/tests/device_space/doctor.rs:42`
- 2026-10-25 验证：在隔离的 6c1fa579 源码副本上复用相同依赖、单独编译并运行，两项失败均在原断言失败，确认不由本次同步修改引入。`core/crates/node/runtime/tests/device_space/doctor.rs:42`
- 2026-10-25 验证：当前 macOS 测试链接需要显式补充本地模型依赖的 Accelerate，命令为 cargo rustc -p operit-node-runtime --lib --profile test -- -l framework=Accelerate，随后运行生成的测试程序；没有修改项目链接配置。`hosts/common/operit-host-local-inference/build.rs:192`
- 2026-10-25 验证：原有 check_structure.py 因 `coverage.json` 与测试清单不一致而失败；本次未新增或重命名该目录的测试用例，也未修改原有清单。`core/crates/node/runtime/tests/device_space/check_structure.py:13`
- 2026-10-25 最终全局方案验证：macOS 与 iOS 27.0 / iPhone 18 Pro Max 模拟器完整原生集成测试均通过。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 最终全局方案验证：首次加入传输 96 MiB 文件、断开监听并积压 96 MiB 文件后恢复增量，均落盘并核对 SHA-256。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 最终全局方案验证：6 字节小文本两端实际同步成功，无新增可见进度事件，截图中无同步浮层。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 最终全局方案验证：切换到工作空间页面后仍显示同一个全局同步浮层；完成后正常收起。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 最终全局方案验证：原生联测发现“仅三秒门槛”误展示慢的小同步，因此增加实际工作量门槛；不额外遍历待同步数据。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 最终全局方案验证：Flutter 全局浮层、设备设置、加入弹窗共 50 项通过；相关界面与集成测试静态分析无问题。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 最终全局方案验证：Rust 进度状态 5 项、同步分页与错误处理 8 项、原调度 gate 4 项通过；新增慢小同步静默、延时后才跨越记录门槛的状态测试。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-10-25 最终全局方案验证：两端原始截图及 verification.json、`native-events.json` 见 docs/assets/sync-progress-2026-10-25/。`apps/flutter/app/integration_test/device_space_sync_coordinator.py:39`
- 2026-10-25 最终全局方案验证：compact-preview.png 仅裁切并拼排原始系统截图；包加载截图为示例包状态的原生界面预览，同步截图来自真实网络传输。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:351`
- 联调场景包括首次加入传输 96 MiB 工作区文件、暂停后台同步后积压 96 MiB 增量再恢复、最后同步一个小文本；大文件核对完整 SHA-256。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 原生集成测试 integration_test/device_space_sync_native_test.dart 在两端分别创建独立存储目录，通过真实 HTTP Peer Link 配对、申请加入、审批并启动原有后台同步。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 协调器启动命令为 python3 apps/flutter/app/integration_test/device_space_sync_coordinator.py --output docs/assets/sync-progress-2026-10-25。`apps/flutter/app/integration_test/device_space_sync_coordinator.py:14`
- 两端分别运行 fvm flutter test integration_test/device_space_sync_native_test.dart -d macos --reporter expanded 与同一命令的 -d iOS 模拟器 UDID 变体。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`

### 2026-11-11 iOS/macOS 联调记录

- 范围说明：本节联调针对代码版本 dc4079ab9、Core 2.0.0-preview.31、协议 v13（v14 反向联调为协议 v14），与当前基线不是同一版本；结论只适用于该次联调。`core/peer-protocol.json:52`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）的测试时间为 00:07–00:20（Asia/Shanghai）。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调的代码版本为 dc4079ab9，Core 为 2.0.0-preview.31，两端协议版本均为 13。`core/peer-protocol.json:52`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：macOS 端为当前工作区构建的原生 Operit2 桌面应用，正常应用入口。`apps/flutter/app/lib/main.dart:1`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：iOS 端为 Device Hub 中的 iPhone 18 Pro / iOS 27.0 模拟器，正常应用入口。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：两端均通过应用里的用户档案创建独立本地身份，然后切换并重启；Mac 测试身份显示为 iOS-Mac，iOS 测试身份为新建的未命名身份。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：本次为模拟器与同一台 Mac 的实际界面操作，不是真机测试。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：iOS 引导选择“加入已有设备空间”，点击“添加设备”后通过附近发现列表看到 macos-arm64，点击该设备；Mac 自动弹出六位配对码。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：在 iOS 屏幕数字键盘输入配对码，点击“完成连接”；iOS 显示“申请加入空间 / 等待批准”，Mac 随后弹出“空间加入申请”，在 Mac 点击“批准”。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：Mac 显示“共 2 台设备 / 2 在线”；iOS 设备条目为“普通用户 / 在线 · 直连 · 空间成员 · 已直连”。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：iOS 完成引导后进入设置中的设备空间，显示“2 台设备 / 2 在线”；Mac 设备条目为“管理员 / 在线 · 直连 · 空间成员 · 已直连”。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：通过 simctl 终止并重新启动 iOS 应用后，Mac 再次显示 iOS 在线、直连、空间成员；后续恢复界面检查中，iOS 设备空间同样显示两台设备在线、直连、空间成员。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：只读核对的本地记录中，Mac 节点为 core-1794327047074-0e5a84557ee14bbaba4b26683ac3a213，iOS 节点为 core-1794327022645-6f9378d30b55488eabf8ced2fc867d9e。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：加入请求为 c170fd78-1962-4a64-926d-79dd3b538ab9，Mac 入站记录 status 为 approved，iOS 出站记录 status 为 joined，加入目标空间为 space-df7fba0d90064f3b95573e40443e6f7a。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：新建身份下，iOS 发起、Mac 配对并批准的完整界面流程成功；iOS 重启后，Mac 观察到连接恢复；未修改配对或加入的业务代码。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：原 Mac 身份加入的是已有 Windows 管理员的空间，Mac 自身为普通用户，Windows 管理员在测试开始时离线；此状态与新建空间不同，审批影响尚未确认，原身份失败尚未复现，不能认定它就是根因，也不能宣布原问题修复。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：未验收范围包括 Mac 发起的全新配对、二维码、真机网络和本地网络授权、旧配对数据迁移、原身份加入失败、完整文件同步。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：此前服务驱动的原生集成测试有配对与加入成功记录，但完整同步测试未通过；新编写的双向传输矩阵未完成执行，已移除未验收的临时测试脚本；这些结果均不替代上述实际界面验证。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：用户报告两端均为最新版，发现设备后不出配对码，二维码能解析但确认后无动作，切换 TCP / HTTP / WebSocket 无效。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：按用户回忆的英文，该故障与源码中的 `PEER_PROTOCOL_UPGRADE_REQUIRED` 的对应关系尚无错误原文确认；该分支检查消息中的 `protocol` 是否缺失，与 `PEER_PROTOCOL_MISMATCH`（明确收到不同版本号）不同。`core/crates/node/runtime/src/HostRuntimePeerService.rs:2305`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：不能仅凭该错误断定用户没有升级，用户另一环境的这次故障也尚未复现。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：源码中 outbound `Hello`、inbound `HelloReply` 的 transcript 都主动写入当前协议。`core/crates/node/runtime/src/HostRuntimePeerService.rs:218`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：新增生产握手的二进制 `Link` 编码回归测试中，双向平台信息都能完成 `hello`/`authorize`，接收端生成配对码；缺少身份字段时按请求、回复分别拒绝并保留具体错误阶段。`core/crates/node/runtime/src/HostRuntimePeerService.rs:2`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：上述回归测试证明当前本地编码路径正常，不证明发布安装包或用户实际运行环境一定正常。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：缺少身份字段的文案不再直接归因为“请升级固件”；保留严格的协议校验，在错误文案和 `details` 里补上收到请求、收到回复、空间协商阶段及本机协议版本。`core/crates/node/runtime/src/PeerProtocol.rs:24`
- 网络配对等待上限（当前）：单端点建连 10 秒（多端点 5 秒、Relay 25 秒），认证整段单端点 20 秒（多端点 5 秒），单次未加密握手交换 5 秒；串口原有重试保留。`core/crates/node/runtime/src/HostRuntimePeerService.rs:618`
- 对不返回的连接，确保有错误返回、关闭已建立的 carrier（`raw.close`），且不发布配对凭据。`core/crates/node/runtime/src/HostRuntimePeerService.rs:654`
- 添加设备窗口在等待时显示连接中状态（`connecting`），失败时恢复操作，并记录发起方式与错误；被配对码或加入弹窗覆盖时停止背景连接动画。`apps/flutter/app/lib/ui/features/settings/runtime/DeviceSpaceConnectionLabels.dart:12`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：当时按仓库构建要求追加开发中的协议修订 v14，既有 v1–v13 保持不变；当时构建互测两端一起使用 v14。`core/peer-protocol.json:56`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：原生 pairing 相关 36 项通过（包含实际 TCP / HTTP / WebSocket、二维码、新增 4 项等待上限和 2 项二进制握手测试），协议校验与构建保护 6 项通过。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：Flutter 的设备操作、二维码、空间加入共 57 项通过；改动 Dart 文件静态检查通过；macOS debug 与 iOS simulator debug 原生构建均成功；这些自动化测试不替代实际 iOS / Mac 界面测试。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 实际界面反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）时间为 01:25–01:29（Asia/Shanghai），两端均重新构建并启动，构建生成的协议版本均为 14；当前协议账本最新为 v62。`core/peer-protocol.json:244`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：Mac 新建并切换身份 Mac-to-iOS-v14，iOS 新建并切换第三个未命名身份。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：本次都使用正常应用入口，没有用服务调用替代点击。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：Mac 引导选择加入已有空间，在“添加设备”发现 iOS，点击设备；iOS 实际弹出配对码，Mac 出现输入窗口；通过 Mac 窗口输入后点击“完成连接”。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：Mac 显示等待批准，iOS 实际弹出“空间加入申请”；点击批准后两端设备空间均显示 2 台设备、2 在线，互相显示在线、直连、空间成员。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：只读记录核对为 Mac 出站 joined、iOS 入站 approved，请求 ID 为 6c177a76-eeb4-4f3e-a7c4-c342bbc41322，目标空间为 space-b4c39a05938c4ab8b144cc0fd9fd3d54。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：Mac 节点为 core-1794331075185-76d189401d534d7d96995c932c3d98a8，iOS 节点为 core-1794331251116-c83a47baffeb4a6992e195ce55ab7199。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：本次没有实际相机扫码验证；二维码路径有原生和 Flutter 自动化验证；v14 新增界面验证是 Mac 发起方向，前述 iOS 发起的界面验证使用 v13。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：用户报告的另一处最新版双向缺少协议身份错误仍未复现，不能认定已修复；后续需要发生错误那一轮的完整错误或诊断日志，才能进一步核对实际接收阶段。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 用户提供的 Android 诊断日志（导出于 2026-11-11 01:49:02）写明：日志共 7393 行，客户端运行时路径为 /data/user/0/app.operit/files/runtime，并记录 Android 前台服务及 CPU 锁，因此这份导出来自 Android；不能用前述 iOS 模拟器与 Mac 测试替代这个实际环境。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 用户提供的 Android 诊断日志（导出于 2026-11-11 01:49:02）写明：日志没有给出另一端平台、应用构建号或当前原生协议版本。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 用户提供的 Android 诊断日志（导出于 2026-11-11 01:49:02）写明：与 Peer 有关的日志只有 7 行，包括 23:28:58.911 监听绑定到 0.0.0.0:39267，以及三次发现完成记录（7 条广播记录、1 个最终候选；5 条广播记录、0 个最终候选；8 条广播记录、1 个最终候选），三次均为 0 个已配对节点。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 用户提供的 Android 诊断日志（导出于 2026-11-11 01:49:02）写明：全文没有 PEER_PROTOCOL、protocol identity、startPairing、finishPairing 或握手错误原文；发现日志不能证明点击后的握手成功，也不能证明用户未点击。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 用户提供的 Android 诊断日志（导出于 2026-11-11 01:49:02）写明：公告请求超时、模型 401、宠物插件窗口异常没有足够证据与配对故障建立因果关系；此前关于打包或运行实例错配的方向仍为假设，当前未发现打包跳过 Rust 编译的证据。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：已确认的日志缺口是配对 UI catch 只显示错误；原生 serve 对校验拒绝调用 sendError，成功发送拒绝后返回 Ok，因此监听循环只记录 serve 返回 Err 的机制不会写出拒绝。`core/crates/node/runtime/src/HostRuntimePeerService.rs:1276`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：在前述修改基础上进一步加入不含配对码、二维码密钥、公钥或会话密钥的原生诊断：启动时记录平台、节点和编译协议版本；配对开始记录目标与传输类型；接收 hello / reply 时记录实际声明的协议；hello 调用失败、协议拒绝、确认失败都记录具体阶段。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：缺字段回归测试改为从二进制消息前的 map 中真正移除字段，验证 serde 默认处理路径；新增日志代码的 pairing 回归 36 项与协议回归 6 项通过。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录（代码版本 dc4079ab9）写明：新增日志尚未部署到用户提供日志的 Android 设备；前述 v14 界面测试构建早于此日志补丁。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录写明：提交前主分支已推进至 6b7771c48，其中已记录协议 v14；为保留已提交的协议记录，本批修改追加 v15，并通过 tools/tests/check_peer_protocol.py --base HEAD 校验。`tools/tests/check_peer_protocol.py:40`
- 2026-11-11 联调记录写明：上面的 v13 / v14 界面联调记录对应各自当时的开发构建，不代表当前 v15 已完成两端界面验收；额外原生诊断代码也尚未完成两端界面验收。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 2026-11-11 联调记录写明：本次提交范围为配对等待超时处理、连接中提示、协议错误阶段与诊断日志，以及对应回归测试；用户现场缺少协议身份的根因仍未确认。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录（当时 v15 工作区）写明：重新验证中配对回归 36 项、协议回归 6 项、握手响应回归 2 项全部通过；Flutter 设备操作、二维码、空间加入 57 项通过，两个改动 Dart 文件静态检查无问题，git diff --check 通过。`tools/tests/check_peer_protocol.py:40`
- 2026-11-11 联调记录（当时 v15 工作区）写明：Rust 首次编译因本地缺少新增内置插件归档而中止，运行仓库 sync_plugin_packages.py（--source runtime、`--no-hot-reload`）生成忽略的构建资源后，以上 Rust 检查均通过。`plugins/tools/sync_plugin_packages.py:1084`

### 范围边界：未验收项

- 真机上的大文件、弱网、移动端后台恢复还需实际验收；本次自动化结果不等于这些场景已经通过。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 实机、弱网与系统长时间后台挂起未在本轮验收范围内；这里的双端结果为 macOS 与 iOS 模拟器前台联测。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：未验收范围包括 Mac 发起的全新配对、二维码、真机网络和本地网络授权、旧配对数据迁移、原身份加入失败、完整文件同步。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 iOS/macOS 模拟器联调（dc4079ab9、Core 2.0.0-preview.31、协议 v13）写明：此前服务驱动的原生集成测试有配对与加入成功记录，但完整同步测试未通过；新编写的双向传输矩阵未完成执行，已移除未验收的临时测试脚本；这些结果均不替代上述实际界面验证。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`
- 2026-11-11 v14 反向联调（Mac 发起 → iOS 接收，iOS 27.0 模拟器）写明：用户报告的另一处最新版双向缺少协议身份错误仍未复现，不能认定已修复；后续需要发生错误那一轮的完整错误或诊断日志，才能进一步核对实际接收阶段。`core/crates/node/runtime/src/peer/space_join.rs:1324`
- 2026-11-11 联调记录写明：上面的 v13 / v14 界面联调记录对应各自当时的开发构建，不代表当前 v15 已完成两端界面验收；额外原生诊断代码也尚未完成两端界面验收。`core/crates/node/runtime/src/HostRuntimePeerService.rs:413`
- 2026-11-11 联调记录写明：本次提交范围为配对等待超时处理、连接中提示、协议错误阶段与诊断日志，以及对应回归测试；用户现场缺少协议身份的根因仍未确认。`core/crates/node/runtime/src/peer/space_join.rs:1324`

## 关键符号

- `SpaceSyncStatus` — `Syncing`、`Waiting`、`Completed` 三种状态。`core/crates/node/runtime/src/SpaceSyncProgress.rs:8`
- `SpaceSyncStage` — 十二个阶段：检查、收据、库存、文件清单、聊天历史、准备基线、基线文件、安装、记录、文件、校验、偏好。`core/crates/node/runtime/src/SpaceSyncProgress.rs:15`
- `SpaceSyncProgress` — 一次同步任务的本地执行进度。`core/crates/node/runtime/src/SpaceSyncProgress.rs:35`
- 进度结构另含 `transferredBytes`、`fileBytes`、`fileSize`、`retryAt`、`error` 字段。`core/crates/node/runtime/src/SpaceSyncProgress.rs:58`
- `LARGE_SYNC_DELAY_MS` / `LARGE_SYNC_RECORDS` / `LARGE_SYNC_BYTES` — 3000 毫秒 / 256 条 / 1024×1024 字节。`core/crates/node/runtime/src/SpaceSyncProgress.rs:75`
- `hasSubstantialWork` — 判断会话是否已有实质工作量。`core/crates/node/runtime/src/SpaceSyncProgress.rs:80`
- `SyncProgressSession` — 一次会话的进度、可见标志与待处理/错误账本。`core/crates/node/runtime/src/SpaceSyncProgress.rs:89`
- `SyncProgressTracker` — 以 `StateFlow` 持有会话列表。`core/crates/node/runtime/src/SpaceSyncProgress.rs:104`
- SyncProgressTracker 的 `peer` — 只返回已可见的会话进度。`core/crates/node/runtime/src/SpaceSyncProgress.rs:118`
- SyncProgressTracker 的 `flow` — 只返回可见会话进度。`core/crates/node/runtime/src/SpaceSyncProgress.rs:124`
- SyncProgressTracker 的 `retain` — 只保留指定空间与成员的会话。`core/crates/node/runtime/src/SpaceSyncProgress.rs:164`
- SyncProgressTracker 的 `mirror` — 镜像协调方进度，保留原 `startedAt`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:181`
- SyncProgressTracker 的 `begin` — 新建或复用会话。`core/crates/node/runtime/src/SpaceSyncProgress.rs:198`
- SyncProgressTracker 的 `revealDelayMs` — 返回隐藏会话的剩余揭示延迟毫秒数。`core/crates/node/runtime/src/SpaceSyncProgress.rs:275`
- SyncProgressTracker 的 `reveal` — 仅在已有实质工作量时把会话置为可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:290`
- SyncProgressTracker 的 `backlog` — 从实际导出清单刷新总量。`core/crates/node/runtime/src/SpaceSyncProgress.rs:322`
- SyncProgressTracker 的 `report` — 按端记录未应用标识与错误。`core/crates/node/runtime/src/SpaceSyncProgress.rs:331`
- SyncProgressTracker 的 `confirmRecords` — 只在两端都不再报未应用后才计入已完成。`core/crates/node/runtime/src/SpaceSyncProgress.rs:353`
- SyncProgressTracker 的 `records` — 累加交换记录，不在文件传输阶段时切到 `Records`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:382`
- SyncProgressTracker 的 `beginFile` — 按批次清单开始文件传输并记录当前文件大小。`core/crates/node/runtime/src/SpaceSyncProgress.rs:393`
- SyncProgressTracker 的 `fileOffset` — 节流发布文件偏移并累加传输字节。`core/crates/node/runtime/src/SpaceSyncProgress.rs:449`
- 结束时按 `pending`、`error`、`pendingRecords` 决定 `Waiting` 或 `Completed`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:481`
- 加入刷新 — 校验审批结果并导入成员、身份和拓扑，发布 `Joined`。`core/crates/node/runtime/src/peer/space_join.rs:1350`
- RuntimeRemoteLinkService 的 `afterJoined` — 只调度后台同步（`scheduleSynchronization("space_joined")`），不等待业务同步。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1572`
- `synchronizeOnce` — 先交换空间投影，再通过 change gate 做权限交换、设备偏好交换、版本检查和业务同步。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:534`
- `synchronizeDomains` — 比较两端 receipt，合并双向差异，按操作数和传输字节分页。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1198`
- `deviceSpaceSnapshotFlow` — 只有成员和拓扑，没有同步执行信息。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:473`
- `RuntimeActivityOverlay` — 根部包加载浮层；大同步状态由 DeviceSpaceState 订阅。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:16`
- `OperitTheme` — 根部保留一个 `RuntimeActivityOverlay`。`apps/flutter/app/lib/ui/theme/OperitTheme.dart:26`
- PluginLoadingOverlay — 已移除，当前浮层为 `RuntimeActivityOverlay`。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:16`
- SpaceSyncProgressCard — 设置页同步卡片，已随 PluginLoadingOverlay 一起移除；当前浮层为 `RuntimeActivityOverlay`。`apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart:16`
- `LocalCoreProxy` — 通过 ArcSwap 共享 `Weak` 缓存复用仍存活的应用客户端。`core/crates/proxy/local/src/lib.rs:43`
- 原 `localApplicationSharedClient()` — 修复前每次创建新的 `Arc`，导致同步服务注册表无法把后台 worker 与进度订阅识别为同一应用。`core/crates/proxy/local/src/lib.rs:276`

## 调用链

1. 加入：刷新校验审批结果并导入成员、身份和拓扑，发布 `Joined`。`core/crates/node/runtime/src/peer/space_join.rs:1350`
2. 加入后：RuntimeRemoteLinkService 的 `afterJoined` 只调度后台同步（`scheduleSynchronization("space_joined")`），不等待业务数据同步。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1572`
3. 加入完成只唤醒后台调度（`scheduleSynchronization`），不等待业务数据全部同步后才向界面返回。`core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1572`
4. 常驻同步由持久化变更、连接变化和工作区文件扫描唤醒（活跃 2 秒、空闲退避至 5 秒，`WORKSPACE_SCAN_ACTIVE_INTERVAL_MS`）。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:49`
5. 常驻服务 `synchronizeOnce` 先交换空间投影，再通过 change gate 对可达成员执行权限交换、设备偏好交换、版本检查和业务同步；业务同步要求两端都有存储权限。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:534`
6. `synchronizeDomains` 比较两端 receipt，合并双向差异，按操作数和传输字节分页；先补齐引用文件，再向两端提交操作。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:1198`
7. 文件 blob 按 `SYNC_BLOB_CHUNK_BYTES` 分块（当前 1 MiB），接收端每对端最多 8 路并发下载；传输后再次检查两端是否落盘。`core/crates/persistence/store/src/RuntimeFileSyncStore.rs:83`
8. 每轮最多 64 页（`MAX_SYNC_PAGES_PER_PASS`）；接收成功不等于业务应用成功，receipt 中的 pending、errors 和缺失文件留给后续轮次。`core/crates/node/runtime/src/SpacePersistenceSyncService.rs:41`
9. 进度产生：新建会话时 `visible` 为 `false`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:221`
10. 新建会话的状态为同步中、阶段为检查，`exchangedRecords`、`completedRecords`、`pendingRecords` 归零，`totalRecords` 为 `None`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:245`
11. `records` 累加 `exchangedRecords`，不在文件传输阶段时把阶段切到 `Records`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:382`
12. `beginFile` 按批次清单开始文件传输：新批次时 `fileBytes` 清零，当前文件大小记为传入大小，阶段切到文件或基线文件阶段。`core/crates/node/runtime/src/SpaceSyncProgress.rs:393`
13. `fileOffset` 每秒最多发布 5 次文件偏移更新（200 毫秒节流），但始终发布最终偏移。`core/crates/node/runtime/src/SpaceSyncProgress.rs:449`
14. `fileOffset` 以实际流量与复用前缀之和为偏移，夹在已报偏移与 `fileSize` 之间，`transferredBytes` 取原值与本批起点加实际流量的较大者。`core/crates/node/runtime/src/SpaceSyncProgress.rs:454`
15. `report` 按端（`side`）记录未应用标识与错误。`core/crates/node/runtime/src/SpaceSyncProgress.rs:331`
16. `pendingRecords` 取各端待处理标识集合的并集大小；错误非空时会话置为可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:338`
17. `confirmRecords` 只在两端都不再把某条原始记录报为未应用后才计入 `completedRecords`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:353`
18. `backlog` 从实际导出清单刷新总量。`core/crates/node/runtime/src/SpaceSyncProgress.rs:322`
19. 可见性门禁：仅在会话已有实质工作量（`hasSubstantialWork`）且已满 3 秒、或出现 `error` 时，会话变为可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:315`
20. 结束时，在 `pending` 为真、有 `error` 或 `pendingRecords` 大于 0 时状态置为 `Waiting`，否则置为 `Completed`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:481`
21. 结束时状态为 `Completed` 的会话清除 `error`，并把 `totalRecords` 置为 `completedRecords`。`core/crates/node/runtime/src/SpaceSyncProgress.rs:491`
22. 快速成功的不可见已完成会话在结束后从会话列表中移除，不产生可观察的生命周期；结束时若仍 pending 但无待处理记录、无错误且无实质工作量，会话先置回不可见，移动的边界本身不让短暂的初始检查在轮次之间留可见。`core/crates/node/runtime/src/SpaceSyncProgress.rs:501`
23. 界面：DeviceSpaceState 订阅 `spaceSyncProgressFlow`；进度显示后跨轮次保留，完成后保留约 3 秒收起。`apps/flutter/app/lib/ui/common/device/DeviceSpaceState.dart:148`
24. 联调验证：协调器启动命令为 python3 apps/flutter/app/integration_test/device_space_sync_coordinator.py --output docs/assets/sync-progress-2026-10-25。`apps/flutter/app/integration_test/device_space_sync_coordinator.py:14`
25. 联调验证：两端分别运行 fvm flutter test integration_test/device_space_sync_native_test.dart -d macos --reporter expanded 与同一命令的 -d iOS 模拟器 UDID 变体。`apps/flutter/app/integration_test/device_space_sync_native_test.dart:28`

## 来源

- `core/crates/node/runtime/src/SpaceSyncProgress.rs`（802 行）
- `core/crates/node/runtime/src/SpacePersistenceSyncService.rs`（2591 行）
- `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs`（1575 行）
- `core/crates/node/runtime/src/peer/space_join.rs`（1583 行）
- `core/crates/node/runtime/src/HostRuntimePeerService.rs`（2625 行）
- `core/crates/node/runtime/src/PeerProtocol.rs`（133 行）
- `core/peer-protocol.json`（248 行）
- `apps/flutter/app/lib/ui/features/startup/RuntimeActivityOverlay.dart`（526 行）
- `apps/flutter/app/lib/ui/common/device/DeviceSpaceState.dart`（196 行）
- `apps/flutter/app/lib/ui/theme/OperitTheme.dart`（2188 行）
- `core/crates/proxy/local/src/lib.rs`（674 行）
- `apps/flutter/app/integration_test/device_space_sync_native_test.dart`（433 行）
- `apps/flutter/app/integration_test/device_space_sync_coordinator.py`（91 行）
- `core/crates/node/runtime/tests/device_space/doctor.rs`（111 行）
- `core/crates/node/runtime/tests/device_space/check_structure.py`（53 行）
- `tools/tests/check_peer_protocol.py`（54 行）
- `plugins/tools/sync_plugin_packages.py`（1165 行）
- 历史说明：2026-10-25 验证与 2026-11-11 联调的原始记录文档已不在当前树，本页保留其结论转述并锚到最接近的存活源码；具体数值（测试项数、节点/请求 ID、日志行数等）无法在当前树复核。
- 范围说明：2026-11-11 联调针对代码版本 dc4079ab9、Core 2.0.0-preview.31、协议 v13/v14/v15，与当前基线不是同一版本；当前协议账本最新为 v62。`core/peer-protocol.json:244`
