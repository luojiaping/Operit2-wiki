---
title: 持久化——数据救援
module: core
platforms: [all]
sources: [core/crates/persistence/rescue/src/lib.rs, core/crates/persistence/rescue/src/archive.rs, core/crates/persistence/rescue/src/secrets.rs, core/crates/persistence/rescue/src/snapshot.rs, hosts/common/operit-host-data-rescue/src/lib.rs, hosts/web/src/data_rescue.rs, core/crates/runtime/application/src/data/backup/RawSnapshotBackupManager.rs]
date: 2026-11-11
---

# 持久化——数据救援

## 概述

- `DataRescue` 是离线便携式数据救援：不启动 Core 或数据库，直接操作 Host 拥有的存储（core/crates/persistence/rescue/src/lib.rs:1）（core/crates/persistence/rescue/src/lib.rs:108）
- 输入是 Host 选定的常规文件，输出是 ZIP 归档，清单以 `manifest.json` 条目写入归档（core/crates/persistence/rescue/src/archive.rs:123）
- 归档清单的 `format` 为 `operit.data-rescue`，`version` 为 1（core/crates/persistence/rescue/src/archive.rs:110）
- 恢复前对每个 payload 逐条调用 `read_payload` 验证（core/crates/persistence/rescue/src/archive.rs:212）
- 恢复先暂存全部文件，再由 `commit_restore` 一次发布（core/crates/persistence/rescue/src/lib.rs:224）
- 本 crate 不区分平台：布局由 Host 的 `layout` 提供（core/crates/persistence/rescue/src/lib.rs:74）
- identity 快照布局统一为 `operit.runtime.v1`（core/crates/persistence/rescue/src/snapshot.rs:5）：原生 Host 有 identity 时用该布局、无 identity 时为 `operit.files.v1`（hosts/common/operit-host-data-rescue/src/lib.rs:1110），浏览器 Host 同用 `operit.runtime.v1`（hosts/web/src/data_rescue.rs:100）
- 导出与检查逻辑已抽到与常规快照共享的 `archive` 模块，便携密钥由 `secrets` 模块处理（core/crates/persistence/rescue/src/archive.rs:15）（core/crates/persistence/rescue/src/secrets.rs:15）

## AI 速览

- `DataRescue` — 离线救援执行器，持 `host` 与 `archives`（core/crates/persistence/rescue/src/lib.rs:108）
- `RescueHost` — Host 存储契约：离线存储、独占访问与发布（core/crates/persistence/rescue/src/lib.rs:70）
- `RescueManifest` — 归档清单：`format`、`version`、`layout`、`files`、`metadata`（core/crates/persistence/rescue/src/lib.rs:61）
- `RescueFile` — 单个常规文件：`path`、`byte_length`、`sha256`（core/crates/persistence/rescue/src/lib.rs:52）
- `RescueProgress` — 维护阶段的已完成工作计数器（core/crates/persistence/rescue/src/lib.rs:26）
- `ArchiveIo` — Host 暂存到 ZIP 可寻址 I/O 的适配器（core/crates/persistence/rescue/src/lib.rs:342）
- `execute` — 按 `operation` 分发救援操作的主入口（core/crates/persistence/rescue/src/lib.rs:115）
- `export` — 流式导出 payload 与完整性清单（core/crates/persistence/rescue/src/lib.rs:151）
- `inspect` — 验证归档全部条目并返回清单（core/crates/persistence/rescue/src/lib.rs:200）
- `restore` — 验证归档、暂存全部文件、一次发布（core/crates/persistence/rescue/src/lib.rs:209）
- `verify_storage_manifest` — 按 Host 重验已暂存 payload（core/crates/persistence/rescue/src/lib.rs:158）
- `validate_path` — 路径边界校验（core/crates/persistence/rescue/src/lib.rs:246）
- `read_payload` — payload 流式校验（core/crates/persistence/rescue/src/archive.rs:222）
- `CHUNK_BYTES` — 64 KiB 分块单位（core/crates/persistence/rescue/src/lib.rs:19）
- `MAX_FILES` — 归档文件数上限 500_000（core/crates/persistence/rescue/src/lib.rs:21）
- `MAX_METADATA_BYTES` — manifest 上限 16 MiB（core/crates/persistence/rescue/src/lib.rs:20）
- archive 模块的 `write_archive` — 流式导出 payload 与完整性清单（core/crates/persistence/rescue/src/archive.rs:15）
- archive 模块的 `inspect_archive` — 验明清单成员、长度与 SHA-256（core/crates/persistence/rescue/src/archive.rs:166）
- archive 模块的 `read_payload` — 流式读单个 payload 并校验（core/crates/persistence/rescue/src/archive.rs:222）
- secrets 模块的 `read_secrets` — 只读已注册密钥（core/crates/persistence/rescue/src/secrets.rs:15）
- secrets 模块的 `restore_secrets` — 按归档精确替换已注册密钥（core/crates/persistence/rescue/src/secrets.rs:70）
- `SECRET_KEYS` — 两个注册键（core/crates/persistence/rescue/src/secrets.rs:8）
- 主入口：DataRescue 的 `execute`（core/crates/persistence/rescue/src/lib.rs:115）
- 数据流向：Host 选定文件 → ZIP 归档（`manifest.json` + `payload/`）→ 验后暂存 → Host 发布（core/crates/persistence/rescue/src/archive.rs:63）（core/crates/persistence/rescue/src/archive.rs:123）

