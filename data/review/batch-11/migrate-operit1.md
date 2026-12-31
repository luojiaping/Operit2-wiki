---
title: 从 Operit1 迁移
module: dev
platforms: [all]
sources: 19
date: 2026-11-11
---

## 概述

- Operit2 把迁移视作个人设备连续性的一部分，CLI 提供身份、存储路径、快照导出与恢复、备份检查入口。`README.md:86`
- 快照、配置与身份数据的确切范围由当前命令帮助与格式版本决定。`README.md:91`
- 活动进程与实时会话留在原节点，有备份不等于全部运行时状态已能无缝迁移。`README.md:91`
- Operit2 处于 Preview 阶段，底层结构、数据格式、插件契约与跨设备工作流仍会发生 breaking change。`README.md:15`
- 详细的 Operit1→Operit2 FAQ 在 Operit-wiki 附录草稿里，本页不重写，只写 CLI 入口与边界。wiki-drafts/appendix-operit1-to-operit2-faq.md:2
- 导入器的结构细节见 [[core-runtime-data|Runtime——数据与插件宿主]]。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:417`

## AI 速览

- `import_operit1_snapshot` — 导入 Operit1 快照的 CLI 处理函数，先预检再写入。`apps/cli/src/cli/transfer.rs:410`
- `inspectOperit1Snapshot` — 服务层预检入口，读快照返回导入前预览。`core/crates/runtime/application/src/services/SnapshotImportManager.rs:394`
- `importOperit1Snapshot` — 服务层导入入口，按所选部分导入一份密封快照（未指定则全部七部分）并发布进度事件。`core/crates/runtime/application/src/services/SnapshotImportManager.rs:419` `core/crates/runtime/application/src/services/SnapshotImportManager.rs:419`
- `Operit1SnapshotPreview` — 导入前预览，含聊天数、消息数、文件数与 `issues`。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:122` `core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:134`
- `Operit1SnapshotImportResult` — 导入结果，含可选 `modelConfig`、`completedSections`、`issues` 与聊天、消息、记忆、文件计数。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:148`
- `Operit1RoomSchemaVersion` — 源 schema 枚举，含 `V10`、`V20`、`V21` 三个变体，目标 SQLite 迁移属于 store 层。`core/crates/runtime/application/src/data/backup/Operit1RoomSchemaMigration.rs:9`
- `exportToBackupDir` — Operit1 侧导出快照的入口。（一代）app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt:105
- 主入口函数：`import_operit1_snapshot`。`apps/cli/src/cli/transfer.rs:410`
- 数据流向：Operit1 快照包 → 预检 → 所选部分（模型配置、语音、偏好、文件、角色和记忆、聊天、统计）→ Operit2 运行时存储。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:492`

## 核心机制

### 快照检查与导入

