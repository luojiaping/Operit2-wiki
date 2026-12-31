---
title: 插件——JS 桥
module: core
platforms: [all]
sources: 8
date: 2026-11-11
---

## 概述

javascript-bridge crate 只公开 `pub mod javascript` 一个模块（`core/crates/plugin/javascript-bridge/src/lib.rs:3`）。
该 crate 以 `extern crate self as operit_js_bridge` 把自身命名为 `operit_js_bridge`（`core/crates/plugin/javascript-bridge/src/lib.rs:1`）。
`JsEngine` 是 JS 执行引擎，实现 SDK 的 `JsExecutionEngine` trait（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3030`）。
`HostJsExecutionProvider` 实现 SDK 的 `JsExecutionProvider` trait，是引擎的提供方（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:99`）。
JS 通过 `__operitNative`* 宿主绑定调用宿主操作，33 个同步绑定以 `executeHostOperation` 为统一分发函数注册到 Host 运行时（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2198`）。
4 个异步宿主绑定以 `executeHostOperation` 的结果结算 Promise（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2542`）。
引擎与 SDK 的衔接点是 `JsExecutionHost`：host 与 context 同时存在时先调 `context.validate()` 再调 `host.for_toolpkg_execution_context(context)`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:414`）。
`JsExecutionHost` 与 `JsExecutionProvider` 两个 trait 的定义见 [[core-plugin-sdk|插件——Plugin SDK]]。
ToolPkg 的包模型与执行入口见 [[core-plugin-sdk|插件——Plugin SDK]]。

## AI 速览

- `JsEngine` — JS 执行引擎，SDK `JsExecutionEngine` trait 的实现（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3030`）
- `JsEngineWorker` — 持有引擎 owner、可选包名与可选执行宿主的工作体（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:74`）
- `JsEngineOwner` — 持有生命周期中断、宿主任务、运行时宿主、状态句柄、存活标志与预备源码（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:80`）
- `JsEngineState` — 引擎状态，持有运行时、执行宿主与包上下文（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:390`）
- `PreparedJsEngine` — 未绑定引擎，bind 一次绑定包环境（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:945`）
- `JsPackageBinding` — 一次性包绑定，重复绑定返回错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:979`）
- `HostJsExecutionProvider` — SDK `JsExecutionProvider` trait 的实现，持有预备引擎池（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:16`）
- `HostJsExecutionEngineFactory` — 执行引擎工厂，持有执行宿主与预备引擎池（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:55`）
- `JsCallContext` — 一次调用的上下文：中断令牌、执行宿主、工具目录快照、运行时类型、中间结果回调、执行监听器、环境变量覆盖、环境归属、文本资源来源与 IPC 计时（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:241`）
- `JsAsyncCallback` — 异步回调枚举，有 `ObservedToolResult`、`ProfiledToolResult`、`HttpIntermediate` 与 Promise 四种回调（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:103`）（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:112`）
- `JsTextResourceSource` — 文本资源来源枚举，有 `Snapshot`、`PreparedSnapshot`、`Package`、`ExecutionHost` 四种来源（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:226`）
- `JsExecutionListener` — 执行监听器 trait，定义 `on_intermediate_result` 与 `on_failed` 两个回调方法（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:50`）
- `JsAsyncCompiler` — 异步编译器，把 async 函数降级为生成器（`core/crates/plugin/javascript-bridge/src/javascript/mod.rs:6`）
- `JsIpcTiming` — IPC 计时，以 Host 调度器的单调时钟记录提交时刻（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:267`）
- `JsPendingScriptExecution` — 进行中的脚本执行，被丢弃时以会话结束完成调用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:319`）
- `executeHostOperation` — 宿主操作统一分发函数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2198`）
- `JsAsyncCompiler` — 异步编译器（`core/crates/plugin/javascript-bridge/src/javascript/mod.rs:6`）
- toolPkgCallContext — 调用身份推导：包目标、上下文键与运行时（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2825`）
- `parseToolCallValue` — 解析工具调用值：工具名、参数与设备（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:32`）
- `toolExecutionResultValue` — 生成工具执行结果信封（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:324`）
- 主入口函数：`new_toolpkg_execution_engine`（创建绑定包环境的引擎）（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1013`）
- 主入口函数：`acquire_toolpkg_execution_engine`（异步获取预备引擎）（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:126`）
- 主入口函数：`execute_toolpkg_main_registration_function`（执行 ToolPkg 主注册函数）（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1096`）
- 数据流向：JS 脚本 → `__operitNative*` 宿主绑定 → `executeHostOperation` 分发 → 执行宿主（`JsExecutionHost`）完成工具调用、包间 IPC、Core 路由或文本资源读取 → 结果结算回 JS Promise。

## 核心机制

### 引擎创建：三种构造与预备引擎池

- `JsEngine` 的 async `new` 用 `JsEngineWorker::new(Some(executionHost), None).await` 创建引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1002`）。
- async `new_toolpkg_execution_engine` 用 `JsEngineWorker::new(Some(executionHost), Some(context)).await` 创建引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1009`）。
- async `new_toolpkg_registration_engine` 用 `JsEngineWorker::new(None, None).await` 创建仅用于注册的引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1020`）。
- `PreparedJsEngine` 的 async `new` 用 `JsEngineWorker::new(None, None).await` 初始化未绑定引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:947`）。
- `bind` 先调 `context.validate()` 再调 `executionHost.for_toolpkg_execution_context(&context)`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:960`）。
- 把 `JsPackageBinding` 写入 `packageBinding`，重复绑定返回 `"ToolPkg execution context is already bound"` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:979`）。
- `HostJsExecutionProvider` 的 `new` 通过 `defaultHostRuntimeTaskSchedulerHost()` 取得 Host 运行时任务调度器（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:22`）。
- `HostJsExecutionProvider` 的 `new` 用 `PreparedEnginePool::new` 创建预备引擎池，工厂闭包每次调用 `PreparedJsEngine::new().await` 创建一个引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:25`）。
- 引擎预备失败时以 `AppLogger::e` 在 `JsEnginePool` 标签下记录 `engine_prepare_failed`（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:29`）。
- 预备任务以 `"ToolPkgEnginePrepare"` 为名经 `scheduleHostRuntimeAsyncTask` 提交到 Host 调度器（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:39`）。
- `HostJsExecutionProvider` 实现 `Default`，默认构造即调用 `new()`（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:46`）。
- 先执行 `context.validate()`，再向预备引擎池请求引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:159`）。
- 预备引擎池关闭时返回 `"Prepared engine pool closed during acquisition"`（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:161`）。
- 取到的预备引擎调用 `bind(host, context)` 后再返回（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:163`）。

### 提供方：工厂与 trait 实现

- `HostJsExecutionEngineFactory` 持有 `execution_host` 与 `prepared_engines` 两个字段（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:55`）。
- `HostJsExecutionEngineFactory` 的 `createExecutionEngine` 先克隆 `execution_host`，再在异步完成中用 `JsEngine::new(execution_host).await` 创建不带包环境的引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:63`）。
- createToolPkgExecutionEngine 先克隆 `execution_host`，再在异步完成中用 `JsEngine::new_toolpkg_execution_engine(execution_host, context).await` 创建绑定包环境的引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:80`）。
- `acquireToolPkgExecutionEngine` 走 `acquirePreparedEngine` 异步获取预备引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:87`）。
- `JsExecutionProvider` 的 `create_execution_engine` 在异步完成中用 `JsEngine::new(execution_host).await` 创建引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:101`）。
- create_toolpkg_execution_engine 在异步完成中用 `JsEngine::new_toolpkg_execution_engine(execution_host, context).await` 创建引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:119`）。
- `acquire_toolpkg_execution_engine` 用 `acquirePreparedEngine` 异步获取预备引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:126`）。
- `create_package_executor` 用 `JsToolManager::new` 以 `package_runtime` 与 `HostJsExecutionEngineFactory` 创建包执行器（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:140`）。

### 引擎状态与生命周期

- `JsEngine` 结构体只含一个 `worker: JsEngineWorker` 字段（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:69`）。
- `JsEngineWorker` 持有 `owner: Arc<JsEngineOwner>`、`package: Option<Arc<str>>` 与可选的 `executionHost`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:74`）。
- `JsEngineOwner` 持有 `lifetimeInterrupt`、`hostTasks`、`runtimeHost`、`stateHandle`、`alive` 与 `preparedSources` 六个字段（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:83`）。
- `JsEngineState` 持有 `runtime`、`executionHost` 与 `toolPkgContext`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:393`）。
- 引擎状态用 `pendingScriptExecutions` 与 `detachedCallContexts` 跟踪进行中与已分离的调用，并用 `packageBinding` 保存一次性包绑定（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:402`）。
- 只有 `toolPkgContext` 而无 host 时返回 `"ToolPkg execution context requires a real host"` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:417`）。
- 以 `"OperitJsEngine"` 为名、`HostJavaScriptRuntimeStateKind::Execution` 种类创建 Host JavaScript 运行时状态（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:432`）。
- 引擎状态创建时先注册宿主绑定，再评估 `buildRuntimeBootstrapScript()` 生成的引导脚本（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1265`）。
- `JsEngineOwner` 的 `destroy` 先触发生命周期中断，再以 `alive` 交换保证只释放一次 Host 运行时状态（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:737`）。
- `cancelScriptRequest` 先触发中断令牌与取消标志，再把取消步骤提交到 Host 调度器（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:514`）。
- `cancelJavaScriptExecutionAsync` 以 100 毫秒为限创建取消清理中断令牌（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1785`）。
- 取消执行时调用 `__operitCancelCallSession` 退役会话（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1790`）。
- 取消执行时以 `HostJavaScriptCommand::Cancel` 取消该调用的 Promise（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1795`）。
- `activateCancelledScriptCall` 只允许显式限定的取消清理恢复已退役的调用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:813`）。
- `JsPendingScriptExecution` 被丢弃时先清除原生调用会话，再以 `"JavaScript execution session ended before completion"` 完成调用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:319`）。
- 未开始的请求在租约丢弃时通过 `cancelScriptRequest` 提交取消（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:377`）。
- `ExecutionScope` 的 `enter` 把生命周期中断与请求中断装入 Host 中断控制器（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:903`）。
- `selectScriptExecution` 在每次 JS 交接时先把该次调用的完整上下文装入线程局部 `CURRENT_CALL_CONTEXT`，再切换线程局部的脚本归属与中断作用域（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:791`）。
- `scriptRequestStepTask`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:750`）在步骤执行结束后检查 `shouldInterrupt` 与 `didTimeOut`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:761`），超时时返回超时错误。

### 脚本执行：调用、超时与分离

- 每次脚本调用生成 `operit_call_` 前缀加 UUID 的 callId（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:604`）。
- 有限超时的请求以 `waitForHostRuntimeDelay` 等待剩余时间并与完成通道竞速，截止先到时返回超时错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:669`）。
- 请求截止时间由 `monotonicTimeMillis` 的当前单调时间加超时毫秒数经 `checked_add` 计算，溢出时返回 `"Script deadline exceeds the host clock range"` 无效请求错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:596`）。
- 剩余等待时间以 `deadline.saturating_sub(now)` 计算后交给 `waitForHostRuntimeDelay`，已过期时等待 0 并立即超时（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:669`）。
- 同步脚本执行转调内部 `executeScriptFunction`，超时参数为 `None`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1035`）。
- `timeoutMillis` 为 0 时直接返回 `"Before hook timed out before execution"` 超时错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1048`）。
- 异步脚本执行转调 worker 的异步执行并以 `JsIntermediateCallback::Text` 包装中间结果回调（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1072`）。
- `registerScriptSourceAsync` 对内容完全相同的脚本直接复用已注册的 sourceId（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1292`）。
- 新脚本注册为 `source_` 加已注册数量格式的 sourceId（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1294`）。
- 请求步骤按 `JsScriptRequestStep::Start` 启动会话，启动前检查 `cancelled` 标志（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1337`）。
- `startScriptFunctionForRequest` 加载模块并启动指定函数，不在等待期间持有状态借用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1364`）。
- 脚本函数通过 Host 运行时调用 `__operitExecuteScriptFunction` 启动（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1457`）。
- 脚本调用通过 Host 运行时的 `__operitExecuteScriptFunction` 执行，参数依次为 callId、参数对象、sourceId、函数名、Compose 标志与包调用上下文（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2121`）。
- `advanceDetachedJavaScriptExecution` 通过 `__operitGetDetachedCallIds` 取得已分离调用并逐个推进，异步回调经 `deliverCallbackBatch` 分批交付、每批至多 32 个（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1891`）（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1871`）。
- `deliverAsyncCallback`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2058`）改为 async 函数，通过 `HostJavaScriptCommand::Settle`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2072`）结算异步回调结果到 JS Promise。
- `resolveCurrentPackageLanguage` 通过执行宿主的 `package_language()` 解析包语言，返回空字符串时报错（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2096`）。
- `execute_script_function_on_current_thread` 是 async 函数，只在测试配置下编译，是直接在当前线程执行的测试入口（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1493`）。
- `waitForExecutionResult` 只在测试配置下编译，在等待结果期间持续交付队列中的宿主回调（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1958`）。

### 注册执行与 Compose DSL

- ToolPkg 注册执行先评估 `buildToolPkgApiRuntimeScript()` 生成的 API 运行时脚本与 `buildToolPkgRegistrationBridgeScript(true)` 生成的注册桥脚本，再执行注册函数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1600`）。
- 注册执行完成后通过 `__operitReadRegistrationCapture` 读取注册捕获结果（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1697`）。
- 注册执行结束时重新评估 `buildToolPkgRegistrationBridgeScript(false)` 生成的运行时桥，恢复运行时桥（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1708`）。
- 注册结果的 `success` 字段为假时返回其 `message` 作为错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3917`）。
- `execute_toolpkg_main_registration_function` 转调带文本资源的注册执行，文本资源参数为 `None`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1096`）。
- Compose DSL 动作的 actionId 去空白后为空时返回 `"compose action id is required"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1132`）。
- Compose DSL 渲染以 `"__operit_render_compose_dsl"` 为入口函数名执行脚本（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1164`）。
- Compose DSL 的异步执行传入 `textResources`，中间结果分发到主线程并使用 Compose DSL 文本资源（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1188`）。

