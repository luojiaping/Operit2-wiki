---
title: Provider——服务聚合
module: core
platforms: [all]
sources: 6
date: 2026-11-11
---

## 概述

- `services` 是当前聚合的 Provider crate，覆盖 LLM 供应商、对话供应商服务、STT/TTS、market、记忆辅助与 runtime support。（core/crates/provider/README.md:9）
- Provider 域拥有 AI 供应商集成与面向供应商的服务，覆盖远程 LLM 供应商、供应商对话编排、媒体供应商、market 服务、记忆供应商辅助与本地模型能力。（core/crates/provider/README.md:3）
- runtime 服务通过显式 handle 使用 Provider 域。（core/crates/provider/README.md:5）
- README 宣称的目标布局是把 services 拆成 `contracts`、`llm`、`chat`、`media`、`memory`、`market` 六个 crate，该拆分是目标不是现状。（core/crates/provider/README.md:14）
- 现状仍是单一 services crate，含 `chat`、`market`、`runtime_support`、`stt`、`tts` 五个公开模块。（core/crates/provider/services/src/lib.rs:3）
- STT、TTS、market 都挂在 services crate 的顶层模块下，与 `chat`、`runtime_support` 并列。（core/crates/provider/services/src/lib.rs:3）
- 本页讲三层：`AIService` 定义供应商接口，ClaudeProvider 是 Anthropic 协议的适配器实现，`EnhancedAIService` 编排对话、工具轮次与 token 用量，ProviderRuntimeSupport 把运行时能力交给 Provider 代码。（core/crates/provider/services/src/chat/EnhancedAIService.rs:86）
- 本页定位见 [[intro-overview|Operit2 是什么]]；对话在节点间交接时经 `resume` 恢复，见 [[arch-routing|路由与转发]]。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1739）

## AI 速览

- `AIService` — 全部模型供应商的公共异步接口。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）
- `SendMessageRequest` — 一次供应商请求的完整载荷。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:23）
- `TokenCounts` — 输入、缓存输入、输出三项 token 计数。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:38）
- `AiServiceError` — 供应商共享的错误类型。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:102）
- `SharedAiResponseStream` — 供应商响应流的类型别名。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:20）
- `ClaudeProvider` — Anthropic 协议的供应商适配器。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:31）
- `EnhancedAIService` — 对话编排服务。（core/crates/provider/services/src/chat/EnhancedAIService.rs:86）
- `MessageCancellationToken` — 每轮发送的取消门。（core/crates/provider/services/src/chat/EnhancedAIService.rs:224）
- `ChatGuidanceInbox` — 轮次间传递用户指导的收件箱。（core/crates/provider/services/src/chat/EnhancedAIService.rs:270）
- `SendMessageOptions` — 一次发送的全部控制参数。（core/crates/provider/services/src/chat/EnhancedAIService.rs:355）
- `SendMessageLifecycleStage` — 发送全流程的 23 个阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:536）
- `SendMessageRuntime` — 一次发送的运行时上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:573）
- `ProviderRuntimeSupport` — Provider 代码向运行时索取能力的 trait。（core/crates/provider/services/src/runtime_support.rs:291）
- `ProviderRuntimeContext` — 持有 `ProviderRuntimeSupport` 实现的上下文。（core/crates/provider/services/src/runtime_support.rs:440）
- `ChatConfigurationResult` — 一次执行的参与者档案与执行快照。（core/crates/provider/services/src/runtime_support.rs:228）
- `ChatConfigurationRequest` — 解析聊天配置的请求。（core/crates/provider/services/src/runtime_support.rs:69）
- `ChatConfigurationPurpose` — Display 与 Execution 两种配置目的。（core/crates/provider/services/src/runtime_support.rs:58）
- `ProviderFunctionModelBinding` — providerId 与 modelId 的绑定。（core/crates/provider/services/src/runtime_support.rs:23）
- 主入口：EnhancedAIService 的 `sendMessage` — 用户消息经提示词、供应商、工具循环发送。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1630）
- 数据流向：用户消息 → 对话历史准备 → 提示词定稿 → 请求窗口估算 → 模型请求 → 响应流收集 → 工具调用提取 → 工具执行 → 工具结果续轮 → 回复定稿。（core/crates/provider/services/src/chat/EnhancedAIService.rs:536）

## 核心机制

### 聚合 crate 与目标拆分

- `services` 是当前聚合的 Provider crate，覆盖 LLM 供应商、对话供应商服务、STT/TTS、market、记忆辅助与 runtime support。（core/crates/provider/README.md:9）
- `local-model` 是独立 crate，负责本地模型目录、注册表、存储、下载、引擎清单与本地推理支持。（core/crates/provider/README.md:10）
- README 宣称的目标布局是把 services 拆成 `contracts`、`llm`、`chat`、`media`、`memory`、`market` 六个 crate。（core/crates/provider/README.md:14）
- 现状仍是单一 services crate，含 `chat`、`market`、`runtime_support`、`stt`、`tts` 五个公开模块，目标拆分的六个 crate 尚未出现。（core/crates/provider/services/src/lib.rs:3）
- lib.rs 把 `chat::llmprovider::AIService` 的全部公开项重导出到 crate 根。（core/crates/provider/services/src/lib.rs:7）
- lib.rs 把 `runtime_support` 的全部公开项重导出到 crate 根。（core/crates/provider/services/src/lib.rs:8）

