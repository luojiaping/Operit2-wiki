---
title: 模型调用与聊天发送契约
module: model
platforms: [all]
sources: 28
date: 2026-11-11
---

## 概述

- SDK 对外暴露的发送与取消方法恰好是 `sendMessage`、`sendMessageStreaming` 与 `cancel` 三个。`core/crates/plugin/sdk/src/js_sdk/runtime_bindings.rs:231`
- Rust 权威实现在 core/crates/plugin/sdk/src/js_sdk/chat.rs，TypeScript 导出在 plugins/types/v201/chat.d.ts，由 Rust 声明生成。`plugins/types/v201/chat.d.ts:1`
- TypeScript 导出位于 plugins/types/v201/chat.d.ts 的 `Chat` 命名空间内。`plugins/types/v201/chat.d.ts:9`
- startTurn、waitTurn、cancelTurn、finishSequence、回调式聊天流与执行句柄不在当前作者契约内。`core/crates/plugin/sdk/src/js_sdk/runtime_bindings.rs:231`
- 会话创建、列表、扩展访问、扩展观察 `watchExtensions`、消息修订读取 `getMessageRevision` 与功能性 `call`、`callStreaming` 是独立的已有会话与模型能力。`core/crates/plugin/sdk/src/js_sdk/runtime_bindings.rs:105`
- `ChatTurnHandle` 等原生句柄与终结记录是内部运行时支持类型，不是插件 SDK 结果。`core/crates/tool/services/src/runtime_support.rs:98`
- `ChatHost` trait 定义聊天服务与执行参与者管理接口。`core/crates/plugin/sdk/src/js_sdk/chat.rs:445`

## AI 速览

