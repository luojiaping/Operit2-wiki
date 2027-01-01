---
title: 事务模型与同步契约
module: sync
platforms: [all]
sources: [6]
date: 2026-11-11
---

## 概述

- 业务修改以事务为单位原子提交，由后来修改生效，最终同步后两个文件一致。`docs/transaction-sync-contract.md:5`
- 文档将 f 定义为 DataStore、SQL 与 File 三类载体的带类型标记并集。`docs/transaction-model.md:6`
- 代码的 `Backend` 只有 `DataStore` 与 `Sql` 两项，未含 File。`core/crates/persistence/store/src/Transaction.rs:139`
- `Transaction` 的字段为 `id`、`revision`、`target` 与 `edits`。`core/crates/persistence/store/src/Transaction.rs:380`
- `Transaction` 的 `backend` 恒返回 `Sql`，事务自身始终是 SQL 数据。`core/crates/persistence/store/src/Transaction.rs:389`
- `merge` 将两端事务按统一顺序和规则计算为一致的业务状态。`docs/transaction-sync-contract.md:27`
- 同步总览与参与节点见 [[sync-overview|同步总览：Space 持久化同步]]。`docs/sync-architecture.md:1`

## AI 速览

- `Transaction` — 一条带固定身份、顺序、目标与操作的原子修改。`core/crates/persistence/store/src/Transaction.rs:380`
- `History` — 保存事务原文的集合，同身份事务须与已存原文一致。`core/crates/persistence/store/src/Transaction.rs:1253`
- `Data` — 完整业务状态，含 `owner` 与 `values`。`core/crates/persistence/store/src/Transaction.rs:402`
- `Migrations` — 格式与 layout 迁移表，含 `owners`、`layouts` 与 `formats`。`core/crates/persistence/store/src/Transaction.rs:1187`
- `Rule` — 含 `SetArrayItemFields`（重写数组项已有可选布尔字段，保留缺失与删除路径）、`ReplaceFieldValue`（精确替换字段值，不创建缺失字段、不改变 edit 范围）、`RenameKey` 与 `RenameField` 两种重命名规则。`core/crates/persistence/store/src/Transaction.rs:756` `core/crates/persistence/store/src/Transaction.rs:764` `core/crates/persistence/store/src/Transaction.rs:770`
- Rule — 含 `SplitObject`、`DropKey` 与 `SplitRecords` 三种结构规则。`core/crates/persistence/store/src/Transaction.rs:784`
- `Snapshot` — 快照，字段为 `node`、`data`、`covered` 与 `generation`。`core/crates/persistence/store/src/Transaction.rs:1413`
- `Manifest` — 有线比较视图，字段为 `owner`、`node`、`revision`、`restoration`、`token` 与 `digest`。`core/crates/persistence/store/src/Transaction.rs:1490` `core/crates/persistence/store/src/Transaction.rs:1496`
- `Correction` — 合并两端 `covered` 的校正结果。`core/crates/persistence/store/src/Transaction.rs:1559` `core/crates/persistence/store/src/Transaction.rs:1573`
- `Replay` — 重放结果，含 `data`、`applied` 与 `pending` 三个字段。`core/crates/persistence/store/src/Transaction.rs:1380`
- `Edit` 的 `Set` — 按 `key` 与 `path` 写入值。`core/crates/persistence/store/src/Transaction.rs:178`
- Edit 的 `Delete` — 按 `key` 与 `path` 删除。`core/crates/persistence/store/src/Transaction.rs:183`
- Edit 的 `Increment` — 按 `key`、`path` 与 `delta` 做增量。`core/crates/persistence/store/src/Transaction.rs:187`
- Edit 的 `Patch` — 一次批量设置与删除同一 `key` 的多个字段。`core/crates/persistence/store/src/Transaction.rs:192`
- Edit 的 `ReplaceRecords` — 原子替换一个记录命名空间。`core/crates/persistence/store/src/Transaction.rs:198`
- `Owner` — 归属，字段为 `backend`、`path`、`format` 与 `layout`。`core/crates/persistence/store/src/Transaction.rs:145`
- `Revision` — `SyncOperationOrder` 的公开类型别名。`core/crates/persistence/store/src/Transaction.rs:13`
- 主入口函数：History 的 `materialize`。`core/crates/persistence/store/src/Transaction.rs:1325`
- 数据流向一句话：事务原文经 `materialize` 迁移基线并重放为 `Data`。`core/crates/persistence/store/src/Transaction.rs:1325`