### AIService：供应商公共接口

- `AIService` 是 `Send + Sync` 的异步 trait，是全部模型供应商的公共接口。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）
- `SendMessageRequest` 包含 `chat_history`、`model_parameters`、`thinking`、`stream`、`available_tools`、`preserve_think_in_history`、`enable_retry`、`on_non_fatal_error`、`on_tool_invocation`。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:28）
- `TokenCounts` 含 `input`、`cached_input`、`output` 三个 i64 计数。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:38）
- `AiServiceError` 有 `ProviderNotImplemented`、`RequestCancelled`、`FirstOutputTimeout`、`ConnectionFailed`、`RequestFailed`、`TokenCalculationFailed` 六个变体。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:104）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:110）
- `AIService` 的 `input_token_count`、`cached_input_token_count`、`output_token_count` 默认实现都返回 0。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:203）
- `AIService` 的 `provider_model` 默认返回 `"UNKNOWN:unknown"`。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:223）
- `AIService` 的 `get_models_list` 默认实现返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:234）
- `AIService` 的 `send_message` 默认实现返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:241）
- `AIService` 的 `test_connection` 默认实现返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:251）
- `AIService` 的 `calculate_input_tokens` 默认实现返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:258）
- `SharedAiResponseStream` 是 `DelegatingRevisableSharedTextStream` 的类型别名。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:20）
- `response_stream_from_chunks` 用已收集的文本块构造可修订响应流。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:118）
- `ensure_response_completed` 在流有 terminal failure 时返回 `RequestFailed`，否则返回 `Ok`。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:145）
- `retry_error_text` 把 `FirstOutputTimeout` 映射为“AI 首字等待超过 120 秒”，其他超时映射为“连接超时”，把 DNS 与主机解析失败映射为“无法解析主机”。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:154）
- `retry_error_text` 把空的 `ConnectionFailed` 与 `RequestFailed` 映射为“网络中断”，把 `RequestCancelled` 映射为“请求已取消”。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:153）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:172）
- `retry_message` 把错误文本格式化为“{错误}，正在进行第 N 次重试...”。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:184）

### ClaudeProvider：Anthropic 适配器