### 宿主绑定：同步、异步与 Core 路由

- `registerHostBindings` 先注册 `__operitNativeCompileModuleFactory` 构造函数，参数为 module、exports、require 与 `__operit_call_runtime`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2158`）。
- 同步宿主绑定数组 `syncNames` 共 33 个名字（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2161`）。
- 33 个同步宿主绑定都以 `executeHostOperation` 为统一分发函数注册到 Host 运行时（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2198`）。
- `__operitNativePrepareJavaScript` 把源码交给 `JsAsyncCompiler::compile` 编译，返回编译后的源码字符串（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3313`）。
- `__operitNativeAsyncMethodKind` 把方法源码交给 `JsAsyncCompiler::method_kind`，返回 function 或 generator（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3318`）。
- `__operitNativeCallToolStructured` 以专属闭包分发结构化工具调用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2315`）。
- 包间 IPC 要求目标包等于绑定上下文的包名，否则拒绝跨包 IPC（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2361`）。
- 依赖调用把目标运行时固定为 `"main"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2393`）。
- JS 定时器要求延迟参数是非负整数，否则返回 `"JavaScript timer delay must be a non-negative integer"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2338`）。
- `registerCoreRoute` 把一个具名 Core 路由注册为 Host 异步 JSON 函数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2134`）。
- Core 路由 `__operitNativeCallCoreRoute` 以 `registerCoreRoute` 注册为 Host 异步 JSON 函数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2452`）。
- Core 路由共 19 个名字，均以 `registerCoreRoute` 注册为 Host 异步 JSON 函数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2452`）。
- 异步宿主绑定数组 `asyncNames` 共 4 个名字（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2529`）。
- 4 个异步宿主绑定以 `executeHostOperation` 的结果结算 Promise（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2542`）。
- `exactHostJavaScriptJsonArguments` 校验结构化宿主绑定的参数个数，不符时返回 `"{name} requires {N} arguments, received {count}"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2578`）。

