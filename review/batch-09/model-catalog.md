---
title: 模型目录与模型识别
module: model
platforms: [all]
sources: 15
date: 2026-11-11
---

## 概述

- 模型目录来自 models.dev：拉取模型、添加模型和对话时用到的价格、上下文长度、能力与思考档位取自该目录；程序内置一份完整快照，首次安装离线也能进入模型界面并识别能力（已由代码验证）。`core/crates/foundation/model/src/ModelsDevCatalog.rs:3` `core/crates/runtime/application/src/services/ModelCatalogService.rs:4`
- 对话时用到的价格、上下文长度、能力与思考档位来自该目录，调用侧见 [[model-chat-send|模型调用与聊天发送契约]]。`core/crates/foundation/model/src/ModelsDevCatalog.rs:3`
- 目录分两个文件下载，存到本机节点本地运行时存储；首次使用时先读本地完整下载，缺失时用内置快照兜底。`core/crates/runtime/application/src/services/ModelCatalogService.rs:84`
- `OPENAI_CODEX` 已有模型列表接口，先请求服务商远程模型列表；`MODEL_CATALOG_MODEL_ROWS` 手工维护行只作已知订阅模型的内置补充元数据。`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:874` `core/crates/foundation/model/collects/ModelCatalog.rs:1`
- 补充元数据不等于绕过目录：`ModelSpecResolver::new` 在构造时先要求完整目录，`OPENAI_CODEX` 抓取远程列表后不再以 `catalogModelIds` 补充目录模型。`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:866` `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:875`
- ModelSpecResolver 的 `new` 对非 `LOCAL_MODEL`、非 ToolPkg 动态供应商先要求完整目录。`core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:103`
- 本地运行的模型不依赖此目录（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:107`

## AI 速览

- `PROVIDER_CATALOG_URL` — 服务商目录的下载地址 `https://models.dev/api.json`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:22`
- `LAB_CATALOG_URL` — 厂商目录的下载地址 `https://models.dev/models.json`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:23`
- `STALE_AFTER_MS` — 过期阈值 24 小时。`core/crates/runtime/application/src/services/ModelCatalogService.rs:29`
- `RETRY_AFTER_MS` — 失败后 30 分钟内不自动重试。`core/crates/runtime/application/src/services/ModelCatalogService.rs:31`
- `CHECK_EVERY_MS` — 进程运行期间每小时检查一次目录年龄。`core/crates/runtime/application/src/services/ModelCatalogService.rs:33`
- `currentCatalog` — 返回在用目录，首次调用时先读本地完整下载、缺失时用内置快照。`core/crates/runtime/application/src/services/ModelCatalogService.rs:84`
- `requireCatalog` — 立即返回在用目录，不等待下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:110`
- `BUNDLED_CATALOG` — 内嵌的 models.dev 快照资产 `assets/models_dev/catalog.json.gz`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:35`
- `bundledCatalog` — 解码内置快照作初始目录，不写成已下载缓存。`core/crates/runtime/application/src/services/ModelCatalogService.rs:115`
- `catalogStatus` — 返回目录的 `updatedAt` 与 `lastError`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:121`
- `refreshCatalog` — 立即下载目录并返回状态。`core/crates/runtime/application/src/services/ModelCatalogService.rs:131`
- `refreshCatalogIfStale` — 仅在本地副本缺失或超过一天时下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:140`
- `startKeepingFresh` — 调度定期检查任务。`core/crates/runtime/application/src/services/ModelCatalogService.rs:152`
- `MODEL_CATALOG_MODEL_ROWS` — 已知订阅模型的内置补充元数据行，共 20 行，全部属于 `OPENAI_CODEX`。`core/crates/foundation/model/collects/ModelCatalog.rs:3`
- 主入口函数是 `requireCatalog`：立即返回在用目录。`core/crates/runtime/application/src/services/ModelCatalogService.rs:110`
- 另一主入口是 `refreshCatalogIfStale`：仅在本地副本缺失或超过一天时下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:140`
- 数据流向一句话：`PROVIDER_CATALOG_URL` 与 `LAB_CATALOG_URL` 下载到本机缓存，经 `ModelsDevCatalog::parse` 解析成在用目录。`core/crates/runtime/application/src/services/ModelCatalogService.rs:239`
- 已知订阅模型的补充元数据来自 `MODEL_CATALOG_MODEL_ROWS` 内置行。`core/crates/foundation/model/collects/ModelCatalog.rs:3`

