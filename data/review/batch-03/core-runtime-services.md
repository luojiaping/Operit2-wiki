---
title: Runtime——业务服务
module: core
platforms: [all]
sources: [core/crates/runtime/application/src/services/ChatServiceCore.rs, core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs, core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs, core/crates/runtime/application/src/services/RuntimeTerminalService.rs]
date: 2026-11-11
---

# Runtime——业务服务

## 概述

本页写 core/crates/runtime/application/src/services/ 下的四个服务：聊天核心 `ChatServiceCore`（core/crates/runtime/application/src/services/ChatServiceCore.rs:318）、Provider 支持 `ProviderRuntimeSupportService`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:32）、工具支持 `ToolRuntimeSupportService`（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:52）、终端服务 `RuntimeTerminalService`（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:104）。
`ChatServiceCore` 是聊天回合的执行入口：收用户消息、跑提交钩子、驱动模型与工具回合、管理聊天历史与工作区（core/crates/runtime/application/src/services/ChatServiceCore.rs:318）。
`ProviderRuntimeSupportService` 与 `ToolRuntimeSupportService` 是两座桥：把 provider crate 与 tools crate 要的接口接到 runtime 自有的管理器与注册表上（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:32、core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:52）。
`RuntimeTerminalService` 是宿主终端 API 的外观：PTY 会话的创建、输入、输出流与退出码都经它走（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:104）。
浏览器服务不在本页 4 个 seed 文件中，本页不写浏览器挂接。
四个服务同属 runtime application 层，与 [[core-runtime|Runtime 总览与 OperitApplication]] 的应用组装互补：本页只写服务本身的实现，不写应用启动时的装配顺序。

## AI 速览

- `ChatServiceCore` — 聊天回合的执行入口，持有三个 delegate 与每聊天一个 `EnhancedAIService`（core/crates/runtime/application/src/services/ChatServiceCore.rs:318、core/crates/runtime/application/src/services/ChatServiceCore.rs:327）
- `MessageProcessingDelegate` — 消息处理状态，由 ChatServiceCore 持有并分发给协调 delegate（core/crates/runtime/application/src/services/ChatServiceCore.rs:328）
- `ChatHistoryDelegate` — 聊天历史操作，由 ChatServiceCore 持有（core/crates/runtime/application/src/services/ChatServiceCore.rs:329）
- MessageCoordinationDelegate — 回合协调，由 ChatServiceCore 在 `initializeDelegates` 里新建（core/crates/runtime/application/src/services/ChatServiceCore.rs:700）
- `ChatUserMessageStarter` — 一次发送的依赖持有者，发送管线在后台执行时不借用 ChatServiceCore（core/crates/runtime/application/src/services/ChatServiceCore.rs:343）
- `ChatConfigurationApi` — 聊天配置解析入口，插件后端可选，原生模型路径独立可用（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:75）
- `MODEL_CONFIGURATION_OWNER` — 内置模型会话归属常量，值为 `host.chat.model`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:64）
- `RuntimeProviderSupport` — `ProviderRuntimeSupport` trait 的 runtime 实现（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:489、core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:537）
- `RuntimeToolSupport` — ToolRuntimeSupport trait 的 runtime 实现（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:84）
- `RuntimeTerminalService` — 宿主终端 API 的外观（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:104）
- `ChatState` — 一次聊天运行时的状态快照：标题、工作区、加载态、待发队列、工具权限请求（core/crates/runtime/application/src/services/ChatServiceCore.rs:198）
- `PendingChatQueueState` — 一次聊天的待发消息队列状态（core/crates/runtime/application/src/services/ChatServiceCore.rs:219）
- `ChatInputMenuSettings` — 输入框行为设置：权限模式、流式开关、画像描述开关、插件开关（core/crates/runtime/application/src/services/ChatServiceCore.rs:133）
- `ChatPluginPage` — 插件列表一页：条目加总数（core/crates/runtime/application/src/services/ChatServiceCore.rs:171）
- `ChatPluginDetails` — 一个插件的有界详情：描述、工具名、偏移与总数（core/crates/runtime/application/src/services/ChatServiceCore.rs:178）
- `RuntimeTerminalSessionInfo` — 已发布的终端会话元数据（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:29）
- `RuntimeTerminalScreen` — 宿主返回的当前终端屏幕快照（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:42）
- 主入口：`sendUserMessage`（core/crates/runtime/application/src/services/ChatServiceCore.rs:850）
- 主入口：`ChatConfigurationApi` 的 `ready`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:84）
- 主入口：ToolRuntimeSupportService 的 `create`（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:56）
- 主入口：RuntimeTerminalService 的 `getInstance`（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:241）
- 数据流向：用户消息 → 提交钩子 → MessageCoordinationDelegate → EnhancedAIService → 模型与工具回合（core/crates/runtime/application/src/services/ChatServiceCore.rs:898）

