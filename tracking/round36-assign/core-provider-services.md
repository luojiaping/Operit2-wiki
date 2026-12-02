# core-provider-services（batch-02）

事实总数：203，初测坏项：27，盲区 A 49 / B 0 / C 8（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- core-provider-services.facts.json#113 `registerDefaultTools` not within ±5 of core/crates/provider/services/src/chat/EnhancedAIService.rs:1362
- core-provider-services.md:29 `ProviderRuntimeSupport` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:417']
- core-provider-services.md:154 `multi_service_manager` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:1209', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:1216', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:1236']
- core-provider-services.md:158 `registerDefaultTools` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:1362']
- core-provider-services.md:159 `package_proxy` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:1363', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:1405', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:3564']
- core-provider-services.md:167 `sendMessageWithConfiguration` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:1654', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:1665']
- core-provider-services.md:169 `support` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:1692']
- core-provider-services.md:206 `apply_finalized_current_user_turn` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:3533']
- core-provider-services.md:207 `apply_finalized_current_user_turn` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:3533']
- core-provider-services.md:208 `resolveToolDisplayName` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:3563', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:3569']
- core-provider-services.md:209 `package_proxy` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:3578', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:3587']
- core-provider-services.md:210 `package_proxy` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:3578', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:3591']
- core-provider-services.md:210 `params` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:3578', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:3591']
- core-provider-services.md:211 `toolRuntimeContextForConfiguration` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:4024', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:4031']
- core-provider-services.md:212 `callerParticipantId` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:4034', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:4038']
- core-provider-services.md:212 `profile.id` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:4034', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:4038']
- core-provider-services.md:213 `function_type_name` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:4045']
- core-provider-services.md:214 `prompt_function_type_name` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:4061']
- core-provider-services.md:215 `resolve_workspace_path_mappings` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:4165']
- core-provider-services.md:222 `defaultTtsConfigId` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:281', 'core/crates/provider/services/src/runtime_support.rs:301']
- core-provider-services.md:223 `aiVisibleSkillPackages` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:281', 'core/crates/provider/services/src/runtime_support.rs:309']
- core-provider-services.md:226 `loadCodexTokens` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:338']
- core-provider-services.md:227 `saveCodexTokens` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:345']
- core-provider-services.md:228 `toolPkgAiProvider` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:380', 'core/crates/provider/services/src/runtime_support.rs:418']
- core-provider-services.md:231 `logMessageTiming` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:404', 'core/crates/provider/services/src/runtime_support.rs:418']
- core-provider-services.md:268 `ProviderRuntimeSupport` not within ±5 of any ref ['core/crates/provider/services/src/runtime_support.rs:417']
- core-provider-services.md:279 `sendMessageWithConfiguration` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:1654', 'core/crates/provider/services/src/chat/EnhancedAIService.rs:1664']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #80 core/crates/provider/services/src/chat/EnhancedAIService.rs:124 -> mapped 123 :: 共享状态记录 last_reply_content、last_provider_model、last_turn_model_identity 与 pendingRouteChange。 | terms: ['last_provider_model', 'last_reply_content', 'last_turn_model_identity', 'pendingRouteChange']
- #91 core/crates/provider/services/src/chat/EnhancedAIService.rs:521 -> mapped 520 :: PreparedRequestWindow::completeHistory 只在历史长度等于请求时的长度时补一条助手回复，且同一轮最多补一次；空回复不产生合成回合。 | terms: ['PreparedRequestWindow', 'completeHistory']
- #97 core/crates/provider/services/src/chat/EnhancedAIService.rs:801 -> mapped 797 :: 启用的包列表排除 ToolPkg 容器包。 | terms: ['ToolPkg']
- #99 core/crates/provider/services/src/chat/EnhancedAIService.rs:877 -> mapped 873 :: MultiServiceManager::from_runtime_context 要求 runtime support 提供 data 目录，否则 panic。 | terms: ['MultiServiceManager', 'data', 'from_runtime_context', 'panic', 'runtime', 'support']
- #102 core/crates/provider/services/src/chat/EnhancedAIService.rs:928 -> mapped 923 :: getModelConfigForFunction 直接返回 runtime.modelConfig。 | terms: ['getModelConfigForFunction', 'runtime.modelConfig']
- #103 core/crates/provider/services/src/chat/EnhancedAIService.rs:935 -> mapped 930 :: refreshServiceForFunction 在刷新失败时 panic。 | terms: ['panic', 'refreshServiceForFunction']
- #104 core/crates/provider/services/src/chat/EnhancedAIService.rs:942 -> mapped 937 :: refreshAllServices 在刷新失败时 panic。 | terms: ['panic', 'refreshAllServices']
- #109 core/crates/provider/services/src/chat/EnhancedAIService.rs:1236 -> mapped 1231 :: generateSummaryForConfiguration 经 ConversationService 与 multi_service_manager 生成摘要。 | terms: ['ConversationService', 'generateSummaryForConfiguration', 'multi_service_manager']
- #110 core/crates/provider/services/src/chat/EnhancedAIService.rs:1341 -> mapped 1336 :: generateConversationTitle 经 ConversationService 与 multi_service_manager 生成标题。 | terms: ['ConversationService', 'generateConversationTitle', 'multi_service_manager']
- #112 core/crates/provider/services/src/chat/EnhancedAIService.rs:1359 -> mapped 1354 :: getAvailableToolsForFunction 在 runtime.availableTools 非空时直接返回，否则在 functionType 不是 CHAT 或模型不支持 toolCall 时返回空列表。 | terms: ['CHAT', 'functionType', 'getAvailableToolsForFunction', 'runtime.availableTools', 'toolCall']
- #116 core/crates/provider/services/src/chat/EnhancedAIService.rs:1538 -> mapped 1533 :: estimateRequestWindowFromMemory 转调 estimateRequestWindowFromMemoryWithBreakdown，由后者调用 estimatePreparedRequestWindowWithB | terms: ['estimatePreparedRequestWindowWithBreakdown', 'estimateRequestWindowFromMemory', 'estimateRequestWindowFromMemoryWithBreakdown']
- #118 core/crates/provider/services/src/chat/EnhancedAIService.rs:1583 -> mapped 1578 :: invalidateAllExecutionContexts 使全部活动执行上下文失效。 | terms: ['invalidateAllExecutionContexts']
- #119 core/crates/provider/services/src/chat/EnhancedAIService.rs:1606 -> mapped 1601 :: isExecutionContextActive 要求上下文仍活跃、取消令牌未取消、且共享状态中仍登记为活跃。 | terms: ['isExecutionContextActive']
- #120 core/crates/provider/services/src/chat/EnhancedAIService.rs:1612 -> mapped 1607 :: startAssistantResponseRound 开新一轮并清空 streamBuffer。 | terms: ['startAssistantResponseRound', 'streamBuffer']
- #123 core/crates/provider/services/src/chat/EnhancedAIService.rs:1695 -> mapped 1690 :: chatConfigurationRequestForOptions 要求 provider 与 model 覆盖必须同时设置，否则返回 RequestFailed。 | terms: ['RequestFailed', 'chatConfigurationRequestForOptions', 'model', 'provider']
- #124 core/crates/provider/services/src/chat/EnhancedAIService.rs:1692 -> mapped 1687 :: 未设覆盖时，默认模型绑定取 support 的 modelBindingForChat，传聊天 id 与 functionType。 | terms: ['functionType', 'modelBindingForChat', 'support']
- #127 core/crates/provider/services/src/chat/EnhancedAIService.rs:1766 -> mapped 1761 :: requestCoreRouteChange 转给 tool_handler.runtimeSupport().requestCoreRouteChange。 | terms: ['requestCoreRouteChange', 'tool_handler.runtimeSupport']
- #128 core/crates/provider/services/src/chat/EnhancedAIService.rs:1783 -> mapped 1778 :: createSendMessageRuntime 先校验配置，再按 profile.modelBinding 取服务包，得到 modelConfig、modelParameters 与 aiService。 | terms: ['aiService', 'createSendMessageRuntime', 'modelConfig', 'modelParameters', 'profile.modelBinding']
- #129 core/crates/provider/services/src/chat/EnhancedAIService.rs:1799 -> mapped 1794 :: createSendMessageRuntime 把 disableUserPreferenceDescription 固定为 false，注释说明插件执行档案已应用持久化的 USER.md 策略。 | terms: ['USER.md', 'createSendMessageRuntime', 'disableUserPreferenceDescription', 'false']
- #132 core/crates/provider/services/src/chat/EnhancedAIService.rs:1822 -> mapped 1817 :: sendMessageWithRuntime 在调度前捕获 execution_generation，并用它创建执行上下文。 | terms: ['execution_generation', 'sendMessageWithRuntime']
- #135 core/crates/provider/services/src/chat/EnhancedAIService.rs:1981 -> mapped 1976 :: executeSendMessageWithRuntime 在准备历史前记录 PrepareConversationHistory 阶段。 | terms: ['PrepareConversationHistory', 'executeSendMessageWithRuntime']
- #136 core/crates/provider/services/src/chat/EnhancedAIService.rs:2189 -> mapped 2184 :: executeSendMessageWithRuntime 在发模型请求前记录 SendMessageRequest 阶段。 | terms: ['SendMessageRequest', 'executeSendMessageWithRuntime']
- #137 core/crates/provider/services/src/chat/EnhancedAIService.rs:2265 -> mapped 2260 :: executeSendMessageWithRuntime 在收流时记录 CollectResponseStream 阶段。 | terms: ['CollectResponseStream', 'executeSendMessageWithRuntime']
- #139 core/crates/provider/services/src/chat/EnhancedAIService.rs:2411 -> mapped 2406 :: executeSendMessageWithRuntime 在处理流完成时记录 ProcessStreamCompletion 阶段。 | terms: ['ProcessStreamCompletion', 'executeSendMessageWithRuntime']
- #140 core/crates/provider/services/src/chat/EnhancedAIService.rs:2518 -> mapped 2513 :: executeSendMessageWithRuntime 在注销执行上下文时记录 UnregisterExecutionContext 阶段。 | terms: ['UnregisterExecutionContext', 'executeSendMessageWithRuntime']
- #141 core/crates/provider/services/src/chat/EnhancedAIService.rs:2574 -> mapped 2569 :: processToolResults 在工具结果消息为空白时返回 RequestFailed。 | terms: ['RequestFailed', 'processToolResults']
- #142 core/crates/provider/services/src/chat/EnhancedAIService.rs:2646 -> mapped 2641 :: processToolResults 在 guidanceInbox 有待处理指导时暂停，不发下一轮模型请求，返回 false。 | terms: ['false', 'guidanceInbox', 'processToolResults']
- #143 core/crates/provider/services/src/chat/EnhancedAIService.rs:2708 -> mapped 2703 :: processToolResults 在 maxTokens 大于 0 且当前 token 用量占比达到 tokenUsageThreshold 时触发超限。 | terms: ['maxTokens', 'processToolResults', 'token', 'tokenUsageThreshold']
- #145 core/crates/provider/services/src/chat/EnhancedAIService.rs:2790 -> mapped 2785 :: processToolResults 的续轮模型请求设置 enable_retry 为 true。 | terms: ['enable_retry', 'processToolResults', 'true']
- #146 core/crates/provider/services/src/chat/EnhancedAIService.rs:2233 -> mapped 2228 :: 首次模型请求同样设置 enable_retry 为 true。 | terms: ['enable_retry', 'true']
- #147 core/crates/provider/services/src/chat/EnhancedAIService.rs:2932 -> mapped 2927 :: processStreamCompletion 循环处理模型轮次与工具轮次：无工具调用时完成，有工具调用时执行工具并把结果送回模型，任一环节返回停止信号时结束。 | terms: ['processStreamCompletion']
- #148 core/crates/provider/services/src/chat/EnhancedAIService.rs:3049 -> mapped 3044 :: completeResponseRound 在内容为空且 disableWarning 为真时直接定稿助手回复并结束；disableWarning 为假时发出空回复警告并继续一轮。 | terms: ['completeResponseRound', 'disableWarning']
- #151 core/crates/provider/services/src/chat/EnhancedAIService.rs:3100 -> mapped 3095 :: completeResponseRound 先用 enhanceToolDetection 规范化工具调用 XML。 | terms: ['completeResponseRound', 'enhanceToolDetection']
- #153 core/crates/provider/services/src/chat/EnhancedAIService.rs:3202 -> mapped 3197 :: handleToolInvocation 要求至少一次调用，空列表返回 RequestFailed。 | terms: ['RequestFailed', 'handleToolInvocation']
- #154 core/crates/provider/services/src/chat/EnhancedAIService.rs:3246 -> mapped 3241 :: handleToolInvocation 对每次调用触发 onToolInvocation 回调，显示名经 resolveToolDisplayName 解析。 | terms: ['handleToolInvocation', 'onToolInvocation', 'resolveToolDisplayName']
- #156 core/crates/provider/services/src/chat/EnhancedAIService.rs:3286 -> mapped 3281 :: 工具批产生 routeChangeIntent 时，handleToolInvocation 把意图存入 pendingRouteChange 并暂停本轮。 | terms: ['handleToolInvocation', 'pendingRouteChange', 'routeChangeIntent']
- #157 core/crates/provider/services/src/chat/EnhancedAIService.rs:3380 -> mapped 3375 :: finalizeAssistantResponse 只保存最后回复内容。 | terms: ['finalizeAssistantResponse']
- #160 core/crates/provider/services/src/chat/EnhancedAIService.rs:3486 -> mapped 3481 :: setCurrentTurnTokenCounts 把负数 token 计数钳制为 0。 | terms: ['setCurrentTurnTokenCounts', 'token']
- #165 core/crates/provider/services/src/chat/EnhancedAIService.rs:3594 -> mapped 3588 :: package_proxy 有 params 参数，类型 object，必填。 | terms: ['object', 'package_proxy', 'params']
- #166 core/crates/provider/services/src/chat/EnhancedAIService.rs:4031 -> mapped 4025 :: toolRuntimeContextForConfiguration 先校验 ChatConfigurationResult，再构建 ToolRuntimeContext。 | terms: ['ChatConfigurationResult', 'ToolRuntimeContext', 'toolRuntimeContextForConfiguration']
- #191 core/crates/provider/services/src/runtime_support.rs:291 -> mapped 296 :: ProviderRuntimeSupport 要求实现方提供 updateTokensForProviderModel。 | terms: ['ProviderRuntimeSupport', 'updateTokensForProviderModel']
- #192 core/crates/provider/services/src/runtime_support.rs:301 -> mapped 306 :: ProviderRuntimeSupport 要求实现方提供 disableUserPreferenceDescription 与 defaultTtsConfigId。 | terms: ['ProviderRuntimeSupport', 'defaultTtsConfigId', 'disableUserPreferenceDescription']
- #195 core/crates/provider/services/src/runtime_support.rs:356 -> mapped 361 :: ProviderRuntimeSupport 要求实现方提供 providerProfile。 | terms: ['ProviderRuntimeSupport', 'providerProfile']
- #196 core/crates/provider/services/src/runtime_support.rs:338 -> mapped 343 :: loadCodexTokens 默认实现返回错误，要求 Codex 授权。 | terms: ['Codex', 'loadCodexTokens']
- #198 core/crates/provider/services/src/runtime_support.rs:380 -> mapped 385 :: ProviderRuntimeSupport 提供 hasToolPkgAiProvider 与 toolPkgAiProvider 查询 ToolPkg AI 供应商注册。 | terms: ['ProviderRuntimeSupport', 'ToolPkg', 'hasToolPkgAiProvider', 'toolPkgAiProvider']
- #200 core/crates/provider/services/src/runtime_support.rs:401 -> mapped 406 :: ProviderRuntimeSupport 提供 decodeToolPkgHookResult 解码 ToolPkg 钩子结果。 | terms: ['ProviderRuntimeSupport', 'ToolPkg', 'decodeToolPkgHookResult']
- #201 core/crates/provider/services/src/runtime_support.rs:404 -> mapped 409 :: ProviderRuntimeSupport 提供 messageTimingNow 取时间快照与 logMessageTiming 写时间日志。 | terms: ['ProviderRuntimeSupport', 'logMessageTiming', 'messageTimingNow']
- #202 core/crates/provider/services/src/runtime_support.rs:418 -> mapped 423 :: ProviderRuntimeContext 用 Arc 持有任意一个 ProviderRuntimeSupport 实现。 | terms: ['ProviderRuntimeContext', 'ProviderRuntimeSupport']
- #203 core/crates/provider/services/src/runtime_support.rs:441 -> mapped 446 :: ProviderRuntimeContext 提供 support() 取引用与 shared_support() 取共享 Arc。 | terms: ['ProviderRuntimeContext', 'shared_support', 'support']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #86 core/crates/provider/services/src/chat/EnhancedAIService.rs:301 :: ChatGuidanceInbox 的 enqueue 拒绝空消息与已关闭的回合。
- #87 core/crates/provider/services/src/chat/EnhancedAIService.rs:330 :: drainOrClose 在无待处理指导时关闭收件箱，之后 enqueue 全部拒绝；有待处理指导时返回全部条目且保持开放。
- #108 core/crates/provider/services/src/chat/EnhancedAIService.rs:1156 :: prepareConversationHistory 完成后把附件路径改写为相对路径。
- #111 core/crates/provider/services/src/chat/EnhancedAIService.rs:1235 :: generateSummaryForConfiguration 在已选定的原生参与者下运行摘要，并走工具运行时上下文。
- #114 core/crates/provider/services/src/chat/EnhancedAIService.rs:1405 :: Full 暴露模式下工具列表取系统工具分类中已在 tool_handler 注册的工具，再追加 package_proxy 代理工具。
- #115 core/crates/provider/services/src/chat/EnhancedAIService.rs:1495 :: estimateRequestWindowFromMemory 先用 prepareConversationHistory 准备历史，再用 getAvailableToolsForFunction 取工具。
- #150 core/crates/provider/services/src/chat/EnhancedAIService.rs:3098 :: 纯思考回复且 disableWarning 为假时，completeResponseRound 发出纯思考警告并继续一轮。
- #152 core/crates/provider/services/src/chat/EnhancedAIService.rs:3178 :: 无工具调用时，completeResponseRound 定稿助手回复并结束。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