- `ClaudeProvider` 的字段含 `api_endpoint`、`key_getter`、`model_name`、`provider_type`、`enable_tool_call`、`custom_headers`，以及默认关闭的 `enable_claude_1h_prompt_cache`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:35）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:41）
- ClaudeProvider 的 `new` 默认关闭 1 小时提示缓存。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:174）
- `with_claude_1h_prompt_cache` 是 builder 方法，用于开启 1 小时提示缓存。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:203）
- `create_request_body` 写入 `model`、`messages`、`stream`，`system` 非空时才写入，`max_tokens` 未指定时补默认值。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:301）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:310）
- 只有 `enable_tool_call` 为真且 `available_tools` 非空时，请求体才带 `tools`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:315）
- 请求体经 `ThinkingDialect::Anthropic` 应用思考方言，再加已启用的模型参数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:322）
- `fit_max_tokens_to_thinking_budget` 在思考预算不小于 `max_tokens` 时，若用户显式设置了 `max_tokens` 则返回错误，否则把 `max_tokens` 扩为 budget 加 `DEFAULT_MAX_TOKENS`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1360）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1380）
- `DEFAULT_MAX_TOKENS` 是 4096。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1353）
- `build_serialized_history` 先经 `StructuredToolCallBridge::compileHistoryForProvider` 编译历史。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:348）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:357）
- SYSTEM 轮拼进 `system` 提示词，SUMMARY 与 USER 轮映射为 user 角色消息。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:368）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:377）
- ASSISTANT 与 TOOL_CALL 轮映射为 assistant 角色消息，`enable_tool_call` 为真时走 `build_assistant_content_blocks` 解析工具调用。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:379）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:387）
- TOOL_RESULT 轮映射为 user 角色消息，`enable_tool_call` 为真时走 `build_tool_result_blocks`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:391）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:399）
- assistant 边界上未配对的工具调用由 `missing_tool_result_blocks` 补成 user 消息。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:363）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:370）
- `missing_tool_result_blocks` 生成 `is_error` 为真的 `tool_result` 块，绑定原调用的 `tool_use_id`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:619）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:626）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:634）
- 历史末尾仍有未配对的工具调用时，同样由 `missing_tool_result_blocks` 补一条 user 消息。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:400）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:407）
- `system` 提示词为空时 `system` 字段为 Null，否则为单个 text 块数组。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:412）
- `cache_control_object` 在开启 1 小时缓存时带 ttl 为 `"1h"`，否则只有 type 为 ephemeral。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:414）
- `apply_stable_cache_breakpoints` 给 `tools` 与 `system` 数组的最后一个块补 `cache_control`，已有的 `cache_control` 不被覆盖。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:422）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:429）
- `apply_stable_cache_breakpoints` 给最后一条消息的最后一个内容块补 `cache_control`，已有的 `cache_control` 不被覆盖。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:448）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:470）
- `build_tool_definitions_for_claude` 把每个 `ToolPrompt` 转为 `name`、`description`、`input_schema`，参数 JSON 解析失败时用空对象 schema 兜底。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:523）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:529）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:535）
- `build_content_array` 把文本中的图片链接转为 base64 image 内容块。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:543）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:557）
- 文本与图片均为空时，`build_content_array` 返回 `"[Empty]"` 文本块。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:577）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:590）
- `add_parameters` 只写入 `isEnabled` 的模型参数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:678）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:684）
- 请求头固定为 `application/json` 与 `anthropic-version` 2023-06-01。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:699）
- `x-api-key` 请求头改由 `key_getter` 在 `sendHttpRequest` 里经 `KeyAuthentication::Header` 附加，`headers` 只拼固定头与 `custom_headers`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:253）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:700）
- OpenAI 兼容口径下，`prompt_tokens` 需减去缓存 token 才得到 `input_base`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:800）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:836）
- Anthropic 口径下 `input_tokens` 本身不含缓存读与缓存创建，缓存创建 token 另行加回 `input`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:813）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:841）
- `cached_input` 取 `cache_read_input_tokens`，依次回退到 `prompt_tokens_details/cached_tokens`、`input_tokens_details/cached_tokens`、`cached_tokens`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:768）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:771）
- 无 `usage` 字段时，token 计数回退到 `TokenCacheManager` 的本地状态。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:51）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:744）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:751）
- `ClaudeProvider` 的 `provider_model` 返回以冒号拼接的 provider 标识与 `model_name`，绑定本地网关时 provider 标识为 `LOCAL_GATEWAY`，否则为 `provider_type`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:891）
- `reset_token_counts` 清零 `TokenCacheManager`、四项 token 计数，并把服务端上报的用量快照 `reportedUsage` 置空。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:51）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:905）
- `cancel_streaming` 把 `cancelled` 置为真。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:913）
- `send_message` 流式时经 Host 任务调度器以后台任务 `"claude-response-stream"` 发送，`RequestCancelled` 不视为终端失败，其他错误写入终端失败。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:915）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:930）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:945）
- `send_message` 非流式时返回冷流，只在首次收集时执行一次请求。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:915）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:950）
- `calculate_input_tokens` 用与发送时相同的序列化内容做预估，且不更新已存储的 token 计数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:983）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:989）
- `send_streaming_message` 在发送前发出 savepoint 修订。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:995）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:997）
- 流式重试时发出 rollback 修订并重置 token 计数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1040）
- 流式重试要求 `request.enable_retry` 为真且未达 `LlmRetryPolicy::MAX_RETRY_ATTEMPTS`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1037）
- 非流式重试同样要求 `enable_retry` 为真且未达 `MAX_RETRY_ATTEMPTS`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1058）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1087）
- 非流式响应按有无 `choices` 字段区分 OpenAI 兼容与 Anthropic 两种解析：有 `choices` 按 OpenAI 口径算 `usage`，否则按 Anthropic 口径。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1102）
- 非流式响应由 `parse_anthropic_non_streaming` 生成内容，包成单块流返回。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1108）
- `process_streaming_response` 对 JSON 媒体类型直接按非流式解析，否则按 SSE 解码。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1114）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1122）
- `"[DONE]"` 事件标志流式响应完成。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1196）
- `message_stop` 事件标志流式响应完成。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1305）
- 流在完成前结束时返回 `ConnectionFailed`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1180）
- `content_block_start` 的 `tool_use` 块仅在 `enable_tool_call` 为真时处理，按内容块序号收集参数，参数完整后才转为随机标签名的 XML 工具调用标记，并按块顺序发布。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1234）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1242）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1249）
- `thinking` 内容块转为 `<think>` 标记包裹的思考文本。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1252）
- `parse_anthropic_non_streaming` 把 `text` 与 `thinking` 块拼成文本，`thinking` 包在 `<think>` 标记内。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1313）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1332）
- `parse_anthropic_non_streaming` 的 `tool_use` 块仅在 `enable_tool_call` 为真时转为随机标签名的 XML 标记。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1313）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1339）
- 无 `content` 数组时，`parse_anthropic_non_streaming` 回退读取 `choices/0/message/content`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1317）

### EnhancedAIService：对话编排