- `operit2 cli backup inspect-operit1-snapshot <snapshot-zip-path>` 调用 `inspectOperit1Snapshot` 做导入前预检。`apps/cli/src/cli/transfer.rs:233`
- `operit2 cli import operit1-snapshot <snapshot-zip-path>` 由 `import_operit1_snapshot` 处理。`apps/cli/src/cli/transfer.rs:169`
- 导入时先调 `inspectOperit1Snapshot` 预览，再调 `importOperit1Snapshot` 并传 `None` 写入全部部分。`apps/cli/src/cli/transfer.rs:416`
- CLI 的 import 子命令分发到 `run_import_command`，backup 子命令分发到 `run_backup_command`。`apps/cli/src/cli/mod.rs:190`
- 预检输出打印 Package、Chats、Messages 三项计数。`apps/cli/src/cli/transfer.rs:240`
- 预检输出打印 `Detected domains`，即源快照中检测到的数据域。`apps/cli/src/cli/transfer.rs:248`
- Detected domains 收集 `model_configs`、`chat_history` 等数据域。`core/crates/runtime/application/src/data/backup/operit1/Operit1ModelMigration.rs:161`
- 预检输出打印模型配置数，逐个列出模型配置名与 configId。`apps/cli/src/cli/transfer.rs:250`
- 预检输出逐个打印 datastore 文件名与 key 数。`apps/cli/src/cli/transfer.rs:255`
- 导入输出打印 Imported chats、Imported messages、Imported memories、Imported files、Imported external files、Imported workspaces 六项计数。`apps/cli/src/cli/transfer.rs:429`
- 导入输出逐条打印 Import issue，汇总结果 `issues` 与模型配置 `skippedFields`。`apps/cli/src/cli/transfer.rs:435`
- 快照格式版本 `FORMAT_VERSION` 为 1。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:13`
- 清单条目 `ENTRY_MANIFEST` 为 manifest.json。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:14`
- `ENTRY_MODEL_CONFIGS` 位于 payload/files/datastore/model_configs.preferences_pb，`ENTRY_FUNCTIONAL_CONFIGS` 位于 payload/files/datastore/functional_configs.preferences_pb。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:15`
- 快照内路径前缀分三类：DataStore 在 `ENTRY_DATASTORE_PREFIX`，普通文件在 `ENTRY_FILES_PREFIX`，外部文件在 `ENTRY_EXTERNAL_FILES_PREFIX`。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:19`
- manifest 含 `formatVersion`、`packageName`、`createdAt` 三个字段。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:40`
- manifest 的 formatVersion 与 `FORMAT_VERSION` 不符时报 Unsupported Operit1 snapshot formatVersion。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:115`
- 归档条目数上限为 100_000，单条 DataStore 条目上限为 64 MiB，manifest 上限为 1 MiB，三个上限分别由 `MAX_ARCHIVE_ENTRY_COUNT`、`MAX_DATASTORE_ENTRY_BYTES`、`MAX_MANIFEST_BYTES` 定义。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:23`
- Operit1 快照包名须以 com.ai.assistance.operit 开头，`isSupportedSnapshotPackageName` 做此前缀校验。（一代）app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt:34
- Operit1 快照 ZIP 文件名前缀 `ZIP_PREFIX` 为 operit_raw_snapshot_。（一代）app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt:41
- `exportToBackupDir` 是 Operit1 侧导出快照的入口。（一代）app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt:105
- Operit1 设置页备份功能在 ChatBackupSettingsScreen.kt:989 调用 `exportToBackupDir` 导出快照。（一代）app/src/main/java/com/ai/assistance/operit/ui/features/settings/screens/ChatBackupSettingsScreen.kt:989
- Operit1 导入时包名不匹配抛 Backup package mismatch。（一代）app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt:412

### 哪些数据能带过来、哪些不能

- 导入先执行 `importAllModelConfigsFromParsed`，迁移模型配置。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:508`
- 导入随后执行 `importSpeechPreferences`，导入语音偏好。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:509`
- 导入随后执行 `importDataStorePreferences`，导入 DataStore 偏好。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:511`
- 导入随后执行 `importSnapshotFiles`，复制快照文件。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:513`
- 导入随后执行 `importCharactersAndMemory` 导入角色和记忆，再执行 `importChatDatabase` 导入聊天数据库。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:520` `core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:526`
- 导入最后执行 `importTokenStatistics`，导入 token 统计。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:531`
- 源 schema 以 `Operit1RoomSchemaVersion` 枚举区分，含 `V10`、`V20`、`V21` 三个变体。`core/crates/runtime/application/src/data/backup/Operit1RoomSchemaMigration.rs:9`
- 导入时先由 `prepareOperit1RoomImport` 校验源 schema，目标 SQLite 迁移属于 store 层，不再由该层按源版本选择。`core/crates/runtime/application/src/data/backup/Operit1RoomSchemaMigration.rs:16`
- Room V10、V20 与 V21 统一走 `readOperit1ChatMetadata` 读工作区与聊天头、`streamOperit1Messages` 按源 schema 流式读消息（承接已删除的 buildChatArchiveFromOperit1RoomV10Database 与 buildChatArchiveFromOperit1RoomV20Database 分版本构建；`buildChatArchiveFromOperit1Database` 现仅测试用）。`core/crates/runtime/application/src/data/backup/operit1/Operit1ChatMigration.rs:26` `core/crates/runtime/application/src/data/backup/operit1/Operit1ChatMigration.rs:253` `core/crates/runtime/application/src/data/backup/operit1/Operit1ChatMigration.rs:4`
- `buildOperit2CharacterCards` 从解析后的快照构建 Operit2 角色卡。`core/crates/runtime/application/src/data/backup/operit1/Operit1CharacterCards.rs:44`
- `buildOperit2CharacterGroups` 构建 Operit2 角色组。`core/crates/runtime/application/src/data/backup/operit1/Operit1CharacterCards.rs:569`
- `buildOperit2TtsConfig` 从解析后的快照构建 TTS 配置。`core/crates/runtime/application/src/data/backup/operit1/Operit1CharacterCards.rs:622`
- `buildOperit1ProviderProfile` 构建模型提供方档案。`core/crates/runtime/application/src/data/backup/operit1/Operit1ModelMigration.rs:66`
- `buildOperit1PluginMemoryRecords` 构建角色插件记忆记录。`core/crates/runtime/application/src/data/backup/operit1/Operit1MemoryStorage.rs:133`
- 导入结果的 `modelConfig` 为可选值，含 `completedSections`、`issues`、`importedChats`、`importedMessages`、`importedMemories`、`importedMemoryLinks`。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:154` `core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:161`
- 导入后计数含 `importedFiles`、`importedExternalFiles`、`importedWorkspaces`、`importedWorkspaceFiles`。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:163`
- `active_prompt_type`、`active_prompt_id`、`active_character_card_id`、`active_character_group_id`、`active_memory_space_id`、`memory_space_list` 属于不采纳的偏好键。`core/crates/runtime/application/src/data/backup/operit1/Operit1PreferenceMigration.rs:243`
- `enable_thinking_mode` 与 `thinking_quality_level` 没有迁移目标，思考改为按模型设置，全局思考开关与质量等级不迁移。`core/crates/runtime/application/src/data/backup/operit1/Operit1PreferenceMigration.rs:252`
- `isDataStoreEntry` 判定条目以 `ENTRY_DATASTORE_PREFIX` 开头且以 .preferences_pb 结尾。`core/crates/runtime/application/src/data/backup/operit1/Operit1DataStorePreferences.rs:31`
- `TOOLPKG_API_VERSION_1_0_0` 为 1.0.0，标注 original contract；`TOOLPKG_API_VERSION_1_0_1` 为 1.0.1，标注 legacy contract。`core/crates/plugin/sdk/src/toolpkg/ToolPkgApiVersion.rs:4`
- `TOOLPKG_API_VERSION_2_0_0` 为 2.0.0，是 Operit2 的 ToolPkg API 契约，`CURRENT_TOOLPKG_API_VERSION` 指向 2.0.1。`core/crates/plugin/sdk/src/toolpkg/ToolPkgApiVersion.rs:10` `core/crates/plugin/sdk/src/toolpkg/ToolPkgApiVersion.rs:16`

### 数据救援流程

- 数据救援入口按平台区分：Android 长按启动器图标选 数据救援；iOS 用 Data Rescue 主屏幕快捷方式且须在 App 完全关闭时使用；OpenHarmony 启动 DataRescueAbility。`apps/flutter/app/android/app/src/main/res/xml/shortcuts.xml:6` apps/flutter/app/ios/Runner/SceneDelegate.swift:47 `apps/flutter/app/ohos/entry/src/main/ets/entryability/DataRescueAbility.ets:21`
- 数据救援入口按平台区分：Windows 从开始菜单选 Operit2 Data Rescue 或用 --data-rescue 启动；macOS 用原生菜单命令或 --data-rescue；Linux 用桌面项或 --data-rescue。`apps/flutter/app/windows/runner/main.cpp:115` `apps/flutter/app/macos/Runner/AppDelegate.swift:16` `apps/flutter/app/linux/runner/my_application.cc:114`
- Web 数据救援打开 data-rescue.html 或用 ?mode=data-rescue。`apps/flutter/app/web/runtime/src/operit_data_rescue.ts:16`
- CLI 数据救援用 operit2 rescue describe、export、inspect、import、resume。`apps/cli/src/rescue.rs:85`
- rescue CLI 入口不启动 Core、不打开 SQLite。`apps/cli/src/rescue.rs:1`
- rescue 帮助列出 describe、export、inspect、import、resume 五条命令，import 与 resume 带 --confirm。`apps/cli/src/rescue.rs:85`
- rescue 的 export、inspect、import、resume 接受公共的 `--runtime-root` 与 `--workspace-root` 选项。`apps/cli/src/rescue.rs:22`
- `--confirm` 仅对 import 与 resume 有效，export 或 inspect 传 `--confirm` 报错。`apps/cli/src/rescue.rs:35`
- 顶层帮助把 `operit2 rescue <command>` 列为导出、检查、导入或恢复数据救援的入口。`apps/cli/src/cli/mod.rs:1619`
- Flutter 维护界面是独立路由，`DataRescueApp` 不构造应用服务与插件 UI，不走 CoreApplicationService、RuntimeBootstrapManager 的常规启动。`apps/flutter/app/lib/ui/rescue/DataRescueApp.dart:50`
- 身份快照原生与浏览器统一用 `operit.runtime.v1` 归档布局（承接已删除的 operit.browser.v1），原生无身份时仍用 `operit.files.v1`；归档是普通 ZIP 文件，不需要密码；每次恢复前按声明大小与 SHA-256 校验每个 payload。`core/crates/persistence/rescue/src/snapshot.rs:5` `hosts/common/operit-host-data-rescue/src/lib.rs:1110` `core/crates/persistence/rescue/src/archive.rs:247`
- 恢复先暂存校验再发布，原目录保留在 `data-rescue/<导入 id>/retained/<role>` 路径（原生平台，目标不在应用目录下时该树位于目标父目录下；旧 journal 的 `.operit-retained-` 前缀路径仍被认证兼容）；浏览器不再生成 data-rescue/retained- 路径，改以导入 journal 保留非快照 OPFS 记录及其原始 extent。`core/crates/persistence/rescue/src/lib.rs:209` `hosts/common/operit-host-data-rescue/src/lib.rs:380` `apps/flutter/app/web/runtime/src/operit_data_rescue_worker.ts:439` `hosts/common/operit-host-data-rescue/src/lib.rs:395`
- 正常进程持有租约时维护界面报告具体锁错误，Android 提供停止正常进程的命令，iOS 须冷启动。`apps/flutter/app/lib/ui/rescue/DataRescueApp.dart:302` apps/flutter/app/ios/Runner/SceneDelegate.swift:47
- 导入只发布声明的托管根并保留被置换的原生根，应用目录下其他条目不再导出、恢复或删除；持久的中断发布阻塞正常启动，由显式 `resume` 完成发布或显式 `abort` 回滚到导入前数据。`apps/flutter/app/lib/ui/rescue/DataRescueApp.dart:966` `hosts/common/operit-host-data-rescue/src/lib.rs:45` `apps/flutter/app/lib/ui/rescue/DataRescueApp.dart:978`
- 清单 `layout` 与当前 Host 布局不符时拒绝恢复（身份快照原生与浏览器同为 operit.runtime.v1）。`core/crates/persistence/rescue/src/archive.rs:190`
- 导出、源读取、清单检查、完整性校验、暂存恢复、恢复文件验证、发布、中断导入完成、目标保存均报告实测阶段计数。`core/crates/persistence/rescue/src/lib.rs:25`

## 关键符号

- `import_operit1_snapshot` — 导入 Operit1 快照的 CLI 处理函数，先预检再写入。`apps/cli/src/cli/transfer.rs:410`
- `inspectOperit1Snapshot` — 服务层预检入口，读快照返回导入前预览。`core/crates/runtime/application/src/services/SnapshotImportManager.rs:394`
- `importOperit1Snapshot` — 服务层导入入口，按所选部分导入一份密封快照（未指定则全部七部分）并发布进度事件。`core/crates/runtime/application/src/services/SnapshotImportManager.rs:419` `core/crates/runtime/application/src/services/SnapshotImportManager.rs:419`
- `Operit1SnapshotPreview` — 导入前预览，含 formatVersion、packageName、createdAt、chatCount、messageCount、issues。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:125` `core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:134`
- `Operit1SnapshotImportResult` — 导入结果，含可选 `modelConfig`、`completedSections`、`issues` 与聊天、消息、记忆、文件计数。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:148`
- `Operit1RoomSchemaVersion` — 源 schema 枚举，含 `V10`、`V20`、`V21` 三个变体，目标 SQLite 迁移属于 store 层。`core/crates/runtime/application/src/data/backup/Operit1RoomSchemaMigration.rs:9`
- `FORMAT_VERSION` — Operit1 快照格式版本，值为 1。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:13`
- `ENTRY_MANIFEST` — 快照清单条目，为 manifest.json。`core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs:14`
- `isDataStoreEntry` — 判定条目是否为 Operit1 DataStore 偏好 payload。`core/crates/runtime/application/src/data/backup/operit1/Operit1DataStorePreferences.rs:31`
- `TOOLPKG_API_VERSION_2_0_0` — Operit2 的 ToolPkg API 契约版本 2.0.0。`core/crates/plugin/sdk/src/toolpkg/ToolPkgApiVersion.rs:10`
- `CURRENT_TOOLPKG_API_VERSION` — 当前 SDK 暴露的 ToolPkg API 契约版本，指向 2.0.1。`core/crates/plugin/sdk/src/toolpkg/ToolPkgApiVersion.rs:16`
- `exportToBackupDir` — Operit1 侧导出快照的入口。（一代）app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt:105
- `isSupportedSnapshotPackageName` — Operit1 快照包名前缀校验。（一代）app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt:34

