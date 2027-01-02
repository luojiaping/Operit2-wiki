---
title: Hooks
module: agent
platforms: [all]
sources: 13
date: 2026-11-11
---

## 概述

Hooks 是 ToolPkg 向应用暴露的扩展机制：每个 hook 是一次注册，记下所属包、hook 标识、函数名与函数来源，Core 在特定时机调用注册的函数（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:12`）。
本页覆盖三组内容：ToolPkg hook 的注册类型、聊天运行时状态 hook 的桥接、hook 超时与 SummaryHook 的关系。
本页机制位于 Core 侧 Rust 代码（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:27`）。
本页超时行为以 ToolPkgPreHookTimeout.rs 代码为准（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:16`）。

## AI 速览

- `ToolPkgHookInvocation` — 调用一个 ToolPkg hook 的完整输入（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:194`）
- `ToolPkgHookDispatcher` — 按已启用包名集合分发 hook 的 trait（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:213`）
- `decodeToolPkgHookResult` — hook 输出解码，合法 JSON 解码、其余原样返回字符串（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:227`）
- `ToolPkgChatRuntimeHookBridge` — 聊天运行时状态 hook 桥（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:27`）
- `ToolPkgSummaryHookBridge` — 摘要 hook 桥，把 ToolPkg 摘要 hook 接入 Core 摘要管线（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:23`）
- `SummaryHookRegistry` — Core 侧摘要 hook 注册表（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:61`）
- `ToolPkgPreHookTimeout` — before-hook 按插件隔离预算的超时策略（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:9`）
- 主入口：`dispatchStateChanged` 派发聊天运行时状态变更通知（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:79`）
- 主入口：`dispatchSummaryGenerateHooks` 在摘要生成三阶段派发摘要 hook（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:97`）
- 数据流向（聊天运行时）：聊天执行状态变更 → `dispatchStateChanged` → 各注册 hook 的主函数（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:79`）。
- 数据流向（摘要）：摘要生成三阶段调用 `dispatchSummaryGenerateHooks`（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:97`）。
- 数据流向（摘要）：`SummaryGenerateBridge` 把 ToolPkg 摘要 hook 接入该管线（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:65`）。
- 数据流向（摘要）：变更写回 `SummaryHookContext`（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:17`）。

## 核心机制

### 注册类型

