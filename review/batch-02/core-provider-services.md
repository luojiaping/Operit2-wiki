---
title: Provider——服务聚合
module: core
platforms: [all]
sources: 10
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
- 本页定位见 [[intro-overview|Operit2 是什么]]；对话在节点间交接时经 `resume` 恢复，见 [[arch-routing|路由与转发]]。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1689）

## AI 速览

- `AIService` — 全部模型供应商的公共异步接口。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）
- `SendMessageRequest` — 一次供应商请求的完整载荷。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:63）
- `TokenCounts` — 输入总量、其子集缓存输入、输出三项 token 计数。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:115）
- `AiServiceError` — 供应商共享的错误类型。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:190）
- `SharedAiResponseStream` — 供应商结构化响应事件流（`AiResponseEvent`）。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:10）
- `ClaudeProvider` — Anthropic 协议的供应商适配器。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:36）
- `EnhancedAIService` — 对话编排服务。（core/crates/provider/services/src/chat/EnhancedAIService.rs:86）
- `MessageCancellationToken` — 每轮发送的取消门。（core/crates/provider/services/src/chat/EnhancedAIService.rs:216）
- `ChatGuidanceInbox` — 轮次间传递用户指导的收件箱。（core/crates/provider/services/src/chat/EnhancedAIService.rs:269）
- `SendMessageOptions` — 一次发送的全部控制参数。（core/crates/provider/services/src/chat/EnhancedAIService.rs:346）
- `prepareSendRequest` — 发送前准备：历史、工具、提示词定稿与窗口估算。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1871）
- `SendMessageRuntime` — 一次发送的运行时上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:519）
- `ProviderRuntimeSupport` — Provider 代码向运行时索取能力的 trait。（core/crates/provider/services/src/runtime_support.rs:291）
- `ProviderRuntimeContext` — 持有 `ProviderRuntimeSupport` 实现的上下文。（core/crates/provider/services/src/runtime_support.rs:444）
- `ChatConfigurationResult` — 一次执行的参与者档案与执行快照。（core/crates/provider/services/src/runtime_support.rs:228）
- `ChatConfigurationRequest` — 解析聊天配置的请求。（core/crates/provider/services/src/runtime_support.rs:69）
- `ChatConfigurationPurpose` — Display 与 Execution 两种配置目的。（core/crates/provider/services/src/runtime_support.rs:58）
- `ProviderFunctionModelBinding` — providerId 与 modelId 的绑定。（core/crates/provider/services/src/runtime_support.rs:23）
- 主入口：EnhancedAIService 的 `sendMessage` — 用户消息经提示词、供应商、工具循环发送。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1580）
- 数据流向：用户消息 → 对话历史准备 → 提示词定稿 → 请求窗口估算 → 模型请求 → 响应流收集 → 工具调用提取 → 工具执行 → 工具结果续轮 → 回复定稿。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2030）

## 核心机制

### 聚合 crate 与目标拆分

- `services` 是当前聚合的 Provider crate，覆盖 LLM 供应商、对话供应商服务、STT/TTS、market、记忆辅助与 runtime support。（core/crates/provider/README.md:9）
- `local-model` 是独立 crate，负责本地模型目录、注册表、存储、下载、引擎清单与本地推理支持。（core/crates/provider/README.md:10）
- README 宣称的目标布局是把 services 拆成 `contracts`、`llm`、`chat`、`media`、`memory`、`market` 六个 crate。（core/crates/provider/README.md:14）
- 现状仍是单一 services crate，含 `chat`、`market`、`runtime_support`、`stt`、`tts` 五个公开模块，目标拆分的六个 crate 尚未出现。（core/crates/provider/services/src/lib.rs:3）
- lib.rs 把 `chat::llmprovider::AIService` 的全部公开项重导出到 crate 根。（core/crates/provider/services/src/lib.rs:7）
- lib.rs 把 `runtime_support` 的全部公开项重导出到 crate 根。（core/crates/provider/services/src/lib.rs:10）

### AIService：供应商公共接口

- `AIService` 是 `Send + Sync` 的异步 trait，是全部模型供应商的公共接口。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）
- `SendMessageRequest` 包含 `chat_history`、`model_parameters`、`thinking`、`stream`、`available_tools`、`preserve_think_in_history`、`enable_retry`、`on_non_fatal_error`、`on_tool_invocation`。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:68）
- `TokenCounts` 含 `input`、`cached_input`、`output` 三个 i64 计数；`input` 是含缓存的输入总量，`cached_input` 是其子集。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:115）
- `AiServiceError` 有 `ProviderNotImplemented`、`RequestCancelled`、`FirstOutputTimeout`、`ConnectionFailed`、`RequestFailed`、`ContextLimit`、`EmptySummary`、`TokenCalculationFailed` 八个变体。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:192）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:198）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:206）
- `AIService` 的 `input_token_count` 返回含缓存输入的累计总量；`input_token_count`、`cached_input_token_count`、`output_token_count` 默认实现都返回 0。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:330）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:340）
- `AIService` 的 `provider_model` 默认返回 `"UNKNOWN:unknown"`。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:355）
- `AIService` 的 `get_models_list` 默认实现返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:366）
- `AIService` 的 `send_message` 默认实现先经 `prepare_history` 与 `validate_history` 处理历史再调 `send_provider_message`，后者默认返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:376）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:390）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:394）
- `AIService` 的 `test_connection` 默认实现返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:400）
- `AIService` 的 `calculate_input_tokens` 默认实现把历史与工具组装成 `SendMessageRequest` 后转调 `estimate_input`，`estimate_input` 的默认实现返回 `ProviderNotImplemented` 错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:407）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:412）
- `SharedAiResponseStream` 是 operit_model 的结构化响应事件流，经 AIService 重导出（原 DelegatingRevisableSharedTextStream 类型别名已删）。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:10）
- `response_stream_from_chunks` 把文本块转成文本事件，构造结构化响应流。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:225）
- `ensure_response_completed` 在流有 terminal failure 时经 `streamFailure` 还原错误：带上下文上限前缀的失败返回 `ContextLimit`，其余返回 `RequestFailed`；无失败时返回 `Ok`。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:274）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:211）
- `retry_error_text` 把 `FirstOutputTimeout` 映射为“AI 首字等待超过 {seconds} 秒”（秒数取自该变体携带的实际超时值），其他超时映射为“连接超时”，把 DNS 与主机解析失败映射为“无法解析主机”。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:283）
- `retry_error_text` 把空的 `ConnectionFailed` 与 `RequestFailed` 映射为“网络中断”，把 `RequestCancelled` 映射为“请求已取消”。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:282）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:301）
- `retry_message` 把错误文本与重试次数包装成 `ProviderNotice::Retry`，不再直接格式化文本；重试文案由 `ProviderNotice` 的错误显示生成。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:313）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:52）

