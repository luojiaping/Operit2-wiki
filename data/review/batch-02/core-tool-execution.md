---
title: 工具系统——执行与注册
module: core
platforms: [all]
sources: [core/crates/tool/README.md, core/crates/tool/services/src/lib.rs, core/crates/tool/services/src/ToolExecutionManager.rs, core/crates/tool/services/src/tools/AIToolHandler.rs, core/crates/tool/services/src/tools/ToolRegistration.rs, core/crates/tool/services/src/tools/ToolPermissionSystem.rs, core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs]
date: 2026-11-11
---

# 工具系统——执行与注册

## 概述

tool 域拥有工具契约、工具执行、内置工具、skills、包、MCP 与工具脚本。`core/crates/tool/README.md:3`
services 是当前聚合工具 crate，包含工具执行、内置工具、权限、skills、包、MCP 与 JavaScript 工具支持。`core/crates/tool/README.md:9`
README 的 Target Split 规划把 services 聚合拆为 contracts、runtime、builtin、skill、package、mcp 与 javascript 七个 crate。`core/crates/tool/README.md:13`
`executeInvocations` 是批处理主入口。`core/crates/tool/services/src/ToolExecutionManager.rs:385`
包工具由 `PackageToolExecutor` 执行，其内部实现见 [[core-tool-packages-mcp|工具系统——包、技能与 MCP]]。`core/crates/tool/services/src/tools/AIToolHandler.rs:766`

## AI 速览

