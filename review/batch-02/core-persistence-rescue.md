---
title: 持久化——数据救援
module: core
platforms: [all]
sources: [core/crates/persistence/rescue/src/lib.rs, core/crates/persistence/rescue/src/archive.rs, core/crates/persistence/rescue/src/secrets.rs, docs/data-rescue.md]
date: 2026-11-11
---

# 持久化——数据救援

## 概述

- `DataRescue` 是离线便携式数据救援：不启动 Core 或数据库，直接操作 Host 拥有的存储（core/crates/persistence/rescue/src/lib.rs:1）（core/crates/persistence/rescue/src/lib.rs:98）
- 输入是 Host 选定的常规文件，输出是 ZIP 归档，清单以 `manifest.json` 条目写入归档（core/crates/persistence/rescue/src/archive.rs:72）
- 归档清单的 `format` 为 `operit.data-rescue`，`version` 为 1（core/crates/persistence/rescue/src/archive.rs:59）
- 恢复前对每个 payload 逐条调用 `read_payload` 验证（core/crates/persistence/rescue/src/archive.rs:161）
- 恢复先暂存全部文件，再由 `commit_restore` 一次发布（core/crates/persistence/rescue/src/lib.rs:220）
- 本 crate 不区分平台：布局由 Host 的 `layout` 提供（core/crates/persistence/rescue/src/lib.rs:72）
- 上游文档称原生布局为 `operit.files.v1`、浏览器布局为 `operit.browser.v1`（docs/data-rescue.md:20）
- 导出与检查逻辑已抽到与常规快照共享的 `archive` 模块，便携密钥由 `secrets` 模块处理（core/crates/persistence/rescue/src/archive.rs:15）（core/crates/persistence/rescue/src/secrets.rs:15）

## AI 速览

- `DataRescue` — 离线救援执行器，持 `host` 与 `archives`（core/crates/persistence/rescue/src/lib.rs:98）
- `RescueHost` — Host 存储契约：离线存储、独占访问与发布（core/crates/persistence/rescue/src/lib.rs:68）
- `RescueManifest` — 归档清单：`format`、`version`、`layout`、`files`、`metadata`（core/crates/persistence/rescue/src/lib.rs:59）
- `RescueFile` — 单个常规文件：`path`、`byte_length`、`sha256`（core/crates/persistence/rescue/src/lib.rs:50）
- `RescueProgress` — 维护阶段的已完成工作计数器（core/crates/persistence/rescue/src/lib.rs:24）
- `ArchiveIo` — Host 暂存到 ZIP 可寻址 I/O 的适配器（core/crates/persistence/rescue/src/lib.rs:305）
- `execute` — 按 `operation` 分发救援操作的主入口（core/crates/persistence/rescue/src/lib.rs:105）
- `export` — 流式导出 payload 与完整性清单（core/crates/persistence/rescue/src/lib.rs:140）
- `inspect` — 验证归档全部条目并返回清单（core/crates/persistence/rescue/src/lib.rs:196）
- `restore` — 验证归档、暂存全部文件、一次发布（core/crates/persistence/rescue/src/lib.rs:205）
- `verify_storage_manifest` — 按 Host 重验已暂存 payload（core/crates/persistence/rescue/src/lib.rs:154）
- `validate_path` — 路径边界校验（core/crates/persistence/rescue/src/lib.rs:242）
- `read_payload` — payload 流式校验（core/crates/persistence/rescue/src/archive.rs:171）
- `CHUNK_BYTES` — 64 KiB 分块单位（core/crates/persistence/rescue/src/lib.rs:17）
- `MAX_FILES` — 归档文件数上限 500_000（core/crates/persistence/rescue/src/lib.rs:19）
- `MAX_METADATA_BYTES` — manifest 上限 16 MiB（core/crates/persistence/rescue/src/lib.rs:18）
- archive 模块的 `write_archive` — 流式导出 payload 与完整性清单（core/crates/persistence/rescue/src/archive.rs:15）
- archive 模块的 `inspect_archive` — 验明清单成员、长度与 SHA-256（core/crates/persistence/rescue/src/archive.rs:115）
- archive 模块的 `read_payload` — 流式读单个 payload 并校验（core/crates/persistence/rescue/src/archive.rs:171）
- secrets 模块的 `read_secrets` — 只读已注册密钥（core/crates/persistence/rescue/src/secrets.rs:15）
- secrets 模块的 `restore_secrets` — 按归档精确替换已注册密钥（core/crates/persistence/rescue/src/secrets.rs:70）
- `SECRET_KEYS` — 两个注册键（core/crates/persistence/rescue/src/secrets.rs:8）
- 主入口：DataRescue 的 `execute`（core/crates/persistence/rescue/src/lib.rs:105）
- 数据流向：Host 选定文件 → ZIP 归档（`manifest.json` + `payload/`）→ 验后暂存 → Host 发布（core/crates/persistence/rescue/src/archive.rs:33）（core/crates/persistence/rescue/src/archive.rs:72）