## 核心机制

### 数据来源

- 服务商目录从 `https://models.dev/api.json` 下载，厂商目录从 `https://models.dev/models.json` 下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:22`
- `api.json` 是各服务商的模型，`models.json` 是各厂商的模型，补充没有服务商列出、但账号可以调用的模型（已由代码验证）。`core/crates/foundation/model/src/ModelsDevCatalog.rs:282` `core/crates/foundation/model/src/ModelsDevCatalog.rs:355`
- 两个目录文件下载后经 `ModelsDevCatalog::parse` 解析成在用目录。`core/crates/runtime/application/src/services/ModelCatalogService.rs:241`
- 目录保存在设备本地 `runtime/cache/models_dev`，不参与 Space 同步（已由代码验证）。`core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:392`
- 目录文件按 `RUNTIME_MODELS_DEV_CACHE_DIR_PATH` 加文件名寻址。`core/crates/runtime/application/src/services/ModelCatalogService.rs:341`
- 服务商目录文件名为 `api.json`，厂商目录文件名为 `models.json`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:24`
- 完成标记文件名为 `downloaded.json`，常量 `STAMP_FILE`，最后写入。`core/crates/runtime/application/src/services/ModelCatalogService.rs:27`
- 时间戳文件内容为含 `updatedAt` 的 JSON。`core/crates/runtime/application/src/services/ModelCatalogService.rs:285`

### 内置快照

- 程序内置一份完整快照，首次安装离线也能进入模型界面并识别能力；后台下载成功后完整替换当前使用的数据（已由代码验证）。`core/crates/runtime/application/src/services/ModelCatalogService.rs:4`
- 快照由 `tools/build_scripts/models_dev_bundle.py` 下载两份目录并校验后原子更新 `catalog.json.gz`（内容未变时跳过重写），发布构建自动执行，快照不提交上游。`core/crates/runtime/application/build.rs:51`
- 内置目录只是初始默认数据，不作为最终权威；已完成下载的目录优先使用，下载成功后整份替换，重启也继续读取下载版本（已由代码验证）。`core/crates/runtime/application/src/services/ModelCatalogService.rs:5`

### 过期与刷新

- 目录超过 24 小时视为过期，`STALE_AFTER_MS` 为 24 小时。`core/crates/runtime/application/src/services/ModelCatalogService.rs:29`
- 启动时在后台检查，运行期间每小时检查一次，已下载目录超过 24 小时会更新（已由代码验证）。`core/crates/runtime/application/src/services/ModelCatalogService.rs:151`
- 进程运行期间按 `CHECK_EVERY_MS`（1 小时）检查目录年龄。`core/crates/runtime/application/src/services/ModelCatalogService.rs:33`
- 本地目录缺失下载时间，或下载时间距今超过 `STALE_AFTER_MS` 时，需要重新下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:201`
- 下载失败后 30 分钟内不自动重试：`needsDownload` 在 `lastFailureAt` 距今不足 `RETRY_AFTER_MS` 时返回 false。`core/crates/runtime/application/src/services/ModelCatalogService.rs:189` `core/crates/runtime/application/src/services/ModelCatalogService.rs:194`
- `refreshCatalog` 立即下载目录并返回状态。`core/crates/runtime/application/src/services/ModelCatalogService.rs:131`
- 用户可通过 `refreshModelCatalog` 手动重试（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:1303`

### 首次使用与失败处理