- `EnhancedAIService` 持有 `multi_service_manager`、`conversation_service`、`tool_handler`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:91）
- `EnhancedAIService` 持有 `provider_runtime_context` 与共享状态 `shared_state`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:86）（core/crates/provider/services/src/chat/EnhancedAIService.rs:98）
- 共享状态记录 `turn_token_usage`、`request_window_estimate`、`active_execution_contexts` 与 `execution_generation`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:109）
- 共享状态记录 `last_reply_content`、`last_provider_model`、`last_turn_model_identity` 与 `pendingRouteChange`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:116）（core/crates/provider/services/src/chat/EnhancedAIService.rs:120）
- `createExecutionContext` 在 generation 不匹配或取消令牌已取消时返回 `RequestCancelled`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:134）（core/crates/provider/services/src/chat/EnhancedAIService.rs:141）
- `invalidateExecutionContexts` 把 `execution_generation` 加一，并把全部活动执行上下文标为不活跃。（core/crates/provider/services/src/chat/EnhancedAIService.rs:170）
- `beginTurn` 在后台响应任务开始前记录选定的模型：`last_provider_model` 与 `last_turn_model_identity`，其中 `providerName` 取 `config.providerName`，`modelName` 取 `config.modelId`，并清空上一轮的回复与 token 用量。（core/crates/provider/services/src/chat/EnhancedAIService.rs:179）（core/crates/provider/services/src/chat/EnhancedAIService.rs:190）
- `SendMessageCallbacks` 只有 `onNonFatalError` 与 `onTokenLimitExceeded` 两个必需方法，均无默认实现；工具调用回调仍由 `SendMessageOptions` 的 `onToolInvocation` 字段承载。（core/crates/provider/services/src/chat/EnhancedAIService.rs:196）（core/crates/provider/services/src/chat/EnhancedAIService.rs:355）（core/crates/provider/services/src/chat/EnhancedAIService.rs:379）
- `MessageCancellationToken` 用共享的 `MessageCancellationState` 做取消门（`AtomicBool` 取消标志加 `Notify` 唤醒信号），`cancel` 置真并唤醒等待者，`isCancelled` 读取，新增异步 `cancelled` 等待取消。（core/crates/provider/services/src/chat/EnhancedAIService.rs:228）（core/crates/provider/services/src/chat/EnhancedAIService.rs:241）
- `ChatGuidanceInbox` 的 `enqueue` 拒绝空消息与已关闭的回合。（core/crates/provider/services/src/chat/EnhancedAIService.rs:291）（core/crates/provider/services/src/chat/EnhancedAIService.rs:293）
- `drainOrClose` 在无待处理指导时关闭收件箱，之后 `enqueue` 全部拒绝；有待处理指导时返回全部条目且保持开放。（core/crates/provider/services/src/chat/EnhancedAIService.rs:321）
- `SendMessageOptions` 默认 `maxTokens` 0、`tokenUsageThreshold` 0.0。（core/crates/provider/services/src/chat/EnhancedAIService.rs:401）（core/crates/provider/services/src/chat/EnhancedAIService.rs:408）
- `SendMessageOptions` 默认 `functionType` 与 `promptFunctionType` 都是 CHAT，`enableThinking` 为 false。（core/crates/provider/services/src/chat/EnhancedAIService.rs:401）（core/crates/provider/services/src/chat/EnhancedAIService.rs:415）
- `SendMessageOptions` 默认 `stream` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:401）（core/crates/provider/services/src/chat/EnhancedAIService.rs:428）
- PreparedRequestWindow 的 `completeHistory` 只在历史长度等于请求时的长度时补一条助手回复，且同一轮最多补一次；空回复不产生合成回合。（core/crates/provider/services/src/chat/EnhancedAIService.rs:517）
- `SendMessageLifecycleStage` 列出从 `SetProcessingState` 到 `UnregisterExecutionContext` 的 23 个发送阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:537）（core/crates/provider/services/src/chat/EnhancedAIService.rs:550）（core/crates/provider/services/src/chat/EnhancedAIService.rs:559）
- `SendMessageRuntime` 含 `modelConfig`、`modelParameters`、`availableTools` 与 `aiService`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:573）（core/crates/provider/services/src/chat/EnhancedAIService.rs:589）（core/crates/provider/services/src/chat/EnhancedAIService.rs:592）
- `RuntimePromptHistoryHooks` 把 `HistoryHookContext` 转为 `PromptHookContext` 分发历史钩子，并要求钩子保留 `prompt_function_type` 与 `processed_input`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:697）（core/crates/provider/services/src/chat/EnhancedAIService.rs:709）
- `RuntimeSystemPromptComposer` 从 `tool_handler` 的 Host 环境与运行时存储 Host 解析工作区路径，每次请求重新解析。（core/crates/provider/services/src/chat/EnhancedAIService.rs:744）（core/crates/provider/services/src/chat/EnhancedAIService.rs:745）
- 系统提示词组合从 `provider_runtime_context` 取 `aiVisibleSkillPackages`，取不到时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:815）（core/crates/provider/services/src/chat/EnhancedAIService.rs:817）
- 启用的包列表排除 ToolPkg 容器包。（core/crates/provider/services/src/chat/EnhancedAIService.rs:797）
- EnhancedAIService 的 `new` 用 `provider_runtime_context` 创建 `ConversationService`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:864）
- `MultiServiceManager::from_runtime_context` 要求 runtime support 提供 data 目录，否则 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:870）
- `getAIServiceForFunction` 直接返回 `runtime.aiService`，忽略 `functionType` 与 provider/model 覆盖参数。（core/crates/provider/services/src/chat/EnhancedAIService.rs:896）（core/crates/provider/services/src/chat/EnhancedAIService.rs:903）
- `getProviderAndModelForFunction` 在第一个冒号处切分 `providerModel`，无冒号时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:906）
- `getModelConfigForFunction` 直接返回 `runtime.modelConfig`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:916）（core/crates/provider/services/src/chat/EnhancedAIService.rs:923）
- `refreshServiceForFunction` 在刷新失败时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:930）
- `refreshAllServices` 在刷新失败时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:937）
- `estimatePreparedRequestWindow` 调服务句柄的 `calculate_input_tokens` 估算请求窗口，`publishEstimate` 为真时发布估算值。（core/crates/provider/services/src/chat/EnhancedAIService.rs:969）（core/crates/provider/services/src/chat/EnhancedAIService.rs:997）
- `prepareConversationHistory` 从模型配置能力取 `toolCall`、`directImage`、`directAudio`、`directVideo`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1062）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1085）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1086）
- `prepareConversationHistory` 把执行上下文的 `chatId` 与 `participantId` 交给系统提示词组合器。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1062）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1098）
- `prepareConversationHistory` 完成后把附件路径改写为相对路径。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1067）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1156）
- `generateSummaryForConfiguration` 经 `ConversationService` 与 `multi_service_manager` 生成摘要。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1204）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1211）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1231）
- `generateConversationTitle` 经 `ConversationService` 与 `multi_service_manager` 生成标题。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1211）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1327）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1336）
- `generateSummaryForConfiguration` 在已选定的原生参与者下运行摘要，并走工具运行时上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1209）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1235）
- `getAvailableToolsForFunction` 在 `runtime.availableTools` 非空时直接返回，否则在 `functionType` 不是 CHAT 或模型不支持 `toolCall` 时返回空列表。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1340）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1350）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1353）
- Cli 暴露模式已删除，工具列表统一调 `registerDefaultTools` 注册默认工具后按宿主环境取 `SystemToolPrompts` 全量分类。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1356）
- Full 暴露模式下工具列表取系统工具分类中已在 `tool_handler` 注册的工具，再追加 `package_proxy` 代理工具。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1358）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1400）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3558）
- `estimateRequestWindowFromMemory` 先用 `prepareConversationHistory` 准备历史，再用 `getAvailableToolsForFunction` 取工具。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1421）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1473）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1495）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1408）
- `estimateRequestWindowFromMemory` 转调 `estimateRequestWindowFromMemoryWithBreakdown`，由后者调用 `estimatePreparedRequestWindowWithBreakdown` 估算已准备请求的窗口大小。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1416）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1452）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1533）
- `registerExecutionContext` 与 `unregisterExecutionContext` 把执行上下文登记进或移出共享状态。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1542）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1548）
- `invalidateAllExecutionContexts` 使全部活动执行上下文失效。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1578）
- `isExecutionContextActive` 要求上下文仍活跃、取消令牌未取消、且共享状态中仍登记为活跃。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1601）
- `startAssistantResponseRound` 开新一轮并清空 `streamBuffer`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1605）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1607）
- `sendMessage` 先检查取消令牌，再解析聊天配置，最后走 `sendMessageWithConfiguration`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1630）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1647）
- `sendMessageWithConfiguration` 先校验 `ChatConfigurationResult`，失败返回 `RequestFailed`；再把 `participantName`、`executionParticipantId`、`chatConfiguration` 写进 options。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1647）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1660）
- `chatConfigurationRequestForOptions` 要求 provider 与 model 覆盖必须同时设置，否则返回 `RequestFailed`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1669）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1690）
- 未设覆盖时，默认模型绑定取 `support` 的 `modelBindingForChat`，传聊天 id 与 `functionType`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1687）
- `resolveChatConfigurationForOptions` 经 `provider_runtime_context` 的 `support()` 再调 `resolveChatConfiguration` 解析执行配置。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1710）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1715）
- `resume` 直接复用 `sendMessage`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1739）
- `requestCoreRouteChange` 转给 `tool_handler` 的 `runtimeSupport()` 再调 `requestCoreRouteChange`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1753）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1759）
- `createSendMessageRuntime` 先校验配置，再按 `profile.modelBinding` 取服务包，得到 `modelConfig`、`modelParameters` 与 `aiService`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1776）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1803）
- `createSendMessageRuntime` 把 `disableUserPreferenceDescription` 固定为 false，注释说明插件执行档案已应用持久化的 USER.md 策略。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1794）
- `createSendMessageRuntime` 的识别标志 `hasImageRecognition`、`hasAudioRecognition`、`hasVideoRecognition` 由 `multi_service_manager` 的 `hasImageRecognitionConfigured`、`hasAudioRecognitionConfigured`、`hasVideoRecognitionConfigured` 判定；直连标志 `chatModelHasDirectImage`、`chatModelHasDirectAudio`、`chatModelHasDirectVideo` 与 `useToolCallApi` 仍取模型能力。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1796）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1799）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1802）
- 工具暴露模式已删除，`createSendMessageRuntime` 不再解析暴露模式；提示词组装时改由 `SystemPromptOptions` 的 `enable_tools` 与 `tool_visibility` 决定包系统是否可见。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/config/SystemPromptConfig.rs:226）
- `sendMessageWithRuntime` 在调度前捕获 `execution_generation`，并用它创建执行上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1810）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1817）
- `sendMessageWithRuntime` 把响应任务以 `"enhanced-ai-response"` 为名交给 Host 任务调度器异步执行。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1810）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1831）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1845）
- 响应任务出错时，取消或 generation 已变的错误不写入终端失败、不改输入处理状态；其他错误写入终端失败并把输入处理状态置为 Error。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1870）
- `executeSendMessageWithRuntime` 在准备历史前记录 `PrepareConversationHistory` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1908）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1976）
- `executeSendMessageWithRuntime` 在发模型请求前记录 `SendMessageRequest` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1908）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2184）
- `executeSendMessageWithRuntime` 在收流时记录 `CollectResponseStream` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1908）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2260）
- `executeSendMessageWithRuntime` 在落 token 用量时记录 `PersistTokenUsage` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1908）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2361）
- `executeSendMessageWithRuntime` 在处理流完成时记录 `ProcessStreamCompletion` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1908）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2406）
- `executeSendMessageWithRuntime` 在注销执行上下文时记录 `UnregisterExecutionContext` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1908）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2513）
- `processToolResults` 在工具结果消息为空白时返回 `RequestFailed`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2540）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2569）
- `processToolResults` 在 `guidanceInbox` 有待处理指导时暂停，不发下一轮模型请求，返回 false。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2540）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2639）
- `processToolResults` 在 `maxTokens` 大于 0 且当前 token 用量占比达到 `tokenUsageThreshold` 时触发超限。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2540）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2703）
- token 超限时触发 `onTokenLimitExceeded` 回调并使执行上下文失效，返回 false。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2727）
- `processToolResults` 的续轮模型请求设置 `enable_retry` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2735）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2785）
- 首次模型请求同样设置 `enable_retry` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2228）
- `processStreamCompletion` 循环处理模型轮次与工具轮次：无工具调用时完成，有工具调用时执行工具并把结果送回模型，任一环节返回停止信号时结束。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2927）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2941）
- `completeResponseRound` 在内容为空且 `disableWarning` 为真时直接定稿助手回复并结束；`disableWarning` 为假时发出空回复警告并继续一轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3022）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3026）
- 纯思考回复且 `disableWarning` 为真时，`completeResponseRound` 直接定稿。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3022）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3071）
- 纯思考回复且 `disableWarning` 为假时，`completeResponseRound` 发出纯思考警告并继续一轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3027）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3076）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3098）
- `completeResponseRound` 先用 `enhanceToolDetection` 规范化工具调用 XML。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3022）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3095）
- 无工具调用时，`completeResponseRound` 定稿助手回复并结束。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3027）
- `handleToolInvocation` 要求至少一次调用，空列表返回 `RequestFailed`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3179）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3196）
- `handleToolInvocation` 对每次调用触发 `onToolInvocation` 回调，显示名经 `resolveToolDisplayName` 解析。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3179）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3241）
- `handleToolInvocation` 经 `ToolExecutionManager::executeInvocations` 执行整批工具调用，并传入 `extensionOwner` 与 `executionData`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3179）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3256）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3265）
- 工具批产生 `routeChangeIntent` 时，`handleToolInvocation` 把意图存入 `pendingRouteChange` 并暂停本轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3179）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3277）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3281）
- `finalizeAssistantResponse` 只保存最后回复内容。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3375）
- `cancelConversation` 使全部执行上下文失效、取消全部流式发送、结束当前 token 请求，并把输入处理状态置回 Idle。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3380）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3387）
- `beginRequestTokenUsage` 在上下文不活跃或已取消时返回 `RequestCancelled`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3450）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3460）
- `setCurrentTurnTokenCounts` 把负数 token 计数钳制为 0。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3481）
- `apply_finalized_current_user_turn` 在末轮 USER 内容与定稿相同时不改，与原文相同时替换为定稿内容（定稿为空时把该轮清空）；定稿为空且不命中前两种情况时返回历史，不追加新轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3527）
- `apply_finalized_current_user_turn` 在其他情况下追加一个新的 USER 轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3527）
- `resolveToolDisplayName` 把 `package_proxy` 解析为 `tool_name` 参数值，其他工具直接用工具名。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3557）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3563）
- `package_proxy` 有 `tool_name` 参数，类型 string，必填。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3572）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3581）
- `package_proxy` 有 `params` 参数，类型 object，必填。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3572）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3585）
- `toolRuntimeContextForConfiguration` 先校验 `ChatConfigurationResult`，再构建 `ToolRuntimeContext`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:4018）（core/crates/provider/services/src/chat/EnhancedAIService.rs:4025）
- 工具运行时上下文含 `callerParticipantId`（取配置 `profile.id`）、`extensionOwner` 与 `executionData`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:4028）（core/crates/provider/services/src/chat/EnhancedAIService.rs:4032）
- `function_type_name` 覆盖 CHAT、SUMMARY、TITLE_GENERATION、MEMORY、UI_CONTROLLER、TRANSLATION、GREP、ROLE_RESPONSE_PLANNER、IMAGE_RECOGNITION、AUDIO_RECOGNITION、VIDEO_RECOGNITION 共 11 种功能类型。（core/crates/provider/services/src/chat/EnhancedAIService.rs:4039）
- `prompt_function_type_name` 只有 CHAT 与 VOICE 两种。（core/crates/provider/services/src/chat/EnhancedAIService.rs:4055）
- `resolve_workspace_path_mappings` 先按目录等价去重，再经 `VisualFileSystem` 校验并规范化路径，返回 `WorkspacePathMapping` 列表。（core/crates/provider/services/src/chat/EnhancedAIService.rs:4150）