### JS 编译：异步降级

- `JsAsyncCompiler` 是 javascript 模块新增的子模块（`core/crates/plugin/javascript-bridge/src/javascript/mod.rs:6`）。
- JsAsyncCompiler 的 `compile` 用 oxc 解析源码并把 async 函数与 async 生成器降级为生成器，辅助调用改写为 __operitAsyncHelpers 后生成代码（`core/crates/plugin/javascript-bridge/src/javascript/JsAsyncCompiler.rs:166`）。
- JsAsyncCompiler 的 `method_kind` 把方法源码包进类方法解析，读其中的 async 标记返回 function 或 generator（`core/crates/plugin/javascript-bridge/src/javascript/JsAsyncCompiler.rs:258`）。
- 非 async 方法或 async 生成器时返回 `Routes require an async method or async generator` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsAsyncCompiler.rs:281`）。
- 引导脚本新增 `__operitCompileJavaScript`，经 `__operitNativePrepareJavaScript` 编译源码后用 `__operitNativeCompileModuleFactory` 建模块工厂（`core/crates/plugin/javascript-bridge/src/javascript/JsLibraries.rs:460`）。
- 引导脚本整体先经 `JsAsyncCompiler::compile` 编译，再在前面拼 `JsAsyncHelpers.script.js` 的异步辅助代码（`core/crates/plugin/javascript-bridge/src/javascript/JsLibraries.rs:998`）。
- 引导脚本拼装 Compose 工厂时不再读 OperitComposeArtifact 缓存，直接调 `__operitNativePrepareComposeModule`（`core/crates/plugin/javascript-bridge/src/javascript/JsLibraries.rs:473`）。
- RuntimeContext.script.js 的 withContext 运行器不再用 eval，改走 `__operitCompileJavaScript` 编译工厂源码（`core/crates/plugin/javascript-bridge/src/javascript/RuntimeContext.script.js:88`）。
- 内联 hook 函数源码不再用 eval 直接求值，改走 `__operitCompileJavaScript` 编译后调用（`core/crates/plugin/javascript-bridge/src/javascript/JsLibraries.rs:924`）。

### 工具调用分发

- 结构化工具调用接受类型、名称、参数与归属调用 ID 四个参数，另可附第 5 个设备元数据参数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2685`）。
- 结构化工具调用在 Host 调度器的阻塞池上执行，工具执行器可做阻塞宿主调用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2762`）。
- JS 定时器经任务表 `schedule` 安排，`waitForHostRuntimeDelay` 到时后回调结算 Promise（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2342`）。
- 包间 IPC 经任务表 `schedule` 在源 Promise 作用域内以执行宿主的 `invoke_toolpkg_ipc`（原 invoke_toolpkg_ipc_async）异步执行，成功时以含 `success` 与 `value` 的 JSON 结算 Promise，失败时以 `buildToolPkgIpcFailure` 生成失败信封（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2814`）。
- Core 路由调用经任务表 `schedule` 以 `operit-core-route` 名在 Host 调度器上异步执行，Promise 作用域取消或引擎销毁时等待被取消（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2149`）。