### ClaudeProvider：Anthropic 适配器

- `ClaudeProvider` 的字段含 `api_endpoint`、`key_getter`、`http_options`（`ProviderHttpOptions` 类型）、`model_name`、`provider_type`、`enable_tool_call`、`custom_headers`，以及 `anthropic_prompt_cache_policy`（`AnthropicPromptCachePolicy` 类型）。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:36）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:45）
- ClaudeProvider 的 `new` 把 `anthropic_prompt_cache_policy` 置为 `AnthropicPromptCachePolicy::default()`，即 `FiveMinutes`（默认 5 分钟缓存，不是关闭）。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:162）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:178）（core/crates/foundation/model/src/ModelConfigData.rs:500）
- `with_anthropic_prompt_cache_policy` 是 builder 方法，按 `AnthropicPromptCachePolicy` 设置自动缓存断点策略，不改调用方自带的 `cache_control`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:192）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:395）
- `create_request_body` 写入 `model`、`messages`、`stream`，`system` 非空时才写入，`max_tokens` 未指定时补默认值。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:288）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:297）
- 只有 `enable_tool_call` 为真且 `available_tools` 非空时，请求体才带 `tools`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:302）
- 请求体经 `ThinkingDialect::Anthropic` 应用思考方言，再加已启用的模型参数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:309）
- `fit_max_tokens_to_thinking_budget` 在思考预算不小于 `max_tokens` 时，若用户显式设置了 `max_tokens` 则返回错误，否则把 `max_tokens` 扩为 budget 加 `DEFAULT_MAX_TOKENS`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1158）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1178）
- `DEFAULT_MAX_TOKENS` 是 4096。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1151）
- `build_serialized_history` 先经 `StructuredToolCallBridge::compileHistoryForProvider` 编译历史。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:339）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:342）
- SYSTEM 轮拼进 `system` 提示词，SUMMARY、SWITCH 与 USER 轮映射为 user 角色消息。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:339）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:348）
- ASSISTANT 与 TOOL_CALL 轮映射为 assistant 角色消息，`enable_tool_call` 为真时 `build_serialized_history` 内联把未标 `incomplete` 的 `ToolCall` part 转为 `tool_use` 块。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:348）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:351）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:339）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:366）
- TOOL_RESULT 轮映射为 user 角色消息，`enable_tool_call` 为真时 `ToolResult` part 内联转为 `tool_result` 块，`is_error` 由 part 的 `status` 属性是否不为 `success` 决定。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:348）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:351）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:370）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:372）
- 未配对工具调用不再补造 tool_result：发送前 `prepare_history` 把无配对结果的调用标为 `incomplete`，跨 `is_tool_history_boundary` 的 USER、SYSTEM、SUMMARY、SWITCH 上下文边界时同样失效；`validate_history` 对仍未终结的配对返回错误。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:377）（core/crates/provider/services/src/chat/llmprovider/AIService.rs:378）（core/crates/provider/services/src/chat/llmprovider/ProviderResponse.rs:96）（core/crates/provider/services/src/chat/llmprovider/ProviderResponse.rs:16）（core/crates/provider/services/src/chat/llmprovider/ProviderResponse.rs:25）（core/crates/provider/services/src/chat/llmprovider/ProviderResponse.rs:170）
- `tool_result` 块的 `tool_use_id` 原样取 part 的 `toolCallId`、不再清洗，无 id 时返回错误。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:371）
- 历史末尾未配对调用同样在发送前被标 `incomplete` 并排除，不再追加 user 消息。（core/crates/provider/services/src/chat/llmprovider/ProviderResponse.rs:168）（core/crates/provider/services/src/chat/llmprovider/ProviderResponse.rs:170）
- `system` 提示词为空时 `system` 字段为 Null，否则为单个 text 块数组。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:384）
- `apply_stable_cache_breakpoints` 按策略生成 `cache_control`：`OneHour` 带 ttl 为 `"1h"`，其余启用策略只有 type 为 ephemeral；`Disabled` 时不补任何自动断点。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:389）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:395）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:398）
- `apply_stable_cache_breakpoints` 给 `tools` 与 `system` 数组的最后一个块补 `cache_control`；但请求顶层或任一内容块已有 `cache_control` 时整组自动断点都不补，已有的不被覆盖。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:389）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:390）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:402）
- `apply_stable_cache_breakpoints` 给最后两条消息各自最后一个非 `thinking`/`redacted_thinking` 内容块补 `cache_control`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:389）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:414）
- `build_tool_definitions_for_claude` 把每个 `ToolPrompt` 转为 `name`、`description`、`input_schema`，参数 JSON 解析失败时用空对象 schema 兜底。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:496）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:488）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:494）
- `build_content_array` 把文本中的图片链接转为 base64 image 内容块。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:506）
- 内容块为空时，`build_content_array` 返回 `"[Empty]"` 文本块。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:506）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:536）
- `add_parameters` 只写入 `isEnabled` 的模型参数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:541）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:547）
- 请求头固定为 `application/json` 与 `anthropic-version` 2023-06-01。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:562）
- `sendHttpRequest` 先经 `http_options` 把 `ProviderHttpOptions`（gzip 请求体与连接/读取超时）交给传输层，`x-api-key` 请求头由 `key_getter` 经 `KeyAuthentication::Header` 附加，`headers` 只拼固定头与 `custom_headers`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:240）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:563）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:675）
- OpenAI 兼容口径下 `usage` 经 `ProviderUsageNormalizer::openai` 归一化，`prompt_tokens`/`input_tokens` 本身含缓存读、不再减缓存，`input` 取 `totalInputTokens`，`cached_input` 是其子集。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:626）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:642）（core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs:12）
- Anthropic 口径下 `input_tokens` 本身不含 `cache_read_input_tokens` 与 `cache_creation_input_tokens`，归一化的 `totalInputTokens` 把两者加回并作为 `input`，缓存项缺失时按 0 计；`input_tokens` 本身缺失时总量为空，`input` 回退本地估算。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:630）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:642）（core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs:58）（core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs:69）（core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs:80）
- `cached_input` 取归一化的 `cachedInputTokens` 并钳制不超过 `input`；OpenAI 口径依次取 `prompt_tokens_details/cached_tokens`、`input_tokens_details/cached_tokens`、`prompt_cache_hit_tokens`、`cache_read_input_tokens`、`cached_tokens`，Anthropic 口径依次取 `cache_read_input_tokens`、`input_tokens_details/cached_tokens`、`cached_tokens`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:637）（core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs:14）（core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs:21）（core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs:60）
- 无 `usage` 字段时，token 计数回退到 `TokenCacheManager` 的本地状态。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:59）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:599）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:618）
- `ClaudeProvider` 的 `provider_model` 返回以冒号拼接的 provider 标识与 `model_name`，绑定本地网关时 provider 标识为 `LOCAL_GATEWAY`，否则为 `provider_type`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:36）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:698）
- `reset_token_counts` 清零 `TokenCacheManager`、四项 token 计数，并把服务端上报的用量快照 `reportedUsage` 置空。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:59）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:705）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:705）
- `cancel_streaming` 把 `cancelled` 置为真。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:718）
- `send_provider_message` 流式与非流式都经 Host 任务调度器以后台任务 `"claude-response"` 发送，错误写入终端失败。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:724）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:731）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:744）
- `send_provider_message` 立即返回 `SharedAiResponseStream` 共享结构化事件流，非流式请求在后台任务内执行并逐事件转发。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:727）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:736）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:738）
- `estimate_input` 用与发送时相同的序列化内容做预估，返回 `InputEstimate`（token 数、thinking 数与消息前缀哈希），且不更新已存储的 token 计数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:442）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:752）
- `send_streaming_message` 在发送前发出 savepoint 修订。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:782）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:784）
- 流式重试时发出 rollback 修订并重置 token 计数。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:829）
- 流式重试要求 `request.enable_retry` 为真且未达 `LlmRetryPolicy::MAX_RETRY_ATTEMPTS`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:826）
- 非流式重试同样要求 `enable_retry` 为真且未达 `MAX_RETRY_ATTEMPTS`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:847）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:878）
- 非流式响应按有无 `choices` 字段区分 OpenAI 兼容与 Anthropic 两种解析：有 `choices` 按 OpenAI 口径算 `usage`，否则按 Anthropic 口径。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:893）
- 非流式响应由 `parse_anthropic_non_streaming` 生成结构化事件，经 `response_stream_from_events` 包成响应流返回。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:899）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1122）
- `process_streaming_response` 对 JSON 媒体类型直接按非流式解析，否则按 SSE 解码。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:904）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:912）
- `"[DONE]"` 事件标志流式响应完成。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:979）
- `message_stop` 事件标志流式响应完成。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1113）
- 流在完成前结束时返回 `ConnectionFailed`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:963）
- `content_block_start` 的 `tool_use` 块仅在 `enable_tool_call` 为真时处理，先发布标 `incomplete` 的结构化工具调用 part，按内容块序号收集参数，块停止后按序发布完整调用。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1017）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1031）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1041）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1043）
- `thinking` 内容块转为 `AiResponseEvent::thinking` 思考事件。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1048）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1056）
- `parse_anthropic_non_streaming` 把 `text` 与 `thinking` 块分别转为文本事件与思考事件。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1122）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1129）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1131）
- `parse_anthropic_non_streaming` 的 `tool_use` 块仅在 `enable_tool_call` 为真时经 `received_tool_call` 转为结构化工具调用事件。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1122）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1135）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1136）
- 无 `content` 数组时，`parse_anthropic_non_streaming` 回退读取 `choices/0/message/content`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1122）