### ProviderRuntimeSupport：向运行时索取能力

- `ProviderRuntimeSupport` 是 `Send + Sync` 的 trait，向 Provider 代码提供运行时拥有的数据与插件操作。（core/crates/provider/services/src/runtime_support.rs:291）
- `ProviderRuntimeSupport` 的 `generateLocalLlm` 默认实现返回错误，提示本地 LLM 运行时支持不可用。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:298）
- `ProviderRuntimeSupport` 要求实现方提供 `updateTokensForProviderModel`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:306）
- `ProviderRuntimeSupport` 要求实现方提供 `disableUserPreferenceDescription` 与 `defaultTtsConfigId`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:315）
- `ProviderRuntimeSupport` 要求实现方提供 `resolveChatConfiguration` 与 `aiVisibleSkillPackages`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:324）
- `ProviderRuntimeSupport` 要求实现方提供 `modelBindingForFunction` 与 `resolvedModelConfig`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:333）（core/crates/provider/services/src/runtime_support.rs:343）
- `ProviderRuntimeSupport` 要求实现方提供 `providerProfile`。（core/crates/provider/services/src/runtime_support.rs:371）（core/crates/provider/services/src/runtime_support.rs:441）
- `loadCodexTokens` 默认实现返回错误，要求 Codex 授权。（core/crates/provider/services/src/runtime_support.rs:356）
- `saveCodexTokens` 默认实现返回错误，Codex 授权无法保存。（core/crates/provider/services/src/runtime_support.rs:363）
- `ProviderRuntimeSupport` 提供 `hasToolPkgAiProvider` 与 `toolPkgAiProvider` 查询 ToolPkg AI 供应商注册。（core/crates/provider/services/src/runtime_support.rs:403）（core/crates/provider/services/src/runtime_support.rs:441）
- `ProviderRuntimeSupport` 提供 `runToolPkgAiProviderHook` 调用 ToolPkg AI 供应商函数。（core/crates/provider/services/src/runtime_support.rs:409）（core/crates/provider/services/src/runtime_support.rs:441）
- `ProviderRuntimeSupport` 提供 `decodeToolPkgHookResult` 解码 ToolPkg 钩子结果。（core/crates/provider/services/src/runtime_support.rs:424）（core/crates/provider/services/src/runtime_support.rs:441）
- `ProviderRuntimeSupport` 提供 `messageTimingNow` 取时间快照与 `logMessageTiming` 写时间日志。（core/crates/provider/services/src/runtime_support.rs:427）（core/crates/provider/services/src/runtime_support.rs:441）
- `ProviderRuntimeContext` 用 `Arc` 持有任意一个 `ProviderRuntimeSupport` 实现。（core/crates/provider/services/src/runtime_support.rs:441）
- `ProviderRuntimeContext` 提供 `support` 取引用与 `shared_support` 取共享 `Arc`。（core/crates/provider/services/src/runtime_support.rs:451）（core/crates/provider/services/src/runtime_support.rs:469）
- `ProviderFunctionModelBinding` 含 `providerId` 与 `modelId`。（core/crates/provider/services/src/runtime_support.rs:24）
- `ProviderMessageTiming` 只含 `startedAtMs`。（core/crates/provider/services/src/runtime_support.rs:45）
- `ProviderPackageInfo` 含 `name` 与 `description`。（core/crates/provider/services/src/runtime_support.rs:51）
- `ChatConfigurationPurpose` 分 Display 与 Execution：Display 只解析展示，不选执行档案；Execution 解析已认证参与者与执行快照。（core/crates/provider/services/src/runtime_support.rs:61）
- `ChatConfigurationRequest` 含 `purpose`、`chatId`、`chatExtension`、`participantId`、`promptFunctionType`、`defaultModelBinding`、`defaultTtsConfigId`。（core/crates/provider/services/src/runtime_support.rs:74）
- `requirePurpose` 拒绝跨目的调用；Display 目的不接受 execution participant。（core/crates/provider/services/src/runtime_support.rs:87）
- `ChatConfigurationDisplayResult` 只含展示数据与显式初始消息，不含可执行档案。（core/crates/provider/services/src/runtime_support.rs:127）
- ChatConfigurationDisplayResult 的 `validate` 要求 `extensionOwner` 已认证。（core/crates/provider/services/src/runtime_support.rs:140）
- ChatConfigurationDisplayResult 的 `validate` 要求 `contextKey` 与 `identity` 要么同时绑定、要么同时为空；无绑定时不得声明参与者或初始消息。（core/crates/provider/services/src/runtime_support.rs:144）
- ChatConfigurationDisplayResult 的 validate 要求参与者 `id` 与 `name` 非空且不重复，初始消息作者必须是已声明参与者。（core/crates/provider/services/src/runtime_support.rs:160）
- `ChatResourceRoute` 含 `key`、`readable`、`writable`。（core/crates/provider/services/src/runtime_support.rs:181）
- `ChatToolAccess` 含 `enabled`、`allowedBuiltinTools`、`allowedPackages`、`allowedSkills`、`allowedMcpServers`。（core/crates/provider/services/src/runtime_support.rs:192）
- `ChatParticipantProfile` 含 `id`、`name`、`avatarUri`、`introPrompt`、`userPreferencesText`、`openingStatement`、`modelBinding`、`ttsConfigId`、`toolAccess`、`resources`。（core/crates/provider/services/src/runtime_support.rs:202）（core/crates/provider/services/src/runtime_support.rs:208）
- `ChatHistoryPolicy` 含 `isolateParticipants` 与 `labelUserMessages`。（core/crates/provider/services/src/runtime_support.rs:220）
- `ChatConfigurationResult` 含 `contextKey`、`historyPolicy`、`profile`、`participants`、`executionData`、`extensionOwner`。（core/crates/provider/services/src/runtime_support.rs:228）（core/crates/provider/services/src/runtime_support.rs:234）
- ChatConfigurationResult 的 `validate` 要求 `contextKey` 非空、`extensionOwner` 已认证、`participants` 非空、`executionData` 非空。（core/crates/provider/services/src/runtime_support.rs:247）
- ChatConfigurationResult 的 validate 要求每位参与者的 `modelBinding` 的 `providerId` 与 `modelId` 以及 `ttsConfigId` 非空，资源路由 `key` 非空且不重复。（core/crates/provider/services/src/runtime_support.rs:265）（core/crates/provider/services/src/runtime_support.rs:274）
- ChatConfigurationResult 的 validate 要求选定的 `profile` 必须是已声明参与者中的精确一项。（core/crates/provider/services/src/runtime_support.rs:282）