## 核心机制

### 离线分发

- `describe` 与 `export` 分别委托给 Host 与 `export()`（core/crates/persistence/rescue/src/lib.rs:117）
- `beginUpload` 生成新 UUID 作 `archiveId`，`byteLength` 必填，长度为 0 拒绝（core/crates/persistence/rescue/src/lib.rs:119）
- `uploadChunk` 对 `bytes` 做 STANDARD 解码，超过 64 KiB 的块拒绝（core/crates/persistence/rescue/src/lib.rs:126）
- `sealUpload` 封存归档后返回 `byteLength`（core/crates/persistence/rescue/src/lib.rs:132）
- `inspect` 检查归档并返回其清单，`restore` 按请求中的归档标识恢复归档（core/crates/persistence/rescue/src/lib.rs:133）
- `resumeRestore` 委托给 `host.resume_restore()`，`verifyFiles` 先解析 manifest 再校验（core/crates/persistence/rescue/src/lib.rs:135）
- `discardArchive` 删除指定归档；未知 `operation` 报错（core/crates/persistence/rescue/src/lib.rs:142）

### 导出

- `export` 先创建导出归档，失败时删除归档，异步导出被取消时析构清理也会删除未封存归档（core/crates/persistence/rescue/src/lib.rs:151）
- 导出先上报 `scan` 阶段（core/crates/persistence/rescue/src/lib.rs:185）
- 再列出文件并按 `path` 排序（core/crates/persistence/rescue/src/archive.rs:44）
- 导出 ZIP 条目用 Deflate 压缩（core/crates/persistence/rescue/src/archive.rs:49）
- 导出文件写入 `payload/<path>` 条目（core/crates/persistence/rescue/src/archive.rs:63）
- 有明文偏好时用明文替代源内容，并按明文重算 `byte_length` 与 `sha256`（core/crates/persistence/rescue/src/archive.rs:66）
- 导出按 `CHUNK_BYTES` 分块读到 EOF 为止，短读不再报错（core/crates/persistence/rescue/src/archive.rs:76）
- 导出后 `byte_length` 改为实测复制字节数回写，源在导出期间增长或缩短均不报错（core/crates/persistence/rescue/src/archive.rs:98）
- 导出 manifest 的 `format` 为 `operit.data-rescue`，`version` 为 1，`layout` 与 `metadata` 由调用方传入（core/crates/persistence/rescue/src/archive.rs:110）
- manifest 的 `layout` 来自 `host.layout()`，`metadata` 来自 `host.export_metadata`（core/crates/persistence/rescue/src/lib.rs:188）
- manifest 序列化后超 16 MiB 拒绝导出（core/crates/persistence/rescue/src/archive.rs:118）
- `export` 返回 `archiveId`、`byteLength`、`fileReference`、`fileCount`（core/crates/persistence/rescue/src/lib.rs:184）（core/crates/persistence/rescue/src/lib.rs:196）
- `finalizeExport` 阶段共 3 个计项（core/crates/persistence/rescue/src/archive.rs:121）

