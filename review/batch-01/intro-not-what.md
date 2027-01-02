---
title: Operit2 不是什么
module: intro
platforms: [all]
sources: [README.md, README-zh.md, docs/core-node-space-binding-architecture.md, docs/link-access-architecture.md, apps/cli/src/cli/link.rs, core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs, core/crates/foundation/model/src/ModelConfigData.rs, core/crates/persistence/store/src/PreferencesDataStore.rs, core/crates/node/runtime/src/CoreNodeRouter.rs, core/crates/node/runtime/src/RuntimeRemoteLinkService.rs, core/crates/node/runtime/src/peer/space_join.rs, core/crates/node/runtime/src/peer/sync_dispatch.rs, core/crates/persistence/store/src/CoreNodeBindingStore.rs, core/crates/persistence/store/src/CoreSpaceStore.rs, core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs, core/crates/application/core/src/lib.rs, core/crates/application/core/README.md, core/crates/provider/services/src/chat/config/SystemToolPrompts.rs]
date: 2026-11-11
---

# Operit2 不是什么

## 概述

Operit2 的定位是一个连接用户设备空间的 `Agent` 核心，见 `README.md:3`。本页只讲 Operit2 不是什么：以 README 与架构文档原文划出的边界为准，不做引申，见 [[intro-overview|Operit2 是什么]]。

预览阶段，底层结构、数据格式、插件契约和跨设备流程仍未冻结，见 `README.md:15`。架构文档中标注为目标、计划或演进方向的内容不代表所有平台已经实现，判断当前实际行为以源码、命令帮助输出、构建结果和目标平台运行结果为准，见 `README.md:246`。

## AI 速览

- `CoreNode` — 运行 Core 的应用实例，见 `README.md:19`
- `Space` — 定义成员和协作范围，见 `docs/core-node-space-binding-architecture.md:9`
- `Binding` — 一个 key 的下一次路由执行由哪个 `CoreNode` 完成，见 `docs/core-node-space-binding-architecture.md:11`
- `Host` — 节点本地能力的来源，见 `README.md:19`
- `HostManager` — 启动一棵 Core 树时由 Host 提供的输入，见 `core/crates/application/core/src/lib.rs:26`
- `OperitApplication` — `CoreApplication` 创建的 runtime 应用，见 `core/crates/application/core/README.md:10`
- `LocalCoreProxy` — `CoreNode` 的组成部分，见 `core/crates/application/core/README.md:10`
- `Router` — 在当前 `Space` 中决定操作应发往哪里、是否允许转发，见 `docs/link-access-architecture.md:9`

主入口：operit2 cli link space `join [device-name|number]`（`apps/cli/src/cli/link.rs:253`），加入请求要求当前配对关系，见 `core/crates/node/runtime/src/peer/space_join.rs:177`。README 示例的 `space join <session-name>` 形式与源码 usage 不一致，以 usage 为准。

数据流向：任务交接以工具结果已持久化、下一轮模型请求尚未开始为边界，目标节点取得同步记录后继续，见 `README.md:23`。

## 核心机制

### 没有固定主节点

`Space` 中的节点地位对等，见 `README.md:21`。
`Linux` 云端设备承担更多任务也不会因此成为固定的主节点，见 `README.md:21`。
服务监听方、连接发起方和请求执行方只是一次连接或调用中的角色，不形成主节点和从节点，见 `docs/core-node-space-binding-architecture.md:13`。
`Linux` 云端设备是 `Space` 中的普通 `CoreNode`，不因此拥有中心身份，见 `README.md:102`。

### 加入 Space 不继承权限

加入 `Space` 不会自动授予节点其他设备的系统权限，见 `README.md:21`。
`Space` 成员资格不会授予其他节点读取本机文件、使用本机终端或获得管理员/root 能力，见 `README.md:128`。
README 声明 `API` key、设备私钥、配对密钥、session 和本地平台权限默认属于节点本地，不随加入 `Space` 复制，见 `README.md:129`。
实现与该原则冲突：ModelConfigManager 经 `preferenceStore` 用 `PreferencesDataStore::newWithStorage` 打开模型配置存储，见 `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:223`。
PreferencesDataStore 的 `newWithStorage` 创建 `Space` 偏好存储，见 `core/crates/persistence/store/src/PreferencesDataStore.rs:1914`。
该存储为存储路径创建 `PreferencesSyncDescriptor` 形式的 `syncDescriptor`，见 `core/crates/persistence/store/src/PreferencesDataStore.rs:1945`。
该存储挂接 `syncOperationStore`，见 `core/crates/persistence/store/src/PreferencesDataStore.rs:1946`。
`writeProvider` 把完整 `ProviderProfile` 作为同步偏好值写入 `provider_<id>`，见 `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2281`。
`ProviderProfile` 包含 `apiKey` 与 `apiKeyPool`，见 `core/crates/foundation/model/src/ModelConfigData.rs:860`、`core/crates/foundation/model/src/ModelConfigData.rs:869`、`core/crates/foundation/model/src/ModelConfigData.rs:871`。
因此 `Provider` 凭证存在随配置同步的路径，不要把 `Provider` 凭证与设备身份、配对密钥、操作系统权限统称不复制，见 `core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs:2281`。
以上同步路径只核对到代码，未做真实双设备同步实验。
`Full` 只表示 AI 能力限制放宽，不表示 `Host` 提权，也不能创造操作系统没有的能力，见 `README.md:130`。
设备身份、配对 secret 和 `Host` 授权保持节点本地，`Space` 成员资格不授予其他节点直接读取本机文件或终端的能力，见 `README.md:129`。