## 核心机制

### 离线分发

- `describe` 与 `export` 分别委托给 Host 与 `export()`（core/crates/persistence/rescue/src/lib.rs:107）
- `beginUpload` 生成新 UUID 作 `archiveId`，`byteLength` 必填，长度为 0 拒绝（core/crates/persistence/rescue/src/lib.rs:110）
- `uploadChunk` 对 `bytes` 做 STANDARD 解码，超过 64 KiB 的块拒绝（core/crates/persistence/rescue/src/lib.rs:117）
- `sealUpload` 封存归档后返回 `byteLength`（core/crates/persistence/rescue/src/lib.rs:122）
- `inspect` 检查归档并返回其清单，`restore` 按请求中的归档标识恢复归档（core/crates/persistence/rescue/src/lib.rs:123）
- `resumeRestore` 委托给 `host.resume_restore()`，`verifyFiles` 先解析 manifest 再校验（core/crates/persistence/rescue/src/lib.rs:125）
- `discardArchive` 删除指定归档；未知 `operation` 报错（core/crates/persistence/rescue/src/lib.rs:132）

### 导出

- `export` 先创建导出归档，失败时删除归档（core/crates/persistence/rescue/src/lib.rs:142）
- 导出先上报 `scan` 阶段（core/crates/persistence/rescue/src/lib.rs:181）
- 再列出文件并按 `path` 排序（core/crates/persistence/rescue/src/archive.rs:24）
- 导出 ZIP 条目用 Deflate 压缩（core/crates/persistence/rescue/src/archive.rs:29）
- 导出文件写入 `payload/<path>` 条目（core/crates/persistence/rescue/src/archive.rs:33）
- 有明文偏好时用明文替代源内容，并按明文重算 `byte_length` 与 `sha256`（core/crates/persistence/rescue/src/archive.rs:36）
- 导出按 `CHUNK_BYTES` 分块读到 EOF 为止，短读不再报错（core/crates/persistence/rescue/src/archive.rs:45）
- 导出后 `byte_length` 改为实测复制字节数回写，源在导出期间增长或缩短均不报错（core/crates/persistence/rescue/src/archive.rs:56）
- 导出 manifest 的 `format` 为 `operit.data-rescue`，`version` 为 1，`layout` 与 `metadata` 由调用方传入（core/crates/persistence/rescue/src/archive.rs:59）
- manifest 的 `layout` 来自 `host.layout()`，`metadata` 来自 `host.describe()`（core/crates/persistence/rescue/src/lib.rs:183）（core/crates/persistence/rescue/src/archive.rs:18）
- manifest 序列化后超 16 MiB 拒绝导出（core/crates/persistence/rescue/src/archive.rs:67）
- `export` 返回 `archiveId`、`byteLength`、`fileReference`、`fileCount`（core/crates/persistence/rescue/src/lib.rs:180）（core/crates/persistence/rescue/src/lib.rs:192）
- `finalizeExport` 阶段共 3 个计项（core/crates/persistence/rescue/src/archive.rs:70）