### EnhancedAIService：对话编排

- `EnhancedAIService` 持有 `multi_service_manager`、`conversation_service`、`tool_handler`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:89）
- `EnhancedAIService` 持有 `provider_runtime_context` 与私有共享状态 `shared_state`（`Arc<Snapshot<EnhancedAISharedState>>`，不可变快照发布）。（core/crates/provider/services/src/chat/EnhancedAIService.rs:86）（core/crates/provider/services/src/chat/EnhancedAIService.rs:93）
- 共享状态记录 `turn_token_usage`、`current_request`（`Option<Arc<RequestTokenUsage>>`）、`window_measurement`、`request_window_estimate`、`active_execution_contexts` 与 `execution_generation`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:100）（core/crates/provider/services/src/chat/EnhancedAIService.rs:102）（core/crates/provider/services/src/chat/EnhancedAIService.rs:105）
- 共享状态记录 `last_reply_content`、`last_provider_model`、`last_turn_model_identity` 与 `pendingRouteChange`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:109）（core/crates/provider/services/src/chat/EnhancedAIService.rs:113）
- `createExecutionContext` 在 generation 不匹配或取消令牌已取消时返回 `RequestCancelled`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:127）（core/crates/provider/services/src/chat/EnhancedAIService.rs:134）
- `invalidateExecutionContexts` 把 `execution_generation` 加一、把全部活动执行上下文标为不活跃，并返回其 `Vec<MessageCancellationToken>`，由调用方在状态发布后逐个取消。（core/crates/provider/services/src/chat/EnhancedAIService.rs:151）（core/crates/provider/services/src/chat/EnhancedAIService.rs:154）
- `beginTurn` 在后台响应任务开始前记录选定的模型：`last_provider_model` 与 `last_turn_model_identity`，其中 `providerName` 取 `config.providerName`，`modelName` 取 `config.modelId`，并清空上一轮的回复、token 用量与 `current_request`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:163）（core/crates/provider/services/src/chat/EnhancedAIService.rs:175）
- `SendMessageCallbacks` 有 `onNonFatalError`（收 `ProviderNotice`，区分传输重试与供应商警告）与 `onTokenLimitExceeded` 两个必需方法（均无默认实现），另有带默认实现（返回 `Ok(None)`）的 `onSystemPrompt`，带 `toolsEnabled` 参数，在定稿系统提示词上提交设备环境切换并可返回一个 `PromptTurn`；工具调用回调仍由 `SendMessageOptions` 的 `onToolInvocation` 字段承载。（core/crates/provider/services/src/chat/EnhancedAIService.rs:185）（core/crates/provider/services/src/chat/EnhancedAIService.rs:190）（core/crates/provider/services/src/chat/EnhancedAIService.rs:346）（core/crates/provider/services/src/chat/EnhancedAIService.rs:370）
- `MessageCancellationToken` 用共享的 `MessageCancellationState` 做取消门（`AtomicBool` 取消标志加 `Notify` 唤醒信号），`cancel` 置真并唤醒等待者，`isCancelled` 读取，新增异步 `cancelled` 等待取消。（core/crates/provider/services/src/chat/EnhancedAIService.rs:220）（core/crates/provider/services/src/chat/EnhancedAIService.rs:233）
- `ChatGuidanceInbox` 的 `enqueue` 收文本与附件，文本与附件皆空时拒绝，回合已关闭时也拒绝；待处理条目是含 `text` 与 `attachments` 的 `ChatGuidanceMessage`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:257）（core/crates/provider/services/src/chat/EnhancedAIService.rs:291）
- `drainOrClose` 在无待处理指导时关闭收件箱，之后 `enqueue` 全部拒绝；有待处理指导时返回全部 `ChatGuidanceMessage` 条目且保持开放。（core/crates/provider/services/src/chat/EnhancedAIService.rs:318）
- `SendMessageOptions` 默认 `maxTokens` 0、`tokenUsageThreshold` 0.0。（core/crates/provider/services/src/chat/EnhancedAIService.rs:393）（core/crates/provider/services/src/chat/EnhancedAIService.rs:423）
- `SendMessageOptions` 默认 `functionType` 与 `promptFunctionType` 都是 CHAT，`enableThinking` 为 false。（core/crates/provider/services/src/chat/EnhancedAIService.rs:393）（core/crates/provider/services/src/chat/EnhancedAIService.rs:430）
- `SendMessageOptions` 默认 `stream` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:393）（core/crates/provider/services/src/chat/EnhancedAIService.rs:443）
- PreparedRequestWindow 的 `completeHistory` 只在历史长度等于请求时的长度时补一条助手回复，且同一轮最多补一次；空回复不产生合成回合。（core/crates/provider/services/src/chat/enhance/RequestWindow.rs:89）
- 发送生命周期阶段枚举已删除，不再记录阶段列表；`executeSendMessageWithRuntime` 拆为 `prepareSendRequest`、本体与 `finishSendRequest` 三段。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2030）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1871）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2215）
- `SendMessageRuntime` 含 `modelConfig`、`modelParameters`、`availableTools` 与 `aiService`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:519）（core/crates/provider/services/src/chat/EnhancedAIService.rs:536）（core/crates/provider/services/src/chat/EnhancedAIService.rs:539）
- `RuntimePromptHistoryHooks` 带 `toolsEnabled` 标志，把 `HistoryHookContext` 转为 `PromptHookContext` 分发历史钩子（`tools_enabled` 随之传入），并要求钩子保留 `prompt_function_type` 与 `processed_input`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:585）（core/crates/provider/services/src/chat/EnhancedAIService.rs:603）（core/crates/provider/services/src/chat/EnhancedAIService.rs:615）
- `RuntimeSystemPromptComposer` 从 `tool_handler` 的 Host 环境与运行时存储 Host 解析工作区路径，每次请求重新解析。（core/crates/provider/services/src/chat/EnhancedAIService.rs:651）（core/crates/provider/services/src/chat/EnhancedAIService.rs:652）
- 系统提示词组合从 `provider_runtime_context` 取 `aiVisibleSkillPackages`，取不到时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:718）（core/crates/provider/services/src/chat/EnhancedAIService.rs:721）
- 启用的包列表经 `enabledPackageDescriptions` 取，排除 ToolPkg 容器包。（core/crates/provider/services/src/chat/EnhancedAIService.rs:704）（core/crates/tool/services/src/tools/packTool/RuntimePackageManager.rs:1341）
- EnhancedAIService 的 `new` 用 `provider_runtime_context` 创建 `ConversationService`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:768）
- `MultiServiceManager::from_runtime_context` 要求 runtime support 提供 data 目录，否则 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:775）
- getAIServiceForFunction 已删除，发送与估算直接用 `runtime.aiService`，不再经 functionType 与 provider/model 覆盖参数转发。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2001）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1487）
- `getProviderAndModelForFunction` 在第一个冒号处切分 `providerModel`，无冒号时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:803）
- EnhancedAIService 的 getModelConfigForFunction 已删除，`prepareConversationHistory` 直接用 `runtime.modelConfig`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1019）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1035）
- `refreshServiceForFunction` 在刷新失败时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:816）
- `refreshAllServices` 在刷新失败时 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:823）
- `estimatePreparedRequestWindow` 经 `preview_window` 与 `estimate_input_window` 估算请求窗口：调服务句柄的 `estimate_input` 得 `InputEstimate`，再按已记录的 `window_measurement` 校准，`publishEstimate` 为真时发布估算值。（core/crates/provider/services/src/chat/EnhancedAIService.rs:871）（core/crates/provider/services/src/chat/EnhancedAIService.rs:844）（core/crates/provider/services/src/chat/EnhancedAIService.rs:851）（core/crates/provider/services/src/chat/EnhancedAIService.rs:905）
- `prepareConversationHistory` 从模型配置能力取 `toolCall`、`directImage`、`directAudio`、`directVideo`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1018）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1036）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1036）
- `prepareConversationHistory` 把执行上下文的 `chatId` 与 `participantId` 交给系统提示词组合器。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1018）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1054）
- `prepareConversationHistory` 把 `fileDirectory` 随 `HistoryFinalization` 返回，附件路径改写推迟到 `finalizeHistory` 定稿时经 `use_relative_attachment_paths` 做。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1019）（core/crates/provider/services/src/chat/EnhancedAIService.rs:981）（core/crates/provider/services/src/chat/EnhancedAIService.rs:513）（core/crates/provider/services/src/chat/EnhancedAIService.rs:981）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1013）
- `generateSummaryForConfiguration` 经 `ConversationService` 与 `multi_service_manager` 生成摘要。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1157）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1164）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1184）
- `generateConversationTitle` 经 `ConversationService` 与 `multi_service_manager` 生成标题。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1164）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1281）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1290）
- `generateSummaryForConfiguration` 在已选定的原生参与者下运行摘要，并走工具运行时上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1158）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1184）
- `getAvailableToolsForFunction` 在 `permissionMode` 为 `Disabled` 时直接返回空列表；否则 `runtime.availableTools` 非空时直接返回，`functionType` 不是 CHAT 或模型不支持 `toolCall` 时返回空列表。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1295）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1305）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1311）
- Cli 暴露模式已删除，工具列表统一调 `registerDefaultTools` 注册默认工具后按宿主环境取 `SystemToolPrompts` 全量分类。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1314）
- `getAvailableToolsForFunction` 工具列表取系统工具分类中已在 `tool_handler` 注册的工具，再追加 `package_proxy` 代理工具。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1295）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1316）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1346）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3025）
- `estimateRequestWindowFromMemoryWithBreakdown` 先用 `prepareConversationHistory` 准备历史，再用 `composeAvailableTools` 取工具。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1410）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1426）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1212）
- `estimateRequestWindowFromMemory` 转调 `estimateRequestWindowFromMemoryWithBreakdown`，后者把定稿历史、工具、模型参数与思考设置组装成 `SendMessageRequest` 后调用 `preview_window` 估算窗口大小。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1374）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1410）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1477）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1487）
- `registerExecutionContext` 与 `unregisterExecutionContext` 把执行上下文登记进或移出共享状态。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1490）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1495）
- `invalidateAllExecutionContexts` 使全部活动执行上下文失效。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1525）
- `isExecutionContextActive` 要求上下文仍活跃、取消令牌未取消、且共享状态中仍登记为活跃；未登记时返回 false，不再 panic。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1557）
- `startAssistantResponseRound` 开新一轮，经 `startNewRound` 重置本轮结构化状态。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1561）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1562）
- `sendMessage` 先检查取消令牌，再解析聊天配置，最后走 `sendMessageWithConfiguration`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1580）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1597）
- `sendMessageWithConfiguration` 先校验 `ChatConfigurationResult`，失败返回 `RequestFailed`；再把 `participantName`、`executionParticipantId`、`chatConfiguration` 写进 options。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1597）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1610）
- `chatConfigurationRequestForOptions` 要求 provider 与 model 覆盖必须同时设置，否则返回 `RequestFailed`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1619）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1640）
- 未设覆盖时，默认模型绑定取 `support` 的 `modelBindingForChat`，传聊天 id 与 `functionType`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1637）
- `resolveChatConfigurationForOptions` 经 `provider_runtime_context` 的 `support()` 再调 `resolveChatConfiguration` 解析执行配置。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1660）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1665）
- `resume` 直接复用 `sendMessage`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1689）
- `requestCoreRouteChange` 转给 `tool_handler` 的 `runtimeSupport()` 再调 `requestCoreRouteChange`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1703）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1709）
- `createSendMessageRuntime` 先校验配置，再按 `profile.modelBinding` 取服务包，得到 `modelConfig`、`modelParameters` 与 `aiService`；`textOnly` 为真时 `permissionMode` 直接置为 `Disabled`，不读工具权限系统。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1717）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1726）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1735）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1760）
- `createSendMessageRuntime` 把 `disableUserPreferenceDescription` 固定为 false，注释说明插件执行档案已应用持久化的 USER.md 策略。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1717）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1751）
- `createSendMessageRuntime` 的识别标志 `hasImageRecognition`、`hasAudioRecognition`、`hasVideoRecognition` 由 `multi_service_manager` 的 `hasImageRecognitionConfigured`、`hasAudioRecognitionConfigured`、`hasVideoRecognitionConfigured` 判定；直连标志 `chatModelHasDirectImage`、`chatModelHasDirectAudio`、`chatModelHasDirectVideo` 与 `useToolCallApi` 仍取模型能力。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1717）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1753）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1755）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1759）
- 工具暴露模式已删除，`createSendMessageRuntime` 不再解析暴露模式；提示词组装时改由 `SystemPromptOptions` 的 `permission_mode`（非 `Disabled`）与 `tool_visibility` 决定包系统是否可见。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1718）（core/crates/provider/services/src/chat/config/SystemPromptConfig.rs:218）
- `sendMessageWithRuntime` 在调度前捕获 `execution_generation`，并用它创建执行上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1774）
- `sendMessageWithRuntime` 把响应任务以 `"enhanced-ai-response"` 为名交给 Host 任务调度器异步执行。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1787）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1798）
- 响应任务出错时，取消或 generation 已变的错误不写入终端失败、不改输入处理状态；其他错误写入终端失败并把输入处理状态置为 Error。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1838）
- `prepareSendRequest` 先经 `prepareConversationHistory` 准备历史，再组合工具、跑提示词定稿钩子、定稿历史并估算请求窗口。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1871）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1901）
- `prepareSendRequest` 经 `provider_request` 组装首次模型请求并随窗口一并返回，`executeSendMessageWithRuntime` 直接以 `send_message` 发送该请求，不再二次组装。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1871）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2000）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2030）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2080）
- `executeSendMessageWithRuntime` 以 `collect` 收响应流并经 `forwardResponseEvent` 转发事件。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2030）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2109）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2136）
- 收流后经 `finishRequest` 落 token 用量。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2148）
- 落用量后调 `processStreamCompletion` 处理流完成，再交 `finishSendRequest` 收尾。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2205）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2212）
- `finishSendRequest` 注销执行上下文并关闭响应流。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2215）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2302）
- `processToolResults` 在工具结果 part 为空时返回 `RequestFailed`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2318）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2329）
- `processToolResults` 在 `guidanceInbox` 有待处理指导时暂停，不发下一轮模型请求，返回 false。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2317）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2383）
- `processToolResults` 在 `maxTokens` 大于 0 且当前 token 用量占比达到 `tokenUsageThreshold` 时触发超限。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2317）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2444）
- token 超限时触发 `onTokenLimitExceeded` 回调并使执行上下文失效，返回 false。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2477）
- `processToolResults` 的续轮模型请求经 `provider_request` 组装，`enable_retry` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2318）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2432）（core/crates/provider/services/src/chat/EnhancedAIService.rs:411）
- 首次模型请求同样经 `provider_request` 组装，`enable_retry` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2000）（core/crates/provider/services/src/chat/EnhancedAIService.rs:411）
- `processStreamCompletion` 循环处理模型轮次与工具轮次：无工具调用时完成，有工具调用时执行工具并把结果送回模型，任一环节返回停止信号时结束。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2619）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2620）
- `completeResponseRound` 在内容为空且 `disableWarning` 为真时直接定稿助手回复并结束；`disableWarning` 为假时发出空回复警告并继续一轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）
- 纯思考回复且 `disableWarning` 为真时，`completeResponseRound` 直接定稿。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）
- 纯思考回复且 `disableWarning` 为假时，`completeResponseRound` 发出纯思考警告并继续一轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）
- `completeResponseRound` 先提交本轮，再经 `invocationsFromParts` 从结构化 part 提取工具调用，文本不参与工具分发。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2693）
- 无工具调用时，`completeResponseRound` 定稿助手回复并结束。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2680）
- `handleToolInvocation` 要求至少一次调用，空列表返回 `RequestFailed`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2649）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2741）
- `handleToolInvocation` 对每次调用触发 `onToolInvocation` 回调，显示名经 `resolveToolDisplayName` 解析。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2729）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2783）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2784）
- `handleToolInvocation` 经 `ToolExecutionManager::executeInvocations` 执行整批工具调用，并传入 `extensionOwner` 与 `executionData`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2729）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2797）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2804）
- 工具批产生 `routeChangeIntent` 时，`handleToolInvocation` 把意图存入 `pendingRouteChange` 并暂停本轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2729）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2815）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2816）
- `finalizeAssistantResponse` 只保存最后回复内容。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2853）
- `cancelConversation` 经 `cancelExecutionContexts` 在同一状态修订内捕获本轮用量与当前请求并使全部执行上下文失效，取消全部流式发送，当前请求存在时以 `finishRequest` 结束它，并把输入处理状态置回 Idle。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2857）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2864）
- `beginRequestTokenUsage` 在上下文不活跃或已取消时返回 `RequestCancelled`；成功时把新建的 `RequestTokenUsage` 登记为共享状态的 `current_request` 并经 `resetRequestTokens` 重置请求 token 计数。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2919）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2930）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2933）
- `setCurrentTurnTokenCounts` 把负数 token 计数钳制为 0。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2953）
- `apply_finalized_current_user_turn` 在末轮 USER 内容与定稿相同时不改，与原文相同时替换为定稿内容（定稿为空时把该轮清空）；定稿为空且不命中前两种情况时返回历史，不追加新轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2979）
- `apply_finalized_current_user_turn` 在其他情况下追加一个新的 USER 轮。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2979）
- `resolveToolDisplayName` 把 `package_proxy` 解析为 `tool_name` 参数值，其他工具直接用工具名。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3009）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3015）
- `package_proxy` 有 `tool_name` 参数，类型 string，必填。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3024）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3033）
- `package_proxy` 有 `params` 参数，类型 object，必填。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3024）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3037）
- `toolRuntimeContextForConfiguration` 先校验 `ChatConfigurationResult`，再构建 `ToolRuntimeContext`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3236）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3243）
- 工具运行时上下文含 `callerParticipantId`（取配置 `profile.id`）、`extensionOwner` 与 `executionData`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3246）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3250）
- `function_type_name` 覆盖 CHAT、SUMMARY、TITLE_GENERATION、MEMORY、UI_CONTROLLER、TRANSLATION、GREP、ROLE_RESPONSE_PLANNER、IMAGE_RECOGNITION、AUDIO_RECOGNITION、VIDEO_RECOGNITION 共 11 种功能类型。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3257）
- `prompt_function_type_name` 只有 CHAT 与 VOICE 两种。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3274）
- `resolve_workspace_path_mappings` 先按目录等价去重，再经 `VisualFileSystem` 的 `openWorkspacePath` 打开并规范化路径，返回 `WorkspacePathMapping` 列表。（core/crates/provider/services/src/chat/EnhancedAIService.rs:3328）（core/crates/provider/services/src/chat/EnhancedAIService.rs:3334）