## 关键符号

- `AIService` — 全部模型供应商的公共异步接口。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:191）
- `SendMessageRequest` — 一次供应商请求的完整载荷。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:23）
- `TokenCounts` — 输入、缓存输入、输出三项 token 计数。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:38）
- `AiServiceError` — 供应商共享的错误类型。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:102）
- `SharedAiResponseStream` — 供应商响应流的类型别名。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:20）
- `ClaudeProvider` — Anthropic 协议的供应商适配器。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:31）
- `EnhancedAIService` — 对话编排服务。（core/crates/provider/services/src/chat/EnhancedAIService.rs:86）
- `MessageCancellationToken` — 每轮发送的取消门。（core/crates/provider/services/src/chat/EnhancedAIService.rs:224）
- `ChatGuidanceInbox` — 轮次间传递用户指导的收件箱。（core/crates/provider/services/src/chat/EnhancedAIService.rs:270）
- `SendMessageOptions` — 一次发送的全部控制参数。（core/crates/provider/services/src/chat/EnhancedAIService.rs:355）
- `SendMessageRuntime` — 一次发送的运行时上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:573）
- `SendMessageLifecycleStage` — 发送全流程的 23 个阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:536）
- `ProviderRuntimeSupport` — Provider 代码向运行时索取能力的 trait。（core/crates/provider/services/src/runtime_support.rs:291）
- `ProviderRuntimeContext` — 持有 `ProviderRuntimeSupport` 实现的上下文。（core/crates/provider/services/src/runtime_support.rs:440）
- `ChatConfigurationResult` — 一次执行的参与者档案与执行快照。（core/crates/provider/services/src/runtime_support.rs:228）
- `ChatConfigurationPurpose` — Display 与 Execution 两种配置目的。（core/crates/provider/services/src/runtime_support.rs:58）
- `ProviderFunctionModelBinding` — `providerId` 与 `modelId` 的绑定。（core/crates/provider/services/src/runtime_support.rs:23）
- `DEFAULT_MAX_TOKENS` — 未指定 `max_tokens` 时的默认值 4096。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1353）
- `ChatToolAccess` — 工具来源策略：内置工具、包、技能、MCP 服务器的允许清单。（core/crates/provider/services/src/runtime_support.rs:192）
- `ChatParticipantProfile` — 一位执行参与者的完整档案：身份、提示词、模型绑定、语音配置、工具访问、资源路由。（core/crates/provider/services/src/runtime_support.rs:202）（core/crates/provider/services/src/runtime_support.rs:208）