`extractToolInvocations` — 从助手响应提取 XML 风格的工具调用。`core/crates/tool/services/src/ToolExecutionManager.rs:340`
`ToolRuntimeContext` — 本次执行的上下文：调用方聊天、参与者与工作区。`core/crates/tool/services/src/ToolExecutionManager.rs:70`
`AITool` — 模型请求的解析形态：工具名与名值对参数。`core/crates/tool/services/src/ToolExecutionManager.rs:126`
`ToolCall` — 结构化参数形态，参数以名值对映射保存。`core/crates/tool/services/src/ToolExecutionManager.rs:133`
`resolveTarget` — 解析代理入口，把代理请求还原为目标工具调用。`core/crates/tool/services/src/ToolExecutionManager.rs:140`
`SystemPromptOptions` — 提示词选项：`enable_tools` 与 `tool_visibility` 决定包系统段是否写入提示词。`core/crates/provider/services/src/chat/config/SystemPromptConfig.rs:223`
`ToolExecutionBatch` — 汇总结果、回填消息、展示消息与路由变更意图。`core/crates/tool/services/src/ToolExecutionManager.rs:285`
`executeInvocations` — 批处理主入口。`core/crates/tool/services/src/ToolExecutionManager.rs:385`
`executeToolInvocation` — 单次执行入口。`core/crates/tool/services/src/tools/AIToolHandler.rs:988`
`AIToolHandler` — 注册表与执行管线：注册、可见性、hook、权限预检、执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:88`
`addToolHook` — 按 hook id 去重注册 hook。`core/crates/tool/services/src/tools/AIToolHandler.rs:297`
`AiPermissionMode` — 权限模式三档：`ReadOnly`、`WorkspaceWrite`、`Full`。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:16`
`RegisteredToolExecutor` — 四种执行契约：`Alias`、`Synchronous`、`Asynchronous`、`Shared`。`core/crates/tool/services/src/ToolExecutionManager.rs:641`
`ToolAccessSpec` — 访问声明：效果与边界。`core/crates/tool/services/src/ToolExecutionManager.rs:707`
`registerAllTools` — 先注册公开工具，再注册内部工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:59`
`get_tool_catalog` — 工具目录入口。`core/crates/tool/services/src/tools/AIToolHandler.rs:1390`
数据流向：模型响应 → 解析 → 批处理 → 逐个执行 → 结果回填，步骤见 ## 调用链。

## 核心机制

### 解析

`extractToolInvocations` 从助手响应中提取 XML 风格的工具调用。`core/crates/tool/services/src/ToolExecutionManager.rs:340`
工具调用参数从 `<param>` 标签解析，参数名取自标签的 name 属性。`core/crates/tool/services/src/ToolExecutionManager.rs:346`
`unescapeXml` 剥离参数值首尾的 `<![CDATA[` 与 `]]>` 标记。`core/crates/tool/services/src/ToolExecutionManager.rs:580`
`unescapeXml` 还原 `&lt;`、`&gt;`、`&amp;`、`&quot;`、`&apos;` 五种 XML 转义。`core/crates/tool/services/src/ToolExecutionManager.rs:578` `core/crates/tool/services/src/ToolExecutionManager.rs:590`
每个 `ToolInvocation` 保留工具请求、原始文本 `rawText` 与响应内起止位置 `responseLocation`。`core/crates/tool/services/src/ToolExecutionManager.rs:272`

### 执行上下文

`ToolRuntimeContext` 记录调用方聊天、参与者、工作区路径与工作区目录列表。`core/crates/tool/services/src/ToolExecutionManager.rs:70`
`ToolRuntimeContext` 的 `extensionOwner` 是本次执行捕获的原生认证配置所有者。`core/crates/tool/services/src/ToolExecutionManager.rs:70` `core/crates/tool/services/src/ToolExecutionManager.rs:79`
`ToolRuntimeContext` 的 `executionData` 保存当前回合的执行数据，不持久化到消息上。`core/crates/tool/services/src/ToolExecutionManager.rs:81`
`validateExecutionContext` 要求 `extensionOwner` 非空且无首尾空白，否则拒绝进入策略分发。`core/crates/tool/services/src/ToolExecutionManager.rs:97`
两个任务局部变量保存上下文：`TOOL_RUNTIME_CONTEXT` 与 `TOOL_INVOCATION_CONTEXT`。`core/crates/tool/services/src/ToolExecutionManager.rs:19`
`ToolInvocationContext` 的 `capture` 优先取当前任务局部的调用上下文。`core/crates/tool/services/src/ToolExecutionManager.rs:210`
无任务局部上下文时，`capture` 回退到 handler 自身的 `invocationSnapshot`。`core/crates/tool/services/src/ToolExecutionManager.rs:213`
`withHook` 把 hook id 记入快照的 `activeHooks`，`isHookActive` 查询该集合。`core/crates/tool/services/src/ToolExecutionManager.rs:243`

### 代理与曝光

`resolveTarget` 只解析 `PACKAGE_PROXY_TOOL_NAME` 一个代理入口，其他工具名原样通过。`core/crates/tool/services/src/ToolExecutionManager.rs:140`
CLI 代理已随曝光模式删除，代理入口只剩 `PACKAGE_PROXY_TOOL_NAME`，`resolveTarget` 不再校验曝光模式。`core/crates/tool/services/src/ToolExecutionManager.rs:141`
代理信封只允许 `tool_name`、`params` 与 `timeout_ms`，其余参数报错。`core/crates/tool/services/src/ToolExecutionManager.rs:143`
代理的目标工具名必须是非空且无首尾空白的精确文本。`core/crates/tool/services/src/ToolExecutionManager.rs:149`
代理不能以另一个代理为目标。`core/crates/tool/services/src/ToolExecutionManager.rs:150`
`PACKAGE_PROXY_TOOL_NAME` 的目标必须写成 `packageName:toolName` 格式，且方法名内不能再含冒号。`core/crates/tool/services/src/ToolExecutionManager.rs:151`
代理的 `params` 必须是 JSON 对象或其旧版文本编码，否则报错。`core/crates/tool/services/src/ToolExecutionManager.rs:159`
曝光模式已删除：工具列表不再按 FULL/CLI 两档分流，统一调 `registerDefaultTools` 注册默认工具后按宿主环境取 `SystemToolPrompts` 全量分类；提示词侧由 `SystemPromptOptions` 的 `enable_tools` 与 `tool_visibility` 控制包系统段是否写入。`core/crates/provider/services/src/chat/EnhancedAIService.rs:1355` `core/crates/provider/services/src/chat/config/SystemPromptConfig.rs:223`
调用未注册的工具时返回失败结果：`getToolExecutorOrActivate` 找不到执行器即报 `Tool not found`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1111`
CLI 公开工具的概念已随曝光模式删除，旧 CLI 工具名不再注册，调用时返回 `Tool not found` 失败结果。`core/crates/tool/services/src/tools/AIToolHandler.rs:1114`
CLI 公开工具的概念已随曝光模式删除，代理入口只剩 `PACKAGE_PROXY_TOOL_NAME`。`core/crates/tool/services/src/ToolExecutionManager.rs:141`