- `sendMessage` — 单次发送，接收 `ChatSendRequest`，返回 `JsFuture<ChatSendMessageResultData>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:524`
- `sendMessageStreaming` — 流式发送，接收 `ChatSendRequest`，返回 `JsAsyncIterable<ChatSendEvent>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:526`
- `cancel` — 取消，接收 `chatId`，返回 `JsFuture<ChatCancelResultData>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:532`
- `call` — 功能模型调用，使用 `ChatCallOptions`，不向聊天历史加一轮；原生 `callChatModel` 对供应商恒以流式请求发送（原按有无 `snapshots` 决定 `stream`，现恒为 true），`snapshots` 只控制是否向调用方投递增量文本。`core/crates/plugin/sdk/src/js_sdk/chat.rs:554` `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1153` `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1198` `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1233`
- `ChatSendRequest` — 以 `kind` 为标签区分请求形态。`core/crates/plugin/sdk/src/js_sdk/chat.rs:250`
- `ChatTurnInput` — 含 `text`、`attachments` 与 `replyToMessageTimestamp` 三个字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:218`
- `ChatInitialTurn` — 只有 `record_only` 与 `execute` 两种形态。`core/crates/plugin/sdk/src/js_sdk/chat.rs:227`
- `ChatSummaryPolicy` — 摘要策略枚举，含 `defer` 取值。`core/crates/plugin/sdk/src/js_sdk/chat.rs:237`
- `after_reply` — 在该回复实际完成后才检查已配置的摘要阈值。`core/crates/plugin/sdk/src/js_sdk/chat.rs:243`
- `ChatMessagePart` — 含 `partId`、`sequence`、`kind`、`content`、`toolCallId`、`toolName`、`attributes`、`arguments`、`providerData` 与 `incomplete` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:306` `core/crates/plugin/sdk/src/js_sdk/chat.rs:315`
- `ChatMessagePartKind` — part 种类枚举，含 `markdown` 与 `thinking`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:346`
- `ChatSendEvent` — 有 `part` 与 `completed` 两种事件。`core/crates/plugin/sdk/src/js_sdk/chat.rs:363`
- `ChatCancelResult` — 含 `chatId` 与 `cancelRequested` 两个字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:373`
- `ChatRuntime` — 只有 `main` 与 `floating` 两种取值。`core/crates/plugin/sdk/src/js_sdk/chat.rs:562`
- `hide_user_message` — 接受该选项时 Core 以 `HIDDEN_PLACEHOLDER` 记录用户消息，原始 parts 保留在持久化历史与模型上下文中。`core/crates/provider/services/src/chat/config/SystemToolPromptsInternal.rs:946` `core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:2077`
- 主入口函数为 `sendMessage`（单次发送）与 `sendMessageStreaming`（流式发送），取消入口为 `cancel`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:524` `core/crates/plugin/sdk/src/js_sdk/chat.rs:526` `core/crates/plugin/sdk/src/js_sdk/chat.rs:532`
- 数据流向一句话：`ChatSendRequest` 经 `sendMessageStreaming` 以 `ChatSendEvent` 输出 part 快照与终端回执。`core/crates/plugin/sdk/src/js_sdk/chat.rs:526`

## 核心机制

### 两种请求形态

- `submit` 保留原始文本、完整附件与显式可空回复目标，其 `turn` 选择执行或真实仅用户持久化。`plugins/types/v201/chat.d.ts:238`
- `ChatSendRequest` 的 `Submit` 变体含 `chatId`、`runtime`、`input`、`turn` 与 `notifyReply` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:255`
- `ChatTurnInput` 含 `text`、`attachments` 与 `replyToMessageTimestamp` 三个字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:218`
- `ChatInitialTurn` 只有 `record_only` 与 `execute` 两种形态。`core/crates/plugin/sdk/src/js_sdk/chat.rs:227`
- `ChatInitialTurn` 的 `Execute` 变体可带可选的 `participantId`、`hideUserMessage` 与 `workParentChatId`，后者把工作呈现路由到直属父会话、执行仍留在子会话（须为执行会话的真实父会话，否则报错）。`core/crates/plugin/sdk/src/js_sdk/chat.rs:231`
- `continue` 标识已提交的用户时间戳与显式 participant，不能重提文本、附件或回复目标。`plugins/types/v201/chat.d.ts:238`
- `Continue` 变体含 `userMessageTimestamp`、`participantId`、`notifyReply` 与 `summaryPolicy` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:264`
- 每次 continuation 都要求显式 `summaryPolicy`，取值为 `defer` 或 `after_reply`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:672`
- `ChatSummaryPolicy` 的 `defer` 推迟普通历史摘要，但工具循环的上下文限制仍触发压缩。`core/crates/plugin/sdk/src/js_sdk/chat.rs:240`
- `after_reply` 在该回复实际完成后才检查已配置的摘要阈值。`core/crates/plugin/sdk/src/js_sdk/chat.rs:243`
- 两种 summaryPolicy 都使 continuation 置 `deferSummary`，抑制回复前与回复中的自动摘要。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1472`
- after_reply 只在成功持久化的助手回复与原生发送清理后才经 `summaryParticipantAfter` 检查已完成的会话。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1367`
- 已取消、被阻止、被消费与非持久化结果不触发 after_reply 检查，`summaryParticipantAfter` 只认已提交完成且有助手回复的结果。`core/crates/runtime/application/src/services/core/ChatTurnTransport.rs:85`
- 摘要失败经 `checkSummaryAfterReply` 只上报而不改变已完成发送的结果，已提交的消息保留；摘要后没有自动 continuation。`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:927`
- 显式提供的 `participantId` 由注册的配置 owner 在解析执行配置时校验。`plugins/packages/buildin/character_cards/src/domain.ts:430`
- 群组执行先记录输入再规划，然后在 continuation 上提供每个实际规划的 participant。`plugins/packages/buildin/character_cards/src/group-execution/executor.ts:236`
- Core 核验 continue 的来源是真实用户行且未被另一用户行取代。`core/crates/runtime/application/src/services/core/ChatTurnTransport.rs:109`
- TypeScript 的 `SendRequest` 类型含 `submit` 与 `continue` 两种形态。`plugins/types/v201/chat.d.ts:238`
- TypeScript 的 `SummaryPolicy` 为 `defer` 或 `after_reply`。`plugins/types/v201/chat.d.ts:233`
- TypeScript 的 `InitialTurn` 为 `record_only` 或 `execute`，`execute` 可带 `participantId`、`hideUserMessage` 与 `workParentChatId`。`plugins/types/v201/chat.d.ts:228`

### 请求校验

- `ChatSendRequest` 的 `validate` 在 `chatId` 为空或全空白时拒绝请求。`core/crates/plugin/sdk/src/js_sdk/chat.rs:274`
- `Submit` 要求文本或附件至少其一，二者都空时 `validate` 拒绝请求。`core/crates/plugin/sdk/src/js_sdk/chat.rs:277`
- `Submit` 的 `replyToMessageTimestamp` 为非正值时请求被拒绝。`core/crates/plugin/sdk/src/js_sdk/chat.rs:280`
- 提交附件的 `fileName` 或 `mimeType` 为空、`fileSize` 为负或 `nodeId` 为空字符串时请求被拒绝。`core/crates/plugin/sdk/src/js_sdk/chat.rs:284`
- `ChatInitialTurn` 的 `Execute` 变体所带的 `participantId` 为空字符串时请求被拒绝。`core/crates/plugin/sdk/src/js_sdk/chat.rs:289`
- `Continue` 要求 `userMessageTimestamp` 为正且 `participantId` 非空，否则请求被拒绝。`core/crates/plugin/sdk/src/js_sdk/chat.rs:294`
- 契约测试断言不带 `summaryPolicy` 的基础请求无法解析为 `ChatSendRequest`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:671`
- 契约测试只接受 `summaryPolicy` 为 `defer` 或 `after_reply` 的值。`core/crates/plugin/sdk/src/js_sdk/chat.rs:672`
- 契约测试断言 `summaryPolicy` 为 `automatic` 的请求反序列化失败。`core/crates/plugin/sdk/src/js_sdk/chat.rs:680`

### 执行控制划分