## 核心机制

- 文档定义 A、B 为两端完整业务状态，`C(A)` 是确定序列化的文件值或同步 SQL 表结构及记录。`docs/transaction-model.md:14`
- 文档定义 `T_a` 是单个事务，`T_A` 是 A 端的一组事务且序列可以为空，`\rho(T_a)` 是业务修改顺序。`docs/transaction-model.md:15`
- 文档定义 `\operatorname{Apply}_\mu(A,\mathcal T)` 按序列逐个原子应用事务，`μ` 是目标数据所属模块的 `merge rule`。`docs/transaction-model.md:16`
- 文档定义 `[]` 为空序列，`‖` 为序列拼接，`π` 为任意到达顺序的排列。`docs/transaction-model.md:17`
- 文档定义 `\cup_{\mathrm{id}}` 按身份合并历史，`N(\mathcal H)` 对历史按身份去重并按 `ρ` 排序，同身份同原文计入一次，同身份不同原文判错。`docs/transaction-model.md:18`
- 文档定义 `\mathsf M_{\mu,b}(\mathcal H)` 将基线 b 和历史改写为等价基线 `b_c` 及更小的历史 `H_c`。`docs/transaction-model.md:19`
- 文档定义 `\operatorname{Eff}_{\mu_T}(\mathcal H)` 校验原文身份后按目标依赖及事务规则求有效的一阶历史，仅有一阶事务时等于原历史。`docs/transaction-model.md:20`
- 文档定义 `m_F` 为格式迁移，`m_L` 为 layout 迁移，组合 `m=m_F\circ m_L` 表示先确定当前归属再转换为对应格式。`docs/transaction-model.md:21`
- 文档定义 `m(A)` 以同一规则迁移完整状态，`m_A(\mathcal T)` 以 A 为上下文转换事务序列。`docs/transaction-model.md:22`
- 文档定义 P 与 E 是按身份识别的待处理与已应用事务集合，`\operatorname{ready}(T)` 表示事务有效且所需格式、归属、上下文和依赖均已就绪。`docs/transaction-model.md:23`
- 文档定义 `X[k]=(x,r)` 表示位置 k 的值为 x、业务修订为 r，`†` 表示保留删除事实。`docs/transaction-model.md:24`
- 文档定义 `α` 是记录 ID 到规范 ID 的持久映射，`\nu_X` 是 X 的快照版本，`↝` 表示经处理后到达的状态。`docs/transaction-model.md:25`
- 文档将完整状态写为 `A=(O,V,\rho,D,\alpha,\sigma,\Delta)`，检查点另保存精确的历史覆盖集合 K。`docs/transaction-model.md:29`
- Transaction 模块由 store 入口以 `pub mod Transaction` 公开声明，路径指向 Transaction.rs。`core/crates/persistence/store/src/lib.rs:24`
- 契约定义数据接口 f 为 DataStore、SQL 和普通文件共有的逻辑访问与变换接口，暴露路径、归属、字段和值以及设置、删除、增量操作语义。`docs/transaction-sync-contract.md:21`
- 契约定义事务为以 SQL 记录承载的一组原子修改，含固定身份、顺序、目标和操作。`docs/transaction-sync-contract.md:22`
- 契约定义修改顺序为因果上后发生的修改排在后面，并发修改按统一逻辑时间和稳定身份排序。`docs/transaction-sync-contract.md:23`
- 契约定义 `merge rule` 为数据所属模块声明的合并策略，包括冲突、删除、内容判同和引用处理。`docs/transaction-sync-contract.md:29`
- 契约定义事务合并为用等价的较新事务或完整基线替代已覆盖历史，持久保存覆盖身份后删除旧 payload。`docs/transaction-sync-contract.md:28`
- `newer` 在同一来源设备内比较 `sequence`，否则按 `Revision` 的全序比较。`core/crates/persistence/store/src/Transaction.rs:56`
- `verify_original` 在同身份原文不一致时返回 `Conflicting immutable transaction` 错误。`core/crates/persistence/store/src/Transaction.rs:64`
- `ordered` 按身份去重并按业务顺序排序，返回统一顺序的事务序列。`core/crates/persistence/store/src/Transaction.rs:94`
- ordered 在同一来源同一 `sequence` 出现两条事务时返回错误。`core/crates/persistence/store/src/Transaction.rs:109`
- `History` 的 `insert` 拒绝空身份，同身份事务须与已存原文一致。`core/crates/persistence/store/src/Transaction.rs:1256`
- History 的 `materialize` 先对基线做 `migrate_data` 再重放事务。`core/crates/persistence/store/src/Transaction.rs:1325`
- 目标为 `Target` 的 `Data` 但 `owner` 与当前数据不一致的事务被当作独立数据集跳过。`core/crates/persistence/store/src/Transaction.rs:1349`
- 求有效视图或迁移失败的事务记入 `pending`。`core/crates/persistence/store/src/Transaction.rs:1351`
- 应用失败的事务记入 `pending`。`core/crates/persistence/store/src/Transaction.rs:1367`
- `Data` 的 `apply` 要求事务目标等于当前 `owner`，否则返回 `Transaction owner/version is not ready` 错误。`core/crates/persistence/store/src/Transaction.rs:524`
- `Data` 的 `apply` 先在副本上应用全部 `edits`，全部成功后才整体提交。`core/crates/persistence/store/src/Transaction.rs:526`
- 整体 `revision` 只在新事务的 `revision` 更新时才推进。`core/crates/persistence/store/src/Transaction.rs:560`
- Data 的 apply_edit 对 ReplaceRecords，较旧的整组替换直接跳过。`core/crates/persistence/store/src/Transaction.rs:583`
- Data 的 apply_edit 对 ReplaceRecords 按整组命名空间保存范围版本。`core/crates/persistence/store/src/Transaction.rs:618`
- 已有更新的祖先范围版本时，较旧的写入被跳过。`core/crates/persistence/store/src/Transaction.rs:654`
- Increment 要求整数且不溢出，否则返回错误。`core/crates/persistence/store/src/Transaction.rs:278`
- 契约要求乱序、重复到达或离线修改按统一顺序合并，每个事务效果计入一次。`docs/transaction-sync-contract.md:39`
- 契约要求同一字段先赋值 A 再赋值 AB 时保留 AB 的原身份和顺序，删除被覆盖的 A。`docs/transaction-sync-contract.md:41`
- 契约要求旧事务同时修改 x、y 而新事务仅覆盖 x 时，y 仍有效，旧事务整体保留。`docs/transaction-sync-contract.md:42`
- Data 含 `revision`，记录文件最后业务修改的顺序。`core/crates/persistence/store/src/Transaction.rs:408`
- Data 含 `deleted` 与 `aliases`，`deleted` 记录删除事实，`aliases` 记录身份映射。`core/crates/persistence/store/src/Transaction.rs:412`
- Data 含 `versions` 与 `additions`，`versions` 记录各修改范围的优先级，`additions` 记录尚需保留的增量贡献。`core/crates/persistence/store/src/Transaction.rs:415`
- 契约定义 preference 迁移为格式迁移，转换同一数据集内部的字段、类型和编码，例如 `name → displayName`。`docs/transaction-sync-contract.md:24`
- 契约定义 layout 迁移为归属迁移，移动路径、转交模块或明确退休旧来源，本机持有执行进度。`docs/transaction-sync-contract.md:25`
- 契约定义 SQL 迁移为格式迁移，转换表结构及行的表示，数据库结构版本与业务修改版本分别记录。`docs/transaction-sync-contract.md:26`
- `rename_field` 在目标字段已存在时返回 `Field destination exists` 错误。`core/crates/persistence/store/src/Transaction.rs:794`
- `Migrations` 的 `resolve_path` 沿 layout 路由链解析当前路径，成环时返回 `Layout migration cycle` 错误。`core/crates/persistence/store/src/Transaction.rs:1194`
- Migrations 的 `migrate_data` 按步骤应用格式规则并迁移数据。`core/crates/persistence/store/src/Transaction.rs:1206`
- `migrate_data` 在应用规则后经 `relocate` 改写路径并替换 `owner`。`core/crates/persistence/store/src/Transaction.rs:1207`
- Migrations 的 `migrate_transaction` 只对 `Target` 的 `Data` 的事务做迁移。`core/crates/persistence/store/src/Transaction.rs:1217`
- Migrations 的 `steps` 在归属未知时返回 `Pending layout owner` 错误。`core/crates/persistence/store/src/Transaction.rs:1230`
- 来源版本高于当前版本时返回 `Pending future layout/format` 错误。`core/crates/persistence/store/src/Transaction.rs:1236`
- 格式迁移规则按来源 `format` 到当前 `format` 逐版本选取。`core/crates/persistence/store/src/Transaction.rs:1240`
- Data 的 `relocate` 按新路径改写 `aliases` 中的身份映射并替换 `owner.path`。`core/crates/persistence/store/src/Transaction.rs:464`
- 契约要求收到未来格式时原文进入待处理，升级就绪后应用。`docs/transaction-sync-contract.md:48`
- 契约要求旧路径事务晚到时按 layout 映射交给当前归属。`docs/transaction-sync-contract.md:49`
- 同一规则经共同 f 表示 `Form` 作用于完整数据与 SQL 事务效果，Data 与 Transaction 均实现该接口。`core/crates/persistence/store/src/Transaction.rs:2486`
- `Form` 要求实现 `migrate` 与 `apply_rule`。`core/crates/persistence/store/src/Transaction.rs:2486`
- `Data` 实现 `Form`。`core/crates/persistence/store/src/Transaction.rs:2490`
- `Transaction` 实现 `Form`。`core/crates/persistence/store/src/Transaction.rs:2498`
- `Migrations` 的 `migrate` 先在副本上迁移，成功后才替换原文。`core/crates/persistence/store/src/Transaction.rs:2507`
- `Rule` 的 `apply` 先在副本上应用规则，成功后才替换原文。`core/crates/persistence/store/src/Transaction.rs:2515`
- SqlDataset 的 `domain` 在聊天数据库路径下为 `chat`，否则为 `plugin_storage`。`core/crates/persistence/store/src/Transaction.rs:1854`
- SqlDataset 的 `coverage` 合并已提交事务身份、初始化覆盖与初始化事务操作身份。`core/crates/persistence/store/src/Transaction.rs:1879`
- SqlDataset 的 `initialization` 返回当前已保存的初始化事务操作。`core/crates/persistence/store/src/Transaction.rs:1865`
- 提交快照时在定义给出时经 `restore_schema` 恢复表结构声明。`core/crates/persistence/store/src/Transaction.rs:2443`
- SQL 快照的投影内容摘要由 `snapshot` 以 `projected` 为真计算，是否需要独立投影由 `needs_projection` 按 `local_columns` 的本地列与 `chat_extensions` 的聊天 `pluginExtensions` 表共同决定，投影摘要还排除已被删除范围覆盖的聊天 scope 版本行（承接已删除的 projected_content_summary）。`core/crates/persistence/store/src/transaction/SqlState.rs:386` `core/crates/persistence/store/src/transaction/SqlState.rs:195` `core/crates/persistence/store/src/transaction/SqlState.rs:205`
- `project` 按 `local_columns` 剔除本地列，并把 `chats`、`messages`、`message_variants` 的 `pluginExtensions` 按 JSON 规范键序重编码后投影单行，投影摘要按行指纹去重计数（承接已删除的 project_sql_table）。`core/crates/persistence/store/src/transaction/SqlState.rs:200` `core/crates/persistence/store/src/transaction/SqlState.rs:144`
- `Target` 分 `Data(Owner)` 与 `Transaction(String)` 两种目标。`core/crates/persistence/store/src/Transaction.rs:153`
- `root` 沿事务目标链追溯到一阶事务。`core/crates/persistence/store/src/Transaction.rs:1311`
- 高阶事务只允许修改目标事务的 `edits` 字段，其余元数据不可变。`core/crates/persistence/store/src/Transaction.rs:1292`
- History 的 `effective` 在高阶事务依赖成环时返回错误。`core/crates/persistence/store/src/Transaction.rs:1272`
- `Snapshot` 含 `damage` 字段，记录损坏证据。`core/crates/persistence/store/src/Transaction.rs:1420`
- `Snapshot` 的 `token` 对 SQL 后端经 `sql_token`/`indexed_token` 以 `sql-state-v2` 绑定原始行摘要与无损覆盖凭据，其余为整份快照摘要。`core/crates/persistence/store/src/Transaction.rs:1424` `core/crates/persistence/store/src/Transaction.rs:1442`
- Snapshot 的 `content_digest` 只对数据值做摘要，与重放账本无关。`core/crates/persistence/store/src/Transaction.rs:1448`
- Snapshot 的 `replace` 以 `token` 做 CAS，期望 `token` 不符时返回 `false`。`core/crates/persistence/store/src/Transaction.rs:1456`
- 替换成功时 `generation` 加一。`core/crates/persistence/store/src/Transaction.rs:1464`
- 替换成功时合并来源与本地的 `covered`。`core/crates/persistence/store/src/Transaction.rs:1470`
- Snapshot 的 `replay` 只重放未被 `covered` 覆盖的事务。`core/crates/persistence/store/src/Transaction.rs:1476`
- Manifest 含 `damaged` 标记。`core/crates/persistence/store/src/Transaction.rs:1501`
- Manifest 含 `contentBytes` 字段，记录同步业务内容字节数。`core/crates/persistence/store/src/Transaction.rs:1499`
- `compare_manifests` 在两端 `owner` 不一致时返回错误。`core/crates/persistence/store/src/Transaction.rs:1512`
- `compare_manifests` 在一端损坏而另一端完好时选完好一方为权威，两端都损坏时返回错误。`core/crates/persistence/store/src/Transaction.rs:1516`
- 摘要相等时判定 `Equal`。`core/crates/persistence/store/src/Transaction.rs:1526`
- 摘要不等时先按 `contentBytes`、再按 `revision`、`node` 的字典序选权威方。`core/crates/persistence/store/src/Transaction.rs:1530`
- `compare` 在摘要相等时返回 `None`。`core/crates/persistence/store/src/Transaction.rs:1565`
- `serialized_digest` 用 `Sha256` 对序列化形式做摘要，`digest` 返回其哈希。`core/crates/persistence/store/src/Transaction.rs:1391`
- SqlDataset 的 `receive_initialization` 在操作身份已被覆盖时返回 `false`，不重复接收。`core/crates/persistence/store/src/Transaction.rs:2282` `core/crates/persistence/store/src/Transaction.rs:2303`
- `receive_validated_initialization` 先经 SqlDataset 的 `migrate_data` 按声明的迁移链转换历史 `owner` format，再在转换后 `owner` 或 `domain` 不符时返回 `Initialization owner differs` 错误。`core/crates/persistence/store/src/Transaction.rs:2361`
- 提交快照时以 `token` 做 CAS，当前 `token` 与期望不符时返回 `false`。`core/crates/persistence/store/src/Transaction.rs:2424`
- `covered_by_initialization` 按初始化覆盖（区间与逐字 ID 两表）判断操作是否已被封存。`core/crates/persistence/store/src/Transaction.rs:2477`
- `operation_digest` 对事务引用返回其内容哈希，否则对事务操作做摘要。`core/crates/persistence/store/src/Transaction.rs:72`
- 契约要求同版本、本轮增量已交换且比较未过期、内容仍不同时判为同步错误，选权威快照覆盖并再次比较。`docs/transaction-sync-contract.md:61`
- Transaction.rs 声明 `transaction/Compaction.rs` 为 `compaction` 模块。`core/crates/persistence/store/src/Transaction.rs:47`

