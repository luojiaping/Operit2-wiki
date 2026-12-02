# agent-loop-overview（batch-04）

事实总数：135，初测坏项：17，盲区 A 0 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- agent-loop-overview.facts.json#6 `expectedByteLength` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:758
- agent-loop-overview.facts.json#11 `CHAT_INPUT_SUBMIT_ACTION_BLOCK` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:344
- agent-loop-overview.facts.json#24 `CoreRouteResumeContext` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:935
- agent-loop-overview.facts.json#28 `executionLease` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:982
- agent-loop-overview.facts.json#38 `ChatModelBindingService::beginExecution` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:1822
- agent-loop-overview.facts.json#48 `ToolPkgRouteRuntime::stream` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:516
- agent-loop-overview.facts.json#54 `tool_handler` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:465
- agent-loop-overview.facts.json#57 `InputProcessor::process_user_input` not within ±5 of core/crates/runtime/application/src/core/chat/AIMessageManager.rs:236
- agent-loop-overview.facts.json#63 `register` not within ±5 of core/crates/runtime/application/src/core/chat/AIMessageManager.rs:349
- agent-loop-overview.facts.json#114 `recordProviderModelRequestDetailed` not within ±5 of core/crates/provider/services/src/chat/enhance/ConversationService.rs:646
- agent-loop-overview.md:52 `register` not within ±5 of any ref ['core/crates/runtime/application/src/core/chat/AIMessageManager.rs:349']
- agent-loop-overview.md:98 `ToolPkgRouteRuntime::stream` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:516']
- agent-loop-overview.md:103 `CoreRouteResumeContext` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:935']
- agent-loop-overview.md:107 `executionLease` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:982']
- agent-loop-overview.md:137 `recordProviderModelRequestDetailed` not within ±5 of any ref ['core/crates/provider/services/src/chat/enhance/ConversationService.rs:646']
- agent-loop-overview.md:143 `ChatModelBindingService::beginExecution` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:1822']
- agent-loop-overview.md:190 `executionLease` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:982']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