- `currentCatalog` 首次调用时先读本地存储的完整下载，缺失时以内置快照兜底，不发 HTTP 请求。`core/crates/runtime/application/src/services/ModelCatalogService.rs:84`
- `loadStoredCatalog` 在时间戳文件不存在时不加载目录，返回空。`core/crates/runtime/application/src/services/ModelCatalogService.rs:293`
- 时间戳文件中的 `updatedAt` 是目录的下载时间。`core/crates/runtime/application/src/services/ModelCatalogService.rs:312`
- 本地保存的两个目录文件读回后经 `ModelsDevCatalog::parse` 解析。`core/crates/runtime/application/src/services/ModelCatalogService.rs:322`
- `requireCatalog` 立即返回在用目录，不等待下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:110`
- 进入模型界面、读取配置、添加或列出模型时直接使用当前目录，不等待 models.dev 请求（已由代码验证）。`core/crates/runtime/application/src/services/ModelCatalogService.rs:109`
- 下载失败时记录 `lastError` 与 `lastFailureAt`，在用目录保持不变。`core/crates/runtime/application/src/services/ModelCatalogService.rs:220`
- 下载成功时在用目录被替换，`updatedAt` 更新，`lastError` 与 `lastFailureAt` 清空。`core/crates/runtime/application/src/services/ModelCatalogService.rs:217`
- `catalogStatus` 返回 `ModelCatalogStatus`，含 `updatedAt` 与 `lastError`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:121`
- 下载失败只记诊断日志和 `getModelCatalogStatus` 返回的 `lastError`；添加模型界面的目录状态行只读 `updatedAt` 与手动重试错误，不读 `lastError`，界面不显示后台下载失败（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:1298` `core/crates/runtime/application/src/services/ModelCatalogService.rs:121` `apps/flutter/app/lib/ui/features/settings/model/ModelSettingsPanel.dart:3796`
- 两份目录完整下载、解析和保存成功才替换，失败不采用半份目录（已由代码验证）。`core/crates/runtime/application/src/services/ModelCatalogService.rs:204`
- 本地目录读入失败时记录 `lastError` 并记一条警告日志。`core/crates/runtime/application/src/services/ModelCatalogService.rs:333`
- 静态 `DOWNLOAD` 锁串行化下载，后台检查与拉取不会重复下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:52`
- `download` 以 GET 请求拉取目录文件，请求头 `User-Agent` 为 `Operit`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:246` `core/crates/runtime/application/src/services/ModelCatalogService.rs:252`
- 连接超时 15 秒，读取超时 60 秒。`core/crates/runtime/application/src/services/ModelCatalogService.rs:256`
- `download` 在 HTTP 状态码不在 200-299 时返回带状态码的错误。`core/crates/runtime/application/src/services/ModelCatalogService.rs:246` `core/crates/runtime/application/src/services/ModelCatalogService.rs:263`
- `storeCatalog` 先保存两个目录文件，再写入为目录标注下载时间的 stamp。`core/crates/runtime/application/src/services/ModelCatalogService.rs:271`

### 内置补充元数据行：已知订阅模型

- 内置补充元数据行以 `pub const MODEL_CATALOG_MODEL_ROWS` 字符串常量手工维护。`core/crates/foundation/model/collects/ModelCatalog.rs:3`
- 内置补充元数据行的首行注释说明其为已知订阅模型的内置元数据，列依次为 provider、model、billing、input、cached input、output、per request、currency、context K、image、audio、video、builtin web search、tool call、structured tools。`core/crates/foundation/model/collects/ModelCatalog.rs:1`
- 内置补充元数据行共 20 行模型记录，全部属于 `OPENAI_CODEX`。`core/crates/foundation/model/collects/ModelCatalog.rs:3`
- 内置补充元数据行首行是 `OPENAI_CODEX` 的 `gpt-5.3-codex-spark`：TOKEN 计费，输入价 1.75、缓存输入价 0.175、输出价 14，上下文 128K，支持图片、内置联网搜索、工具调用与结构化工具，不支持音频与视频输入。`core/crates/foundation/model/collects/ModelCatalog.rs:4`
- 内置补充元数据行中 `gpt-5.4` 的输入价为 2.5、缓存输入价 0.25、输出价 15（USD，TOKEN 计费），上下文为 1050K，支持图片、内置联网搜索、工具调用与结构化工具，不支持音频与视频输入。`core/crates/foundation/model/collects/ModelCatalog.rs:5`
- 内置补充元数据行最后一行是 `OPENAI_CODEX` 的 `gpt-6-sol-fast`。`core/crates/foundation/model/collects/ModelCatalog.rs:23`
- 内置补充元数据行的列定义中没有思考档位相关列。`core/crates/foundation/model/collects/ModelCatalog.rs:2`

### 识别规则（已由代码验证）

- 模型匹配在 `ModelsDevCatalog`，按顺序查找，先找到的生效（已由代码验证）。`core/crates/foundation/model/src/ModelsDevCatalog.rs:11` `core/crates/foundation/model/src/ModelsDevCatalog.rs:270`
- 服务商自己在 models.dev 里的条目优先：服务商按接口地址对应到 models.dev 的 `api` 字段；models.dev 没有记录地址的官方服务商按服务商类型对应，只限接口地址在该厂商自己的服务器上（已由代码验证）。`core/crates/foundation/model/src/ModelsDevCatalog.rs:399`
- 不分服务商按去掉 `/` 前缀的小写模型 ID 查找，上下文与能力取多数条目的说法，条目的 `canonical_model_id` 也算该模型的 ID（已由代码验证）。`core/crates/foundation/model/src/ModelsDevCatalog.rs:4` `core/crates/foundation/model/src/ModelsDevCatalog.rs:117`
- `-pro-max` 与 `-pro`、`-mini`、:batch、`-2507` 等变体不会被当成同一个模型；价格优先取对应服务商自己的条目，其次取添加时服务商列表价，两者都没有时才用模型厂商的原厂目录价跨渠道估算，不使用其他中转服务商的价格（已由代码验证）。`core/crates/foundation/model/src/ModelsDevCatalog.rs:17` `core/crates/foundation/model/src/ModelsDevCatalog.rs:762` `core/crates/foundation/model/src/ModelsDevCatalog.rs:438` `core/crates/foundation/model/src/ModelsDevCatalog.rs:455` `core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:391`
- 目录识别不了的模型使用添加时服务商列表自带的信息（`listed`，OpenRouter 的列表带价格、上下文与模态），再使用默认值（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:380` `core/crates/foundation/model/src/ModelCatalog.rs:43`
- 本机安装的本地模型不参与识别，按本地运行配置描述（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:7`

### 用户设置与目录（已由代码验证）

- 模型配置里的 `*Override` 字段只保存用户改过的值，按字段区分；没改过的字段在读取时按目录计算，目录更新后已添加模型里用户没改过的字段跟着更新（已由代码验证）。`core/crates/foundation/model/src/ModelConfigData.rs:746`
- 保存时和目录值相同的字段不会记为用户设置；上下文按整千 token 比较，因为设置页按整千显示（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:353`