## 关键符号

- `Transaction` — 一条带固定身份、顺序、目标与操作的原子修改。`core/crates/persistence/store/src/Transaction.rs:380`
- `Transaction` 的 `backend` — 恒返回 `Sql`。`core/crates/persistence/store/src/Transaction.rs:389`
- `Revision` — `SyncOperationOrder` 的公开类型别名。`core/crates/persistence/store/src/Transaction.rs:13`
- `Owner` — 归属，字段为 `backend`、`path`、`format` 与 `layout`。`core/crates/persistence/store/src/Transaction.rs:145`
- `Backend` — 只有 `DataStore` 与 `Sql` 两项。`core/crates/persistence/store/src/Transaction.rs:139`
- `Target` — 分 `Data` 与 `Transaction` 两种目标。`core/crates/persistence/store/src/Transaction.rs:153`
- `Edit` 的 `Set` — 按 `key` 与 `path` 写入值。`core/crates/persistence/store/src/Transaction.rs:178`
- Edit 的 `Delete` — 按 `key` 与 `path` 删除。`core/crates/persistence/store/src/Transaction.rs:183`
- Edit 的 `Increment` — 按 `key`、`path` 与 `delta` 做增量。`core/crates/persistence/store/src/Transaction.rs:187`
- Edit 的 `Patch` — 一次批量设置与删除同一 `key` 的多个字段。`core/crates/persistence/store/src/Transaction.rs:192`
- Edit 的 `ReplaceRecords` — 原子替换一个记录命名空间。`core/crates/persistence/store/src/Transaction.rs:198`
- `Path` — 分 `Field`、`Item` 与 `Records` 三种定位。`core/crates/persistence/store/src/Transaction.rs:160`
- `Data` — 完整业务状态，含 `owner` 与 `values`。`core/crates/persistence/store/src/Transaction.rs:402`
- Data 的 `revision` — 文件最后业务修改的顺序。`core/crates/persistence/store/src/Transaction.rs:408`
- Data 的 `deleted` 与 `aliases` — 删除事实与身份映射。`core/crates/persistence/store/src/Transaction.rs:412`
- Data 的 `versions` 与 `additions` — 各修改范围的优先级与尚需保留的增量贡献。`core/crates/persistence/store/src/Transaction.rs:415`
- `History` 的 `insert` — 拒绝空身份，同身份事务须与已存原文一致。`core/crates/persistence/store/src/Transaction.rs:1256`
- History 的 `materialize` — 先对基线做 `migrate_data` 再重放事务。`core/crates/persistence/store/src/Transaction.rs:1325`
- History 的 `effective` — 在高阶事务依赖成环时返回错误。`core/crates/persistence/store/src/Transaction.rs:1272`
- History 的 `root` — 沿事务目标链追溯到一阶事务。`core/crates/persistence/store/src/Transaction.rs:1311`
- `Replay` — 重放结果，含 `data`、`applied` 与 `pending` 三个字段。`core/crates/persistence/store/src/Transaction.rs:1380`
- `Migrations` — 格式与 layout 迁移表，含 `owners`、`layouts` 与 `formats`。`core/crates/persistence/store/src/Transaction.rs:1187`
- `Migrations` 的 `resolve_path` — 沿 layout 路由链解析当前路径，成环时返回错误。`core/crates/persistence/store/src/Transaction.rs:1194`
- Migrations 的 `migrate_data` — 按步骤应用格式规则并迁移数据。`core/crates/persistence/store/src/Transaction.rs:1206`
- Migrations 的 `migrate_transaction` — 只对 `Target` 的 `Data` 的事务做迁移。`core/crates/persistence/store/src/Transaction.rs:1217`
- `Rule` — 含 `SetArrayItemFields`（重写数组项已有可选布尔字段，保留缺失与删除路径）、`ReplaceFieldValue`（精确替换字段值，不创建缺失字段、不改变 edit 范围）、`RenameKey` 与 `RenameField` 两种重命名规则。`core/crates/persistence/store/src/Transaction.rs:756` `core/crates/persistence/store/src/Transaction.rs:764` `core/crates/persistence/store/src/Transaction.rs:770`
- Rule — 含 `SplitObject`、`DropKey` 与 `SplitRecords` 三种结构规则。`core/crates/persistence/store/src/Transaction.rs:784`
- `rename_field` — 在目标字段已存在时返回错误。`core/crates/persistence/store/src/Transaction.rs:794`
- `Snapshot` — 快照，字段为 `node`、`data`、`covered` 与 `generation`。`core/crates/persistence/store/src/Transaction.rs:1413`
- `Snapshot` 的 `token` — SQL 后端经 `sql_token`/`indexed_token` 以 `sql-state-v2` 绑定原始行与无损覆盖凭据，其余为整份快照摘要。`core/crates/persistence/store/src/Transaction.rs:1424` `core/crates/persistence/store/src/Transaction.rs:1442`
- Snapshot 的 `content_digest` — 只对数据值做摘要，与重放账本无关。`core/crates/persistence/store/src/Transaction.rs:1448`
- Snapshot 的 `replace` — 以 `token` 做 CAS，期望 `token` 不符时返回 `false`。`core/crates/persistence/store/src/Transaction.rs:1456`
- Snapshot 的 `replay` — 只重放未被 `covered` 覆盖的事务。`core/crates/persistence/store/src/Transaction.rs:1476`
- `snapshot` 的投影摘要 — 以 `projected` 为真计算，`needs_projection` 按本地列与聊天 `pluginExtensions` 表决定是否独立投影，投影摘要还排除已被删除范围覆盖的聊天 scope 版本行（承接已删除的 projected_content_summary）。`core/crates/persistence/store/src/transaction/SqlState.rs:386` `core/crates/persistence/store/src/transaction/SqlState.rs:195` `core/crates/persistence/store/src/transaction/SqlState.rs:205`
- `Manifest` — 有线比较视图，字段为 `owner`、`node`、`revision`、`restoration`、`token` 与 `digest`。`core/crates/persistence/store/src/Transaction.rs:1490` `core/crates/persistence/store/src/Transaction.rs:1496`
- `Correction` — 合并两端 `covered` 的校正结果。`core/crates/persistence/store/src/Transaction.rs:1559` `core/crates/persistence/store/src/Transaction.rs:1573`
- `compare_manifests` — 在两端 `owner` 不一致时返回错误。`core/crates/persistence/store/src/Transaction.rs:1512`
- `compare` — 在摘要相等时返回 `None`。`core/crates/persistence/store/src/Transaction.rs:1565`
- `ordered` — 按身份去重并按业务顺序排序，返回统一顺序的事务序列。`core/crates/persistence/store/src/Transaction.rs:94`
- `newer` — 在同一来源设备内比较 `sequence`，否则按 `Revision` 的全序比较。`core/crates/persistence/store/src/Transaction.rs:56`
- `verify_original` — 在同身份原文不一致时返回错误。`core/crates/persistence/store/src/Transaction.rs:64`
- SqlDataset 的 `domain` — 在聊天数据库路径下为 `chat`，否则为 `plugin_storage`。`core/crates/persistence/store/src/Transaction.rs:1854`
- SqlDataset 的 `coverage` — 合并已提交事务身份、初始化覆盖与初始化事务操作身份。`core/crates/persistence/store/src/Transaction.rs:1879`
- SqlDataset 的 `initialization` — 返回当前已保存的初始化事务操作。`core/crates/persistence/store/src/Transaction.rs:1865`
- SqlDataset 的 `receive_initialization` — 在操作身份已被覆盖时返回 `false`，不重复接收。`core/crates/persistence/store/src/Transaction.rs:2282` `core/crates/persistence/store/src/Transaction.rs:2303`
- `covered_by_initialization` — 按初始化覆盖（区间与逐字 ID 两表）判断操作是否已被封存。`core/crates/persistence/store/src/Transaction.rs:2477`
- `Form` — 要求实现 `migrate` 与 `apply_rule`。`core/crates/persistence/store/src/Transaction.rs:2486`
- `serialized_digest` — 用 `Sha256` 对序列化形式做摘要。`core/crates/persistence/store/src/Transaction.rs:1391`
- `operation_digest` — 对事务引用返回其内容哈希，否则对事务操作做摘要。`core/crates/persistence/store/src/Transaction.rs:72`
- `project` — 按 `local_columns` 剔除本地列，并把聊天表的 `pluginExtensions` 按 JSON 规范键序重编码后投影单行（承接已删除的 project_sql_table）。`core/crates/persistence/store/src/transaction/SqlState.rs:200`