### 调用身份与运行时推导

- 调用身份从绑定上下文或 `__operit_ui_package_name` 参数推导 `packageTarget`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2837`）。
- 调用身份从绑定上下文或 `__operit_execution_context_key` 参数推导 `contextKey`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2840`）。
- 上下文键以 `toolpkg_provider:` 开头时运行时为 `provider`，以 `toolpkg_compose:` 等开头时为 `ui`，含子包 ID 时为 `sandbox`，其余为 `main`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2860`）。
- 运行时取值只接受 `main`、`ui`、`sandbox`、`provider`，其他值返回 `ToolPkg execution runtime is invalid` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2870`）。
- IPC 请求要求 channel 非空，否则返回 `"ToolPkg.ipc channel is required"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2895`）。
- IPC 请求的目标运行时只接受 `main`、`ui`、`sandbox`、`provider` 或空（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2901`）。
- `clearThreadLocalCallState` 只清空当前脚本归属与活跃调用上下文，不在仿射任务之间保留调用能力（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2922`）。
- `installThreadLocalCallContext` 把一次调用的完整 `JsCallContext` 装入线程局部 `CURRENT_CALL_CONTEXT`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2929`）。
- `packageTextResourceSource` 在有包上下文时用包的文本资源宿主，否则用执行宿主（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2938`）。