### 不搬迁运行中的东西

任务交接以工具结果已持久化、下一轮模型请求尚未开始为边界，见 `README.md:23`。
任务接续依赖保存的上下文和任务事实，不搬迁正在运行的模型请求、终端进程或浏览器会话，见 `README.md:23`。
活动中的进程和实时会话仍然属于原节点，备份不等于所有运行时状态已经能够无缝迁移，见 `README.md:91`。
上下文压缩与交接的两个条件无关，见 `docs/core-node-space-binding-architecture.md:25`。
实时结果由 Link 承载，离线后可恢复的事实由持久化同步保证，见 `docs/core-node-space-binding-architecture.md:38`。
目标须等到本地副本覆盖交接要求的写入再恢复执行，收到交接消息本身不能推进同步时钟，见 `docs/core-node-space-binding-architecture.md:28`。

### Binding 只决定下一步，不移动数据

`Binding` 只表达一句话：这个 key 对应的下一次路由执行由哪个 `CoreNode` 完成，见 `docs/core-node-space-binding-architecture.md:11`。
`Binding` 不表示业务数据位于目标节点，见 `docs/core-node-space-binding-architecture.md:11`。
同一个 Agent 的不同聊天可以绑定不同 `CoreNode`，切换 `Binding` 不会移动 Agent，也不会移动其对话，见 `docs/core-node-space-binding-architecture.md:11`。
`Binding` 改变不移动数据，见 `docs/core-node-space-binding-architecture.md:11`。
一个 chat 的同一执行轮次只有一个节点可以推进，见 `docs/core-node-space-binding-architecture.md:3`。
原节点离线时可把后续执行交给可达且有资格的成员，接管不自动续跑旧任务，见 `docs/core-node-space-binding-architecture.md:34`。
`effectiveBinding` 在目标不可达时只修改返回副本的 `nodeId`，不写回持久化 `Binding`，见 `core/crates/node/runtime/src/CoreNodeRouter.rs:462`。
`generation` 在比较写入成功后递增，见 `core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`。
因此该基线实现只支持本次选择本地执行，不能承诺持久化 `Binding` 已完成原子接管，见 `core/crates/node/runtime/src/CoreNodeRouter.rs:462`。

### Space 不表达执行位置与数据归属

`Space` 定义成员和协作范围，并组织节点之间的持久化同步，见 `README.md:19`。
`Space` 定义协作范围，执行归属由 `Binding` 决定，见 `docs/core-node-space-binding-architecture.md:11`。
加入空间不自动获得存储或系统权限，见 `docs/core-node-space-binding-architecture.md:9`。
哪些设备协作、能在哪里执行、谁推进下一步是三个分开的问题，对应 `Space`、`CoreNode` 与 `Binding`，见 `docs/core-node-space-binding-architecture.md:9`。
监听连接、发起调用、保存数据和执行任务是不同角色，不能由其中一个推出其余三个，见 `docs/core-node-space-binding-architecture.md:13`。
业务副本同步只在双方都具备 `storage.provide` 且实际提供 Core 存储服务时运行，见 `core/crates/node/runtime/src/peer/sync_dispatch.rs:136`。

### 不是中心化 Server

`Web Access` 不是自动加入 `Space` 的浏览器节点，也不是中心化 Agent Server，见 `README.md:100`。
打开 `Web Access` 页面不会自动让浏览器成为 `Space` 中的独立节点，见 `README.md:73`。
当前仓库还没有可以直接发布的完整 Server 产品，见 `README.md:104`。
`ESP32` Edge Node 不保存完整业务副本，见 `README.md:103`。
当前以个人设备空间为主要场景，尚未验证数千节点调度，也不以企业组织治理为产品目标，见 `README.md:149`。

### 不是全平台相同

单节点 Agent 的能力取决于平台 `Host`、模型 Provider 和本地配置，见 `README.md:31`。
单节点 Agent 的能力并不在所有平台完全相同，见 `README.md:40`。
架构文档中标注为目标、计划或演进方向的内容不代表所有平台已经实现，见 `README.md:246`。

### 配对不等于加入