- ToolPkgHooks.rs 共定义 16 个 Registration 结构体，其中 14 个是 hook 注册，另有菜单对话框子结构与 AI Provider 注册各 1 个（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:181`）。
- 应用生命周期 hook 由 `ToolPkgAppLifecycleHookRegistration` 登记，含事件名 `event`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:9`）。
- 消息处理插件由 `ToolPkgMessageProcessingHookRegistration` 登记，以 `pluginId` 标识插件（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:20`）。
- XML 渲染插件由 `ToolPkgXmlRenderHookRegistration` 登记，以 `pluginId` 加 `tag` 标识渲染目标（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:30`）。
- 输入菜单开关插件由 `ToolPkgInputMenuToggleHookRegistration` 登记，以 `pluginId` 标识插件（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:41`）。
- 聊天输入 hook 由 `ToolPkgChatInputHookRegistration` 登记（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:51`）。
- 聊天视图 hook 由 `ToolPkgChatViewHookRegistration` 登记（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:61`）。
- 聊天消息持久化 hook 由 `ToolPkgChatMessageHookRegistration` 登记（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:71`）。
- manifest 扩展处理器由 `ToolPkgManifestExtensionRegistration` 登记，以 `extensionKey` 标识扩展键（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:81`）。
- 聊天消息上下文菜单项由 `ToolPkgChatMessageMenuItemRegistration` 登记，含 `itemId`、`title`、`icon`、`order`、`senders` 与可选 `dialog`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:103`）。
- 菜单项对话框是子结构 `ToolPkgChatMessageMenuDialogRegistration`，只含 `screen` 与 `title` 两字段（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:91`）。
- 聊天运行时状态 hook 由 `ToolPkgChatRuntimeHookRegistration` 登记（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:114`）。
- 工具生命周期 hook 由 `ToolPkgToolLifecycleHookRegistration` 登记（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:124`）。
- prompt hook 与 summary hook 共用 `ToolPkgPromptHookRegistration` 登记，文档写明该结构覆盖两者（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:134`）。
- 创建初始化器由 `ToolPkgChatLifecycleHookRegistration` 登记，文档写明 `containerPackageName` 标识真实注册包而非插件返回的 owner（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:167`）。
- 宿主来源事件 hook 由 `ToolPkgHostEventRegistration` 登记，含 `source`、`trigger` 与 `enabled` 开关（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:184`）。
- 多数 hook 注册用 `hookId` 标识一次注册（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:11`）。
- 消息处理、XML 渲染与输入菜单开关三类用 `pluginId` 标识插件（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:22`）。
- `ToolPkgAiProviderRegistration` 是 ToolPkg 支撑的 AI Provider 注册结构，不是 hook 注册（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:144`）。
- 14 个 hook 注册结构都有 `containerPackageName`、`functionName` 与可选的 `functionSource`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:12`）；菜单对话框子结构只含 `screen` 与 `title`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:91`）；AI Provider 注册 `ToolPkgAiProviderRegistration`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:144`）是六组独立方法字段 `listModelsFunctionName`/`listModelsFunctionSource`、`sendMessageFunctionName`/`sendMessageFunctionSource`、`testConnectionFunctionName`/`testConnectionFunctionSource`、`calculateInputTokensFunctionName`/`calculateInputTokensFunctionSource`、`usageFunctionName`/`usageFunctionSource`、`checkinFunctionName`/`checkinFunctionSource`，无通用函数名与函数来源（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:152`、`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:158`）。

### 调用输入与结果解码

- 调用一个 ToolPkg hook 的完整输入是 `ToolPkgHookInvocation`，含包名、函数名、事件、事件名、插件 id 与事件载荷（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:194`）。
- ToolPkgHookInvocation 的 `timeoutMillis` 是可选的毫秒超时（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:207`）。
- `timeoutMillis` 的文档写明它只约束显式定时的 before hook，普通 hook 等待完成（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:206`）。
- `ToolPkgHookDispatcher` 规定 `dispatchToolPkgHook` 按已启用包名集合调用一个 ToolPkg hook（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:216`）。
- `decodeToolPkgHookResult` 把 hook 输出为空或非 JSON 时原样返回字符串，合法 JSON 则解码为 JSON 值（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:227`）。
- `decodeToolPkgHookResult` 输入为 None 时返回 None（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:228`）。

### hook 结果模型

- XML 渲染 hook 的对象结果是 `ToolPkgXmlRenderHookObjectResult`，含 `handled`、`text`、`content` 与 `composeDsl`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:22`）。
- 渲染 hook 的 Compose DSL 结果是 `ToolPkgXmlRenderHookComposeDslResult`，含 `screen`、`state`、`memo` 与 `moduleSpec`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:10`）。
- 工具生命周期事件载荷是 `ToolPkgToolLifecycleEventPayload`，含工具名、参数、授权结果与执行结果字段（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:34`）。
- prompt hook 的一轮对话是 `ToolPkgPromptTurn`，含 `kind`、`content`、`parts`、可选 `toolName` 与 `metadata`（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:52`）（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:59`）。
- prompt hook 的对象结果是 `ToolPkgPromptHookObjectResult`，含原始输入、处理后输入、两份历史、系统提示、工具提示与可用工具（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:68`）。

### 聊天运行时桥接

- `ToolPkgChatRuntimeHookBridge` 的 `register` 把应用运行时按 `registryKey` 存入按运行时分键的状态表，供后续分发取用（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:27`、`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:39`）。
- `syncToolPkgRegistrations` 从已启用容器的 `chatRuntimeHooks` 同步聊天运行时 hook 注册（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:53`、`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:64`）。
- 同步时每个注册的包名取容器 `packageName`，hook 标识取 hook 的 id，函数名取 hook 的 function（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:68`）。
- 注册时订阅包目录变更监听，目录变化时重同步遗留桥的注册（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgCommonBridgePlugin.rs:39`）。
- 聊天执行状态更新的发布路径调用 `dispatchToolPkgChatRuntimeStateChange`（`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1297`）。
- `dispatchToolPkgChatRuntimeStateChange` 把聊天执行状态变更交给聊天运行时桥（`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1261`）。
- `dispatchStateChanged` 接收聊天 id、新状态、活跃聊天 id 与三组计数、当前轮次与任务标题，通知经 `scheduleToolPkgNotification` 异步发出（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:79`、`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:95`）。
- 派发入口先取已注册的运行时状态，未注册时直接返回，不发出通知（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:90`）。
- 异步任务克隆当前注册列表，注册为空时直接返回，不执行任何 hook（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:103`）。
- 每个 hook 经 `runToolPkgMainHook` 执行，事件为 `TOOLPKG_EVENT_CHAT_RUNTIME`，事件名是 `CHAT_RUNTIME_EVENT_STATE_CHANGED`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:130`）。
- `TOOLPKG_EVENT_CHAT_RUNTIME` 的值是 toolpkg_chat_runtime（`core/crates/plugin/sdk/src/toolpkg/ToolPkgCommonPluginConstants.rs:29`）。
- `CHAT_RUNTIME_EVENT_STATE_CHANGED` 的值是 state_changed（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:24`）。
- 单个 hook 成功记 done 日志，失败记 error 日志，循环继续执行下一个 hook（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:146`、`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:156`）。
- 载荷的 slot 固定为 main，活跃聊天 id 先排序再装入（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:191`）。
- 载荷含状态、展示文本、工具名、进度、是否活跃、活跃聊天 id 与三组计数、任务标题与当前轮次，时间戳取当前毫秒时间（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:192`）。
- `stateName` 把 12 种 `InputProcessingState` 映射为线名（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:206`）。
- `stateMessage` 只对带 message 字段的状态返回展示文本，其余返回 None（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:225`）。
- `stateToolName` 只对 ExecutingTool、ToolProgress、ProcessingToolResult 三种状态返回工具名（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:241`）。
- `stateProgress` 只对 ToolProgress 返回进度值（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:252`）。
- `stateIsActive` 在 Idle、Completed、Error 时为 false，其余状态为 true（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:261`）。
- 聊天运行时 hook 用不限时的 `runToolPkgMainHook` 执行，未传入超时预算（`core/crates/tool/services/src/tools/packTool/RuntimePackageManager.rs:5065`）。