### 思考档位（已由代码验证）

- 模型能怎么思考取自 models.dev 条目的 `reasoning` 和 `reasoning_options`：一个开关、若干 effort 档位、一个 token 预算，或者都没有；厂商目录（`models.json`）不记录思考控制（已由代码验证）。`core/crates/foundation/model/src/ModelsDevCatalog.rs:584` `core/crates/foundation/model/src/ModelsDevCatalog.rs:282`
- 思考档位统一成 `off`、`enabled`、`minimal`、`low`、`medium`、`high`、`xhigh`、`max`，界面在各种语言下都显示这些写法（已由代码验证）。`core/crates/command/core/src/commands/model.rs:726` `apps/flutter/app/lib/ui/common/ThinkingLevelText.dart:8`
- 档位按模型保存为模型档案的 `thinkingLevel`；没设置过的模型沿用最近一次在任意模型上设置的档位，换成该模型最接近的一档（已由代码验证）。`core/crates/foundation/model/src/ModelConfigData.rs:772` `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:1796`
- 目录没有或说得不对的模型，用户可自己描述为模型档案的 `thinkingOverride`，描述整体替换目录的说法（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:205`
- 本机运行的本地模型由内置运行时处理，每个模型都可开关思考（已由代码验证）。`core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs:207`
- 命令行有 `operit2 model catalog-status`、`operit2 model catalog-refresh` 与 `operit2 model thinking <provider-id> <model-id> [档位]`（已由代码验证）。`core/crates/command/core/src/commands/model.rs:1264` `core/crates/command/core/src/commands/model.rs:489`
- `provider-model-available-list` 的输出列出每个模型识别成的目录模型（已由代码验证）。`core/crates/command/core/src/commands/mod.rs:169` `core/crates/command/core/src/commands/model.rs:400`

## 关键符号

- `PROVIDER_CATALOG_URL`：服务商目录下载地址 `https://models.dev/api.json`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:22`
- `LAB_CATALOG_URL`：厂商目录下载地址 `https://models.dev/models.json`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:23`
- `PROVIDER_CATALOG_FILE`：服务商目录文件名 `api.json`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:24`
- `LAB_CATALOG_FILE`：厂商目录文件名 `models.json`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:25`
- `STAMP_FILE`：完成标记文件名 `downloaded.json`，最后写入。`core/crates/runtime/application/src/services/ModelCatalogService.rs:27`
- `STALE_AFTER_MS`：过期阈值，24 小时。`core/crates/runtime/application/src/services/ModelCatalogService.rs:29`
- `RETRY_AFTER_MS`：失败后不自动重试的间隔，30 分钟。`core/crates/runtime/application/src/services/ModelCatalogService.rs:31`
- `CHECK_EVERY_MS`：进程运行期间检查目录年龄的间隔，1 小时。`core/crates/runtime/application/src/services/ModelCatalogService.rs:33`
- `DOWNLOAD`：串行化下载的静态互斥锁。`core/crates/runtime/application/src/services/ModelCatalogService.rs:52`
- `BUNDLED_CATALOG`：内嵌的 models.dev 快照资产 `assets/models_dev/catalog.json.gz`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:35`
- `bundledCatalog`：解码内置快照作初始目录，不写成已下载缓存。`core/crates/runtime/application/src/services/ModelCatalogService.rs:115`
- `currentCatalog`：返回在用目录（`Option<Arc<ModelsDevCatalog>>`），首次调用时先读本地完整下载、缺失时用内置快照。`core/crates/runtime/application/src/services/ModelCatalogService.rs:84`
- `requireCatalog`：立即返回在用目录，返回 `Result<Arc<ModelsDevCatalog>, String>`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:110`
- `catalogStatus`：返回 `ModelCatalogStatus`（`updatedAt` 与 `lastError`）。`core/crates/runtime/application/src/services/ModelCatalogService.rs:121`
- `refreshCatalog`：立即下载目录并返回状态。`core/crates/runtime/application/src/services/ModelCatalogService.rs:131`
- `refreshCatalogIfStale`：仅在本地副本缺失或超过一天时下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:140`
- `startKeepingFresh`：调度 `model-catalog-refresh` 任务启动定期检查，重复调用只调度一次。`core/crates/runtime/application/src/services/ModelCatalogService.rs:152` `core/crates/runtime/application/src/services/ModelCatalogService.rs:163`
- `checkAndReschedule`：执行过期检查后按 `CHECK_EVERY_MS` 安排下一次检查。`core/crates/runtime/application/src/services/ModelCatalogService.rs:173`
- `needsDownload`：判断本地目录是否缺失、过期且不在失败冷却期内。`core/crates/runtime/application/src/services/ModelCatalogService.rs:189`
- `downloadCatalog`：下载两个目录文件、保存并投入使用；失败时保留在用目录。`core/crates/runtime/application/src/services/ModelCatalogService.rs:205`
- `fetchCatalog`：下载两个目录文件并经 `ModelsDevCatalog::parse` 解析。`core/crates/runtime/application/src/services/ModelCatalogService.rs:238`
- `download`：以 GET 请求拉取单个目录文件，连接超时 15 秒，读取超时 60 秒。`core/crates/runtime/application/src/services/ModelCatalogService.rs:246`
- `storeCatalog`：先保存两个目录文件，再写入为目录标注下载时间的 stamp。`core/crates/runtime/application/src/services/ModelCatalogService.rs:271`
- `loadStoredCatalog`：从本地存储读回目录与下载时间；时间戳缺失时返回空。`core/crates/runtime/application/src/services/ModelCatalogService.rs:293`
- `cachePath`：把目录文件定位在 `RUNTIME_MODELS_DEV_CACHE_DIR_PATH` 之下。`core/crates/runtime/application/src/services/ModelCatalogService.rs:340`
- `MODEL_CATALOG_MODEL_ROWS`：已知订阅模型的内置补充元数据行，手工维护的字符串常量。`core/crates/foundation/model/collects/ModelCatalog.rs:3`