- 两种模式共用一次准入与已有的 `startUserMessage` 管线。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1476`
- 原生执行拥有规范租约、输入钩子分发、持久化回执、完成发布与租约释放。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1329`
- 被接受的发送不依赖插件代码最终调用另一个 finish 方法，原生任务拥有其终结与清理。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1010`
- `sendMessage` 只在真实回执与原生清理完成后才 resolve。`core/crates/plugin/sdk/src/js_sdk/chat.rs:523`

### 隐藏自动用户消息

- `hide_user_message` 为 true 时 Core 以 `HIDDEN_PLACEHOLDER` 记录用户消息，同时在持久化历史与模型上下文中保留原始 parts。`core/crates/provider/services/src/chat/config/SystemToolPromptsInternal.rs:946` `core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:2077`
- 隐藏用户行在 Flutter 转录中只经 `ChatTimelineMarker` 显示紧凑占位符，点击打开完整原文纯文本；隐藏行省略复制、编辑重发与插件上下文菜单动作，并排除在多消息文本复制之外。`apps/flutter/app/lib/ui/features/chat/components/style/common/HiddenUserMessagePlaceholder.dart:10`

### 流式观察

- `sendMessageStreaming` 接收 `ChatSendRequest`，返回 `JsAsyncIterable<ChatSendEvent>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:526`
- `sendMessageStreaming` 经一个异步迭代器流式输出权威解析 part 快照与真实终端回执。`core/crates/plugin/sdk/src/js_sdk/chat.rs:525`
- `ChatSendEvent` 有 `part` 与 `completed` 两种事件。`core/crates/plugin/sdk/src/js_sdk/chat.rs:363`
- `ChatSendEvent` 的 `Part` 变体含 `chatId`、`messageTimestamp`、`revision` 与 `parts` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:365`
- `ChatSendEvent` 的 `Completed` 变体携带 `MessageSendResultData` 作为 `result`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:367`
- part 事件替换整条有序 part 列表，包括被移除或修订的块。`core/crates/plugin/sdk/src/js_sdk/chat.rs:359`
- part 标识 markdown、thinking、工具调用、工具结果与 status，工具身份与属性已结构化。`core/crates/plugin/sdk/src/js_sdk/chat.rs:350`
- 被移除的 part 在下一次替换中消失，消费者必须替换消息状态而不是追加每次快照。`core/crates/plugin/sdk/src/js_sdk/chat.rs:359`
- 多个物理助手消息保留以各自实际消息时间戳标识的独立快照。`core/crates/runtime/application/src/services/core/ChatSendStream.rs:20`
- 每次发送的快照内容与元数据记账上限为 8 MiB，溢出会显式拒绝观察。`core/crates/runtime/application/src/services/core/ChatSendStream.rs:18`
- 慢消费会把未消费的修订合并为最新权威状态，不产生仅追加的分块队列。`core/crates/plugin/sdk/src/js_sdk/chat.rs:360`
- JavaScript 迭代器上同时只能有一个待处理的 `next` 调用。`core/crates/plugin/sdk/src/chat_runtime.js:76`
- 流式提交在第一次拉取时开始，请求在迭代器创建时被捕获，调用方变更不能改变随后的原生准入。`core/crates/plugin/sdk/src/chat_runtime.js:11`
- 从未启动的迭代器返回不会发送请求。`core/crates/plugin/sdk/src/chat_runtime.js:32`
- completed 事件携带实际的最终回执，其 `MessageSendOutcome` 区分已提交的完成或取消、非持久化输出、被阻止的输入与被插件消费的输入。`core/crates/plugin/sdk/src/js_sdk/results.rs:1472`
- 被消费的请求不能证明消费插件自己后续的工作已完成。`core/crates/plugin/sdk/src/js_sdk/results.rs:1497`
- 原生失败会拒绝迭代，而不是制造一个完成事件。`core/crates/runtime/application/src/services/core/ChatSendStream.rs:109`
- `ChatMessagePart` 含 `partId`、`sequence`、`kind`、`content`、`toolCallId`、`toolName`、`attributes`、`arguments`、`providerData` 与 `incomplete` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:306` `core/crates/plugin/sdk/src/js_sdk/chat.rs:315`
- `ChatMessagePartKind` 包括 `markdown` 与 `thinking` 两种 part。`core/crates/plugin/sdk/src/js_sdk/chat.rs:346`
- 消息 part 还包括 `tool_call`、`tool_result` 与 `status` 三种。`core/crates/plugin/sdk/src/js_sdk/chat.rs:350`
- TypeScript 的 `SendEvent` 含 `part` 与 `completed` 两种事件。`plugins/types/v201/chat.d.ts:266`
- TypeScript 的 `MessagePartKind` 有 `markdown`、`thinking`、`tool_call`、`tool_result` 与 `status` 五种。`plugins/types/v201/chat.d.ts:259`

### 取消与释放

- `cancel` 只接收 `chatId`，返回 `JsFuture<ChatCancelResultData>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:532`
- `cancel` 只取消调用插件在指定会话中已捕获的执行。`core/crates/plugin/sdk/src/js_sdk/chat.rs:531`
- `ChatCancelResult` 含 `chatId` 与 `cancelRequested` 两个字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:373`
- TypeScript 的 `CancelResult` 含 `chatId` 与 `cancelRequested` 字段。`plugins/types/v201/chat.d.ts:271`
- TypeScript 导出 `cancel(chatId: string)`，返回 `Promise<ChatCancelResultData>`。`plugins/types/v201/chat.d.ts:338`
- 中断循环、调用迭代器的 return() 或消费者抛错都会释放观察，显式释放会唤醒待处理的原生拉取。`core/crates/plugin/sdk/src/chat_runtime.js:81`
- 这些释放操作都不取消模型生成，原生发送终结仍会运行。`core/crates/runtime/application/src/services/core/ChatSendStream.rs:148`
- `cancel` 在异步访问模型之前捕获调用引擎的已启用已认证包及其在该聊天的确切活动执行。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1055`
- 已排队的请求不能取消另一个包或更新的执行。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1054`
- 取消确认含 `chatId` 与 `cancelRequested`，终端回执报告原始发送的实际结果。`core/crates/plugin/sdk/src/js_sdk/chat.rs:373`
- 没有活动的自有执行时产生 `cancelRequested: false` 的真实确认。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1061`