### hook 超时

- 每插件 before-hook 预算秒数来自持久化偏好，由 ToolPkgPreHookTimeout 的 `fromPreferences` 读取，同一分发内每个插件各有一份（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:16`）。
- `fromSeconds` 把秒数钳制在 1 到 60 秒之间再换算为每插件毫秒上限，不再生成全分发共享的截止时间（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:24`）。
- `ToolPkgPreHookTimeout` 按包名跟踪每个插件在一次分发内各自的 pre-hook 剩余预算，插件之间互不消耗、互不刷新（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:9`）。
- `forStage` 只对 11 个 before 阶段创建按插件隔离的预算（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:50`）。
- 11 个阶段是 before_process、before_prepare_history、before_finalize_prompt、before_send_to_model、before_prepare_summary_prompt、before_compose_system_prompt、compose_system_prompt_sections、build_tool_prompt、before_compose_tool_prompt、filter_tool_prompt_items、filter_tool_call_tools（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:40`）。
- 不在名单内的阶段返回 None，不创建预算（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:50`）。
- 有预算时先以异步的 `remainingMillis` 按包名取该插件的剩余时间（原 remainingTimeoutMillis 已删除，由它改名承接），再调用带毫秒超时的 `runToolPkgMainHookWithTimeoutMillis`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:73`）。
- 无预算时调用不限时的 `runToolPkgMainHook`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:100`）。
- 有预算的 hook 跑完后按本次实际耗时扣减该插件的剩余预算，扣完不为正且 hook 本身成功时返回 `reportToolPkgHookTimeout` 的超时错误，hook 本身失败时保留其原错误（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:94`）。
- 该插件剩余预算耗尽时 `remainingMillis` 返回 None，runHook 以 `reportToolPkgHookTimeout` 的超时错误返回，不再启动该插件的下一个 hook，其他插件的预算不受影响（原 remainingTimeoutMillis 已删除）（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:73`）。
- 异步的 `remainingMillis` 按包名查该插件的剩余预算，首次取上限 `limitMillis`，扣减本次调用耗时后写回，剩余为正才返回 Some；等待其他插件的时间不计入（原 remainingTimeoutMillis 已删除，由它改名承接）（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:118`）。

### hook 与 SummaryHook 的关系

- `SummaryHookRegistry` 是 Core 侧原生的摘要 hook 注册表，与 ToolPkg hook 注册是两套机制（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:61`）。
- `SummaryHookContext` 是摘要 hook 的上下文，含阶段、两份历史、系统提示、摘要提示与摘要结果（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:17`）。
- 摘要 hook 返回的变更经 `applySummaryHookMutation` 写回上下文，只写有值的字段（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:114`）。
- `SummaryGenerateHook` 是摘要生成 hook 的 trait，同步版默认返回 None，异步版默认转调同步版（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:48`）。
- `registerSummaryGenerateHook` 按 id 原子替换同名 hook 并注册到派发顺序末尾，避免重复（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:73`）。
- `dispatchSummaryGenerateHooks` 先快照当前 hook 列表再按序执行（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:97`）。
- 注册表分发中任一已注册 hook 返回错误时直接返回错误，成功返回的变更立即应用（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:104`）。
- 摘要桥的 `register` 把 `SummaryGenerateBridge` 注册进 `SummaryHookRegistry`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:29`）。
- `SummaryGenerateBridge` 的 id 是 builtin.toolpkg.summary-generate-bridge（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:72`）。
- ToolPkg 摘要 hook 以一个内置 Rust hook 的身份参与 Core 摘要管线，不是独立的第二条管线（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:29`）。
- 摘要桥的同步从已启用容器的 `summaryGenerateHooks` 取注册，复用 `ToolPkgPromptHookRegistration` 结构登记（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:51`）。
- 摘要 hook 的事件名是 `TOOLPKG_EVENT_SUMMARY_GENERATE`，值是 toolpkg_summary_generate（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:104`）。
- 摘要桥按当前阶段取超时预算，偏好读取失败时直接返回错误；单个摘要 hook 调用失败则跳过该 hook 继续后续 hook（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:86`）。
- 摘要桥把 hook 返回值解码后交 `parse_summary_hook_result` 解析，对象结果反序列化为变更，字符串结果按阶段写入摘要提示或摘要结果（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:115`）。
- 对象结果按字段名反序列化为变更，覆盖两份历史、系统提示、摘要提示、摘要结果与元数据（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:167`）。
- ToolPkg 摘要 hook 上下文现含完整 `chatHistory` 与 `preparedHistory`，随每轮 hook 调用传入（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:156`）。
- 字符串结果按阶段写入变更：`before_prepare_summary_prompt` 与 `before_send_to_model` 写摘要提示，`after_generate_summary` 写摘要结果（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:177`）。
- 结果为 None 或 null 时 `parse_summary_hook_result` 返回 None，不产生变更（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:167`）。
- 对象字段类型不对时对象结果反序列化返回错误（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:173`）。
- 返回布尔、数组等其他类型时解析返回错误（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:184`）。
- 任一摘要 hook 改了内容就返回 `Some` 包裹的 `SummaryHookMutation`，否则返回 None（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:136`）。
- 摘要生成在 before_prepare_summary_prompt 阶段派发摘要 hook（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:269`）。
- 摘要生成在 before_send_to_model 阶段派发摘要 hook（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:303`）。
- 摘要生成在 after_generate_summary 阶段派发摘要 hook（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:348`）。
- `before_prepare_summary_prompt` 分发前先用 `buildSummaryPreparedHistory` 预生成 `prepared_history`，不再传空历史（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:258`）。
- 分发后用 `reconcileSummaryPreparedHistory` 对账，取 hook 改动后的 preparedHistory（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:272`）。
- before_prepare_summary_prompt 与 before_send_to_model 在超时名单内（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:39`）。
- after_generate_summary 不在名单内、不创建预算（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:141`）。
- JS 侧摘要 hook 对象结果是 `ToolPkgSummaryHookObjectResult`，字段与摘要上下文对应（`core/crates/plugin/sdk/src/js_sdk/toolpkg.rs:1128`）。
- 摘要机制的完整说明见 [[agent-compaction|上下文压缩与摘要]]。

## 关键符号

- `ToolPkgHookInvocation` — 调用一个 ToolPkg hook 的完整输入（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:194`）
- `ToolPkgHookDispatcher` — 按已启用包名集合分发 hook 的 trait（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:213`）
- `decodeToolPkgHookResult` — hook 输出解码（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:227`）
- `ToolPkgChatRuntimeHookRegistration` — 聊天运行时状态 hook 的注册结构（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:114`）
- `ToolPkgPromptHookRegistration` — prompt hook 或 summary hook 的注册结构（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs:134`）
- `ToolPkgChatRuntimeHookBridge` — 聊天运行时状态 hook 桥（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:27`）
- `ToolPkgSummaryHookBridge` — 摘要 hook 桥（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:23`）
- `SummaryHookRegistry` — Core 侧摘要 hook 注册表（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:61`）
- `SummaryHookContext` — 摘要 hook 的上下文（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:12`）
- `SummaryHookMutation` — 摘要 hook 返回的变更（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:29`）
- `ToolPkgPreHookTimeout` — before-hook 按插件隔离预算的超时策略（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:9`）
- `ToolPkgXmlRenderHookObjectResult` — XML 渲染 hook 的对象结果（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:18`）
- `ToolPkgPromptHookObjectResult` — prompt hook 的对象结果（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:64`）
- `ToolPkgToolLifecycleEventPayload` — 工具生命周期事件载荷（`core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs:30`）

