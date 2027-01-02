---
title: Agent 回路总览
module: agent
platforms: [all]
sources: 6
date: 2026-11-11
---

## 概述

本页描述一轮 Agent 请求在 Core 层的完整链路，从用户输入经模型工具循环到回填（`core/crates/runtime/application/src/services/ChatServiceCore.rs:810`）。
回路逻辑在 Rust Core 层实现，全部平台共用；`ChatInputMenuSettings` 的设置属于聊天绑定选定的执行 Core，不属于 UI 设备（`core/crates/runtime/application/src/services/ChatServiceCore.rs:133`）。
ChatServiceCore 是 Runtime 域的聊天服务核心（见 [[core-runtime|Runtime 总览与 OperitApplication]]），持有四个委托与服务字段（`core/crates/runtime/application/src/services/ChatServiceCore.rs:327`）。
模型工具循环本体在 EnhancedAIService 内，本页 seed 未通读其实现，只核实调用点（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:498`）。
轮次编排本体在 MessageCoordinationDelegate，本页只读过其中 `sendRoutedContinuation` 与总结检查相关区段（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:566`）。

## AI 速览

- `sendUserMessage` — `operit_core_route` 路由入口，绑定键为 `chatIdOverride`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:810`）
- `startUserMessage` — 发送入口，跑输入钩子后交协调委托（`core/crates/runtime/application/src/services/ChatServiceCore.rs:858`）
- sendUserMessageStream — 按 `expectedByteLength` 收完流式文本再发送（`core/crates/runtime/application/src/services/ChatServiceCore.rs:832`）
- `newEnhancedAiServiceForChat` — 按会话 id 取独占 `EnhancedAIService`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:643`）
- MessageCoordinationDelegate.sendUserMessage — 协调委托的发送入口（`core/crates/runtime/application/src/services/ChatServiceCore.rs:444`）
- AIMessageManager.sendMessage — 登记本次发送操作（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:351`）
- `getMemoryFromMessages` — 从最后一条总结起取历史（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:710`）
- prepare_conversation_history — 跑钩子、注入系统提示、原样保留结构化历史（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:134`）
- summarizeMemory — 只总结上一次总结之后的消息（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:575`）
- `shouldGenerateSummary` — 只看配置的上下文 token 阈值（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:697`）
- `insertSummary` — 只在用户或 AI 消息处插入总结（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1870`）
- `compactChat` — 手动压缩为检查点，不论阈值（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）
- switch_core — 内置工具，预检目标节点（`core/crates/tool/services/src/tools/ToolRegistration.rs:214`）
- `resolveSwitchCoreTarget` — 解析目标节点引用（`core/crates/tool/services/src/tools/ToolRegistration.rs:1516`）
- `beforeChangeRoute` — Binding 移动前检查执行归属（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`）
- `afterChangeRoute` — 路由变更到达目标 Core 后恢复目标会话（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1100`）
- `resumeFromRouteContext` — 用路由上下文恢复轮次（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1015`）
- `sendRoutedContinuation` — 路由续发，不先做总结检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:566`）
- `generateLocalLlm` — 只在 Binding 归属节点做模型推理（`core/crates/runtime/application/src/services/ChatServiceCore.rs:612`）
- `callToolPkgRoute` — 经 Binding 路由执行插件方法（`core/crates/runtime/application/src/services/ToolPkgRouteService.rs:22`）
- cancelOperationForId — 先取消令牌再关流、调 cancelConversation（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1074`）
- `steerMessage` — 只引导当前逻辑轮次（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1131`）

## 核心机制

### 一轮发送链路