### Flutter 引导（Flutter 专属）

- Flutter 引导支持文本与附件（至少其一），回复目标会被拒绝且不清空草稿。`apps/flutter/app/lib/ui/features/chat/screens/AIChatScreen.dart:2676`
- Flutter 的 Guide current conversation 调用内部 `steerMessage`（`chatId`、`messageText`、`attachments`、`fromQueue`）Core 路由。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1131`
- Flutter 的 Interrupt and send 有意组合 `cancelMessage` 与新普通发送；桌面端空输入按 Enter 也会打断当前轮次并发送队首排队消息。`apps/flutter/app/lib/ui/features/chat/screens/AIChatScreen.dart:2692` `apps/flutter/app/lib/ui/features/chat/components/style/input/common/ChatInputEnterShortcuts.dart:90`
- 引导不是第二次普通发送，也不获取另一个执行租约，只把文本与附件入队到活动轮次。`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1896`
- 活动聊天轮次拥有共享 FIFO 收件箱，provider 在已完成的工具结果之后、开始下一个模型请求之前查看该收件箱。`core/crates/provider/services/src/chat/EnhancedAIService.rs:2383`
- 引导不取消在途的 provider 请求或工具调用，也不自己消费收件箱，provider 只查看待处理条目。`core/crates/provider/services/src/chat/EnhancedAIService.rs:266`
- 在已完成物理响应边界，外层聊天轮次提交当前助手段，再逐条抽干并持久化每条引导条目为各自可见的用户消息。`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:1625`
- 多条引导条目按 FIFO 顺序恰好消费一次，截止后到达的条目留给下一段。`core/crates/provider/services/src/chat/EnhancedAIService.rs:318`
- 最终回执仍标识原始用户提交，同时返回最终助手修订。`core/crates/runtime/application/src/services/core/ChatTurnTransport.rs:215`
- 空的最终收件箱会原子关闭，之后的引导请求收到错误而不是被滞留在已完成的轮次中。`core/crates/provider/services/src/chat/EnhancedAIService.rs:318`
- 取消关闭收件箱且只丢弃尚未提交的条目。`core/crates/provider/services/src/chat/EnhancedAIService.rs:333`
- 该 Flutter/Core 控制路由不是新的插件 SDK 方法。`core/crates/runtime/application/src/services/ChatServiceCore.rs:1131`

### 群组适配

- `NativeGroupTurnTransport` 只用 `sendMessage` 与 `cancel`。`plugins/packages/buildin/character_cards/src/group-execution/native-transport.ts:29`
- 群组 `finish`/`abandon` 方法是插件本地规划操作，不是额外的 Tools.Chat API。`plugins/packages/buildin/character_cards/src/group-execution/contracts.ts:69`
- 原始用户输入在调用响应规划器之前用 `record_only` 持久化一次。`plugins/packages/buildin/character_cards/src/group-execution/executor.ts:236`
- 每个 participant 都用引用该已确认时间戳的 continuation。`plugins/packages/buildin/character_cards/src/group-execution/executor.ts:263`
- 中间回复用 `summaryPolicy` `defer`，最终规划回复用 `after_reply` 且只有它有资格收到完成通知。`plugins/packages/buildin/character_cards/src/group-execution/executor.ts:260`
- 空计划或 speak-false 计划只留用户记录且不检查摘要。`plugins/packages/buildin/character_cards/src/group-execution/executor.ts:246`
- continuation 终结不会再次增加原始用户提交计数。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1400`
- 包在生产聊天输入钩子中注册 `group-input-submit`。`plugins/packages/buildin/character_cards/src/group-execution/hooks.ts:161`
- 该钩子在返回 `Consume` 并清空 composer 之前等待实际输入持久化回执，规划与生成留在钩子之外。`plugins/packages/buildin/character_cards/src/group-execution/hooks.ts:81`
- 输入持久化失败时 composer 保持完整，规划器或响应失败保留已记录的原始输入并传播原始错误。`plugins/packages/buildin/character_cards/src/group-execution/executor.ts:117`
- source 为 `Sequence` 的原生发送不递归进入群组规划。`plugins/packages/buildin/character_cards/src/group-execution/hooks.ts:58`

### 上下文与历史策略