## 调用链

1. `History` 的 `insert` 收录事务原文，同身份事务须与已存原文一致。`core/crates/persistence/store/src/Transaction.rs:1256`
2. History 的 `materialize` 先对基线做 `migrate_data` 再重放事务。`core/crates/persistence/store/src/Transaction.rs:1325`
3. 对高阶事务求有效视图，只允许修改目标事务的 `edits` 字段。`core/crates/persistence/store/src/Transaction.rs:1292`
4. Migrations 的 `migrate_transaction` 只对 `Target` 的 `Data` 的事务做迁移。`core/crates/persistence/store/src/Transaction.rs:1217`
5. `ordered` 按身份去重并按业务顺序排序，返回统一顺序的事务序列。`core/crates/persistence/store/src/Transaction.rs:94`
6. `Data` 的 `apply` 先在副本上应用全部 `edits`，全部成功后才整体提交。`core/crates/persistence/store/src/Transaction.rs:526`
7. 重放结果记入 `Replay`，含 `data`、`applied` 与 `pending` 三个字段。`core/crates/persistence/store/src/Transaction.rs:1380`
8. 两端以 `Manifest` 比较，`owner` 不一致时返回错误。`core/crates/persistence/store/src/Transaction.rs:1512`
9. 摘要相等时判定 `Equal`。`core/crates/persistence/store/src/Transaction.rs:1526`
10. 摘要不等时先按 `contentBytes`、再按 `revision`、`node` 的字典序选权威方。`core/crates/persistence/store/src/Transaction.rs:1530`
11. `compare` 在摘要相等时返回 `None`。`core/crates/persistence/store/src/Transaction.rs:1565`
12. `Correction` 合并两端 `covered`。`core/crates/persistence/store/src/Transaction.rs:1559` `core/crates/persistence/store/src/Transaction.rs:1573`
13. Snapshot 的 `replace` 以 `token` 做 CAS，期望 `token` 不符时返回 `false`。`core/crates/persistence/store/src/Transaction.rs:1456`
14. Snapshot 的 `replay` 只重放未被 `covered` 覆盖的事务。`core/crates/persistence/store/src/Transaction.rs:1476`
15. SQL 侧由 SqlDataset 的 `receive_initialization` 接收初始化事务，已覆盖的操作身份返回 `false`。`core/crates/persistence/store/src/Transaction.rs:2282` `core/crates/persistence/store/src/Transaction.rs:2303`
16. 提交快照时以 `token` 做 CAS，当前 `token` 与期望不符时返回 `false`。`core/crates/persistence/store/src/Transaction.rs:2424`