### 宿主操作工具

- `parseToolCallValue` 在工具名去空白后为空时返回 `"Tool name cannot be empty"`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:32`）。
- 工具参数必须是 JSON 对象，否则返回 `"Tool params must be a JSON object"`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:36`）。
- `JsToolCallRequest` 的 `device` 字段初始为 `None`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:39`）。
- 二进制句柄前缀常量 `BINARY_HANDLE_PREFIX` 为 `"@binary_handle:"`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:16`）。
- 二进制数据阈值常量 `BINARY_DATA_THRESHOLD` 为 `32 * 1024` 字节（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:17`）。
- 二进制结果注册表 `BINARY_DATA_REGISTRY` 是 `Registry<Vec<u8>>`，即 `ArcSwapOption<BTreeMap<String, Arc<Vec<u8>>>>`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:49`）。
- 位图注册表 `BITMAP_REGISTRY` 是 `Registry<DynamicImage>`，即 `ArcSwapOption<BTreeMap<String, Arc<DynamicImage>>>`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:50`）。
- `readBinaryOrBase64` 遇到二进制句柄前缀时从注册表一次性取出字节，句柄无效时报错（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:77`）。
- `decompress` 只支持 `deflate` 算法，其他算法返回 `Unsupported algorithm` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:89`）。
- `crypto` 的 `binary` 算法分发给 `JsBinaryCrypto::execute`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:109`）。
- `crypto` 的 `md5` 只接受 `hash` 操作且输入必须恰好一个字符串（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:112`）。
- AES 解密只接受 `decrypt` 操作，其他操作返回 `Unknown AES operation` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:126`）。
- AES 解密要求输入长度是 16 的倍数，否则返回输入长度必须是 16 的倍数的错误（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:142`）。
- AES 解密按密钥长度 16/24/32 字节分别选用 Aes128、Aes192、Aes256（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:149`）。
- `imageProcessing` 支持 read、create、crop、cover、composite、getwidth、getheight、getbase64、release 九种操作（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:183`）。
- `read` 操作把解码后的图片存入位图注册表并返回新 UUID（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:196`）。
- `getbase64` 只支持 `image/png` 与 `image/jpeg` 两种 MIME 类型（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:267`）。
- `release` 操作从位图注册表删除指定 ID 的图片（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:290`）。
- `toolExecutionResultValue` 生成的信封含 `success` 字段，失败时含 `message` 字段（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:324`）。
- 二进制数据时信封中加入 `dataType` 字段（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:336`）。
- 超过 `BINARY_DATA_THRESHOLD` 的二进制结果生成 UUID 句柄并存入注册表，信封数据为 `BINARY_HANDLE_PREFIX` 前缀加句柄（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:352`）。
- 未超过阈值的二进制结果在信封中以 base64 编码返回（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:354`）。
- `JsToolCallResultData::Value` 直接透传数据且 `dataType` 为 `None`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:361`）。

### 文本资源、中间结果与完成

- 文本资源读取按 Snapshot、PreparedSnapshot、Package、ExecutionHost 四种来源分发（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3355`）。
- `JsIpcTiming` 的 `new` 以 Host 调度器的单调时钟记录提交时刻（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:267`）。
- `log` 只在成功且设置了 `OPERIT_PROFILE_COMPOSE_STAGES` 环境变量时才输出成功阶段耗时，失败时总输出日志（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:289`）。
- 中间结果要求有活跃的归属调用，先调监听器的 `on_intermediate_result` 再调中间结果回调（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3194`）。
- 文本中间结果投递要求调用是普通脚本调用（`JsIntermediateCallback::Text`），否则返回 "Text output requires an ordinary script call" 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3190`）。
- `textScriptCompletion` 把结构化脚本结果适配为文本结果（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3203`）。
- 普通脚本只接受字符串结果，非字符串的结构化结果返回序列化错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3215`）。
- `sendStructuredIntermediate` 只通过归属调用在 `CURRENT_ACTIVE_CALL_CONTEXTS` 中的上下文发中间结果，调用无活跃归属时返回 `"Compose response requires an active owning call"` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3220`）。
- `CancelScope` 回调用于取消指定作用域的 Promise（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:121`）。
- `requireHostObject` 要求宿主载荷是结构化对象，不接受序列化 JSON 文本（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3621`）。
- `storeExecutionResult` 要求结果归属的调用仍活跃，否则返回 `"Completion requires an active owning call"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3658`）。
- `storeExecutionError` 只接受 `success` 为假且 `message` 为字符串的错误信封，否则以协议错误与生成的错误载荷上报；合法信封先调执行监听器的 `on_failed`，再把错误存入原生调用会话（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3675`）（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3683`）。
- 插件数据目录路径必须是绝对 VFS 路径，否则返回 `"Plugin data directory must be an absolute VFS path"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3307`）。

### 环境、调用方上下文与配置

- 调用方上下文的 participantId、extensionOwner 与 chatId 写入 `__operit_package_caller_participant_id` 等参数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3712`）。
- 注册模式下环境归属取自参数 `toolPkgId`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3738`）。
- 非注册模式下优先取绑定包上下文的包名，否则取 `__operit_package_name` 参数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3768`）。
- `setHostEnvironmentValue` 要求环境变量名非空，否则返回 `"Environment variable name is required"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3796`）。
- 解析出的配置目录必须是绝对 VFS 路径，否则报错（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3839`）。
- `currentExecutionHost` 从线程局部 `CURRENT_CALL_CONTEXT` 取当前调用的上下文再取其执行宿主，不存在时报错 `"JavaScript execution host is unavailable"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3852`）。

### Java 桥（Android 宿主）

- `__operitNativeJavaGetCurrentActivity` 恒返回 `"current activity is null"` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3508`）。
- `__operitNativeJavaCallStaticSuspend`、`__operitNativeJavaGetStaticField`、`__operitNativeJavaSetStaticField` 返回 `"Java host operation is not implemented: {name}"` 错误（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:3538`）。

## 关键符号

- `JsEngine` — JS 执行引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:69`）
- `JsEngineWorker` — 持有引擎 owner、可选包名与可选执行宿主（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:74`）
- `JsEngineOwner` — 持有生命周期中断、宿主任务、运行时宿主、状态句柄、存活标志与预备源码（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:80`）
- `JsEngineState` — 引擎状态（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:390`）
- `PreparedJsEngine` — 未绑定引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:945`）
- `JsPackageBinding` — 一次性包绑定（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:979`）
- `JsCallContext` — 一次调用的上下文（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:241`）
- `JsAsyncCallback` — 异步回调枚举（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:98`）
- `JsTextResourceSource` — 文本资源来源枚举（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:226`）
- `JsExecutionListener` — 执行监听器 trait（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:50`）
- `JsIpcTiming` — IPC 计时（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:267`）
- `JsPendingScriptExecution` — 进行中的脚本执行（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:319`）
- `HostJsExecutionProvider` — SDK `JsExecutionProvider` trait 的实现（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:16`）
- `HostJsExecutionEngineFactory` — 执行引擎工厂（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:55`）
- `registerHostBindings` — 注册宿主绑定（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2158`）
- `registerCoreRoute` — 注册 Core 路由（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2134`）
- `executeHostOperation` — 宿主操作统一分发函数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2198`）
- dispatchStructuredToolCall — 结构化工具调用分发（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2685`）
- toolPkgCallContext — 调用身份推导（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2825`）
- `parseToolCallValue` — 解析工具调用值（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:32`）
- `toolExecutionResultValue` — 生成工具执行结果信封（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:324`）
- `BINARY_DATA_REGISTRY` — 二进制结果注册表（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:49`）
- `BITMAP_REGISTRY` — 位图注册表（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:50`）

