---
title: 上下文压缩与摘要
module: agent
platforms: [all]
sources: [core/crates/runtime/application/src/services/ChatServiceCore.rs, core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs, core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs, core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs, core/crates/foundation/model/src/ModelConfigData.rs, core/crates/provider/services/src/chat/EnhancedAIService.rs, core/crates/runtime/application/src/core/chat/AIMessageManager.rs, core/crates/provider/services/src/chat/config/FunctionalPrompts.rs, core/crates/provider/services/src/chat/config/SummaryPrompt.rs, core/crates/provider/services/src/chat/enhance/ConversationService.rs, core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs, core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs, core/crates/runtime/application/src/services/core/TokenStatisticsDelegate.rs]
date: 2026-11-11
---

## 概述

上下文压缩把过长的对话历史压缩成检查点摘要，压缩后对话以摘要为历史继续（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1781`）。
手动压缩入口是 ChatServiceCore 的 `compactChat`，未传 chatId 时取当前聊天（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）。
手动压缩无视阈值，把当前聊天压缩成检查点（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1781`）。
自动压缩存在：ModelSummarySettings 默认启用摘要，默认阈值 0.85（`core/crates/foundation/model/src/ModelConfigData.rs:197`）。
2026-10-13 差距调查把自动 compaction 缺失列为 P0，HEAD 上的实现与该结论相反，自动压缩已存在且默认启用（`core/crates/foundation/model/src/ModelConfigData.rs:197`）。
自动摘要只取决于配置的上下文 token 阈值（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:696`）。
摘要 hook 在摘要生成全过程分发三阶段事件，hook 可改写提示词与结果（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:89`）。
路由变更本身不触发摘要：路由变更测试断言切换后不产生摘要任务（`core/crates/runtime/application/src/services/ChatServiceCore.rs:4167`）。
上下文用量显示存在：chatInputMenuSummary 返回当前窗口大小与累计 token 数（`core/crates/runtime/application/src/services/ChatServiceCore.rs:3202`）。
摘要消息的 sender 为 summary、roleName 为 system（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:645`）。

## AI 速览

- `compactChat` — 手动压缩入口（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）
- `insertSummary` — 在用户或 AI 消息处插入总结（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1870`）
- `ModelSummarySettings` — 摘要开关与阈值配置（`core/crates/foundation/model/src/ModelConfigData.rs:426`）
- SummarySendPolicy — 发送前摘要策略（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:78`）
- `prepareSummaryForSend` — 发送前摘要检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:856`）
- checkSummaryAfterReply — 回复后摘要检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:927`）
- handleTokenLimitExceeded — 执行中超限处理（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1376`）
- manuallySummarizeConversationForChat — 手动摘要执行（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1333`）
- launchSummary — 摘要任务调度（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1002`）
- generateAndStoreSummary — 摘要生成与持久化（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1142`）
- AIMessageManager 的 `summarizeMemory` — 摘要内容生成（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:563`）
- AIMessageManager 的 `shouldGenerateSummary` — 阈值判断（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:697`）
- AIMessageManager 的 `getMemoryFromMessages` — 提示记忆取用（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:710`）
- SummaryHookRegistry — 摘要 hook 注册与分发（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:89`）
- `SummaryHookContext` — hook 上下文（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:13`）
- ToolPkgSummaryHookBridge — ToolPkg 摘要 hook 桥（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:73`）
- FunctionalPrompts 的 `summaryContinuationInstruction` — 摘要指令生成（`core/crates/provider/services/src/chat/config/FunctionalPrompts.rs:106`）
- `SummaryPromptConfig` — 可定制的摘要指令配置（`core/crates/provider/services/src/chat/config/SummaryPrompt.rs:5`）
- `chatInputMenuSummary` — 上下文用量显示（`core/crates/runtime/application/src/services/ChatServiceCore.rs:3202`）
- beforeChangeRoute — 路由变更前钩子（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`）
- afterChangeRoute — 路由变更后钩子（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1100`）
- 主入口：`compactChat`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）
- 数据流向：消息发送 / 回复 / 执行 → 阈值检查 → 摘要生成 → 摘要消息落库 → 窗口重算。

## 核心机制

### 手动压缩

- `compactChat` 未传 chatId 时取当前聊天（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）。
- `compactChat` 手动压缩无视阈值，把当前聊天压缩成检查点（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）。
- compactChat 压缩前通过 `ChatModelBindingService::beginExecution` 取执行租约（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1900`）。
- compactChat 压缩完成后调用 `release` 释放执行租约（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1918`）。
- compactChat 在 `newEnhancedAiServiceForChat` 返回空或协调委托缺失时返回 `Err`（chat.summary.unavailable），不执行压缩（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1903`、`core/crates/runtime/application/src/services/ChatServiceCore.rs:1916`）。
- compactChat 把压缩交给 `manuallySummarizeConversationForChat`，释放执行租约成功时其结果原样作为 compactChat 的返回值，释放失败则返回该错误（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1911`、`core/crates/runtime/application/src/services/ChatServiceCore.rs:1919`）。
- manuallySummarizeConversationForChat 在 `summaryTaskForChat` 返回进行中任务时直接返回 `Err`（chat.summary.busy）（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1340`）。
- manuallySummarizeConversationForChat 以 `autoContinue` 为假启动摘要（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1368`）。
- `manuallySummarizeConversationForChat` 摘要失败时以 `Err` 向上传播错误，不再自行上报 toast（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1333`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1343`）。
- MessageCoordinationDelegate 的 `manuallySummarizeConversationForChat` 为显式指定的聊天启动用户请求的摘要并等待其 host 任务完成（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1333`）。
- ChatServiceCore 的 `insertSummary` 只在用户或 AI 消息处插入总结，其他发送者直接失败（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1870`）。
- insertSummary 通过 `loadMessagesForSummaryInsertion` 取选中消息前后的待总结消息（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1282`）。
- insertSummary 调用 AIMessageManager 的 `summarizeMemory` 生成摘要，第三个参数传 false（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1298`）。
- insertSummary 通过 `addSummaryMessage` 持久化摘要，相邻位置已有总结时插入失败（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1311`）。
- insertSummary 插入摘要后调用 `refreshStableContextWindow` 重新计算稳定上下文窗口（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1322`）。

### 自动压缩：配置与三处触发

- `ModelSummarySettings` 含 `enableSummary` 与 `summaryTokenThreshold` 两个字段（`core/crates/foundation/model/src/ModelConfigData.rs:426`）。
- ModelSummarySettings 默认启用摘要，默认阈值 `DEFAULT_SUMMARY_TOKEN_THRESHOLD` 为 0.85（`core/crates/foundation/model/src/ModelConfigData.rs:197`）。
- ModelSummarySettings 的 `tokenThresholdRatio` 把大于 1 的旧百分比阈值除以 100，并钳制到 0 到 1（`core/crates/foundation/model/src/ModelConfigData.rs:450`）。
- 发送前摘要策略的启用条件是 `settings.enableSummary` 与 `turnOptions.persistTurn` 同时成立，禁用时阈值为 `f64::MAX`（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:90`）。
- SummarySendPolicy 的 `checkBeforeSend` 要求启用、允许发送前检查、非后台发送且未 `deferSummary`（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:100`）。
- MessageCoordinationDelegate 的 `prepareSummaryForSend` 在发送前做摘要检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:856`）。
- 发送前检查按 `SummarySendPolicy` 决策：`checkBeforeSend` 为真且无进行中摘要任务时才评估窗口占比（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:878`）。
- 窗口占比达到阈值时 prepareSummaryForSend 调用 `shouldGenerateSummary` 判断并启动摘要，窗口经 `contextWindowSize` 取实时值、实时值不为正时回退持久化值（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:895`）。
- prepareSummaryForSend 启动的摘要不阻塞发送，其完成句柄以 `let _summaryCompletion` 丢弃（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:902`）。
- 发送前摘要检查的开关在续跑、自动续跑与 resume 时为假，三个标志是 `isContinuation`、`isAutoContinuation` 与 `isResume`（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:789`）。
- MessageCoordinationDelegate 的 `checkSummaryAfterReply` 回复后取窗口：单参与者经 `contextWindowSize` 取实时窗口（实时值不为正时回退持久化的 `currentWindowSize`），多参与者才调用 `refreshStableContextWindow` 重算稳定窗口（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:927`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:956`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:958`）。
- checkSummaryAfterReply 逐个参与者调用 `shouldGenerateSummary` 核对各自模型的摘要阈值（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:967`）。
- 在已准入回合完成、且回合工作要求回复后摘要（`summaryPolicy` 为 `AfterReply`，`core/crates/runtime/application/src/services/core/ChatTurnTransport.rs:87`）且结果已提交完成时，ToolRuntimeSupportService 调用 `checkSummaryAfterReply`（`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1378`）。
- 执行中 `usageRatio` 达到 `tokenUsageThreshold` 时记 `chat.token_limit` 日志（`core/crates/provider/services/src/chat/EnhancedAIService.rs:2460`）。
- 超限后调用 `onTokenLimitExceeded` 回调（`core/crates/provider/services/src/chat/EnhancedAIService.rs:2477`）。
- MessageCoordinationDelegate 的 `handleTokenLimitExceeded` 有进行中摘要任务时只等 `summaryTaskForChat` 返回的任务完成，跳过无任务分支的 `isCurrentChatTurn` 回合归属校验与新摘要启动（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1376`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1383`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1389`）。
- handleTokenLimitExceeded 无进行中摘要任务时以 `autoContinue` 为真启动摘要（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1412`）。
- handleTokenLimitExceeded 压缩后调用 `sendMessageInternal` 续跑同一已提交用户回合（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1429`）。
- 续跑时原执行租约以 `Some(request.executionLease)` 传入（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1446`）。
- AIMessageManager 的 `shouldGenerateSummary` 的文档注明自动摘要只取决于配置的上下文 token 阈值（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:696`）。
- AIMessageManager 的 `shouldGenerateSummary` 在启用、`maxTokens` 大于 0 且当前 token 数占比达到 `tokenUsageThreshold` 时返回真（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:697`）。
- MessageCoordinationDelegate 的 `launchSummary` 把摘要排成名为 chat-summary 的可取消 host 任务（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1042`）。
- launchSummary 把输入处理状态置为 `Summarizing`，消息为 `chat_compressing_history`（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1067`）。
- 摘要插入位置取最新 AI 消息之后，由 `rposition` 内联计算（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1175`）。
- generateAndStoreSummary 生成摘要后调用 `addSummaryMessage` 持久化，成功后以当前 configuration 调 `calculateStableWindowForHistoryFromDelegates` 重算窗口并经 `persistStableContextWindow` 落盘，重算失败只记日志、不使摘要失败（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1201`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1211`、`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1220`）。
- ChatHistoryDelegate 的 `addSummaryMessage` 把摘要消息持久化到相邻消息时间戳之间（`core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:2204`）。
- ChatHistoryDelegate 的 `addSummaryMessage` 接受 `expectedHistory` 源快照校验，返回 `Result<Option<ChatMessage>, String>`（`core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:2206`）。
- ChatServiceCore 在注册委托时挂钩 `setBeforeDestructiveHistoryMutation`，破坏性历史变更前取消该聊天的摘要任务（`core/crates/runtime/application/src/services/ChatServiceCore.rs:662`）。

### 摘要生成：待总结集只取上一次摘要之后

- summarizeMemory 的待总结集只取 `lastSummaryIndex` 之后的用户与 AI 消息，无上一次摘要时取全部用户与 AI 消息（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:575`）。
- summarizeMemory 取上一次 `sender` 为 `summary` 的消息正文作 `previousSummary`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:578`）。
- summarizeMemory 在 `autoContinue` 为真时在对话回顾 part 末尾追加如果任务尚未完成请基于以上摘要继续，正文与回顾分属 `summary-body` 与 `summary-review` 两个 part（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:634`）。
- summarizeMemory 生成的摘要消息 `sender` 为 `summary`，`roleName` 为 `system`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:642`）。
- 摘要消息的 token 数取自摘要生成的真实用量：输入 token 为 `usage.input`、输出 token 为 `usage.output`，另记缓存输入 token `usage.cached_input`（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:645`）。
- AIMessageManager 的 `getMemoryFromMessages` 只取上一次摘要消息起的后续消息作提示记忆（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:710`）。
- FunctionalPrompts 的 `summaryContinuationInstruction` 以默认 `SummaryPromptConfig` 生成摘要指令：先写仅总结本条消息之前对话的压缩说明，再附摘要指令；上一次摘要不再拼进系统提示，改为随历史中的摘要回合原样进入待总结历史（`core/crates/provider/services/src/chat/config/FunctionalPrompts.rs:106`）。
- 摘要默认内容 `ZH_CONTENT` 要求新摘要取代旧摘要，成为后续对话的唯一历史参考（`core/crates/provider/services/src/chat/config/SummaryPrompt.rs:91`）。
- FunctionalPrompts 的 `boundaryWrapper` 按语言取检查点包装语（`core/crates/provider/services/src/chat/config/FunctionalPrompts.rs:67`）。
- FunctionalPrompts 的 `boundaryPreservedNote` 标注检查点之后保留的最近原文（`core/crates/provider/services/src/chat/config/FunctionalPrompts.rs:77`）。
- FunctionalPrompts 的 `boundaryContinue` 提供自动或交接触发压缩的续跑指令（`core/crates/provider/services/src/chat/config/FunctionalPrompts.rs:87`）。

### 摘要 hook：三阶段

- `SummaryHookContext` 含 `stage`、`chat_id`、`use_english` 与 `previous_summary`（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:13`）。
- SummaryHookContext 含 `chat_history`、`prepared_history`、`system_prompt`、`summary_prompt`、`summary_result`、`model_parameters` 与 `metadata`（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:19`）。
- `SummaryGenerateHook` 要求实现 `id`，`on_event` 默认返回空（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:46`）。
- SummaryGenerateHook 的 `on_event_async` 把同步 `on_event` 适配为异步分发（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:52`）。
- SummaryHookRegistry 的 `registerSummaryGenerateHook` 按 id 移除同 id 旧 hook 后追加到分发顺序末尾，避免同一 hook 重复挂载（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:73`）。
- 摘要 hook 分发先对 hook 列表做 `snapshot` 再按序调用 `applySummaryHookMutation`，首个执行失败即返回（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:101`）。
- 变更应用只替换给出的字段，`metadata` 做合并（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:130`）。
- ConversationService 在 `before_prepare_summary_prompt` 阶段分发摘要 hook 之前先以 `buildSummaryPreparedHistory` 生成 `prepared_history`，此时 `summary_result` 为空（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:259`）。
- 分发后以 `reconcileSummaryPreparedHistory` 调和 hook 改动：hook 显式改了 `prepared_history` 就保留，否则只在源组件变化时以 `buildSummaryPreparedHistory` 重建（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:683`）。
- before_prepare_summary_prompt 的元数据含 `providerModel` 与 `sourceMessageCount`（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:234`）。
- ConversationService 在 `before_send_to_model` 阶段分发摘要 hook，此时 `prepared_history` 已生成（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:283`）。
- before_send_to_model 的元数据追加 `preparedMessageCount`（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:296`）。
- ConversationService 在 `after_generate_summary` 阶段分发摘要 hook，此时 `summary_result` 为已生成内容（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:352`）。
- after_generate_summary 的元数据追加 `preparedMessageCount`、`inputTokens`、`cachedInputTokens` 与 `outputTokens`（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:366`）。

### ToolPkg 摘要 hook 桥

- ToolPkgSummaryHookBridge 的 hook id 为 `builtin.toolpkg.summary-generate-bridge`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:73`）。
- ToolPkgSummaryHookBridge 的 `register` 把摘要桥注册进 `SummaryHookRegistry`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:31`）。
- ToolPkgSummaryHookBridge 的 `syncToolPkgRegistrations` 从已提交的活跃包目录收集 `summaryGenerateHooks`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:46`）。
- ToolPkgSummaryHookBridge 发给 JS hook 的上下文现含完整历史 `chatHistory` 与 `preparedHistory`，以及标量字段、`modelParameters` 与 `metadata`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:159`）。
- ToolPkgSummaryHookBridge 用 `parse_summary_hook_result` 解析 JS hook 结果：对象按 `SummaryHookMutation` 整体反序列化，非法结果直接报错（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:170`）。
- JS hook 返回字符串时，前两阶段作 `summary_prompt`，`after_generate_summary` 阶段作 `summary_result`（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:179`）。
- ToolPkgSummaryHookBridge 从 JS hook 结果取回 `metadata` 并合并进变更（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:142`）。
- ToolPkgSummaryHookBridge 按 `context.stage` 取每阶段超时预算，取预算失败直接向上传播；单个 JS hook 调用失败则跳过该 hook 继续后续 hook（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:86`）。
- ToolPkgSummaryHookBridge 以 `TOOLPKG_EVENT_SUMMARY_GENERATE` 事件名调用 JS hook 函数（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:104`）。