### 批处理

`executeInvocations` 在批处理开始前校验 `ToolRuntimeContext`。`core/crates/tool/services/src/ToolExecutionManager.rs:385` `core/crates/tool/services/src/ToolExecutionManager.rs:405`
`executeInvocations` 入口调用 `registerDefaultTools` 注册内置工具。`core/crates/tool/services/src/ToolExecutionManager.rs:385` `core/crates/tool/services/src/ToolExecutionManager.rs:428`
`executeInvocations` 按顺序逐个执行调用，串行处理整批。`core/crates/tool/services/src/ToolExecutionManager.rs:385` `core/crates/tool/services/src/ToolExecutionManager.rs:451`
批处理不再在循环里向调用参数注入包调用上下文；调用方名字由 `executeInvocations` 存入 `ToolRuntimeContext` 的 `callerName`，随回合上下文经 `toolpkg_caller_context` 提供给 JS 执行侧。`core/crates/tool/services/src/ToolExecutionManager.rs:385` `core/crates/tool/services/src/ToolExecutionManager.rs:404` `core/crates/tool/services/src/ToolExecutionManager.rs:417` `core/crates/tool/services/src/tools/AIToolHandler.rs:1335`
批处理中每个调用经 `executeToolInvocation` 以 `ToolExecutionPolicy::Ai` 执行。`core/crates/tool/services/src/ToolExecutionManager.rs:441`
多结果合并时，失败项文本标为 `Step error`。`core/crates/tool/services/src/ToolExecutionManager.rs:510`
多个原始结果以换行拼接成一个合并字符串。`core/crates/tool/services/src/ToolExecutionManager.rs:512`
只有显示名为 `switch_core`、结果工具名为 `switch_core` 且成功时，才生成 `RouteChangeIntent`。`core/crates/tool/services/src/ToolExecutionManager.rs:524`
`RouteChangeIntent` 的 `targetNodeId` 取自结果文本去首尾空白后的内容。`core/crates/tool/services/src/ToolExecutionManager.rs:527`
同一批中后一个调用的路由意图会覆盖前一个。`core/crates/tool/services/src/ToolExecutionManager.rs:461`
`ToolExecutionBatch` 的 `new` 用 `buildToolResultMessage` 生成回填模型的消息，用 `formatToolResultForDisplay` 生成展示消息。`core/crates/tool/services/src/ToolExecutionManager.rs:294`
`ToolExecutionBatch` 汇总结果、回填消息、展示消息与路由变更意图。`core/crates/tool/services/src/ToolExecutionManager.rs:285`

### 调用管线（单次执行）