### 检查

- `inspect` 先封存归档；条目数为 0 或超 `MAX_FILES + 1` 拒绝（core/crates/persistence/rescue/src/archive.rs:138）（core/crates/persistence/rescue/src/archive.rs:166）
- `inspect` 拒绝加密条目、重复条目、目录与符号链接条目（core/crates/persistence/rescue/src/archive.rs:166）
- `manifest.json` 超 16 MiB 时拒绝（core/crates/persistence/rescue/src/archive.rs:174）
- `inspect` 要求 `format` 为 `operit.data-rescue` 且 `version` 为 1（core/crates/persistence/rescue/src/archive.rs:166）（core/crates/persistence/rescue/src/archive.rs:187）
- `inspect` 要求 `layout` 与 `host.layout()` 一致（core/crates/persistence/rescue/src/archive.rs:190）（core/crates/persistence/rescue/src/lib.rs:203）
- 归档条目集合与 manifest 精确一致：`manifest.json` 加全部 `payload/<path>`（core/crates/persistence/rescue/src/archive.rs:194）（core/crates/persistence/rescue/src/archive.rs:202）
- 对每个 payload 逐条调用 `read_payload` 验证（core/crates/persistence/rescue/src/archive.rs:212）

### 恢复

- `restore` 先 `inspect`，再建新 UUID 作 `restore_id`；`begin_restore` 失败时丢弃暂存（core/crates/persistence/rescue/src/lib.rs:211）
- `restore` 暂存失败时丢弃暂存，清理失败时把两段错误拼进返回（core/crates/persistence/rescue/src/lib.rs:221）
- `restore` 暂存全部文件后调用 `commit_restore` 发布（core/crates/persistence/rescue/src/lib.rs:224）
- `stage_restore` 每文件先验证 payload，再边验边写，写完调 `finish_restore_file`（core/crates/persistence/rescue/src/lib.rs:228）（core/crates/persistence/rescue/src/lib.rs:234）
- 中断的发布只由显式恢复推进：`resume_restore` 从 Host 维护日志恢复（core/crates/persistence/rescue/src/lib.rs:98）

### 校验与边界

- `validate_path` 拒绝空路径、超 4096 字节、含反斜杠、冒号或空字节、含空段、`.` 或 `..` 的路径（core/crates/persistence/rescue/src/lib.rs:246）
- `validate_files` 要求 `sha256` 为 64 位十六进制，拒绝重复路径与祖先重叠（core/crates/persistence/rescue/src/lib.rs:260）
- `validate_source_files` 在摘要计算前验源路径，检查文件数不超过 `MAX_FILES` 上限、路径合法、路径不重复、祖先路径不重叠四类，不验长度与哈希（core/crates/persistence/rescue/src/lib.rs:273）
- `validate_ancestors` 按 `/` 切分逐段查，祖先与子路径共存时拒绝（core/crates/persistence/rescue/src/lib.rs:284）
- `read_payload` 用 `CHUNK_BYTES` 大小的缓冲流式读，累计用 `checked_add` 防溢出（core/crates/persistence/rescue/src/archive.rs:222）（core/crates/persistence/rescue/src/archive.rs:232）（core/crates/persistence/rescue/src/archive.rs:239）
- 累计超声明 `byte_length` 时拒绝；结束时总长与 `sha256` 一致（core/crates/persistence/rescue/src/archive.rs:241）（core/crates/persistence/rescue/src/archive.rs:247）
- `verify_storage_manifest` 要求 format、version、layout 三者一致，否则拒绝（core/crates/persistence/rescue/src/lib.rs:159）
- 校验暂存 payload 时短读报错：暂存 payload 被截断（core/crates/persistence/rescue/src/lib.rs:171）
- 校验时在文件末尾多读 1 字节，非空或哈希不符时报完整性失败（core/crates/persistence/rescue/src/lib.rs:176）
- `archiveId` 只接受能解析为 UUID 的标识（core/crates/persistence/rescue/src/lib.rs:300）
- 请求缺失字符串字段时报错（core/crates/persistence/rescue/src/lib.rs:295）

### 进度