## 来源

- docs/transaction-model.md（345 行）
- docs/transaction-sync-contract.md（64 行）
- docs/sync-architecture.md（23 行）
- core/crates/persistence/store/src/Transaction.rs（2521 行）
- core/crates/persistence/store/src/lib.rs（93 行）
- core/crates/persistence/store/src/transaction/SqlState.rs（1208 行）
- 否定性结论核验方法（第72轮对新基线 4c0aed2 实测）：对 Transaction.rs 全文 grep File，命中 10、1557、1560、1829、1831、2274、2280、2285 八行——1556–1560 行为 transaction/FileIndex.rs 模块声明与 FileSource 重导出（full 特性门控，344 行，以 sync_file_sources 表为内容哈希建 live 文件索引，仅作 blob 引用来源）；10、1829、1831、2274、2280、2285 行为 RuntimeFileSyncStore 的 TransactionBlobs 租约、blob_files 与 requiredBlob 调用（为 SQL 初始化 blob 的文件同步仓储暂存引用，旧 readSqlInitialization 调用已无）。Backend 枚举仍只有 DataStore 与 Sql 两项，无文件载体分支；全文 grep merge 为 0 命中，equivalence 仅命中 1623、1641 两行注释，文档的 M 合并、迁移等价式逐步校验、J 检查点合并、resume_m、readOptional、内容判同在本文件内无对应函数，合并相关逻辑在 transaction/Compaction.rs（如 superseded 在 238 行），不在本文件内；全文 grep export 命中注释、prepare_chat_export 与一处错误字符串，导出范围记号在本文件内无对应实现；全文 grep retire 命中快照提交与封存的 retire 回调及 retired 标记写入，layout 退休映射为空效果在本文件内无对应实现。原契约文档的细节节与事务模型文档的实现入口行已在新基线删除，相关事实已改锚源码。