### 检查

- `inspect` 先封存归档；条目数为 0 或超 `MAX_FILES + 1` 拒绝（core/crates/persistence/rescue/src/archive.rs:87）（core/crates/persistence/rescue/src/archive.rs:115）
- `inspect` 拒绝加密条目、重复条目、目录与符号链接条目（core/crates/persistence/rescue/src/archive.rs:115）
- `manifest.json` 超 16 MiB 时拒绝（core/crates/persistence/rescue/src/archive.rs:123）
- `inspect` 要求 `format` 为 `operit.data-rescue` 且 `version` 为 1（core/crates/persistence/rescue/src/archive.rs:115）（core/crates/persistence/rescue/src/archive.rs:136）
- `inspect` 要求 `layout` 与 `host.layout()` 一致（core/crates/persistence/rescue/src/archive.rs:139）（core/crates/persistence/rescue/src/lib.rs:199）
- 归档条目集合与 manifest 精确一致：`manifest.json` 加全部 `payload/<path>`（core/crates/persistence/rescue/src/archive.rs:143）（core/crates/persistence/rescue/src/archive.rs:151）
- 对每个 payload 逐条调用 `read_payload` 验证（core/crates/persistence/rescue/src/archive.rs:161）

### 恢复

- `restore` 先 `inspect`，再建新 UUID 作 `restore_id`；`begin_restore` 失败时丢弃暂存（core/crates/persistence/rescue/src/lib.rs:207）
- `restore` 暂存失败时丢弃暂存，清理失败时把两段错误拼进返回（core/crates/persistence/rescue/src/lib.rs:217）
- `restore` 暂存全部文件后调用 `commit_restore` 发布（core/crates/persistence/rescue/src/lib.rs:220）
- `stage_restore` 每文件先验证 payload，再边验边写，写完调 `finish_restore_file`（core/crates/persistence/rescue/src/lib.rs:224）（core/crates/persistence/rescue/src/lib.rs:230）
- 中断的发布只由显式恢复推进：`resume_restore` 从 Host 维护日志恢复（core/crates/persistence/rescue/src/lib.rs:92）

### 校验与边界

- `validate_path` 拒绝空路径、超 4096 字节、含反斜杠、冒号或空字节、含空段、`.` 或 `..` 的路径（core/crates/persistence/rescue/src/lib.rs:242）
- `validate_files` 要求 `sha256` 为 64 位十六进制，拒绝重复路径与祖先重叠（core/crates/persistence/rescue/src/lib.rs:256）
- `validate_source_files` 在摘要计算前验源路径，检查文件数不超过 `MAX_FILES` 上限、路径合法、路径不重复、祖先路径不重叠四类，不验长度与哈希（core/crates/persistence/rescue/src/lib.rs:269）
- `validate_ancestors` 按 `/` 切分逐段查，祖先与子路径共存时拒绝（core/crates/persistence/rescue/src/lib.rs:280）
- `read_payload` 用 `CHUNK_BYTES` 大小的缓冲流式读，累计用 `checked_add` 防溢出（core/crates/persistence/rescue/src/archive.rs:171）（core/crates/persistence/rescue/src/archive.rs:181）（core/crates/persistence/rescue/src/archive.rs:188）
- 累计超声明 `byte_length` 时拒绝；结束时总长与 `sha256` 一致（core/crates/persistence/rescue/src/archive.rs:191）（core/crates/persistence/rescue/src/archive.rs:196）
- `verify_storage_manifest` 要求 format、version、layout 三者一致，否则拒绝（core/crates/persistence/rescue/src/lib.rs:155）
- 校验暂存 payload 时短读报错：暂存 payload 被截断（core/crates/persistence/rescue/src/lib.rs:167）
- 校验时在文件末尾多读 1 字节，非空或哈希不符时报完整性失败（core/crates/persistence/rescue/src/lib.rs:172）
- `archiveId` 只接受能解析为 UUID 的标识（core/crates/persistence/rescue/src/lib.rs:296）
- 请求缺失字符串字段时报错（core/crates/persistence/rescue/src/lib.rs:291）