### ProviderRuntimeSupport：向运行时索取能力

- `ProviderRuntimeSupport` 是 `Send + Sync` 的 trait，向 Provider 代码提供运行时拥有的数据与插件操作。（core/crates/provider/services/src/runtime_support.rs:291）
- `ProviderRuntimeSupport` 的 `generateLocalLlm` 带 `onToken` 流式回调参数（`Option<Box<dyn Fn(bool, &str) + Send>>`），默认实现返回错误，提示本地 LLM 运行时支持不可用。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:300）
- `ProviderRuntimeSupport` 要求实现方提供 `updateTokensForProviderModel`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:308）
- `ProviderRuntimeSupport` 要求实现方提供 `disableUserPreferenceDescription` 与 `defaultTtsConfigId`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:317）
- `ProviderRuntimeSupport` 要求实现方提供 `resolveChatConfiguration` 与 `aiVisibleSkillPackages`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:326）
- `ProviderRuntimeSupport` 要求实现方提供 `modelBindingForFunction` 与 `resolvedModelConfig`。（core/crates/provider/services/src/runtime_support.rs:291）（core/crates/provider/services/src/runtime_support.rs:335）（core/crates/provider/services/src/runtime_support.rs:345）
- `ProviderRuntimeSupport` 要求实现方提供 `providerProfile`。（core/crates/provider/services/src/runtime_support.rs:375）（core/crates/provider/services/src/runtime_support.rs:445）
- `loadCodexTokens` 默认实现返回错误，要求 Codex 授权。（core/crates/provider/services/src/runtime_support.rs:358）
- `saveCodexTokens` 默认实现返回错误，Codex 授权无法保存。（core/crates/provider/services/src/runtime_support.rs:365）
- `ProviderRuntimeSupport` 提供 `hasToolPkgAiProvider` 与 `toolPkgAiProvider` 查询 ToolPkg AI 供应商注册。（core/crates/provider/services/src/runtime_support.rs:407）（core/crates/provider/services/src/runtime_support.rs:445）
- `ProviderRuntimeSupport` 提供 `runToolPkgAiProviderHook` 调用 ToolPkg AI 供应商函数。（core/crates/provider/services/src/runtime_support.rs:413）（core/crates/provider/services/src/runtime_support.rs:445）
- `ProviderRuntimeSupport` 提供 `decodeToolPkgHookResult` 解码 ToolPkg 钩子结果。（core/crates/provider/services/src/runtime_support.rs:428）（core/crates/provider/services/src/runtime_support.rs:445）
- `ProviderRuntimeSupport` 提供 `messageTimingNow` 取时间快照与 `logMessageTiming` 写时间日志。（core/crates/provider/services/src/runtime_support.rs:431）（core/crates/provider/services/src/runtime_support.rs:445）
- `ProviderRuntimeContext` 用 `Arc` 持有任意一个 `ProviderRuntimeSupport` 实现。（core/crates/provider/services/src/runtime_support.rs:445）
- `ProviderRuntimeContext` 提供 `support` 取引用与 `shared_support` 取共享 `Arc`。（core/crates/provider/services/src/runtime_support.rs:455）（core/crates/provider/services/src/runtime_support.rs:473）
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