`sendUserMessage` 是 `operit_core_route` 路由入口，绑定键为 `chatIdOverride`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:810`）。
路由入口把一轮发送交给 `startUserMessage` 执行（`core/crates/runtime/application/src/services/ChatServiceCore.rs:823`）。
没有显式会话 id 时，发送入口先调 `initializeChatHistory` 再解析输入会话（`core/crates/runtime/application/src/services/ChatServiceCore.rs:891`）。
原生序列执行要求 `admittedLease` 与 `deferSequenceCompletion`、`nativeExecutionId` 同时有或同时无（`core/crates/runtime/application/src/services/ChatServiceCore.rs:887`）。
非续发（`continuation` 为空）且 `chatInputSubmitRequestedHandled` 未处理过时，发送前派发 `CHAT_INPUT_EVENT_SUBMIT_REQUESTED` 输入钩子，由 `dispatchRegisteredChatInputHooks` 执行（`core/crates/runtime/application/src/services/ChatServiceCore.rs:401`）。
非续发且未处理过时，钩子返回 `CHAT_INPUT_SUBMIT_ACTION_BLOCK` 或 `CHAT_INPUT_SUBMIT_ACTION_CONSUME` 时本轮不发送（`core/crates/runtime/application/src/services/ChatServiceCore.rs:409`）。
非续发且未处理过时，钩子返回 `CHAT_INPUT_SUBMIT_ACTION_REPLACE` 或 `CHAT_INPUT_SUBMIT_ACTION_ALLOW` 时继续发送，`REPLACE` 在钩子给出文本时用该文本替换输入（`core/crates/runtime/application/src/services/ChatServiceCore.rs:423`）。
非续发且 `chatInputSubmittedHandled` 未处理过时，提交后派发 `CHAT_INPUT_EVENT_SUBMITTED` 输入钩子，钩子错误用 `?` 直接传播（`core/crates/runtime/application/src/services/ChatServiceCore.rs:435`）。
钩子跑完后调用 `invalidateToggleDefinitions` 使输入菜单开关定义失效（`core/crates/runtime/application/src/services/ChatServiceCore.rs:441`）。
待处理队列的投递状态由 `QueueDelivery` 状态机管理，取值为 `Ready`、`Submitting`、`ManualInterrupt`、`Blocked`，发送启动不再把非空队列标记为阻塞（`core/crates/runtime/application/src/services/ChatServiceCore.rs:229`）。
每轮发送通过 `newEnhancedAiServiceForChat` 取该会话独占的 AI 服务实例，未初始化时返回错误（`core/crates/runtime/application/src/services/ChatServiceCore.rs:893`）。
发送入口经 ChatUserMessageStarter 捕获协调委托，再由启动器把本轮交给委托的 `sendUserMessage`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:444`）。
sendMessage 先取该工具处理器所属运行时的 chatManagerState 状态，再经 `updateSnapshot` 在 `operations` 上 `register` 登记本次发送操作，取操作 id（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:371`）。
sendMessage 用 `promptHistoryOverride` 覆盖时跳过 `getMemoryFromMessages`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:390`）。
图片链接与媒体链接不再按偏好轮数裁剪：sendMessage 调 `limitImageLinksInChatHistory`、`limitMediaLinksInChatHistory` 时均传 `i32::MAX`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:405`）。
sendMessage 先调 `limitImageLinksInChatHistory` 再调 `limitMediaLinksInChatHistory` 裁剪历史（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:407`）。
插件消息处理钩子命中时由插件执行接管本次发送（`ToolPkgMessageProcessingBridge::createExecutionIfMatched`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:409`）。
偏好关闭流式输出时，本次发送不启用流式（`disableStreamOutputFlow`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:439`）。
`resume` 为真时以 `ResumeRequest` 调 `resume`，否则调 `sendMessageWithConfiguration`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:498`）。
发送成功后把响应流登记进本次操作（`responseStream`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:514`）。
响应流清理任务排在宿主运行时异步任务上（`scheduleHostRuntimeAsyncTask`），收完流才注销操作（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:528`）。
历史准备在 ConversationService.prepare_conversation_history 内完成，先跑 `before_prepare_history` 钩子再组装历史（`dispatch_prompt_history_hooks`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:143`）。
历史里没有 `SYSTEM` 轮次时才注入系统提示（`PromptTurnKind::SYSTEM`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:158`）。
系统提示后追加用户偏好文本（`USER.md:` 段），除非配置禁用了用户偏好描述（`disable_user_preference_description`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:786`）。
系统提示里的 `{{aiName}}` 与 `{aiName}` 占位符替换为 AI 名称（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:794`）。
prepare_conversation_history 不再归一化工具标记，历史轮次原样克隆进准备结果（`prepared_history`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:176`）。
准备完再跑 `after_prepare_history` 钩子，返回钩子处理后的历史（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:179`）。
助手输出没有 XML 标签时，整段内容作一个助手轮次（`PromptTurnKind::ASSISTANT`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:993`）。
助手消息不再按 XML 状态标签拆轮，整条消息的 parts 原样进入一个 `ASSISTANT` 轮次（`assistantPromptTurnsFromParts`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:782`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:783`）。
工具调用与工具结果 part 保留在同一助手轮次内，不再拆成独立轮次（`PromptTurn::from_parts`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:783`）。
`getMemoryFromMessages` 从最后一条总结消息起取历史，之前的消息不进入本轮（`lastSummaryIndex`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:713`）。
总结消息在历史投影里是 `SUMMARY` 轮次（`PromptTurnKind::SUMMARY`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:751`）。
工具调用 part 保留在助手轮次的 parts 中，工具名与参数不转文本协议（`message.parts`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:783`）。
工具结果 part 同样保留在助手轮次的 parts 中，与调用 part 按原顺序共存（`message.parts`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:783`）。
取消后，若当前轮次要求持久化（`persistTurn`）且有已生成部分消息，经 `commitAssistantMessageSegment` 提交为助手消息段（`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1787`、`core/crates/runtime/application/src/services/ChatServiceCore.rs:1120`）。
`steerMessage` 只引导当前逻辑轮次，不取消当前模型或工具回合（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1131`）。
cancelOperationForId 先取消本次操作的取消令牌（`cancellationToken`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1086`）。
取消操作随后调 `cancelConversation` 取消会话（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1102`）。