## 调用链

1. `startKeepingFresh` 调度名为 `model-catalog-refresh` 的任务启动定期检查。`core/crates/runtime/application/src/services/ModelCatalogService.rs:152` `core/crates/runtime/application/src/services/ModelCatalogService.rs:163`
2. `checkAndReschedule` 执行 `refreshCatalogIfStale` 后按 `CHECK_EVERY_MS` 安排下一次检查。`core/crates/runtime/application/src/services/ModelCatalogService.rs:173`
3. `currentCatalog` 首次调用时先读本地完整下载，缺失时用内置快照兜底。`core/crates/runtime/application/src/services/ModelCatalogService.rs:84`
4. 时间戳文件不存在时 `loadStoredCatalog` 不加载目录，返回空。`core/crates/runtime/application/src/services/ModelCatalogService.rs:293`
5. 需要能力解析时 `requireCatalog` 立即返回在用目录，不等待下载。`core/crates/runtime/application/src/services/ModelCatalogService.rs:110`
6. 本地无完整下载时 `currentCatalog` 以内置快照兜底，能力解析离线可用。`core/crates/runtime/application/src/services/ModelCatalogService.rs:84`
7. `needsDownload` 为 true 时触发 `downloadCatalog`；为 false 时直接返回。`core/crates/runtime/application/src/services/ModelCatalogService.rs:146`
8. `fetchCatalog` 下载两个目录文件并经 `ModelsDevCatalog::parse` 解析。`core/crates/runtime/application/src/services/ModelCatalogService.rs:238`
9. `storeCatalog` 先保存两个目录文件，再写入为目录标注下载时间的 stamp。`core/crates/runtime/application/src/services/ModelCatalogService.rs:271`
10. 下载成功后在用目录被替换，`updatedAt` 更新。`core/crates/runtime/application/src/services/ModelCatalogService.rs:210`
11. 下载失败时记录 `lastError` 与 `lastFailureAt`，在用目录保持不变。`core/crates/runtime/application/src/services/ModelCatalogService.rs:220`
12. `catalogStatus` 返回 `updatedAt` 与 `lastError`。`core/crates/runtime/application/src/services/ModelCatalogService.rs:121`
- 13. `OPENAI_CODEX` 先抓取服务商远程模型列表，抓取后不再以 `catalogModelIds` 补充目录模型；目录要求由 `ModelSpecResolver::new` 在构造时完成。`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:866` `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:874`