- `AIService` — 全部模型供应商的公共异步接口。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:323）
- `SendMessageRequest` — 一次供应商请求的完整载荷。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:63）
- `TokenCounts` — 输入总量、其子集缓存输入、输出三项 token 计数。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:115）
- `AiServiceError` — 供应商共享的错误类型。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:190）
- `SharedAiResponseStream` — 供应商结构化响应事件流（`AiResponseEvent`）。（core/crates/provider/services/src/chat/llmprovider/AIService.rs:10）
- `ClaudeProvider` — Anthropic 协议的供应商适配器。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:36）
- `EnhancedAIService` — 对话编排服务。（core/crates/provider/services/src/chat/EnhancedAIService.rs:86）
- `MessageCancellationToken` — 每轮发送的取消门。（core/crates/provider/services/src/chat/EnhancedAIService.rs:216）
- `ChatGuidanceInbox` — 轮次间传递用户指导的收件箱。（core/crates/provider/services/src/chat/EnhancedAIService.rs:269）
- `SendMessageOptions` — 一次发送的全部控制参数。（core/crates/provider/services/src/chat/EnhancedAIService.rs:346）
- `SendMessageRuntime` — 一次发送的运行时上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:519）
- `finishSendRequest` — 发送收尾：窗口重算、注销执行上下文与关闭响应流。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2215）
- `ProviderRuntimeSupport` — Provider 代码向运行时索取能力的 trait。（core/crates/provider/services/src/runtime_support.rs:291）
- `ProviderRuntimeContext` — 持有 `ProviderRuntimeSupport` 实现的上下文。（core/crates/provider/services/src/runtime_support.rs:444）
- `ChatConfigurationResult` — 一次执行的参与者档案与执行快照。（core/crates/provider/services/src/runtime_support.rs:228）
- `ChatConfigurationPurpose` — Display 与 Execution 两种配置目的。（core/crates/provider/services/src/runtime_support.rs:58）
- `ProviderFunctionModelBinding` — `providerId` 与 `modelId` 的绑定。（core/crates/provider/services/src/runtime_support.rs:23）
- `DEFAULT_MAX_TOKENS` — 未指定 `max_tokens` 时的默认值 4096。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:1151）
- `ChatToolAccess` — 工具来源策略：内置工具、包、技能、MCP 服务器的允许清单。（core/crates/provider/services/src/runtime_support.rs:192）
- `ChatParticipantProfile` — 一位执行参与者的完整档案：身份、提示词、模型绑定、语音配置、工具访问、资源路由。（core/crates/provider/services/src/runtime_support.rs:202）（core/crates/provider/services/src/runtime_support.rs:208）