配对建立直接信任，加入空间决定协作范围，两者都不代替业务授权，见 `docs/link-access-architecture.md:12`。
退出设备空间时本机成员记录改写为新 `spaceId` 的单设备空间，见 `core/crates/persistence/store/src/CoreSpaceStore.rs:433`。
身份是本地隔离边界，不同身份各自持有节点身份、配对关系、空间和业务数据，见 `docs/core-node-space-binding-architecture.md:13`。
下列数据默认保持节点本地，不随加入 `Space` 复制：`API` key、设备私钥、配对密钥、session 和本地平台权限，见 `README.md:129`。
应用界面缩放归本机 `CoreNode` 所有、从不复制到设备空间，见 `core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs:274`。

## 关键符号

- `CoreNode` — 运行 Core 的应用实例，见 `README.md:19`
- `CoreApplication` 创建 `OperitApplication`、`LocalCoreProxy`、`CoreNodeLocalRuntime`、`CoreNodeRouter` 与 `RuntimeRemoteLinkService`，见 `core/crates/application/core/README.md:10`
- `Space` — 定义成员和协作范围，见 `docs/core-node-space-binding-architecture.md:9`
- `Binding` — 一个 key 的下一次路由执行由哪个 `CoreNode` 完成，见 `docs/core-node-space-binding-architecture.md:11`
- `chatId` — 聊天 `Binding` 直接以 `chatId` 为 key 比较写入，见 `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240`
- `generation` — 比较写入成功后 `generation` 递增，见 `core/crates/persistence/store/src/CoreNodeBindingStore.rs:151`
- `Router` — 在当前 `Space` 中决定操作应发往哪里、是否允许转发，见 `docs/link-access-architecture.md:9`
- 转发不能据此推断目的设备的系统能力已获授权，见 `docs/link-access-architecture.md:9`
- `list_core_nodes` — 列出当前设备与设备空间内全部设备及可达性，见 `core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:817`
- `switch_core` — 为另一台当前可达设备输出目标标记，目标不是可达的空间成员时失败，见 `core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:821`
- 数据进度 — 目标本地副本须覆盖交接要求的写入才能恢复执行，见 `docs/core-node-space-binding-architecture.md:28`
- `Host` — 节点本地能力的来源，见 `README.md:19`

## 调用链

切换执行节点发生在工具调用已经完成、工具结果已经持久化、下一轮模型请求尚未发起的边界，见 `docs/core-node-space-binding-architecture.md:25`。完整流程：

1. node-A 的模型产生 `switch_core` 目标标记，目标须是当前可达的设备空间成员，见 `core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:821`
2. 本轮结束后，运行时先确认目标设备的当前对话上下文完整，上下文不完整则中止切换并保留原设备；工作区文件在后台同步，下载完成不是切换前提，见 `core/crates/provider/services/src/chat/config/SystemToolPrompts.rs:822`
3. 以 `chatId` 为 key 比较写入 `Binding`，把执行者从当前节点换到目标节点，见 `core/crates/node/runtime/src/RuntimeRemoteLinkService.rs:1240`
4. 比较写入成功后执行代次递增，旧执行者观察到代次变化就不能再发起下一轮，见 `docs/core-node-space-binding-architecture.md:27`
5. 目标取得新绑定时须等本地副本覆盖交接要求的写入，见 `docs/core-node-space-binding-architecture.md:28`
6. 收到交接消息本身不能推进同步时钟，见 `docs/core-node-space-binding-architecture.md:28`
7. 新绑定已生效而数据尚未就绪时，恢复失败必须显式可见，见 `docs/core-node-space-binding-architecture.md:30`
8. 入口节点保持一条逻辑响应流，按新绑定接入下一段执行，见 `docs/core-node-space-binding-architecture.md:38`
9. 实时结果由 Link 承载，离线后可恢复的事实由持久化同步保证，见 `docs/core-node-space-binding-architecture.md:38`
10. 目标节点依据保存的上下文和任务事实继续工作，不搬迁正在运行的模型请求、终端进程或浏览器会话，见 `README.md:23`

## 来源

- README.md（266 行）
- README-zh.md（267 行）
- docs/core-node-space-binding-architecture.md（50 行）
- docs/link-access-architecture.md（26 行）
- apps/cli/src/cli/link.rs（341 行）
- core/crates/runtime/application/src/data/preferences/ModelConfigManager.rs（4245 行）
- core/crates/foundation/model/src/ModelConfigData.rs（1092 行）
- core/crates/persistence/store/src/PreferencesDataStore.rs（3144 行）
- core/crates/node/runtime/src/CoreNodeRouter.rs（6225 行）
- core/crates/node/runtime/src/RuntimeRemoteLinkService.rs（1575 行）
- core/crates/node/runtime/src/peer/space_join.rs（1583 行）
- core/crates/node/runtime/src/peer/sync_dispatch.rs（143 行）
- core/crates/persistence/store/src/CoreNodeBindingStore.rs（414 行）
- core/crates/persistence/store/src/CoreSpaceStore.rs（3190 行）
- core/crates/foundation/host-contract/src/RuntimeStorageLayout.rs（804 行）
- core/crates/application/core/src/lib.rs（320 行）
- core/crates/application/core/README.md（28 行）
- core/crates/provider/services/src/chat/config/SystemToolPrompts.rs（915 行）