## 调用链

### 聊天运行时状态通知

1. 聊天执行状态更新的发布路径调用 `dispatchToolPkgChatRuntimeStateChange`（`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1297`）。
2. `dispatchToolPkgChatRuntimeStateChange` 把聊天执行状态变更交给聊天运行时桥（`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1261`）。
3. `dispatchStateChanged` 经 `scheduleToolPkgNotification` 把通知异步发出（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:79`、`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:95`）。
4. 派发入口先取已注册的运行时状态，未注册时直接返回（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:90`）。
5. 异步任务克隆当前注册列表，注册为空时直接返回（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:103`）。
6. 逐个 hook 经 `runToolPkgMainHook` 执行，事件为 `TOOLPKG_EVENT_CHAT_RUNTIME`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:130`）。
7. 单个 hook 成功记 done 日志（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:146`）。
8. 单个 hook 失败记 error 日志，循环继续执行下一个 hook（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs:156`）。

### 摘要生成

1. 摘要生成在 before_prepare_summary_prompt 阶段派发摘要 hook（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:269`）。
2. 摘要生成在 before_send_to_model 阶段派发摘要 hook（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:303`）。
3. 摘要生成在 after_generate_summary 阶段派发摘要 hook（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:348`）。
4. `dispatchSummaryGenerateHooks` 先快照当前 hook 列表再按序执行（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:97`）。
5. 摘要桥按当前阶段取超时预算（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:86`）。
6. 每个 ToolPkg 摘要 hook 经带预算的执行入口运行，事件为 `TOOLPKG_EVENT_SUMMARY_GENERATE`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:104`）。
7. hook 返回值经 `decodeToolPkgHookResult` 解码后交 `parse_summary_hook_result` 解析（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:115`）。
8. 对象结果按字段名反序列化为变更，覆盖两份历史、系统提示、摘要提示、摘要结果与元数据（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:167`）。
9. 有变更返回 `Some` 包裹的 `SummaryHookMutation`，否则返回 None（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:136`）。
10. 变更经 `applySummaryHookMutation` 写回上下文，注册表分发中任一已注册 hook 返回错误时直接返回（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:104`）。