## 调用链

1. `sendMessage` 检查取消令牌，再解析聊天配置，最后走 `sendMessageWithConfiguration`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1630）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1647）
2. `sendMessageWithConfiguration` 校验 `ChatConfigurationResult`，把参与者信息写进 options。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1647）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1659）
3. `createSendMessageRuntime` 按 `profile.modelBinding` 取服务包，得到 `modelConfig`、`modelParameters` 与 `aiService`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1776）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1803）
4. `sendMessageWithRuntime` 捕获 `execution_generation`，创建执行上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1810）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1817）
5. `sendMessageWithRuntime` 把响应任务以 `"enhanced-ai-response"` 为名交给 Host 任务调度器异步执行。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1810）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1831）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1845）
6. `executeSendMessageWithRuntime` 准备对话历史，记录 `PrepareConversationHistory` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1908）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1976）
7. 执行 `before_finalize_prompt` 与 `before_send_to_model` 两轮提示词定稿钩子。（core/crates/provider/services/src/chat/EnhancedAIService.rs:690）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2109）
8. 估算已准备请求的窗口大小，记录 `EstimatePreparedRequestWindow` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2156）
9. 向 `AIService` 发模型请求，记录 `SendMessageRequest` 阶段，`enable_retry` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2069）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2184）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2228）
10. 收集响应流，记录 `CollectResponseStream` 阶段，落 token 用量时记录 `PersistTokenUsage` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2260）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2361）
11. `processStreamCompletion` 循环：`completeResponseRound` 定稿或返回工具动作，`handleToolInvocation` 执行工具，`processToolResults` 把工具结果送回模型。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2927）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2967）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2973）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2993）
12. 无工具调用时定稿助手回复，注销执行上下文，记录 `UnregisterExecutionContext` 阶段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2513）
- ClaudeProvider 的 `send_message` 流式时经 Host 任务调度器以后台任务 `"claude-response-stream"` 发送，`RequestCancelled` 不视为终端失败，其他错误写入终端失败。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:918）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:933）
14. `create_request_body` 组装 Anthropic 请求体：`model`、`messages`、`stream`、`system`、`max_tokens`、条件 `tools`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:297）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:305）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:312）
15. `process_streaming_response` 对 JSON 媒体类型按非流式解析，否则按 SSE 解码事件流。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1114）
16. `resume` 在目标 CoreNode 上同步历史后直接复用 `sendMessage` 恢复模型处理，见 [[arch-routing|路由与转发]]。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1739）

## 来源

- core/crates/provider/README.md
- core/crates/provider/services/src/lib.rs
- core/crates/provider/services/src/chat/EnhancedAIService.rs
- core/crates/provider/services/src/chat/llmprovider/AIService.rs
- core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs
- core/crates/provider/services/src/runtime_support.rs