### 上下文用量显示

- `ChatInputMenuSummary` 含 `currentWindowSize`、`inputTokenCount`、`outputTokenCount` 与 `maxContextTokens`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:148`）。
- chatInputMenuSummary 的 `maxContextTokens` 取自已解析模型配置的 `config.context.maxContextTokens`（`core/crates/runtime/application/src/services/ChatServiceCore.rs:3314`）。
- ChatServiceCore 的 `currentWindowSizeFlow` 暴露当前上下文窗口大小的状态流（`core/crates/runtime/application/src/services/ChatServiceCore.rs:3487`）。
- ChatServiceCore 的 `inputTokenCountFlow` 暴露累计输入 token 数的状态流（`core/crates/runtime/application/src/services/ChatServiceCore.rs:3495`）。
- ChatServiceCore 的 `outputTokenCountFlow` 暴露累计输出 token 数的状态流（`core/crates/runtime/application/src/services/ChatServiceCore.rs:3503`）。
- `syncTokenStatisticsForCurrentChat` 先以 `setActiveChatId` 设活跃会话，再经 `restoreTokenCountsForNavigation` 把当前 ChatHistory 的输入、输出 token 与持久化窗口大小恢复进 token 统计委托；已有窗口快照时不覆盖其窗口大小与分解，无快照时才以持久化窗口大小建快照（`core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:1514`）。
- ChatServiceCore 的 `resetTokenStatistics` 清空 `UsageStatisticsStore` 的全部 token 用量记录（`core/crates/runtime/application/src/services/ChatServiceCore.rs:2513`）。
- ChatServiceCore 的 `updateCumulativeStatistics` 为当前聊天重算累计 token 统计（`core/crates/runtime/application/src/services/ChatServiceCore.rs:2535`）。
- 从 `windowFlow` 快照刷新活跃聊天统计时，`currentWindowSize` 被写入快照的窗口大小并推送 `currentWindowSizeFlow`（`core/crates/runtime/application/src/services/core/TokenStatisticsDelegate.rs:75`、`core/crates/runtime/application/src/services/core/TokenStatisticsDelegate.rs:87`）。

### 压缩与 CoreNode 切换的时序

- beforeChangeRoute 在路由变更前调用 `beginChatExecution` 取执行租约并立即释放，用于校验执行归属（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1091`）。
- afterChangeRoute 在路由到达目标 Core 后调用 `resumeFromRouteContext` 续跑（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1109`）。
- resumeFromRouteContext 经 sendRoutedContinuation 把路由携带的 `runtimeChatHistory` 交给续跑发送（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:598`）。
- 路由变更测试断言切换后不产生摘要任务，`summaryTaskForChat` 返回空（`core/crates/runtime/application/src/services/ChatServiceCore.rs:4167`）。
- 路由决策与跨节点调用写在 [[core-node-runtime|节点——节点运行时]]。