- `RescueProgress` 只在对应工作成功后推进，并向 Host 上报（core/crates/persistence/rescue/src/lib.rs:26）（core/crates/persistence/rescue/src/lib.rs:38）
- `scan` 阶段上报文件枚举，`total` 未知，单位 `files`（core/crates/persistence/rescue/src/lib.rs:185）（core/crates/persistence/rescue/src/lib.rs:29）
- `export` 阶段按源字节计量（core/crates/persistence/rescue/src/archive.rs:50）
- `finalizeExport` 阶段共 3 个计项（core/crates/persistence/rescue/src/archive.rs:121）
- `readManifest` 阶段按归档条目数计量（core/crates/persistence/rescue/src/archive.rs:141）
- `verifyArchive` 阶段按 payload 总字节计量（core/crates/persistence/rescue/src/archive.rs:206）
- `verifyRestored` 阶段按 payload 总字节计量（core/crates/persistence/rescue/src/lib.rs:163）
- `restore` 阶段按 payload 总字节计量（core/crates/persistence/rescue/src/lib.rs:231）

### 归档 I/O

- `ArchiveIo` 是公开结构体，把 Host 暂存适配为标准 ZIP 可寻址 I/O（core/crates/persistence/rescue/src/lib.rs:342）
- `ArchiveIo` 读按 `CHUNK_BYTES` 封顶，短读报暂存归档截断（core/crates/persistence/rescue/src/lib.rs:364）
- `ArchiveIo` 写按 `CHUNK_BYTES` 分块提交给 Host（core/crates/persistence/rescue/src/lib.rs:376）
- `ArchiveIo` 的 `flush` 是空操作，持久化交给归档封存（core/crates/persistence/rescue/src/lib.rs:384）
- `ArchiveIo` 的 `seek` 拒绝溢出、负向定位与超出归档长度的定位（core/crates/persistence/rescue/src/lib.rs:388）

### 共享模块

- 导出与检查的 ZIP 读写、清单校验与 payload 校验由 `archive` 模块提供，与常规快照共享（core/crates/persistence/rescue/src/archive.rs:15）（core/crates/runtime/application/src/data/backup/RawSnapshotBackupManager.rs:67）
- 常规快照用 `operit.runtime.v1` 布局（core/crates/persistence/rescue/src/snapshot.rs:5），范围仍是运行时目录（core/crates/runtime/application/src/data/backup/RawSnapshotBackupManager.rs:57）加 `system/host-secrets.json`（core/crates/persistence/rescue/src/secrets.rs:7）
- 便携密钥只有两个注册键：`operit.preferences.encryption_key.v1` 与 `market.github-oauth-pending`（core/crates/persistence/rescue/src/secrets.rs:8）
- 导出只读已注册密钥，导入先验密钥再精确替换（core/crates/persistence/rescue/src/secrets.rs:15）（core/crates/persistence/rescue/src/secrets.rs:70）

### 测试

- 内置测试覆盖路径边界拒绝（core/crates/persistence/rescue/src/lib.rs:407）
- 内置测试覆盖无效 sha256 摘要拒绝（core/crates/persistence/rescue/src/lib.rs:419）
- 内置测试覆盖路径前缀碰撞拒绝（core/crates/persistence/rescue/src/lib.rs:425）

## 关键符号

- `DataRescue` — 离线救援执行器（core/crates/persistence/rescue/src/lib.rs:108）
- `RescueHost` — Host 存储契约（core/crates/persistence/rescue/src/lib.rs:70）
- `RescueManifest` — 归档清单（core/crates/persistence/rescue/src/lib.rs:61）
- `RescueFile` — 单个常规文件（core/crates/persistence/rescue/src/lib.rs:52）
- `RescueProgress` — 阶段进度计数器（core/crates/persistence/rescue/src/lib.rs:26）
- `ArchiveIo` — Host 暂存到 ZIP I/O 的适配器（core/crates/persistence/rescue/src/lib.rs:342）
- `CHUNK_BYTES` — 64 KiB 分块单位（core/crates/persistence/rescue/src/lib.rs:19）
- `MAX_METADATA_BYTES` — manifest 上限 16 MiB（core/crates/persistence/rescue/src/lib.rs:20）
- `MAX_FILES` — 归档文件数上限 500_000（core/crates/persistence/rescue/src/lib.rs:21）
- `payload_bytes` — `checked_add` 累加 payload 总字节（core/crates/persistence/rescue/src/lib.rs:45）
- `validate_path` — 路径边界校验（core/crates/persistence/rescue/src/lib.rs:246）
- `validate_files` — manifest 记录校验（core/crates/persistence/rescue/src/lib.rs:255）
- `validate_ancestors` — 祖先路径重叠校验（core/crates/persistence/rescue/src/lib.rs:282）
- `read_payload` — payload 流式校验（core/crates/persistence/rescue/src/archive.rs:222）
- `archive_id` — 只接受 UUID 标识（core/crates/persistence/rescue/src/lib.rs:299）