## 调用链

1. 在 Operit1 设置页备份功能调用 `exportToBackupDir` 导出快照。（一代）app/src/main/java/com/ai/assistance/operit/ui/features/settings/screens/ChatBackupSettingsScreen.kt:989
2. `operit2 cli backup inspect-operit1-snapshot <snapshot-zip-path>` 预检，`inspectOperit1Snapshot` 返回预览。`apps/cli/src/cli/transfer.rs:233`
3. `operit2 cli import operit1-snapshot <snapshot-zip-path>` 先调 `inspectOperit1Snapshot` 预览，再调 `importOperit1Snapshot` 并传 `None` 写入全部部分。`apps/cli/src/cli/transfer.rs:416`
4. 全部导入按模型配置、语音偏好、DataStore 偏好、文件、角色和记忆、聊天库、token 统计顺序执行，单部分或单条失败记入问题并继续。`core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs:492`
5. 导入完成后打印 Imported chats、Imported messages、Imported memories、Imported files、Imported external files、Imported workspaces 六项计数，并逐条打印 Import issue。`apps/cli/src/cli/transfer.rs:429` `apps/cli/src/cli/transfer.rs:437`
6. 数据救援走独立入口 operit2 rescue describe、export、inspect、import、resume，import 与 resume 带 --confirm。`apps/cli/src/rescue.rs:85`