## 调用链

1. `sendMessage` 检查取消令牌，再解析聊天配置，最后走 `sendMessageWithConfiguration`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1580）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1597）
2. `sendMessageWithConfiguration` 校验 `ChatConfigurationResult`，把参与者信息写进 options。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1597）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1609）
3. `createSendMessageRuntime` 按 `profile.modelBinding` 取服务包，得到 `modelConfig`、`modelParameters` 与 `aiService`。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1717）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1726）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1760）
4. `sendMessageWithRuntime` 捕获 `execution_generation`，创建执行上下文。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1774）
5. `sendMessageWithRuntime` 把响应任务以 `"enhanced-ai-response"` 为名交给 Host 任务调度器异步执行。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1767）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1787）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1798）
6. `prepareSendRequest` 准备对话历史。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1871）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1901）
7. 执行 `before_finalize_prompt` 与 `before_send_to_model` 两轮提示词定稿钩子。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1978）（core/crates/provider/services/src/chat/EnhancedAIService.rs:1982）
8. `prepareSendRequest` 以 `estimate_input_window`（经 `estimate_input`）估算已准备请求的窗口大小并发布估算值。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1871）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2001）（core/crates/provider/services/src/chat/EnhancedAIService.rs:851）
9. `prepareSendRequest` 经 `provider_request` 组装首次请求，`executeSendMessageWithRuntime` 以 `send_message` 向供应商发送，`enable_retry` 为 true。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1871）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2000）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2030）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2080）（core/crates/provider/services/src/chat/EnhancedAIService.rs:411）
10. 以 `collect` 收集响应流，收流后经 `finishRequest` 落 token 用量。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2109）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2148）
11. `processStreamCompletion` 循环：`completeResponseRound` 定稿或返回工具动作，`handleToolInvocation` 执行工具，`processToolResults` 把工具结果送回模型。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2620）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2644）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2654）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2662）
12. 无工具调用时定稿助手回复，`finishSendRequest` 注销执行上下文并关闭响应流。（core/crates/provider/services/src/chat/EnhancedAIService.rs:2215）（core/crates/provider/services/src/chat/EnhancedAIService.rs:2302）
13. ClaudeProvider 的 `send_provider_message` 流式与非流式都经 Host 任务调度器以后台任务 `"claude-response"` 发送，错误写入终端失败。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:724）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:731）
14. `create_request_body` 组装 Anthropic 请求体：`model`、`messages`、`stream`、`system`、`max_tokens`、条件 `tools`。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:284）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:292）（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:299）
15. `process_streaming_response` 对 JSON 媒体类型按非流式解析，否则按 SSE 解码事件流。（core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs:904）
16. `resume` 在目标 CoreNode 上同步历史后直接复用 `sendMessage` 恢复模型处理，见 [[arch-routing|路由与转发]]。（core/crates/provider/services/src/chat/EnhancedAIService.rs:1689）

## 来源

- core/crates/provider/README.md
- core/crates/provider/services/src/lib.rs
- core/crates/provider/services/src/chat/EnhancedAIService.rs
- core/crates/provider/services/src/chat/enhance/RequestWindow.rs
- core/crates/provider/services/src/chat/llmprovider/AIService.rs
- core/crates/provider/services/src/chat/llmprovider/ClaudeProvider.rs
- core/crates/provider/services/src/chat/llmprovider/ProviderUsageNormalizer.rs
- core/crates/foundation/model/src/ModelConfigData.rs
- core/crates/provider/services/src/runtime_support.rs
- core/crates/tool/services/src/tools/packTool/RuntimePackageManager.rs