## 调用链

### 导出

1. `execute` 收到 `operation` 为 `export` 的请求（core/crates/persistence/rescue/src/lib.rs:118）
2. `export` 生成新 UUID 并创建导出归档（core/crates/persistence/rescue/src/lib.rs:151）
3. `write_export` 上报 `scan`，列出文件并按 `path` 排序（core/crates/persistence/rescue/src/lib.rs:185）
4. 逐文件写入 `payload/<path>`，有明文偏好时用明文替代（core/crates/persistence/rescue/src/archive.rs:66）
5. 写 `manifest.json`，超 16 MiB 拒绝（core/crates/persistence/rescue/src/archive.rs:123）
6. 封存归档并返回 `archiveId`、`byteLength`、`fileReference`、`fileCount`（core/crates/persistence/rescue/src/lib.rs:196）

### 检查

1. `inspect` 先封存归档（core/crates/persistence/rescue/src/lib.rs:201）
2. 条目数为 0 或超 `MAX_FILES + 1` 时拒绝（core/crates/persistence/rescue/src/archive.rs:138）
3. 逐条目检查加密、重复、目录与符号链接（core/crates/persistence/rescue/src/archive.rs:101）
4. 读 `manifest.json` 并验 format、version、layout（core/crates/persistence/rescue/src/archive.rs:173）（core/crates/persistence/rescue/src/archive.rs:187）
5. 核对条目集合与 manifest 精确一致（core/crates/persistence/rescue/src/archive.rs:202）
6. 对每个 payload 逐条调用 `read_payload` 验证（core/crates/persistence/rescue/src/archive.rs:212）

### 恢复

1. `execute` 收到 `restore`，先 `inspect` 归档（core/crates/persistence/rescue/src/lib.rs:115）（core/crates/persistence/rescue/src/lib.rs:134）
2. 建新 UUID 作 `restore_id` 并调 `begin_restore`（core/crates/persistence/rescue/src/lib.rs:211）
3. `stage_restore` 逐文件验证并写入隔离目的地（core/crates/persistence/rescue/src/lib.rs:228）
4. `commit_restore` 发布暂存导入（core/crates/persistence/rescue/src/lib.rs:224）

### 上传

1. `beginUpload` 生成 `archiveId` 并创建归档（core/crates/persistence/rescue/src/lib.rs:119）
2. `uploadChunk` 按 base64 块追加，每块不超 64 KiB（core/crates/persistence/rescue/src/lib.rs:126）
3. `sealUpload` 封存后返回 `byteLength`（core/crates/persistence/rescue/src/lib.rs:132）
4. `inspect` 或 `restore` 接手已封存归档（core/crates/persistence/rescue/src/lib.rs:133）

## 来源

- `core/crates/persistence/rescue/src/lib.rs` — seed，427 行，已全读；`archive.rs`（345 行）与 `secrets.rs`（162 行）为同 crate 模块，事实引用均出自这三个文件；`snapshot.rs`（80 行）仅引用 identity 快照布局定义行。
- `hosts/common/operit-host-data-rescue/src/lib.rs`（1670 行）与 `hosts/web/src/data_rescue.rs`（154 行）— 交叉引用：仅引用原生与浏览器布局定义行。
- `core/crates/runtime/application/src/data/backup/RawSnapshotBackupManager.rs`（842 行）— 交叉引用：仅引用常规快照布局、范围与共享 `archive` 调用行。