## 来源

- seed 文件：README.md（266 行），全文已读；原 docs/data-rescue.md 已删除，数据救援事实改锚源码（见下）。`README.md:1`
- 直接相关的 Operit2 文件：apps/cli/src/cli/transfer.rs、apps/cli/src/cli/mod.rs、apps/cli/src/rescue.rs、core/crates/runtime/application/src/services/SnapshotImportManager.rs、core/crates/runtime/application/src/data/backup/Operit1SnapshotImportManager.rs、core/crates/runtime/application/src/data/backup/operit1/Operit1SnapshotArchive.rs、core/crates/runtime/application/src/data/backup/Operit1RoomSchemaMigration.rs、core/crates/runtime/application/src/data/backup/operit1/Operit1ChatMigration.rs、core/crates/runtime/application/src/data/backup/operit1/Operit1PreferenceMigration.rs、core/crates/runtime/application/src/data/backup/operit1/Operit1DataStorePreferences.rs、core/crates/runtime/application/src/data/backup/operit1/Operit1CharacterCards.rs、core/crates/runtime/application/src/data/backup/operit1/Operit1ModelMigration.rs、core/crates/runtime/application/src/data/backup/operit1/Operit1MemoryStorage.rs、core/crates/plugin/sdk/src/toolpkg/ToolPkgApiVersion.rs，以上均已按引用行核验。`README.md:1`
- 数据救援源码锚：apps/flutter/app/lib/ui/rescue/DataRescueApp.dart（1506 行）、core/crates/persistence/rescue/src/archive.rs（345 行）、core/crates/persistence/rescue/src/lib.rs（427 行）、hosts/common/operit-host-data-rescue/src/lib.rs（1670 行）、hosts/web/src/data_rescue.rs（154 行）与各平台入口文件，均已按引用行核验。`core/crates/persistence/rescue/src/archive.rs:190`
- 直接相关的一代文件（来源仓库：一代，AAswordman/Operit @ dbf71916）：app/src/main/java/com/ai/assistance/operit/data/backup/RawSnapshotBackupManager.kt、app/src/main/java/com/ai/assistance/operit/ui/features/settings/screens/ChatBackupSettingsScreen.kt，均已按引用行核验。`README.md:1`
- 详细的 Operit1→Operit2 FAQ 在 Operit-wiki 附录草稿里，本页不重写。wiki-drafts/appendix-operit1-to-operit2-faq.md:2
- 源码基线：AAswordman/Operit2 @ 7fbfa2b；一代 AAswordman/Operit @ dbf71916。`README.md:1`
- 否定性核验方法（2026-11-12 对基线 364d1d594；2026-11-15 在 ff5373fb6 上重核，结论不变）：在 Operit2 仓库内对 docs/*.md 与 README.md 执行 grep -i faq，零命中，Operit2 仓库内无迁移 FAQ 正文；对 core/crates/runtime/application/src/data/backup/operit1/ 执行 ls 与 grep -i thinking，思考过程无独立迁移文件，全局思考开关见 Operit1PreferenceMigration.rs:245-247 的不采纳注释。`core/crates/runtime/application/src/data/backup/operit1/Operit1PreferenceMigration.rs:252`
- 草稿勘误：wiki-drafts 附录草稿所写的聊天桥接目标为 SQLite V27、含独立思考过程迁移文件，两处在基线 364d1d594 上已过时，ff5373fb6 上重核仍成立：桥接目标为 V30，思考过程无独立迁移文件，全局思考开关不迁移。`core/crates/runtime/application/src/data/backup/Operit1RoomSchemaMigration.rs:41`