### 切换 CoreNode 的边界

switch_core 工具以 `BuiltinToolName::SwitchCore` 注册为内置工具（`core/crates/tool/services/src/tools/ToolRegistration.rs:214`）。
switch_core 工具要求 `node_id` 参数，缺失时校验失败（`core/crates/tool/services/src/tools/ToolRegistration.rs:221`）。
switch_core 目标必须能承载 Core 执行（`canExecute`），否则工具调用直接失败（`core/crates/tool/services/src/tools/ToolRegistration.rs:1525`）。
switch_core 目标必须当前可达（`reachable`），否则工具调用直接失败（`core/crates/tool/services/src/tools/ToolRegistration.rs:1531`）。
switch_core 目标不是当前设备空间成员时工具调用直接失败（`CoreNodeReferenceMatch::Unknown`）（`core/crates/tool/services/src/tools/ToolRegistration.rs:1539`）。
switch_core 目标有歧义时工具调用直接失败，并列出候选（`CoreNodeReferenceMatch::Ambiguous`）（`core/crates/tool/services/src/tools/ToolRegistration.rs:1540`）。
switch_core 的实际 Binding 移动发生在当前模型轮次结束后，工具调用时只做预检（`core/crates/tool/services/src/tools/ToolRegistration.rs:241`）。
switch_core 调用成功时返回规范节点 id（`stringResultData`、`targetNodeId`）（`core/crates/tool/services/src/tools/ToolRegistration.rs:261`）。
`beforeChangeRoute` 在 Binding 移动前检查执行归属，保留当前上下文（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`）。
beforeChangeRoute 先申请执行租约（`beginChatExecution`）再释放它（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1091`）。
路由变更测试断言：执行中的会话拒绝切换，`beforeChangeRoute` 返回含 Conversation is executing 的错误（`core/crates/runtime/application/src/services/ChatServiceCore.rs:4118`）。
`afterChangeRoute` 在路由变更到达目标 Core 后恢复目标会话（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1100`）。

### Binding 路由与模型工具循环的配合

`generateLocalLlm` 只在 Binding 归属节点上做模型推理，会话与工具各自走自己的路由（`bindingKey`）（`core/crates/runtime/application/src/services/ChatServiceCore.rs:612`）。
`callToolPkgRoute` 经普通 Binding 路由目录执行带装饰的插件方法（`ToolPkgRouteRuntime::invoke`）（`core/crates/runtime/application/src/services/ToolPkgRouteService.rs:26`）。
`watchToolPkgRoute` 返回被捕获的 Core 流（`ToolPkgRouteRuntime::stream`）（`core/crates/runtime/application/src/services/ToolPkgRouteService.rs:63`）。
`pushToolPkgRoute` 在装饰插件的所属运行时消费有类型反向流（`core/crates/runtime/application/src/services/ToolPkgRouteService.rs:77`）。
`ToolPkgRouteService` 的 `getInstance` 捕获运行时工具处理器供插件方法执行（原 toolPkgRouteHost 已删除，由它承接）（`core/crates/runtime/application/src/services/ToolPkgRouteService.rs:10`）。
`resume` 在已拥有该会话 Binding 的 CoreNode 上恢复 AI 轮次（`core/crates/runtime/application/src/services/ChatServiceCore.rs:963`）。
恢复轮次前先调 `resolveChatConfigurationForOptions` 解析该会话的执行配置（`core/crates/runtime/application/src/services/ChatServiceCore.rs:980`）。
`resumeFromRouteContext` 用随路由变更带来的 `CoreRouteResumeContext` 恢复轮次（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1015`）。
路由恢复先为会话申请执行租约（`ChatModelBindingService::beginExecution`），租约保存在 `executionLease` 里（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1049`）。
路由恢复用 `ChatConfigurationApi::ready` 解析执行配置（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1055`）。
路由恢复按 `ChatConfigurationPurpose::Execution` 解析配置，参与者取自路由上下文（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1059`）。
路由恢复把轮次交给 `sendRoutedContinuation`，并把 `executionLease` 传过去（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1070`）。
当配置的 `extensionOwner` 不是 `MODEL_CONFIGURATION_OWNER` 时，路由续发校验配置与执行快照的身份一致，扩展归属或参与者不符时返回错误（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:575`）。
路由续发以恢复模式发送，不把空消息记入历史（`suppressUserMessageInHistory`、`isResume`）（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:611`）。