## 来源

- `core/crates/runtime/application/src/services/ModelCatalogService.rs`（342 行）
- `core/crates/foundation/model/collects/ModelCatalog.rs`（65 行）
- `core/crates/foundation/model/src/ModelsDevCatalog.rs`（1206 行）
- `core/crates/foundation/model/src/ModelCatalog.rs`（508 行）
- `core/crates/foundation/model/src/ModelConfigData.rs`（1084 行）
- `core/crates/foundation/model/src/ModelThinking.rs`（402 行）
- `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs`（4302 行）
- `core/crates/runtime/application/src/data/preferences/ModelSpecResolver.rs`（453 行）
- `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs`（798 行）
- `core/crates/command/core/src/commands/model.rs`（1301 行）
- `core/crates/command/core/src/commands/mod.rs`（192 行）
- `apps/flutter/app/lib/ui/features/settings/model/ModelSettingsPanel.dart`（10266 行）
- `apps/flutter/app/lib/ui/common/ThinkingLevelText.dart`（44 行）
- `tools/build_scripts/models_dev_bundle.py`（65 行）
- `core/crates/runtime/application/build.rs`（554 行）
- 以上行数按新基线 6795281 实测。最初三份 seed 为已删除的模型目录文档、目录服务与固定列表文件，源码基线为 `AAswordman/Operit2 @ 59de537f6`（2026-11-16，本地 worktree 已核验 `git rev-parse HEAD`）；为核实内置补充元数据行与目录初始化的关系，另读 `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs` 与 `ModelSpecResolver.rs`（基线 59de537f6；非本页 seed）。`core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:875`
- 第 57 轮复核（基线 7fbfa2b）：上游删除了原模型目录文档，本页全部指向该文档的引用已迁到新树源码行，事实条数保持 74 条不变。本页相关源码文件与旧基线 d0ddc24 逐字相同，行为未变；原文档说法已逐条对新树代码核对，成立的改直接陈述并注明已由代码验证，与代码不符的两处说法（ChatGPT Codex 没有模型列表接口、目录识别不了时只有 OpenRouter 提供列表自带信息）已按代码改写。
- 否定性结论核验方法为历史记录（2026-11-16，基线 59de537f6）：当时对三份 seed 文件执行符号 grep，`getModelCatalogStatus`、`refreshModelCatalog`、`ModelProfile`、`ThinkingDialect` 与 thinking/reasoning 相关符号仅在原文档中命中，两份代码文件零命中；固定列表列定义逐字读表头注释，无思考档位相关列；补充元数据行共 20 行且无其他服务商行；本地模型不依赖目录的说法当时只来自原文档。上述符号与说法已在第 57 轮对新树源码逐条复核并改锚。`core/crates/foundation/model/collects/ModelCatalog.rs:2`
- 档位怎么写进请求由 `core/crates/provider/services/src/chat/llmprovider/ThinkingDialect.rs` 按接口协议决定，不在本页范围，未读未引。
- 原文档中"模型连接检测结果"一节超出本页四问范围，未写入正文（历史叙述，原文档已删除）。
- 上述源码文件中无平台分支表述，`platforms: [all]` 指 Core 侧目录服务本身不区分 Host。