### before-hook 超时

1. 派发方按阶段调 `forStage` 取预算（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:50`）。
2. 有预算时用该插件的剩余预算调 `runToolPkgMainHookWithTimeoutMillis`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:77`）。
3. 跑完后按本次实际耗时扣减该插件的剩余预算，扣完不为正且 hook 本身成功才返回超时错误（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:93`）。
4. 该插件剩余预算耗尽时不再启动它的下一个 hook，其他插件不受影响（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:73`）。
5. 不在名单内的阶段不创建预算，不限时执行（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs:50`）。

## 来源

- core/crates/plugin/sdk/src/toolpkg/ToolPkgHooks.rs（seed：hook 注册类型、调用输入、结果解码）
- core/crates/plugin/sdk/src/toolpkg/ToolPkgHookModels.rs（seed：hook 结果模型）
- core/crates/runtime/application/src/plugins/toolpkg/ToolPkgChatRuntimeHookBridge.rs（seed：聊天运行时 hook 桥）
- core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs（补充：摘要 hook 桥）
- core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs（补充：Core 侧摘要 hook 注册表）
- core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPreHookTimeout.rs（补充：before-hook 超时策略）
- core/crates/runtime/application/src/plugins/toolpkg/ToolPkgCommonBridgePlugin.rs（补充：各桥注册与目录变更同步）
- core/crates/runtime/application/src/plugins/toolpkg/ToolPkgPromptHookBridge.rs（补充：按应用运行时绑定聊天 hook 桥）
- core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs（补充：聊天运行时状态变更触发点）
- core/crates/provider/services/src/chat/enhance/ConversationService.rs（补充：摘要生成三阶段派发点）
- core/crates/plugin/sdk/src/toolpkg/ToolPkgCommonPluginConstants.rs（补充：事件常量值）
- core/crates/tool/services/src/tools/packTool/RuntimePackageManager.rs（补充：主 hook 入口与超时入口）
- core/crates/plugin/sdk/src/js_sdk/toolpkg.rs（补充：JS 侧摘要 hook 对象结果）