## 关键符号

- `compactChat` — 手动压缩入口（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）
- `insertSummary` — 在用户或 AI 消息处插入总结（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1870`）
- `ModelSummarySettings` — 摘要开关与阈值配置（`core/crates/foundation/model/src/ModelConfigData.rs:426`）
- SummarySendPolicy — 发送前摘要策略（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:78`）
- `prepareSummaryForSend` — 发送前摘要检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:856`）
- checkSummaryAfterReply — 回复后摘要检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:927`）
- handleTokenLimitExceeded — 执行中超限处理（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1376`）
- manuallySummarizeConversationForChat — 手动摘要执行（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1333`）
- launchSummary — 摘要任务调度（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1002`）
- generateAndStoreSummary — 摘要生成与持久化（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1142`）
- AIMessageManager 的 `summarizeMemory` — 摘要内容生成（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:563`）
- AIMessageManager 的 `shouldGenerateSummary` — 阈值判断（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:697`）
- AIMessageManager 的 `getMemoryFromMessages` — 提示记忆取用（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:710`）
- `SummaryHookContext` — hook 上下文（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:13`）
- SummaryHookRegistry — 摘要 hook 注册与分发（`core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs:89`）
- ToolPkgSummaryHookBridge — ToolPkg 摘要 hook 桥（`core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs:73`）
- FunctionalPrompts 的 `summaryContinuationInstruction` — 摘要指令生成（`core/crates/provider/services/src/chat/config/FunctionalPrompts.rs:106`）
- `SummaryPromptConfig` — 可定制的摘要指令配置（`core/crates/provider/services/src/chat/config/SummaryPrompt.rs:5`）
- `chatInputMenuSummary` — 上下文用量显示（`core/crates/runtime/application/src/services/ChatServiceCore.rs:3202`）
- beforeChangeRoute — 路由变更前钩子（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1084`）
- afterChangeRoute — 路由变更后钩子（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1100`）