### 进度

- `RescueProgress` 只在对应工作成功后推进，并向 Host 上报（core/crates/persistence/rescue/src/lib.rs:24）（core/crates/persistence/rescue/src/lib.rs:36）
- `scan` 阶段上报文件枚举，`total` 未知，单位 `files`（core/crates/persistence/rescue/src/lib.rs:181）（core/crates/persistence/rescue/src/lib.rs:27）
- `export` 阶段按源字节计量（core/crates/persistence/rescue/src/archive.rs:30）
- `finalizeExport` 阶段共 3 个计项（core/crates/persistence/rescue/src/archive.rs:70）
- `readManifest` 阶段按归档条目数计量（core/crates/persistence/rescue/src/archive.rs:90）
- `verifyArchive` 阶段按 payload 总字节计量（core/crates/persistence/rescue/src/archive.rs:155）
- `verifyRestored` 阶段按 payload 总字节计量（core/crates/persistence/rescue/src/lib.rs:159）
- `restore` 阶段按 payload 总字节计量（core/crates/persistence/rescue/src/lib.rs:227）

### 归档 I/O

- `ArchiveIo` 把 Host 暂存适配为标准 ZIP 可寻址 I/O（core/crates/persistence/rescue/src/lib.rs:305）
- `ArchiveIo` 读按 `CHUNK_BYTES` 封顶，短读报暂存归档截断（core/crates/persistence/rescue/src/lib.rs:315）
- `ArchiveIo` 写按 `CHUNK_BYTES` 分块提交给 Host（core/crates/persistence/rescue/src/lib.rs:327）
- `ArchiveIo` 的 `flush` 是空操作，持久化交给归档封存（core/crates/persistence/rescue/src/lib.rs:335）
- `ArchiveIo` 的 `seek` 拒绝溢出与负向定位（core/crates/persistence/rescue/src/lib.rs:339）

### 共享模块

- 导出与检查的 ZIP 读写、清单校验与 payload 校验由 `archive` 模块提供，与常规快照共享（core/crates/persistence/rescue/src/archive.rs:15）（docs/data-rescue.md:22）
- 常规快照用 `operit.runtime.v1` 布局，范围仍是运行时目录加 `system/host-secrets.json`（docs/data-rescue.md:22）
- 便携密钥只有两个注册键：`operit.preferences.encryption_key.v1` 与 `market.github-oauth-pending`（core/crates/persistence/rescue/src/secrets.rs:8）
- 导出只读已注册密钥，导入先验密钥再精确替换（core/crates/persistence/rescue/src/secrets.rs:15）（core/crates/persistence/rescue/src/secrets.rs:70）

### 测试

- 内置测试覆盖路径边界拒绝（core/crates/persistence/rescue/src/lib.rs:357）
- 内置测试覆盖无效 sha256 摘要拒绝（core/crates/persistence/rescue/src/lib.rs:369）
- 内置测试覆盖路径前缀碰撞拒绝（core/crates/persistence/rescue/src/lib.rs:375）

## 关键符号