`executeToolInvocation` 先用 `ToolInvocationContext::capture` 捕获调用方上下文，再在该上下文作用域内执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:993`
`resolveTarget` 解析失败时返回失败结果，不抛错中断批处理。`core/crates/tool/services/src/tools/AIToolHandler.rs:1062`
`resolveTarget` 失败路径在 AI 策略下仍通知请求与结果 hook。`core/crates/tool/services/src/tools/AIToolHandler.rs:1058` `core/crates/tool/services/src/tools/AIToolHandler.rs:1068`
曝光检查以原始请求判定，在代理目标解析之后、拦截检查之前执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:1144`
拦截检查在代理目标解析之后、激活之前执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:1103`
工具未注册时先尝试激活，仍不存在返回 `Tool not found` 失败结果。`core/crates/tool/services/src/tools/AIToolHandler.rs:1114`
`getToolExecutorOrActivate` 对包名:工具名先准备 MCP 包。`core/crates/tool/services/src/tools/AIToolHandler.rs:710`
`getToolExecutor` 从注册表直接克隆已注册执行器的 `Arc` 共享句柄返回，不持有租约等待执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:700`
AI 调用才做权限预检：`prepared.access` 为 `Some` 时调用 `executeAccessPreflightAsync`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1124`
执行器真正调用在 `prepared.invoke`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1130`
内置工具执行器返回的结果必须与请求同名，失败结果必须带 `error`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1135`
执行器返回空结果时，整个调用以错误结束。`core/crates/tool/services/src/tools/AIToolHandler.rs:1140`
`executeTool` 以 `Direct` 策略执行并取最后一个结果。`core/crates/tool/services/src/tools/AIToolHandler.rs:1181`
`Direct` 策略的调用不经过 AI 生命周期 hook 与权限预检。`core/crates/tool/services/src/ToolExecutionManager.rs:311`

### Hook

`addToolHook` 按 hook id 去重，同 id 的 hook 只注册一次。`core/crates/tool/services/src/tools/AIToolHandler.rs:297`
`notifyHooks` 跳过当前已激活的 hook，避免同一 hook 递归重入。`core/crates/tool/services/src/tools/AIToolHandler.rs:324` `core/crates/tool/services/src/tools/AIToolHandler.rs:339`
`onToolCallRequested` 在拦截检查前通知各 hook。`core/crates/tool/services/src/tools/AIToolHandler.rs:346`
`checkToolInterception` 逐个询问 hook，跳过已激活的 hook，任一 `Block` 即返回该决定。`core/crates/tool/services/src/tools/AIToolHandler.rs:352` `core/crates/tool/services/src/tools/AIToolHandler.rs:365`
hook 拦截产生的失败结果 `error` 为 hook 给出的原因。`core/crates/tool/services/src/tools/AIToolHandler.rs:382`
`ToolInvocationLifecycle` 的 `Drop` 保证执行结束时恰好调用一次 `notifyToolExecutionFinished` 发布完成事件。`core/crates/tool/services/src/tools/AIToolHandler.rs:108`

### 执行器契约

`ToolExecutor` 要求实现 `validateParameters`、`accessSpec` 与 `invokeAndStream` 三个方法。`core/crates/tool/services/src/ToolExecutionManager.rs:601`
`AsyncToolExecutor` 的 `invokeAndStreamAsync` 接收 `ToolInvocationContext`。`core/crates/tool/services/src/ToolExecutionManager.rs:613` `core/crates/tool/services/src/ToolExecutionManager.rs:619`
`SharedToolExecutor` 的 `prepare` 一次解码校验，`checkAccess` 为真时才声明 `access`。`core/crates/tool/services/src/ToolExecutionManager.rs:634`
`RegisteredToolExecutor` 分 `Alias`、`Synchronous`、`Asynchronous`、`Shared` 四种执行契约。`core/crates/tool/services/src/ToolExecutionManager.rs:641`
`Alias` 契约必须在取执行器前解析，直接 `prepare` 会报错。`core/crates/tool/services/src/ToolExecutionManager.rs:663`
同步与异步执行器在 `prepare` 时先校验参数，校验失败返回错误信息。`core/crates/tool/services/src/ToolExecutionManager.rs:667`
`prepare` 只在 `checkAccess` 为真时调用 `accessSpec` 取访问声明。`core/crates/tool/services/src/ToolExecutionManager.rs:669`
`ToolEffect` 只有 `READ` 与 `WRITE` 两档。`core/crates/tool/services/src/ToolExecutionManager.rs:689`
`ToolBoundary` 分 `None`、`FilePath` 与 `FilePair` 三种，文件边界各带读写效果。`core/crates/tool/services/src/ToolExecutionManager.rs:695`
`ToolAccessSpec` 由 `effect` 与 `boundary` 组成。`core/crates/tool/services/src/ToolExecutionManager.rs:707`

### 注册

`registerAllTools` 先注册公开工具，再注册内部工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:59`
`registerDefaultTools` 经 OnceLock 的 `get_or_init` 保证内置工具只注册一次。`core/crates/tool/services/src/tools/AIToolHandler.rs:683`
`registerDefaultTools` 首次调用时经 OnceLock 的 `get_or_init` 执行 `registerAllTools` 注册全部工具。`core/crates/tool/services/src/tools/AIToolHandler.rs:686`
`registerBuiltinTool` 重复注册同名内置工具时断言失败。`core/crates/tool/services/src/tools/AIToolHandler.rs:542` `core/crates/tool/services/src/tools/AIToolHandler.rs:551`
`registerToolWithVisibility` 拒绝以内置工具名注册，要求内置工具走 `registerBuiltinTool`。`core/crates/tool/services/src/tools/AIToolHandler.rs:567` `core/crates/tool/services/src/tools/AIToolHandler.rs:574`
工具可见性分 `PUBLIC` 与 `INTERNAL` 两档。`core/crates/tool/services/src/tools/AIToolHandler.rs:55`
`getPublicToolNames` 只返回可见性为 `PUBLIC` 的工具名。`core/crates/tool/services/src/tools/AIToolHandler.rs:511`
`getInternalToolNames` 只返回可见性为 `INTERNAL` 的工具名。`core/crates/tool/services/src/tools/AIToolHandler.rs:523`
`getAllToolNames` 返回全部已注册工具名，不论可见性。`core/crates/tool/services/src/tools/AIToolHandler.rs:418`
`BuiltinToolName::PackageProxy` 以 `Alias` 契约注册为内部工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:868`
包工具按 `包名:工具名` 的格式注册。`core/crates/tool/services/src/tools/AIToolHandler.rs:752`
A2A 包的工具用 `A2AToolExecutor` 执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:754`
MCP 包的工具用 `MCPToolExecutor` 执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:758`
其余包工具用 `PackageToolExecutor` 执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:766`
`registerPackageActivationTool` 注册 `BuiltinToolName::UsePackage` 工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:68`
`BuiltinToolName::UsePackage` 执行时先准备 MCP 包。`core/crates/tool/services/src/tools/ToolRegistration.rs:72` `core/crates/tool/services/src/tools/ToolRegistration.rs:85`
use_package 激活包成功后调用 `registerPackageTools` 注册该包的工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:101`
`sleep` 工具无 `duration_ms` 参数时默认等待 1000 毫秒。`core/crates/tool/services/src/tools/ToolRegistration.rs:112`
文件工具以异步契约注册为 `PUBLIC` 工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:1467`
跨节点文件传输端点注册为内部异步工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:1441`
`unregisterTool` 删除工具注册与其可见性记录。`core/crates/tool/services/src/tools/AIToolHandler.rs:235`
`unregisterMcpServerTools` 按 `服务器名:` 前缀批量删除该 MCP 服务器的工具。`core/crates/tool/services/src/tools/AIToolHandler.rs:243` `core/crates/tool/services/src/tools/AIToolHandler.rs:249`