## 调用链

1. 手动压缩：`compactChat` 取当前聊天（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1892`）。
2. 手动压缩：`ChatModelBindingService::beginExecution` 取执行租约（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1900`）。
3. 手动压缩：`manuallySummarizeConversationForChat` 启动摘要（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1911`）。
4. 手动压缩：launchSummary 把摘要排成 `chat-summary` 任务（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1075`）。
5. 手动压缩：generateAndStoreSummary 生成摘要并持久化（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1142`）。
6. 手动压缩：压缩完成后 `release` 释放执行租约（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1918`）。
7. 发送前自动压缩：`prepareSummaryForSend` 做摘要检查（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:856`）。
8. 发送前自动压缩：`SummarySendPolicy` 决策是否评估窗口占比（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:878`）。
9. 发送前自动压缩：窗口占比达到阈值时 `shouldGenerateSummary` 判断并启动摘要，窗口经 `contextWindowSize` 取实时值、实时值不为正时回退持久化值（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:895`）。
10. 回复后自动压缩：在已准入回合完成、且回合工作要求回复后摘要（`summaryPolicy` 为 `AfterReply`，`core/crates/runtime/application/src/services/core/ChatTurnTransport.rs:87`）且结果已提交完成时，ToolRuntimeSupportService 调用 `checkSummaryAfterReply`（`core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1378`）。
11. 回复后自动压缩：checkSummaryAfterReply 逐个参与者核对摘要阈值（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:967`）。
12. 执行中超限：`usageRatio` 达到 `tokenUsageThreshold` 时记 `chat.token_limit` 日志（`core/crates/provider/services/src/chat/EnhancedAIService.rs:2460`）。
13. 执行中超限：超限后调用 `onTokenLimitExceeded` 回调（`core/crates/provider/services/src/chat/EnhancedAIService.rs:2477`）。
14. 执行中超限：handleTokenLimitExceeded 无进行中摘要任务时以 `autoContinue` 为真启动摘要（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1412`）。
15. 执行中超限：压缩后 `sendMessageInternal` 续跑同一已提交用户回合（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:1429`）。
16. 摘要生成：summarizeMemory 只总结上一次摘要之后的用户与 AI 消息（`core/crates/runtime/application/src/core/chat/AIMessageManager.rs:575`）。
17. 摘要生成：`summaryContinuationInstruction` 生成摘要指令，附在待总结历史末尾（`core/crates/provider/services/src/chat/config/FunctionalPrompts.rs:106`）。
18. 摘要生成：三阶段 hook 分发从 `before_prepare_summary_prompt` 开始（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:254`）。
19. 摘要生成：`before_send_to_model` 阶段 `prepared_history` 已生成（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:283`）。
20. 摘要生成：`after_generate_summary` 阶段 `summary_result` 为已生成内容（`core/crates/provider/services/src/chat/enhance/ConversationService.rs:352`）。
21. 摘要生成：`addSummaryMessage` 把摘要持久化到最新 AI 消息之后（`core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:2204`）。
22. 摘要生成：`refreshStableContextWindow` 重算稳定上下文窗口（`core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:958`）。
23. 路由切换：beforeChangeRoute 取租约并立即释放，校验执行归属（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1091`）。
24. 路由切换：afterChangeRoute 调用 `resumeFromRouteContext` 续跑（`core/crates/runtime/application/src/services/ChatServiceCore.rs:1109`）。

## 来源

- `core/crates/runtime/application/src/services/ChatServiceCore.rs`
- `core/crates/provider/services/src/chat/hooks/SummaryHookRegistry.rs`
- `core/crates/runtime/application/src/plugins/toolpkg/ToolPkgSummaryHookBridge.rs`
- `core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs`
- `core/crates/foundation/model/src/ModelConfigData.rs`
- `core/crates/provider/services/src/chat/EnhancedAIService.rs`
- `core/crates/runtime/application/src/core/chat/AIMessageManager.rs`
- `core/crates/provider/services/src/chat/config/FunctionalPrompts.rs`
- `core/crates/provider/services/src/chat/config/SummaryPrompt.rs`
- `core/crates/provider/services/src/chat/enhance/ConversationService.rs`
- `core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs`
- `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs`
- `core/crates/runtime/application/src/services/core/TokenStatisticsDelegate.rs`