### 切换与总结压缩

路由变更测试断言：路由变更本身不总结、不改写会话，且切换后该会话无待处理总结任务（`summaryTaskForChat` 为空）（`core/crates/runtime/application/src/services/ChatServiceCore.rs:4167`）。
`sendRoutedContinuation` 直接调用消息处理委托发送续发，不先做总结检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:566`）。
`prepareSummaryForSend` 在发送前启动快照压缩且不延迟发送（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:856`）。
快照压缩只在发送前检查开启且该会话无进行中总结任务时启动（`checkBeforeSend`、`summaryTaskForChat`）（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:879`）。
发送前检查用 `shouldGenerateSummary` 判断 `contextWindowSize` 取的当前窗口（实时值优先、持久化值回退）是否达到阈值（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:895`）。
达到阈值时以后台任务启动总结（`launchSummary`）（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:902`）。
回复完成后按每位参与者的配置阈值复查是否需要总结（`checkSummaryAfterReply`）（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:927`）。
`shouldGenerateSummary` 只看配置的上下文 token 阈值：开启总结、最大 token 大于 0、当前占比达到 `tokenUsageThreshold`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:697`）。
summarizeMemory 的待总结集只取上一次总结之后的消息（`lastSummaryIndex`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:575`）。
总结沿用上一次总结的正文作为前序总结（`previousSummary`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:578`）。
总结经 `generateSummaryForConfiguration` 生成（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:622`）。
对话回顾经 `appendConversationReview` 生成后单独成 `summary-review` part，不再拼进总结正文（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:634`）。
对话回顾条数上限 `MAX_CONVERSATION_REVIEW_ENTRIES`（100 条），超限时保留前 `CONVERSATION_REVIEW_HEAD_ENTRIES`（30 条）与后 70 条，中间省略（总条数 − 100）条（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:1168`）。
总结消息的 token 数取自摘要生成的真实用量：输入 token 为 `usage.input`、输出 token 为 `usage.output`，另记缓存输入 token `usage.cached_input`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:648`）。
总结消息的发送方记为 `summary`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:642`）。
总结消息的角色名是 `system`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:645`）。
总结用 `SUMMARY` 功能的模型配置与服务（`getModelConfigForFunction`、`getServiceForFunction`、`FunctionType::SUMMARY`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:209`、`core/crates/provider/services/src/chat/enhance/ConversationService.rs:225`）。
总结生成先跑 `before_prepare_summary_prompt` 钩子（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:254`）。
总结发送前跑 `before_send_to_model` 钩子（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:283`）。
总结生成后跑 `after_generate_summary` 钩子（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:349`）。
总结请求带上会话的可用工具（`available_tools`），内容含工具调用时报错（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:325`）。
总结流经 `collect_response_text_observed` 收完并校验响应完整（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:333`）。
空总结通不过 `validateSummaryContent` 校验，返回带摘要模型名的 `EmptySummary` 错误（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:713`）。
总结的 token 用量在拿到服务端上报用量时才写回 Provider 模型（`updateTokensForProviderModel`），取上报的输入、计费输出与缓存输入 token（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:382`）。
总结请求按 `SUMMARY_GENERATION` 来源记用量统计（`recordProviderModelRequest`、`UsageRequestSource::SUMMARY_GENERATION`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:399`）。
总结提示由 buildSummaryPreparedHistory 按系统提示、历史、总结提问三段组装（`PromptTurnKind::SYSTEM`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:700`）。
会话标题由 `generateConversationTitle` 用标题生成功能的模型以流式请求生成（原为非流式，现 `stream: true`，用量记录同步为 true）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:432` `core/crates/provider/services/src/chat/enhance/ConversationService.rs:474`）。
`insertSummary` 只在用户或 AI 消息处插入总结（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1870`）。
insertSummary 用 `summarizeMemory` 生成总结（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1298`）。
insertSummary 生成有效总结后经 `addSummaryMessage` 插入到选定位置（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1311`）。
`compactChat` 手动把当前会话压缩为检查点，不论阈值（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）。
`compactChat` 压缩前先为目标会话申请执行租约（`ChatModelBindingService::beginExecution`）（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1900` `core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）。
compactChat 压缩经 `manuallySummarizeConversationForChat` 执行（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1911`）。
compactChat 压缩完成后释放执行租约（`executionLease`）（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1918`）。

## 关键符号

- ChatServiceCore — 聊天服务核心，持有四个委托与服务字段（`core/crates/runtime/application/src/services/ChatServiceCore.rs:327`）
- `chatEnhancedAiServicesByChatId` — 每会话独占 AI 服务缓存（`core/crates/runtime/application/src/services/ChatServiceCore.rs:339`）
- `AIMessageManager` — 无字段的单元结构体，负责发送、摘要与取消（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:45`）
- `ChatOperationRegistry` — 按会话键保存操作，操作 id 全局递增（`nextOperationId`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:122`）
- `ConversationService` — 绑定 Provider 运行时上下文（`runtime_context`）（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:123`）
- `SystemPromptOptions` — 提示词选项：`permission_mode`（非 `Disabled`）与 `tool_visibility` 决定包系统段是否写入提示词（`core/crates/provider/services/src/chat/config/SystemPromptConfig.rs:218`）
- `CoreRouteResumeContext` — 随路由变更带来的恢复上下文（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1018`）
- `ChatConfigurationPurpose::Execution` — 路由恢复解析配置的目的（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1059`）
- `BuiltinToolName::SwitchCore` — switch_core 的内置工具注册名（`core/crates/tool/services/src/tools/ToolRegistration.rs:214`）
- `resolveSwitchCoreTarget` — 解析目标节点引用（`core/crates/tool/services/src/tools/ToolRegistration.rs:1516`）
- `CoreNodeReferenceMatch::Unknown` — 目标不是设备空间成员的匹配结果（`core/crates/tool/services/src/tools/ToolRegistration.rs:1539`）
- `CoreNodeReferenceMatch::Ambiguous` — 目标有歧义的匹配结果（`core/crates/tool/services/src/tools/ToolRegistration.rs:1540`）
- `assistantPromptTurnsFromParts` — 助手消息 parts 原样进入单个助手轮次（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:782`）
- `PromptTurn::from_parts` — 以结构化 parts 构造轮次（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:783`）
- `PromptTurnKind::SUMMARY` — 总结轮次（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:752`）
- `ChatInputMenuSettings` — 设置属于执行 Core，不属于 UI 设备（`core/crates/runtime/application/src/services/ChatServiceCore.rs:133`）
- `ChatRuntime::Main` — FOLLOW_GLOBAL 选主槽位时的插件运行时；`ChatRuntime::Floating` — LOCAL_ONLY 选悬浮槽位时的插件运行时（`core/crates/runtime/application/src/services/ChatServiceCore.rs:524`）

## 调用链

一轮发送链：

1. sendUserMessage（路由入口）把一轮发送交给 `startUserMessage`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:823`）。
2. 非续发且未处理过时，startUserMessage 派发 `SUBMIT_REQUESTED` 钩子（`core/crates/runtime/application/src/services/ChatServiceCore.rs:401`）。
3. 非续发且未处理过时，钩子放行后派发 `SUBMITTED` 钩子（`core/crates/runtime/application/src/services/ChatServiceCore.rs:437`）。
4. 取会话独占 EnhancedAIService（`core/crates/runtime/application/src/services/ChatServiceCore.rs:893`）。
5. 协调委托 `sendUserMessage`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:444`）。
6. AIMessageManager.sendMessage 登记本次发送操作（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:365`）。
7. 投影历史，`promptHistoryOverride` 有值时跳过 `getMemoryFromMessages`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:390`）。
8. 裁剪媒体链接（`limitImageLinksInChatHistory`、`limitMediaLinksInChatHistory`）（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:406`）。
9. 插件消息处理钩子命中时由插件执行接管（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:409`）。
10. `resume` 为真时以 `ResumeRequest` 调 `resume`，否则调 `sendMessageWithConfiguration`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:498`）。
11. 历史准备：prepare_conversation_history 跑钩子、注入系统提示、原样保留结构化历史（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:143`）。
12. 回填：取消后，若当前轮次要求持久化（`persistTurn`）且有已生成部分消息，经 `commitAssistantMessageSegment` 提交已生成的部分消息（`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1787`、`core/crates/runtime/application/src/services/ChatServiceCore.rs:1120`）。

切换节点链：

1. switch_core 只做预检，实际 Binding 移动发生在当前模型轮次结束后（`core/crates/tool/services/src/tools/ToolRegistration.rs:241`）。
2. 轮次结束后走 `beforeChangeRoute` 检查执行归属（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`）。
3. 到达目标 Core 后 `afterChangeRoute` 恢复目标会话（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1100`）。
4. 恢复时 resumeFromRouteContext 先申请执行租约（`core/crates/runtime/application/src/services/ChatServiceCore.rs:989`）。
5. 路由恢复把轮次交给 `sendRoutedContinuation`，并把 `executionLease` 传过去（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1070`）。

## 来源

- `core/crates/runtime/application/src/services/ChatServiceCore.rs`（4782 行）
- `core/crates/runtime/application/src/services/ToolPkgRouteService.rs`（补充：ToolPkg 插件方法 Binding 路由）
- `core/crates/runtime/application/src/core/chat/AIMessageManager.rs`（2134 行）
- `core/crates/provider/services/src/chat/enhance/ConversationService.rs`（1092 行）
- `core/crates/tool/services/src/tools/ToolRegistration.rs`（补充：switch_core 工具注册与 `resolveSwitchCoreTarget` 相关区段）
- `core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs`（补充：`sendRoutedContinuation` 与总结检查相关区段）