### 权限

`AiPermissionMode` 分 `ReadOnly`、`WorkspaceWrite` 与 `Full` 三档。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:16`
未保存过权限模式时，getAiPermissionMode 默认返回 `WorkspaceWrite`。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:23`
权限模式以 `ai_permission_mode` 为键持久化。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:112`
`ReadOnly` 只允许 `READ` 效果，`WorkspaceWrite` 与 `Full` 允许全部效果。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:43`
沙箱逃逸审批先查会话批准集：同一工具在本会话已批准则直接放行。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:215`
未安装交互审批回调时，审批请求返回失败结果 Tool approval failed: Tool approval requester is not installed.，而不是默认拒绝。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:231`
`ALLOW_SESSION` 把工具名记入会话批准集，本会话内后续调用不再询问。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:254`
`checkSandboxEscapeApprovalAsync` 是沙箱逃逸审批的异步入口。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:193`
`Full` 模式下工作区边界检查直接通过。`core/crates/tool/services/src/tools/AIToolHandler.rs:878`
`READ` 效果的文件路径检查直接通过，不要求工作区。`core/crates/tool/services/src/tools/AIToolHandler.rs:903`
`node:` 限定路径在目标设备上按其自身能力模式执行，不受本地工作区边界限制。`core/crates/tool/services/src/tools/AIToolHandler.rs:923`
写文件路径不在当前工作区目录内时，返回 `RequiresApproval` 而不是直接拒绝；工作区路径本身限定为另一节点、且写路径为相对路径时，直接通过本地边界检查。`core/crates/tool/services/src/tools/AIToolHandler.rs:980`
`WorkspaceWrite` 模式下，非文件边界的 `WRITE` 操作仍需一次审批。`core/crates/tool/services/src/tools/AIToolHandler.rs:838`
权限模式不允许该效果时，执行前发起沙箱逃逸审批。`core/crates/tool/services/src/tools/AIToolHandler.rs:803`
工作区边界要求审批时，执行前发起沙箱逃逸审批。`core/crates/tool/services/src/tools/AIToolHandler.rs:808`
用户拒绝审批时返回 `User denied the tool execution.` 错误。`core/crates/tool/services/src/tools/AIToolHandler.rs:822`
`executeAccessPreflightAsync` 读取当前权限模式失败时，返回失败结果而不是抛错。`core/crates/tool/services/src/tools/AIToolHandler.rs:776`