## 调用链

### JS 调用宿主工具

1. JS 调用 `__operitNativeCallToolStructured`，专属闭包分发结构化工具调用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2315`）。
2. dispatchStructuredToolCall 接受类型、名称、参数与归属调用 ID 四个参数，另可附第 5 个设备元数据参数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2685`）。
3. 结构化工具调用在 Host 调度器的阻塞池上执行，工具执行器可做阻塞宿主调用（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2762`）。
4. 参数经 `parseToolCallValue` 校验，工具名去空白后为空时返回 `"Tool name cannot be empty"`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:32`）。
5. 参数必须是 JSON 对象，否则返回 `"Tool params must be a JSON object"`（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:36`）。
6. 结果经 `toolExecutionResultValue` 生成信封，信封含 `success` 字段，失败时含 `message` 字段（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:324`）。
7. 超过 `BINARY_DATA_THRESHOLD` 的二进制结果生成 UUID 句柄并存入注册表，信封数据为 `BINARY_HANDLE_PREFIX` 前缀加句柄（`core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs:352`）。
8. 异步结果通过 `deliverAsyncCallback` 结算到 JS Promise（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2058`）。

### ToolPkg 注册执行

1. 宿主经 `acquire_toolpkg_execution_engine` 用 `acquirePreparedEngine` 异步获取预备引擎（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:126`）。
2. 取到的预备引擎调用 `bind(host, context)` 后再返回（`core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs:163`）。
3. 注册执行先评估 `buildToolPkgApiRuntimeScript()` 生成的 API 运行时脚本与 `buildToolPkgRegistrationBridgeScript(true)` 生成的注册桥脚本，再执行注册函数（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1600`）。
4. 注册执行完成后通过 `__operitReadRegistrationCapture` 读取注册捕获结果（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1697`）。
5. 注册执行结束时重新评估 `buildToolPkgRegistrationBridgeScript(false)` 生成的运行时桥，恢复运行时桥（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:1708`）。

### 包间 IPC

1. 调用身份从绑定上下文或 `__operit_ui_package_name` 参数推导 `packageTarget`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2837`）。
2. IPC 请求要求 channel 非空，否则返回 `"ToolPkg.ipc channel is required"`（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2895`）。
3. 包间 IPC 要求目标包等于绑定上下文的包名，否则拒绝跨包 IPC（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2361`）。
4. 包间 IPC 经任务表 `schedule` 在源 Promise 作用域内以执行宿主的 `invoke_toolpkg_ipc`（原 invoke_toolpkg_ipc_async）异步执行，成功时以含 `success` 与 `value` 的 JSON 结算 Promise，失败时以 `buildToolPkgIpcFailure` 生成失败信封（`core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:2814`）。

## 来源

- `core/crates/plugin/javascript-bridge/src/lib.rs`（3 行）
- `core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs`（3927 行）
- `core/crates/plugin/javascript-bridge/src/javascript/JsExecutionProvider.rs`（166 行）
- `core/crates/plugin/javascript-bridge/src/javascript/JsHostOperations.rs`（487 行）
- `core/crates/plugin/javascript-bridge/src/javascript/mod.rs`（60 行）
- `core/crates/plugin/javascript-bridge/src/javascript/JsAsyncCompiler.rs`（312 行）
- `core/crates/plugin/javascript-bridge/src/javascript/JsAsyncHelpers.script.js`（34 行）
- `core/crates/plugin/javascript-bridge/src/javascript/JsLibraries.rs`（1001 行）
- `core/crates/plugin/javascript-bridge/src/javascript/RuntimeContext.script.js`（187 行）