- 会话级上下文刷新读取当前绑定并为每个当前绑定 participant 估算请求窗口，存储的会话窗口取其中最大值。`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:292`
- 带显式 participant 的刷新只估算该 participant，历史助手作者不选择会话的当前配置。`core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:196`
- 重新生成助手修订需要该修订的持久化 participant 身份，缺失身份、目录初始化错误与扩展读取错误以原始失败停止重新生成而不是选替代 participant。`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:175` [[model-catalog|模型目录与模型识别]]
- 手动摘要插入以不带显式执行 participant 的选项解析配置并调用摘要模型，用户消息处也可插入。`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1235`
- 共享 JavaScript 运行时为每个待处理 Promise 反应经 `retainCallReference` 保留一次调用引用，主钩子完成可返回 Consume 而这些反应让会话保持分离。`core/crates/plugin/javascript-bridge/src/javascript/JsInitRuntime.script.js:284`
- 插件不需要为观察到的后台工作设置固定时长的 keepalive 定时器，待处理反应本身保留调用引用。`core/crates/plugin/javascript-bridge/src/javascript/JsInitRuntime.script.js:284`
- 配置执行结果要求完整的 `historyPolicy` 对象含 `isolateParticipants` 与 `labelUserMessages`，普通模型会话两者都为 false。`core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:372`
- 群组同时启用 `isolateParticipants` 与 `labelUserMessages`，单卡与普通模型会话两者都为 false；Core 对模型请求与上下文窗口估算都应用该策略。`plugins/packages/buildin/character_cards/src/domain.ts:445`
- 隔离的助手消息按其持久化 participant ID 在已认证配置 owner 下归属，其他 participant 的有序 Markdown 发言成为前缀为 [From role: name] 的用户参考上下文。`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:739`
- 其他 participant 的 thinking、status 与工具协议被排除，群组用户输入前缀为 [From user]。`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:746`
- 投影从最新摘要开始，不从改名卡片、重复显示名或当前群组成员推断历史作者，缺失必需作者或显示身份是错误。`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:718`
- 最终回复后 Core 检查已配置的摘要阈值：单参与者用实时聊天窗口（`contextWindowSize`：实时估算大于 0 时取实时值、否则取持久化窗口，与发送前检查同口径），多参与者才刷新会话窗口并检查每个已配置模型的阈值，超阈值调度规范摘要任务且 `autoContinue` 为 false。`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:975`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:956`
- 该 API 的配置与历史策略类型只声明通用 participant 策略，不含角色卡群组概念。`core/crates/provider/services/src/runtime_support.rs:215`

### 原生存储宿主

- 原生存储宿主用 `fs2` 文件锁而非标准库文件锁，因标准库文件锁不支持 Android。`hosts/common/operit-host-native-storage/src/lib.rs:152`
- 争用的租约仍归活动进程所有，其他锁错误经宿主 API 传播。`hosts/common/operit-host-native-storage/src/lib.rs:287`

### 验证范围

- node --test core/crates/plugin/javascript-bridge/tests/chat-send-contracts.test.mjs 是无需 Rust/Flutter 编译的可重复检查。`core/crates/plugin/javascript-bridge/tests/chat-send-contracts.test.mjs:182`
- 源码断言与受控原生 ABI 执行不是 Rust 类型检查、实时 AI 请求或跨平台运行时验收。`core/crates/plugin/javascript-bridge/tests/chat-send-contracts.test.mjs:182`

## 关键符号

- `ChatHost` — 聊天服务与执行参与者管理接口。`core/crates/plugin/sdk/src/js_sdk/chat.rs:445`
- `sendMessage` — 单次发送，接收 `ChatSendRequest`，返回 `JsFuture<ChatSendMessageResultData>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:524`
- `sendMessageStreaming` — 流式发送，接收 `ChatSendRequest`，返回 `JsAsyncIterable<ChatSendEvent>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:526`
- `cancel` — 取消，接收 `chatId`，返回 `JsFuture<ChatCancelResultData>`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:532`
- `call` — 功能模型调用，使用 `ChatCallOptions`，不向聊天历史加一轮；原生 `callChatModel` 对供应商恒以流式请求发送（原按有无 `snapshots` 决定 `stream`，现恒为 true），`snapshots` 只控制是否向调用方投递增量文本。`core/crates/plugin/sdk/src/js_sdk/chat.rs:554` `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1153` `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1198` `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1233`
- `ChatSendRequest` — 以 `kind` 为标签区分请求形态。`core/crates/plugin/sdk/src/js_sdk/chat.rs:250`
- `ChatTurnInput` — 含 `text`、`attachments` 与 `replyToMessageTimestamp` 三个字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:218`
- `ChatInitialTurn` — 只有 `record_only` 与 `execute` 两种形态。`core/crates/plugin/sdk/src/js_sdk/chat.rs:227`
- `ChatSendAttachment` — 含 `vfsPath`、`filePath` 与 `nodeId` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:596`
- 附件的 `fileName`、`mimeType`、`fileSize` 与 `content` 分别记录原始文件名、MIME 类型、字节数与原始内联载荷。`core/crates/plugin/sdk/src/js_sdk/chat.rs:603`
- `ChatSendContinuation` — 只含 `userMessageTimestamp` 一个字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:614`
- `ChatSendMessageOptions` — 含 `runtime`、`persist_turn` 与 `notify_reply` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:626`
- 发送选项还含 `hide_user_message`、`disable_warning` 与 `timeout_ms` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:636`
- 发送选项的 `continuation` 指向已提交的用户消息，附件、回复与替换文本被禁止。`core/crates/plugin/sdk/src/js_sdk/chat.rs:645`
- `ChatRuntime` — 只有 `main` 与 `floating` 两种取值。`core/crates/plugin/sdk/src/js_sdk/chat.rs:562`
- `hide_user_message` — 接受该选项时 Core 以 `HIDDEN_PLACEHOLDER` 记录用户消息，原始 parts 保留在持久化历史与模型上下文中。`core/crates/provider/services/src/chat/config/SystemToolPromptsInternal.rs:946` `core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:2077`
- TypeScript 导出 `sendMessage(request: SendRequest)`，返回 `Promise<ChatSendMessageResultData>`。`plugins/types/v201/chat.d.ts:413`
- TypeScript 导出 `sendMessageStreaming(request: SendRequest)`，返回 `AsyncIterable<SendEvent>`。`plugins/types/v201/chat.d.ts:417`
- TypeScript 导出的 `call` 调用配置的功能模型且不向聊天历史加一轮。`plugins/types/v201/chat.d.ts:328`

## 调用链

1. 插件构造 `Submit` 请求：`chatId`、`runtime`、`input`、`turn` 与 `notifyReply`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:255`
2. `Continue` 变体含 `userMessageTimestamp`、`participantId`、`notifyReply` 与 `summaryPolicy` 字段。`core/crates/plugin/sdk/src/js_sdk/chat.rs:264`
3. 校验先行：`ChatSendRequest` 的 `validate` 在 `chatId` 为空或全空白时拒绝请求。`core/crates/plugin/sdk/src/js_sdk/chat.rs:274`
4. 两种模式共用一次准入与已有的 `startUserMessage` 管线。`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1476`
5. `sendMessage` 只在真实回执与原生清理完成后才 resolve。`core/crates/plugin/sdk/src/js_sdk/chat.rs:523`
6. `sendMessageStreaming` 经一个异步迭代器流式输出权威解析 part 快照与真实终端回执。`core/crates/plugin/sdk/src/js_sdk/chat.rs:525`
7. `Completed` 事件携带 `MessageSendResultData` 作为 `result`。`core/crates/plugin/sdk/src/js_sdk/chat.rs:367`
8. `cancel` 只取消调用插件在指定会话中已捕获的执行。`core/crates/plugin/sdk/src/js_sdk/chat.rs:531`
9. 中断循环、调用迭代器的 return() 或消费者抛错只释放观察，都不取消模型生成。`core/crates/plugin/sdk/src/chat_runtime.js:81`