### 包调用上下文

`bindCallerContext` 先删除传入的同名 __operit_package_* 参数，再按回合上下文写入给定值。`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3736`
包调用注入不再覆盖 PACKAGE_CALLER_NAME_PARAM、PACKAGE_CHAT_ID_PARAM 与 PACKAGE_CALLER_PARTICIPANT_ID_PARAM 三个参数；调用方名字、聊天与参与者改为由 `ToolRuntimeContext` 的 `callerName`、`callerChatId`、`callerParticipantId` 字段承载。`core/crates/tool/services/src/ToolExecutionManager.rs:73`
PACKAGE_CALLER_OWNER_PARAM 不再由批处理注入；调用方所有者仍由 `ToolRuntimeContext` 的 `extensionOwner` 承载，并经 `toolpkg_caller_context` 提供给 JS 执行侧。`core/crates/tool/services/src/ToolExecutionManager.rs:83` `core/crates/tool/services/src/ToolExecutionManager.rs:93` `core/crates/tool/services/src/tools/AIToolHandler.rs:1335`
包调用上下文绑定不再按包名判定是否为包工具；JS 执行时直接取回合上下文绑定 __operit_package_* 参数。`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3736`

### 展示名与目录

`resolveDisplayToolName` 对代理工具显示目标工具名。`core/crates/tool/services/src/ToolExecutionManager.rs:532`
工具目录中的内置工具 `source` 为 `builtin`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1421`
工具目录中的包工具 `source` 为 `package`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1461`
`execute_tool_call` 经 `executeToolInvocation` 以 `ToolExecutionPolicy::Direct` 执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:1470` `core/crates/tool/services/src/tools/AIToolHandler.rs:1489`
`reset` 清空注册表与可见性，并把 `defaultToolsRegistration` 重置为新的 OnceLock。`core/crates/tool/services/src/tools/AIToolHandler.rs:1189`

## 关键符号

`ToolRuntimeContext` — 执行上下文结构。`core/crates/tool/services/src/ToolExecutionManager.rs:70`
`AITool` — 模型请求的解析形态。`core/crates/tool/services/src/ToolExecutionManager.rs:126`
`ToolCall` — 结构化参数形态。`core/crates/tool/services/src/ToolExecutionManager.rs:133`
`ToolInvocation` — 单次工具调用：请求、原始文本与响应位置。`core/crates/tool/services/src/ToolExecutionManager.rs:272`
`ToolExecutionBatch` — 批处理结果汇总。`core/crates/tool/services/src/ToolExecutionManager.rs:285`
`SystemPromptOptions` — 提示词选项：`enable_tools` 与 `tool_visibility` 决定包系统段是否写入提示词。`core/crates/provider/services/src/chat/config/SystemPromptConfig.rs:223`
`ToolExecutionPolicy` — 执行策略枚举：`Ai` 与 `Direct`。`core/crates/tool/services/src/ToolExecutionManager.rs:308`
`ToolExecutor` — 同步执行器契约。`core/crates/tool/services/src/ToolExecutionManager.rs:601`
`AsyncToolExecutor` — 异步执行器契约。`core/crates/tool/services/src/ToolExecutionManager.rs:613`
`SharedToolExecutor` — 共享执行器契约。`core/crates/tool/services/src/ToolExecutionManager.rs:634`
`RegisteredToolExecutor` — 注册的执行器契约枚举。`core/crates/tool/services/src/ToolExecutionManager.rs:641`
`ToolEffect` — 效果枚举：`READ` 与 `WRITE`。`core/crates/tool/services/src/ToolExecutionManager.rs:689`
`ToolBoundary` — 边界枚举。`core/crates/tool/services/src/ToolExecutionManager.rs:695`
`ToolAccessSpec` — 访问声明结构。`core/crates/tool/services/src/ToolExecutionManager.rs:707`
`AIToolHandler` — 注册表与执行管线。`core/crates/tool/services/src/tools/AIToolHandler.rs:88`
`AIToolHandlerState` — 注册表状态结构。`core/crates/tool/services/src/tools/AIToolHandler.rs:115`
`ToolRegistrationVisibility` — 可见性枚举：`PUBLIC` 与 `INTERNAL`。`core/crates/tool/services/src/tools/AIToolHandler.rs:55`
`ToolPermissionSystem` — 权限系统。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:74`
`AiPermissionMode` — 权限模式枚举。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:16`
`PermissionRequestResult` — 审批结果枚举。`core/crates/tool/services/src/tools/ToolPermissionSystem.rs:54`
`extractToolInvocations` — 解析入口。`core/crates/tool/services/src/ToolExecutionManager.rs:340`
`executeInvocations` — 批处理入口。`core/crates/tool/services/src/ToolExecutionManager.rs:385`
`executeToolInvocation` — 单次执行入口。`core/crates/tool/services/src/tools/AIToolHandler.rs:988`
`executeTool` — `Direct` 策略执行入口。`core/crates/tool/services/src/tools/AIToolHandler.rs:1181`
`registerAllTools` — 注册全部工具。`core/crates/tool/services/src/tools/ToolRegistration.rs:59`
`registerDefaultTools` — 注册内置工具。`core/crates/tool/services/src/tools/AIToolHandler.rs:683`
`get_tool_catalog` — 工具目录入口。`core/crates/tool/services/src/tools/AIToolHandler.rs:1390`
`execute_tool_call` — JS 工具调用入口。`core/crates/tool/services/src/tools/AIToolHandler.rs:1470`
`reset` — 清空注册表。`core/crates/tool/services/src/tools/AIToolHandler.rs:1189`

## 调用链

1. 模型响应经 `extractToolInvocations` 解析为 `ToolInvocation` 列表。`core/crates/tool/services/src/ToolExecutionManager.rs:340`
2. `executeInvocations` 校验 `ToolRuntimeContext`。`core/crates/tool/services/src/ToolExecutionManager.rs:385` `core/crates/tool/services/src/ToolExecutionManager.rs:405`
3. `executeInvocations` 调用 `registerDefaultTools` 注册内置工具。`core/crates/tool/services/src/ToolExecutionManager.rs:385` `core/crates/tool/services/src/ToolExecutionManager.rs:428`
4. 包调用上下文不再逐个注入调用参数；调用方名字存入 `ToolRuntimeContext` 的 `callerName`。`core/crates/tool/services/src/ToolExecutionManager.rs:396`
5. 调用按顺序逐个执行。`core/crates/tool/services/src/ToolExecutionManager.rs:451`
6. 每个调用经 `executeToolInvocation` 以 `ToolExecutionPolicy::Ai` 执行。`core/crates/tool/services/src/ToolExecutionManager.rs:441`
7. `executeToolInvocation` 用 `ToolInvocationContext::capture` 捕获调用方上下文。`core/crates/tool/services/src/tools/AIToolHandler.rs:993`
8. `resolveTarget` 解析失败时返回失败结果，不抛错中断批处理。`core/crates/tool/services/src/tools/AIToolHandler.rs:1062`
9. 曝光检查以原始请求判定。`core/crates/tool/services/src/tools/AIToolHandler.rs:1144`
10. 拦截检查在代理目标解析之后、激活之前执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:1103`
11. 工具未注册时先尝试激活，仍不存在返回 `Tool not found` 失败结果。`core/crates/tool/services/src/tools/AIToolHandler.rs:1114`
12. `getToolExecutorOrActivate` 对包名:工具名先准备 MCP 包。`core/crates/tool/services/src/tools/AIToolHandler.rs:710`
13. `getToolExecutor` 取已注册执行器的共享句柄。`core/crates/tool/services/src/tools/AIToolHandler.rs:700`
14. 权限预检：`prepared.access` 为 `Some` 时调用 `executeAccessPreflightAsync`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1124`
15. 执行器真正调用在 `prepared.invoke`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1130`
16. 内置工具执行器返回的结果必须与请求同名，失败结果必须带 `error`。`core/crates/tool/services/src/tools/AIToolHandler.rs:1135`
17. `ToolExecutionBatch` 的 `new` 生成回填消息与展示消息。`core/crates/tool/services/src/ToolExecutionManager.rs:294`
18. 多个原始结果以换行拼接成一个合并字符串。`core/crates/tool/services/src/ToolExecutionManager.rs:512`
19. 只有显示名为 `switch_core`、结果工具名为 `switch_core` 且成功时，才生成 `RouteChangeIntent`。`core/crates/tool/services/src/ToolExecutionManager.rs:524`
20. `execute_tool_call` 经 `executeToolInvocation` 以 `ToolExecutionPolicy::Direct` 执行。`core/crates/tool/services/src/tools/AIToolHandler.rs:1470` `core/crates/tool/services/src/tools/AIToolHandler.rs:1489`
21. `Direct` 策略的调用不经过 AI 生命周期 hook 与权限预检。`core/crates/tool/services/src/ToolExecutionManager.rs:311`

## 来源

- `core/crates/tool/README.md`（13 行，100% 已读）
- `core/crates/tool/services/src/lib.rs`（13 行，100% 已读）
- `core/crates/tool/services/src/ToolExecutionManager.rs`（930 行，100% 已读）
- `core/crates/tool/services/src/tools/AIToolHandler.rs`（4320 行，100% 已读）
- `core/crates/tool/services/src/tools/ToolRegistration.rs`（1822 行，100% 已读）
- `core/crates/tool/services/src/tools/ToolPermissionSystem.rs`（259 行，100% 已读）
- `core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs`（3816 行，`bindCallerContext` 相关段落已读）