## 核心机制

ChatServiceCore 的 `new` 按 `ChatSelectionMode` 先映射槽位：`FOLLOW_GLOBAL` 用 `ChatRuntimeSlot::MAIN`，`LOCAL_ONLY` 用 `ChatRuntimeSlot::FLOATING`（core/crates/runtime/application/src/services/ChatServiceCore.rs:493）；再按槽位决定 `chatInputRuntime`：MAIN 用 `ChatRuntime::Main`，FLOATING 用 `ChatRuntime::Floating`，DETACHED 为 None（core/crates/runtime/application/src/services/ChatServiceCore.rs:523）。
`initializeDelegates` 只新建 MessageCoordinationDelegate；`ChatHistoryDelegate` 与 `MessageProcessingDelegate` 已在 `new` 构造时创建（core/crates/runtime/application/src/services/ChatServiceCore.rs:700、core/crates/runtime/application/src/services/ChatServiceCore.rs:532）。
`initializeChatConfiguration` 成功恢复持久化历史后只初始化一次，失败不缓存、下次调用可重试（core/crates/runtime/application/src/services/ChatServiceCore.rs:714）。
initializeChatConfiguration 成功后置 `initialized` 为 true（core/crates/runtime/application/src/services/ChatServiceCore.rs:730）。
`newEnhancedAiServiceForChat` 按 chatId 返回独立的 `EnhancedAIService` 实例并缓存（core/crates/runtime/application/src/services/ChatServiceCore.rs:683）。
`sendUserMessage` 是带 `operit_core_route` 的公开发送入口，binding 为 `chatIdOverride`（core/crates/runtime/application/src/services/ChatServiceCore.rs:850）。
sendUserMessage 转交给 `startUserMessage` 执行（core/crates/runtime/application/src/services/ChatServiceCore.rs:862）。
`sendUserMessageStream` 要求显式空提交块加 EOF，中断上传不得把已收前缀变成聊天消息（core/crates/runtime/application/src/services/ChatServiceCore.rs:870）。
sendUserMessageStream 先经 `chat_input_stream::receive` 收齐流式文本，再由捕获的 starter 执行发送管线（core/crates/runtime/application/src/services/ChatServiceCore.rs:891）。
`startUserMessage` 要求 admittedLease、deferSequenceCompletion、nativeExecutionId 三者一致，否则返回错误（core/crates/runtime/application/src/services/ChatServiceCore.rs:898）。
`startUserMessage` 先经 `captureUserMessageStarter` 捕获共享聊天状态与起始选择，后台 `MessageCoordinationDelegate` 由 `forBackgroundWork` 从 `messageProcessingDelegate` 的克隆共享 `tokenStatisticsDelegate`，再由 starter 执行发送管线（core/crates/runtime/application/src/services/ChatServiceCore.rs:898、core/crates/runtime/application/src/services/ChatServiceCore.rs:923、core/crates/runtime/application/src/services/ChatServiceCore.rs:934、core/crates/runtime/application/src/services/core/MessageCoordinationDelegate.rs:129）。
startUserMessage 在提交前先派发 `CHAT_INPUT_EVENT_SUBMIT_REQUESTED` 钩子（core/crates/runtime/application/src/services/ChatServiceCore.rs:404）。
提交钩子返回 `BLOCK` 或 `CONSUME` 时本轮不进入生成，`CONSUME` 对应 outcome `Consumed`，`BLOCK` 对应 outcome Blocked（core/crates/runtime/application/src/services/ChatServiceCore.rs:414）。
提交钩子返回 `REPLACE` 或 `ALLOW` 时继续执行，`REPLACE` 用决策文本替换原消息文本（core/crates/runtime/application/src/services/ChatServiceCore.rs:423）。
startUserMessage 在 SUBMIT_REQUESTED 之后还派发 `CHAT_INPUT_EVENT_SUBMITTED` 钩子（core/crates/runtime/application/src/services/ChatServiceCore.rs:437）。
`generateLocalLlm` 只在 Binding 归属节点做模型推理，对话与工具走各自的路由（core/crates/runtime/application/src/services/ChatServiceCore.rs:612）。
`resume` 在已拥有聊天的 CoreNode 上恢复指定聊天的 AI 回合，不改变当前选定聊天（core/crates/runtime/application/src/services/ChatServiceCore.rs:1003）。
`resumeFromRouteContext` 用路由变更携带的 `CoreRouteResumeContext` 恢复目标聊天（core/crates/runtime/application/src/services/ChatServiceCore.rs:1055）。
`beforeChangeRoute` 在路由变更前开启执行租约并立即释放以校验执行归属（core/crates/runtime/application/src/services/ChatServiceCore.rs:1124）。
afterChangeRoute 把恢复交给 `resumeFromRouteContext`（core/crates/runtime/application/src/services/ChatServiceCore.rs:1149，恢复入口 core/crates/runtime/application/src/services/ChatServiceCore.rs:1055）。
`cancelMessage` 取消指定聊天的消息生成，persistTurn 为真时提交已生成的部分消息（core/crates/runtime/application/src/services/ChatServiceCore.rs:1167、core/crates/runtime/application/src/services/ChatServiceCore.rs:1154）。
`steerMessage` 新增 `attachments` 与 `fromQueue` 参数，在不取消当前模型或工具回合的前提下引导进行中的逻辑回合，非队列来源时消费输入框中对应的草稿附件（core/crates/runtime/application/src/services/ChatServiceCore.rs:1183）。
`enqueuePendingQueueMessage` 向指定聊天的待发消息队列追加一条消息并消费对应的草稿附件，被阻塞的队列恢复为就绪，聊天未在处理时调度自动发送（core/crates/runtime/application/src/services/ChatServiceCore.rs:1211）。
`takeNextPendingQueueMessageIfReady` 已改为私有方法，仅当聊天未在处理、队列归属本槽位且投递状态为就绪时取出下一条排队消息并置为提交中（core/crates/runtime/application/src/services/ChatServiceCore.rs:1285）。
`restorePendingQueueMessage` 把被拒绝的排队消息插回所属聊天队列头部（core/crates/runtime/application/src/services/ChatServiceCore.rs:1347）。
`setPendingQueueExpanded` 更新指定聊天待发消息队列在界面上的展开状态（core/crates/runtime/application/src/services/ChatServiceCore.rs:1359）。
`chatConfiguration` 只解析通用展示身份、有序参与者与插件初始化数据（core/crates/runtime/application/src/services/ChatServiceCore.rs:1535）。
`chatConfigurationForMessage` 按消息的配置归属解析模型与语音回放用的消息作者（core/crates/runtime/application/src/services/ChatServiceCore.rs:1566）。
`chatConfigurationForParticipant` 精确解析指定执行参与者，解析出的 profile 与请求不一致且归属不是 MODEL_CONFIGURATION_OWNER 时返回错误（core/crates/runtime/application/src/services/ChatServiceCore.rs:1611）。
`projectMessagesForDisplay` 对客户端消息快照做一次深度查询并经消息变换桥批量投影显示（core/crates/runtime/application/src/services/ChatServiceCore.rs:1391）。
`splitMarkdownContent` 经 `MarkdownRenderEventStream::fromContent` 把 Markdown 内容拆成渲染事件，XML-like 文本走 XML 分发、不再字面化，并经工具处理器装饰工具展示事件（core/crates/runtime/application/src/services/ChatServiceCore.rs:1367）。
`messageTransformRevisionFlow` 暴露消息变换处理器的修订号流（core/crates/runtime/application/src/services/ChatServiceCore.rs:1377）。
`deleteChatHistory` 删除会话前先取消破坏性变更中的消息生成并删除待发队列（core/crates/runtime/application/src/services/ChatServiceCore.rs:1665）。
`compactChat` 手动把当前聊天压缩为检查点，不论阈值是否达到（core/crates/runtime/application/src/services/ChatServiceCore.rs:1941）。
`insertSummary` 仅在用户或 AI 消息处插入总结，其他发送者返回失败（core/crates/runtime/application/src/services/ChatServiceCore.rs:1919）。
`updateMessage` 在持久化前先调用 `prepareChatForDestructiveMutation`，再经 `ToolPkgMessageTransformBridge` 对编辑后消息做 before_persist 变换，变换失败返回 false（core/crates/runtime/application/src/services/ChatServiceCore.rs:1758、core/crates/runtime/application/src/services/ChatServiceCore.rs:1805、core/crates/runtime/application/src/services/ChatServiceCore.rs:1819）；switch 环境切换消息经 `ChatEnvironment::editSwitch` 编辑（core/crates/runtime/application/src/services/ChatServiceCore.rs:1788）。
`rollbackToMessage` 仅当目标消息是用户消息时回滚聊天到该消息，工作区文件快照不可用时不再阻断回滚（core/crates/runtime/application/src/services/ChatServiceCore.rs:2466）。
`rewindAndResendMessage` 回滚用户消息后用编辑内容作为新回合重新发送（core/crates/runtime/application/src/services/ChatServiceCore.rs:2482）。
`regenerateSingleAiMessage` 原地重新生成一条 AI 消息，保留周围聊天历史（core/crates/runtime/application/src/services/ChatServiceCore.rs:2503）。
`handleAttachment` 委托 `ChatAttachmentTask` 按前缀分发粘贴文本与粘贴图片附件（core/crates/runtime/application/src/services/ChatServiceCore.rs:2578）。
handleAttachment 经 ChatAttachmentTask 收到 `screen_capture`、`notifications_capture`、location_capture 时分别做屏幕 OCR、通知与位置捕获（core/crates/runtime/application/src/services/ChatAttachmentTask.rs:95、core/crates/runtime/application/src/services/ChatAttachmentTask.rs:99）。
handleAttachment 用 `PACKAGE_ATTACHMENT_PREFIX` 与 `WORKSPACE_MENTION_ATTACHMENT_PREFIX` 分发包附件与工作区引用附件（core/crates/runtime/application/src/services/ChatAttachmentTask.rs:107、core/crates/runtime/application/src/services/ChatAttachmentTask.rs:111）。
`chatAvailablePlugins` 只列出已启用且包名不超过 108 字符的插件容器（core/crates/runtime/application/src/services/ChatServiceCore.rs:3024）。
chatAvailablePlugins 的 items 用 `take(6)` 截取，每页返回 6 个插件（core/crates/runtime/application/src/services/ChatServiceCore.rs:3043）。
chatPluginDetails 的 tools 用 `take(3)` 截取，每页返回 3 个工具名（core/crates/runtime/application/src/services/ChatServiceCore.rs:3078）。
`chatPluginStatus` 只运行插件自有的诊断导出，不做只读模块存在检查（core/crates/runtime/application/src/services/ChatServiceCore.rs:3087）。
chatPluginStatus 的 `testKind` 缺省为 `connection`，对应 `test_connection`；`tool` 对应 `test_tool_call`（core/crates/runtime/application/src/services/ChatServiceCore.rs:3101）。
`chatMessagesWindowFlow` 按消息索引分页显示窗口，不传输完整历史或工具负载（core/crates/runtime/application/src/services/ChatServiceCore.rs:2861）。
`chatMessagesWindowFlow` 向前翻页时一次加载 14 条消息（core/crates/runtime/application/src/services/ChatServiceCore.rs:2861）。
chatImagePreviewChunk 先校验图片归属再返回图像预览分块，格式仅支持 `rgb565le`（core/crates/runtime/application/src/services/ChatServiceCore.rs:2907）。
`authorizeChatImage` 仅当图片 id 被本聊天的消息引用且长度不超过 80 字符时才授权（core/crates/runtime/application/src/services/ChatServiceCore.rs:3918）。
`localChatMessagesFlow` 返回本地 Core 上指定聊天的消息流；打开时若该聊天有进行中的显示流，会把活动流补挂到未完成、选中版本一致且尚无 contentStream 的占位消息上，晚到观察者也能看到实时回复（core/crates/runtime/application/src/services/ChatServiceCore.rs:3374）。
localChatStateFlow 用 `combine5` 合并执行状态、显示窗口状态、文件上下文、待发队列与工具权限请求五路流（core/crates/runtime/application/src/services/ChatServiceCore.rs:3451）。
`ChatConfigurationApi` 的 `ready` 加载可选插件后端，不把插件就绪作为聊天前提（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:84）。
`extensionOwner` 无插件时返回 `MODEL_CONFIGURATION_OWNER`，有插件时返回插件归属（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:117）。
`pluginConfiguration` 以 CONFIGURATION_TIMEOUT_MILLIS 为限调用插件公开 API，失败后禁用插件并回退（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:124）。
`CONFIGURATION_TIMEOUT_MILLIS` 为 10_000 毫秒（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:369）。
`resolveDisplay` 先尝试插件解析，失败则用 modelDisplay 做原生展示（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:160）。
`resolve` 在 `participantId` 为 `model:chat` 时跳过插件，直接走原生模型执行路径（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:177）。
`resolveContextParticipants` 在无指定参与者且有插件时逐参与者解析上下文配置，任一参与者解析出的上下文键或 profile 与展示不一致时禁用插件并整体回退原生路径；解析调用本身出错则直接返回错误（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:189）。
`updateBinding` 只在有插件时调用插件方法，无插件时直接返回 `Ok`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:262）。
updateBinding 要求插件返回 {acknowledgement:true}，否则返回错误（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:271）。
`modelProfile` 要求默认 TTS 配置 id 非空，否则返回错误（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:278）。
modelProfile 生成的参与者 id 为 `model:chat`，名称为解析出的模型 id（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:288）。
modelProfile 生成的参与者 `toolAccess` 关闭，内置工具、包、技能、MCP 服务器清单均为空（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:298）。
`nativeModelExecution` 生成 `schemaVersion` 为 1 的原生执行数据，`historyPolicy` 两项均为 false（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:350）。
`decodeDisplayConfigurationResult` 拒绝插件提供的 extensionOwner 字段，归属只由运行时指定（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:386）。
`decodeConfigurationResult` 拒绝插件提供的 extensionOwner 字段，归属只由运行时指定（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:409）。
`selectChatConfigurationOwner` 无候选时返回 `MODEL_CONFIGURATION_OWNER`，唯一候选时返回该候选，多候选时报错（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:429）。
`selectChatConfigurationOwner` 拒绝插件注册冒用 `MODEL_CONFIGURATION_OWNER`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:430）。
`validateModelExecutionData` 要求 `schemaVersion` 为 1、`contextKey` 与 profile id 均为 `model:chat`、名称等于模型绑定模型 id、单一参与者、resources 与三段提示词均为空（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:458）。
`validateNativeModelExecutionData` 还要求 `participantId` 与保存的 profile id 一致（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:470）。
RuntimeProviderSupport::generateLocalLlm 经 `LocalLlmService` 做本地推理，`bindingKey` 为空时先调用 `ensureLocalLlmBinding`，并把可选的 onToken 回调透传给本地推理；调用方停止收集本地响应时丢弃已路由的推理工作（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:568）。
注：RuntimeProviderSupport 的 dataDir 接口已删除；`modelBindingForFunction`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:701）、`resolvedModelConfig`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:743）、`providerProfile`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:793）三函数改用运行时存储宿主的配置管理器，不再接收 rootDir 参数。
RuntimeProviderSupport::resolveChatConfiguration 在异步任务中经 `ChatConfigurationApi` 解析持久化聊天上下文，调度器取自工具处理器上下文、缺失时返回错误（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:655、core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:665）。
RuntimeProviderSupport 的 `loadCodexTokens` 返回保存的 ChatGPT Codex 会话，未保存时返回错误（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:769）。
`bindRuntimeServices` 绑定工具处理器与 provider 运行时上下文，重复绑定返回错误（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:198）。
`bindChatHistoryManager` 捕获与聊天 delegate 共享的规范记录管理器，重复绑定返回错误（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:223）。
`bindDeviceToolRuntime` 安装设备工具运行时，重复初始化返回错误（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:365）。
`executeDeviceTool` 在设备工具路由未初始化时返回失败结果而不 panic（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:372）。
`bindCoreNodeToolRuntime` 安装外部 Core 代理提供的实时路由能力（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:381）。
`coreNodeRouteState` 从已安装的外部 Core 代理读取当前路由状态，未安装时返回错误（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:389）。
`bindCoreRouteChangeHandler` 安装归属 Core 应用提供的路由变更控制器，重复绑定返回错误（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:398）。
`requestCoreRouteChange` 经已安装的控制器请求路由变更，未绑定时返回错误（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:411）。
synthesizeSpeech 经 `TtsSynthesisService` 按配置合成语音，未指定配置时用当前 TTS 配置（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:457）。
speakSpeech 按解析出的系统语音配置朗读，`interrupt` 缺省为 true，`pitch` 缺省为 1.0（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:489）。
speakSpeech 经 TtsPlaybackService 的 `speakConfigured` 异步播放，播放前由其经 ttsConfigManager 的 `clean_speech` 清洗文本（清洗失败返回错误）（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:493）（core/crates/runtime/application/src/services/TtsPlaybackService.rs:118）。
`transcribeSpeech` 经 `SttRecognitionService` 转录语音，未指定配置时用当前配置（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:521）。
`listTtsConfigs` 读取全部真实配置语音记录，不参考角色偏好（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:536）。
`applyThemeConfig` 只应用确切存在的命名主题，id 为空或含首尾空白时返回错误（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:558）。
`setCurrentTtsConfigId` 写入当前语音 id，要求 id 为确切非空文本（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:577）。
`readToolSourceCatalog` 读取四类真实工具来源注册表：内置工具、包、技能、MCP 服务器（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:588）。
`startChatServices` 启动父级聊天服务，取 MAIN 与 FLOATING 两个核心（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:825）。
`stopChatServices` 停止父级聊天服务并清空核心与计数器（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:837）。
`openPluginChatMessage` 准入恰好一次已认证发送并拥有其生成、最终收据与清理（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:999）。
`requestPluginChatCancellation` 同步捕获归属以便排队取消不指向后续执行（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1047）。
`sendChatMessage` 在 Holder 之外调用权威提交钩子，只等待发起回合的实际提交收据（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1072）。
`callChatModel` 直接调用配置的功能模型，不记入聊天历史；对 provider 恒开启流式，`request.snapshots` 为 Some 时才向调用方发布合并后的可见 Markdown 文本快照，快照只控制交付、不控制 provider 流式；采样选项须经归属交互范围审批后才应用到模型参数（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1142）（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1222）。
RuntimeTerminalService 的 `getInstance` 要求 `TerminalHost` 已配置，否则 panic（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:246）。
`startTerminalPty` 返回 Future，在宿主阻塞池上启动 PTY 终端会话并挂接输出流，启动期间不持有 Core proxy 锁（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:545）。
startTerminalPty 在 `enterTerminalDirectory` 失败时关闭已建会话并返回错误（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:634）。
`terminalPtyOutput` 返回指定 PTY 会话的共享输出流（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:651）。
`writeTerminalPty` 向 PTY 会话直接写入二进制字节并返回写入字节数（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:663）。
`closeTerminalPty` 关闭 PTY 会话并移除其输出流，随后重新发布会话快照（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:709）。
`inputTerminalSession` 向终端会话发送文本输入并返回接受的字符数（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:726）。
`getTerminalSessionScreen` 读取终端会话的当前屏幕内容（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:742）。
`ensureTerminalPtyOutputStream` 复用已有输出流，不为同一会话重复创建读取器（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:765）。
PTY 输出流用 `MutableSharedStreamImpl::new(512)` 创建，共享缓冲容量为 512（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:772）。
`start_terminal_pty_output_reader` 不再按 40 毫秒轮询等待，改为 await 宿主推送的输出并以二进制 `CoreBuffer` 发出（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:217）。
poll_terminal_pty_output 已删除；宿主在 EOF 前排空最后到达的字节，`start_terminal_pty_output_reader` 随后发布会话快照并关闭输出流（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:217）。
`resolve_terminal_working_dir` 不再按路径分支，全部路径经 VFS 的 `resolveResourcePath` 解析后由 `terminalDirectory` 处理（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:792)(core/crates/runtime/application/src/services/RuntimeTerminalService.rs:798)(core/crates/runtime/application/src/services/RuntimeTerminalService.rs:806）；上一层先经 `CoreNodeIdentityStore::localVfsPath` 把工作目录解析为本机 VFS 路径（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:609），再由 TerminalHost 的 `resolveWorkingDirectory` 处理所选终端的命名空间（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:612），不是所有终端路径都直接送 VFS。

## 关键符号

- `ChatServiceCore` — 聊天回合的执行入口（core/crates/runtime/application/src/services/ChatServiceCore.rs:318）
- `ChatState` — 一次聊天运行时的状态快照（core/crates/runtime/application/src/services/ChatServiceCore.rs:198）
- `ChatInputMenuSettings` — 输入框行为设置（core/crates/runtime/application/src/services/ChatServiceCore.rs:133）
- `ChatInputMenuSummary` — 输入框摘要：窗口大小与 token 计数（core/crates/runtime/application/src/services/ChatServiceCore.rs:143）
- `ChatPluginPage` — 插件列表一页（core/crates/runtime/application/src/services/ChatServiceCore.rs:171）
- `ChatPluginDetails` — 一个插件的有界详情（core/crates/runtime/application/src/services/ChatServiceCore.rs:178）
- `PendingChatQueueState` — 一次聊天的待发消息队列状态（core/crates/runtime/application/src/services/ChatServiceCore.rs:219）
- `PendingChatQueueStore` — 在各聊天 surface 间共享待发消息队列（core/crates/runtime/application/src/services/ChatServiceCore.rs:251）
- `ChatServiceUiBridge` — 聊天服务 UI 桥 trait，当前实现为空桥（core/crates/runtime/application/src/services/ChatServiceCore.rs:100）
- `EmptyChatServiceUiBridge` — 空的 UI 桥实现（core/crates/runtime/application/src/services/ChatServiceCore.rs:102）
- `sendUserMessage` — 公开发送入口（core/crates/runtime/application/src/services/ChatServiceCore.rs:850）
- `startUserMessage` — 内部发送管线：钩子、队列、delegate（core/crates/runtime/application/src/services/ChatServiceCore.rs:898）
- `captureUserMessageStarter` — 捕获共享聊天状态与起始选择，供发送管线在后台执行（core/crates/runtime/application/src/services/ChatServiceCore.rs:923）
- `recordOnlySequenceInput` — 只提交原始输入的序列入口（core/crates/runtime/application/src/services/ChatServiceCore.rs:943）
- `finishNativeChatSequence` — 校验收据后发布序列级完成（core/crates/runtime/application/src/services/ChatServiceCore.rs:981）
- `chatConfiguration` — 解析通用展示配置（core/crates/runtime/application/src/services/ChatServiceCore.rs:1535）
- `chatConfigurationForMessage` — 按消息归属解析消息作者配置（core/crates/runtime/application/src/services/ChatServiceCore.rs:1566）
- `chatConfigurationForParticipant` — 精确解析指定执行参与者（core/crates/runtime/application/src/services/ChatServiceCore.rs:1611）
- `projectMessagesForDisplay` — 对客户端消息快照做消息变换投影（core/crates/runtime/application/src/services/ChatServiceCore.rs:1391）
- `projectMessageForDisplay` — 投影单条客户端消息（core/crates/runtime/application/src/services/ChatServiceCore.rs:1383）
- `messageTransformRevisionFlow` — 消息变换处理器修订号流（core/crates/runtime/application/src/services/ChatServiceCore.rs:1377）
- `ProviderRuntimeSupportService` — 创建 provider 运行时服务的工厂（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:32）
- `MODEL_CONFIGURATION_OWNER` — 内置模型会话归属常量（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:64）
- `ChatConfigurationApi` — 聊天配置解析入口（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:75）
- `ChatConfigurationPlugin` — 可选插件配置后端（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:69）
- `RuntimeProviderSupport` — `ProviderRuntimeSupport` trait 的 runtime 实现（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:489、core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:537）
- `CONFIGURATION_TIMEOUT_MILLIS` — 插件配置调用时限 10_000 毫秒（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:369）
- `nativeModelExecution` — 生成原生模型执行数据（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:350）
- `validateNativeModelExecutionData` — 校验原生模型执行数据与参与者身份（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:470）
- `ToolRuntimeSupportService` — 创建 tools 运行时服务的工厂（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:52）
- `RuntimeToolSupport` — ToolRuntimeSupport trait 的 runtime 实现（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:84）
- `RuntimeToolBindings` — 绑定到 runtime 支持实例的工具处理器与 provider 上下文（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:77）
- `bindRuntimeServices` — 绑定工具处理器与 provider 运行时上下文（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:198）
- `bindChatHistoryManager` — 捕获共享的规范记录管理器（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:223）
- `bindDeviceToolRuntime` — 安装设备工具运行时（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:365）
- `bindCoreNodeToolRuntime` — 安装外部 Core 代理的实时路由能力（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:381）
- `bindCoreRouteChangeHandler` — 安装路由变更控制器（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:398）
- `synthesizeSpeech` — 经 TtsSynthesisService 合成语音（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:450）
- `speakSpeech` — 经 TtsPlaybackService 朗读（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:465）
- `transcribeSpeech` — 经 `SttRecognitionService` 转录语音（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:521）
- `openPluginChatMessage` — 准入一次已认证的插件发送（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:999）
- `sendChatMessage` — 工具侧发送聊天消息的入口（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1072）
- `callChatModel` — 直接调用功能模型（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1142）
- `builtinSkillNames` — 返回无需启用 AI 可见性的内置技能名（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:753）
- `RuntimeTerminalService` — 宿主终端 API 的外观（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:104）
- `RuntimeTerminalSessionInfo` — 已发布的终端会话元数据（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:29）
- `RuntimeTerminalScreen` — 当前终端屏幕快照（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:42）
- `RuntimeTerminalTypeInfo` — 一个可创建的终端类型（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:55）
- `RuntimeTerminalInfo` — 活跃宿主暴露的全部终端类型（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:66）
- `RuntimeTerminalPtyOutputStream` — 暴露 PTY 输出给 Kotlin 风格收集器的流包装（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:111）
- `startTerminalPty` — 启动 PTY 终端会话（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:545）
- `terminalPtyOutput` — 返回 PTY 会话的共享输出流（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:651）
- `getMimeTypeFromPath` — 按扩展名返回 MIME 类型（core/crates/runtime/application/src/services/ChatServiceCore.rs:3841）
- `authorizeChatImage` — 校验图片归属后授权预览（core/crates/runtime/application/src/services/ChatServiceCore.rs:3918）

## 调用链

1. 用户发消息 → `sendUserMessage` → startUserMessage（core/crates/runtime/application/src/services/ChatServiceCore.rs:850）。
2. startUserMessage 派发 `CHAT_INPUT_EVENT_SUBMIT_REQUESTED` 钩子：BLOCK/CONSUME 拦截本轮，REPLACE/ALLOW 继续执行（core/crates/runtime/application/src/services/ChatServiceCore.rs:404）。
3. startUserMessage 再派发 `CHAT_INPUT_EVENT_SUBMITTED` 钩子，然后把回合交给 MessageCoordinationDelegate（core/crates/runtime/application/src/services/ChatServiceCore.rs:437）。
4. 协调 delegate 用按 chatId 缓存的 `EnhancedAIService` 跑模型与工具回合（core/crates/runtime/application/src/services/ChatServiceCore.rs:683）；收据经 `finishNativeChatSequence` 校验后发布（core/crates/runtime/application/src/services/ChatServiceCore.rs:981）。
5. 配置解析：`ChatConfigurationApi` 的 `ready`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:84）找公开 API 为 `chat.configuration.resolve`（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:96）的插件后端；有插件时走插件解析，失败或无插件时走原生模型路径。
6. 原生模型路径：modelProfile 生成 id 为 `model:chat` 的参与者，`nativeModelExecution` 生成 `schemaVersion` 为 1 的执行数据（core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs:350）。
7. 路由变更：`beforeChangeRoute` 开启并释放执行租约，afterChangeRoute 经 resumeFromRouteContext 在目标 Core 恢复（core/crates/runtime/application/src/services/ChatServiceCore.rs:1124）。
8. 工具侧发送：RuntimeToolSupport 的 `sendChatMessage` 在 Holder 之外跑权威提交钩子，再调 ChatServiceCore::startUserMessage 并等待提交收据（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1072）。
9. 插件发送：`openPluginChatMessage` 准入一次已认证发送，异步任务跑回合并做最终收据与租约清理（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:999）。
10. 语音合成：`synthesizeSpeech` → TtsSynthesisService；朗读：speakSpeech → TtsPlaybackService；转录：transcribeSpeech → SttRecognitionService（core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:450）。
11. 终端：`getInstance` 取宿主 `TerminalHost`（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:246），`startTerminalPty` 建会话并挂输出流（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:545）。
12. 终端输入输出：`terminalPtyOutput` 读输出（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:651）、`writeTerminalPty` 写输入（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:663）。
13. 终端退出：`pollTerminalPtyExit` 查退出码（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:695）、`closeTerminalPty` 关闭（core/crates/runtime/application/src/services/RuntimeTerminalService.rs:709）。
14. 状态聚合：localChatStateFlow 用 `combine5` 合并执行状态、显示窗口状态、文件上下文、待发队列、工具权限请求，产出 ChatState（core/crates/runtime/application/src/services/ChatServiceCore.rs:3451）。

## 来源

- `core/crates/runtime/application/src/services/ChatServiceCore.rs`（4812 行）
- `core/crates/runtime/application/src/services/ProviderRuntimeSupportService.rs`（1176 行）
- `core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs`（1595 行）
- `core/crates/runtime/application/src/services/RuntimeTerminalService.rs`（856 行）