- `DataRescue` — 离线救援执行器（core/crates/persistence/rescue/src/lib.rs:98）
- `RescueHost` — Host 存储契约（core/crates/persistence/rescue/src/lib.rs:68）
- `RescueManifest` — 归档清单（core/crates/persistence/rescue/src/lib.rs:59）
- `RescueFile` — 单个常规文件（core/crates/persistence/rescue/src/lib.rs:50）
- `RescueProgress` — 阶段进度计数器（core/crates/persistence/rescue/src/lib.rs:24）
- `ArchiveIo` — Host 暂存到 ZIP I/O 的适配器（core/crates/persistence/rescue/src/lib.rs:305）
- `CHUNK_BYTES` — 64 KiB 分块单位（core/crates/persistence/rescue/src/lib.rs:17）
- `MAX_METADATA_BYTES` — manifest 上限 16 MiB（core/crates/persistence/rescue/src/lib.rs:18）
- `MAX_FILES` — 归档文件数上限 500_000（core/crates/persistence/rescue/src/lib.rs:19）
- `payload_bytes` — `checked_add` 累加 payload 总字节（core/crates/persistence/rescue/src/lib.rs:43）
- `validate_path` — 路径边界校验（core/crates/persistence/rescue/src/lib.rs:242）
- `validate_files` — manifest 记录校验（core/crates/persistence/rescue/src/lib.rs:251）
- `validate_ancestors` — 祖先路径重叠校验（core/crates/persistence/rescue/src/lib.rs:278）
- `read_payload` — payload 流式校验（core/crates/persistence/rescue/src/archive.rs:171）
- `archive_id` — 只接受 UUID 标识（core/crates/persistence/rescue/src/lib.rs:295）

## 调用链

### 导出

1. `execute` 收到 `operation` 为 `export` 的请求（core/crates/persistence/rescue/src/lib.rs:108）
2. `export` 生成新 UUID 并创建导出归档（core/crates/persistence/rescue/src/lib.rs:142）
3. `write_export` 上报 `scan`，列出文件并按 `path` 排序（core/crates/persistence/rescue/src/lib.rs:181）
4. 逐文件写入 `payload/<path>`，有明文偏好时用明文替代（core/crates/persistence/rescue/src/archive.rs:36）
5. 写 `manifest.json`，超 16 MiB 拒绝（core/crates/persistence/rescue/src/archive.rs:72）
6. 封存归档并返回 `archiveId`、`byteLength`、`fileReference`、`fileCount`（core/crates/persistence/rescue/src/lib.rs:192）

### 检查

1. `inspect` 先封存归档（core/crates/persistence/rescue/src/lib.rs:197）
2. 条目数为 0 或超 `MAX_FILES + 1` 时拒绝（core/crates/persistence/rescue/src/archive.rs:87）
3. 逐条目检查加密、重复、目录与符号链接（core/crates/persistence/rescue/src/archive.rs:101）
4. 读 `manifest.json` 并验 format、version、layout（core/crates/persistence/rescue/src/archive.rs:122）（core/crates/persistence/rescue/src/archive.rs:136）
5. 核对条目集合与 manifest 精确一致（core/crates/persistence/rescue/src/archive.rs:151）
6. 对每个 payload 逐条调用 `read_payload` 验证（core/crates/persistence/rescue/src/archive.rs:161）

### 恢复

1. `execute` 收到 `restore`，先 `inspect` 归档（core/crates/persistence/rescue/src/lib.rs:105）（core/crates/persistence/rescue/src/lib.rs:124）
2. 建新 UUID 作 `restore_id` 并调 `begin_restore`（core/crates/persistence/rescue/src/lib.rs:207）
3. `stage_restore` 逐文件验证并写入隔离目的地（core/crates/persistence/rescue/src/lib.rs:224）
4. `commit_restore` 发布暂存导入（core/crates/persistence/rescue/src/lib.rs:220）

### 上传

1. `beginUpload` 生成 `archiveId` 并创建归档（core/crates/persistence/rescue/src/lib.rs:110）
2. `uploadChunk` 按 base64 块追加，每块不超 64 KiB（core/crates/persistence/rescue/src/lib.rs:117）
3. `sealUpload` 封存后返回 `byteLength`（core/crates/persistence/rescue/src/lib.rs:122）
4. `inspect` 或 `restore` 接手已封存归档（core/crates/persistence/rescue/src/lib.rs:123）

## 来源

- `core/crates/persistence/rescue/src/lib.rs` — seed，377 行，已全读；`archive.rs`（255 行）与 `secrets.rs`（162 行）为同 crate 新模块，事实引用均出自这三个文件。
- `docs/data-rescue.md` — 交叉引用：上游文档描述各平台入口与布局；本页事实以 lib.rs 为准，文档中的布局名与入口不在本 crate 内定义。