## 来源

- `core/crates/plugin/sdk/src/js_sdk/chat.rs`：Rust 权威实现，全文 796 行。
- `plugins/types/v201/chat.d.ts`：由 Rust 声明生成的 TypeScript 导出，全文 729 行。
- `core/crates/plugin/sdk/src/js_sdk/runtime_bindings.rs`：Chat 命名空间方法绑定，全文 301 行。
- `core/crates/plugin/sdk/src/js_sdk/results.rs`：发送结果与 outcome 类型，全文 3402 行。
- `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs`：原生准入、终结与取消捕获，全文 1606 行。
- `core/crates/runtime/application/src/services/core/ChatTurnTransport.rs`：原生序列租约、回执与摘要策略判定，全文 312 行。
- `core/crates/runtime/application/src/services/core/ChatSendStream.rs`：有界最新状态流式观察，全文 222 行。
- `core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs`：引导提交、隐藏用户消息与序列终结，全文 3987 行。
- `core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs`：上下文窗口、重生成身份与摘要检查，全文 1669 行。
- `core/crates/runtime/application/src/services/ChatServiceCore.rs`：startUserMessage、steerMessage 与手动摘要插入，全文 4782 行。
- `core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs`：配置解析与上下文 participant 估算，全文 1194 行。
- `core/crates/provider/services/src/chat/EnhancedAIService.rs`：引导收件箱与 provider 查看边界，全文 4108 行。
- `core/crates/runtime/application/src/core/chat/AIMessageManager.rs`：历史投影与 participant 隔离，全文 2134 行。
- `core/crates/provider/services/src/runtime_support.rs`：通用历史策略与配置结果类型，全文 706 行。
- `core/crates/tool/services/src/runtime_support.rs`：原生句柄与终结记录类型，全文 920 行。
- `core/crates/plugin/sdk/src/chat_runtime.js`：JavaScript 流式迭代器，全文 86 行。
- `core/crates/plugin/javascript-bridge/src/javascript/JsInitRuntime.script.js`：Promise 反应调用引用保留，全文 451 行。
- `core/crates/plugin/javascript-bridge/tests/chat-send-contracts.test.mjs`：受控原生 ABI 契约测试，全文 207 行。
- `plugins/packages/buildin/character_cards/src/domain.ts`：配置 owner 的 participant 校验与历史策略，全文 446 行。
- `plugins/packages/buildin/character_cards/src/group-execution/executor.ts`：群组记录、规划与 continuation，全文 290 行。
- `plugins/packages/buildin/character_cards/src/group-execution/hooks.ts`：group-input-submit 钩子，全文 166 行。
- `plugins/packages/buildin/character_cards/src/group-execution/native-transport.ts`：群组原生传输，全文 127 行。
- `plugins/packages/buildin/character_cards/src/group-execution/contracts.ts`：群组 transport 接口，全文 164 行。
- `apps/flutter/app/lib/ui/features/chat/screens/AIChatScreen.dart`：Flutter 引导与 Interrupt and send，全文 3698 行。
- `apps/flutter/app/lib/ui/features/chat/components/style/common/HiddenUserMessagePlaceholder.dart`：隐藏用户行占位符，全文 54 行。
- `apps/flutter/app/lib/ui/features/chat/components/MessageContextMenu.dart`：隐藏行菜单与多消息复制排除，全文 812 行。
- `hosts/common/operit-host-native-storage/src/lib.rs`：原生存储宿主文件锁与租约回收，全文 2018 行。
- `core/crates/provider/services/src/chat/config/SystemToolPromptsInternal.rs`：hide_user_message 工具参数，全文 2629 行。
- 复核（2026-11-19，新基线 f9b7555）：chat.rs 新增预备/排程消息类型与 ChatHost 方法（deliverPrepared、scheduleMessage、cancelScheduledMessage、listScheduledMessages），发送/取消/调用与附件、选项、契约测试引用行号顺延；chat.d.ts 新增 PreparedMessageRequest/ScheduledMessageRequest 及四个方法导出，相关引用行号顺延；chat.rs 全文 606→696 行，chat.d.ts 471→517 行；事实条数不变（128 条），未为预备/排程消息新增事实。
- 复核（2026-11-20，新基线 35cffab）：chat.rs 新增 ChatScheduledGeneration 与 ChatScheduledMessageRequest.generation（生成式排程回复），相关引用行号顺延；chat.d.ts 新增 ScheduledGeneration 接口与 ScheduledMessageRequest.generation，相关引用行号顺延；results.rs 的 ChatScheduledMessage 新增 text 字段与 preparing/invalidated 状态（未立新事实）；chat.rs 全文 696→729 行，chat.d.ts 517→531 行；事实条数不变（128 条），未为生成式排程回复新增事实。
- 复核（2026-11-21，新基线 6c41242）：原发送契约说明在 Flutter 引导段末新增 composer 附件刷新内容（排队消息自动发送或 Interrupt and send 后活动聊天从 Core 刷新 composer 附件；submit hook 返回 Consume 且 clearInput 为 true 时清空 Core 附件后亦刷新 composer）；chat.rs 与 chat.d.ts 0 行改动；事实条数不变（128 条），未为 composer 附件刷新新增事实。
- 复核（2026-11-27，新基线 7a79245）：原发送契约说明在群组段末新增取消落定后新输入替换已取消计划等内容与回滚/编辑重发段（before_history_truncate 生命周期契约）；chat.rs 与 chat.d.ts 0 行改动；事实条数不变（128 条），未为已取消计划替换与回滚/编辑重发生命周期新增事实。
- 复核（2026-11-29，新基线 abb0515）：原发送契约说明新增消息定位与 CLI 回滚、CLI completion 与 Headless Linux runtime events 等内容；chat.rs 与 chat.d.ts 0 行改动；事实条数不变（128 条），未为新增内容新增事实。
- 复核（2026-12-10，新基线 3a47eb7）：ChatMessagePart 新增 arguments/providerData/incomplete 三字段，chat.d.ts 新增 ToolCallArguments/MessageProviderData 等结构化类型（未立新事实）；chat.rs 全文 729→736 行，chat.d.ts 531→690 行；事实条数不变（128 条）。
- 复核（2026-12-12，新基线 1659ab9）：ChatInitialTurn 的 Execute 与 TypeScript InitialTurn 的 execute 形态新增可选 hideUserMessage（自动触发标记、保留上下文，未立新事实，既有形状事实已补字段）；chat.rs 新增隐藏自动执行契约测试，契约测试引用行号顺延；chat.rs 全文 736→747 行，chat.d.ts 690 行不变；事实条数不变（128 条）。
- 复核（2026-12-16，新基线 7fbfa2b）：上游删除原 docs 发送契约文档，本页全部锚点迁至新树源码、类型定义与契约测试，自动锚逐条审计并更换误锚；摘要失败、原生存储文件锁与群组历史策略三处按源码订正表述；chat.rs 全文 747 行、chat.d.ts 全文 690 行不变；事实条数不变（128 条），未立新事实。
- 复核（2026-12-17，新基线 834b89f）：上游新增聊天环境切换（switch 行持久化与投影、`SendMessageCallbacks.onSystemPrompt`）与 `ChatTimelineMarker` 共享标记，隐藏占位符改经 `ChatTimelineMarker` 渲染（既有事实已改写、锚点迁至类定义行）；MessageProcessingDelegate 全文 3873→3891 行、EnhancedAIService 4750→4832 行、AIMessageManager 1957→2055 行、HiddenUserMessagePlaceholder 83→54 行；事实条数不变（128 条），未为环境切换新增事实。
- 复核（2026-12-18，新基线 8d8e9a7）：ChatHost 与 TypeScript Chat 命名空间新增功能模型流式调用 callStreaming（ToolPkg API 2.0.1，未立新事实，既有独立能力枚举已补入）；results.rs 删除 AutomationExecutionResultData 等自动化结果类型、ChatObservationResultData 新增 call 变体；SystemToolPromptsInternal 删除 run_ui_subagent 内部工具声明；chat.rs 全文 747→751 行、chat.d.ts 690→696 行；事实条数不变（128 条）。
- 复核（2026-12-18，新基线 faa3d99）：ChatHost 与 TypeScript Chat 命名空间新增扩展观察 watchExtensions 与消息修订读取 getMessageRevision（JS_TOOL_API_VARIANTS 记 since 2.0.0，v200 与 v201 的 chat.d.ts/results.d.ts 声明同步刷新，v201 仍为现行导出，未立新事实，既有独立能力枚举已补入）；results.rs 的 ChatObservationResultData 新增 extensions 变体、ChatMessageInfo 新增可选 parts（仅精确修订读取时带）；ChatMessagePart 投影抽为 From impl 供实时发送与已提交修订共用，ChatSendStream 改调该投影、行为不变；JS_TOOL_BINDINGS 166→168 条；chat.rs 全文 751→789 行、chat.d.ts 696→720 行、chat-send-contracts.test.mjs 181→207 行；事实条数不变（128 条）。
- 复核（2026-12-19，新基线 47bbc9c）：JS_TOOL_BINDINGS 新增 UI 命名空间 scroll 绑定（BuiltinToolName::Scroll，未立新事实），Chat 命名空间发送/取消/会话绑定不变，相关引用行号顺延；JS_TOOL_BINDINGS 168→169 条；runtime_bindings.rs 全文 298→299 行，SystemToolPromptsInternal.rs 新增 scroll 内部工具声明（中英两份，未立新事实）、全文 2605→2629 行；事实条数不变（128 条）。
- 复核（2026-12-20，新基线 d65368f）：功能模型调用 `callChatModel` 对供应商恒流式（原 `stream = request.snapshots.is_some()`，现恒 true，`snapshots` 只控制向调用方投递），既有 `call` 事实已改写、锚点迁至 `callChatModel` 定义行；ToolRuntimeSupportService 全文 1525→1526 行；事实条数不变（128 条），未立新事实。
- 复核（2026-12-20，新基线 5ef8a4e）：MessageProcessingDelegate 新增 activeDisplayStream、ChatServiceCore 的 localChatMessagesFlow 打开时为晚到观察者补挂活动显示流（未立新事实）；AIChatScreen 消息与输入处理状态改走独立 ValueNotifier 发布、_ChatContentData 不再携带 messages/inputProcessingState，引导与 Interrupt and send 行为不变；原生存储宿主新增 claimImportPath（未立新事实）；ChatServiceCore 全文 4668→4714 行、MessageProcessingDelegate 3891→3906 行、AIChatScreen 3626→3658 行、原生存储 lib.rs 1864→1878 行；事实条数不变（128 条）。
- 复核（2026-12-22，新基线 d0b6abf）：`ChatInitialTurn` 的 `Execute` 与 TypeScript `InitialTurn` 的 `execute` 新增可选 `workParentChatId`（工作呈现在直属父会话、执行仍在子会话，须为真实父会话），既有形状事实已补字段；功能模型调用抽为 `prepareFunctionalModel` 并新增 MCP sampling 复用（未立新事实），`call` 恒流式不变；EnhancedAIService 请求处理拆分（enhance/AttachmentPaths、PromptHookPayload、RequestWindow）不改变引导收件箱语义；原生存储新增 `openStagedSqlite` 且非法 UTF-8 的 SQLite TEXT 改为报错而非 panic（未立新事实）；chat.rs 全文 789→792 行、chat.d.ts 720→721 行；事实条数不变（128 条）。
- 复核（2026-12-28，新基线 d03ce20）：ChatHostGetMessagesRangeOptions 与 TypeScript 对应选项新增可选 timestamps、through_timestamp（按时间戳选修订/分页至含该时间戳，未立新事实，无对应形状事实）；generateLocalLlm 新增 onToken 回调参数（未立新事实）；原生存储宿主新增 sharesSnapshotSecrets 与 read_only_chat_count（未立新事实）；聊天发送链内部状态由 Mutex/RwLock/watch 全面迁至 ArcSwap 快照（ChatTurnTransport、ChatSendStream、MessageProcessingDelegate、EnhancedAIService 引导收件箱、ToolRuntimeSupportService、ProviderRuntimeSupportService），发送/取消/引导/快照上限语义不变；chat.rs 全文 792→796 行、chat.d.ts 721→729 行；事实条数不变（128 条）。

否定性核验方法：2026-12-16 对新基线 7fbfa2b 本地树执行 grep，startTurn、waitTurn、cancelTurn、finishSequence 在 chat.rs、v201 chat.d.ts 与 runtime_bindings.rs 中均为 0 命中；Chat 命名空间绑定清单只含既有发送、取消与会话方法。

范围说明：原生执行内部（规范租约、startUserMessage 管线、Flutter 引导、群组适配、8 MiB 上限、迭代器语义、取消语义）的陈述现锚到新树实现源码与契约测试；摘要失败与原生存储文件锁的旧说明与源码不符，已按源码改写。

未读文件：character_cards 测试与脚本、check-chat-configuration.mjs 等不在本页引用范围内，未读未引。
