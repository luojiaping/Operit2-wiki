# agent-compaction（batch-04）

事实总数：90，初测坏项：16，盲区 A 0 / B 0 / C 0（C 不动），纯中文无反引号 0。

## 初测坏项（机械核验 ±5 窗口未命中）
- agent-compaction.facts.json#22 `inputTokens` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:616
- agent-compaction.facts.json#22 `outputTokens` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:616
- agent-compaction.facts.json#23 `UsageStatisticsStore` not within ±5 of core/crates/runtime/application/src/services/ChatServiceCore.rs:2218
- agent-compaction.facts.json#37 `checkSummaryAfterReply` not within ±5 of core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1270
- agent-compaction.facts.json#38 `tokenUsageThreshold` not within ±5 of core/crates/provider/services/src/chat/EnhancedAIService.rs:2712
- agent-compaction.facts.json#53 `findProperSummaryPosition` not within ±5 of core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:2498
- agent-compaction.facts.json#75 `reconcileSummaryPreparedHistory` not within ±5 of core/crates/provider/services/src/chat/enhance/ConversationService.rs:960
- agent-compaction.md:76 `checkSummaryAfterReply` not within ±5 of any ref ['core/crates/runtime/application/src/services/core/ChatTurnTransport.rs:71', 'core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1270']
- agent-compaction.md:77 `tokenUsageThreshold` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:2712']
- agent-compaction.md:90 `findProperSummaryPosition` not within ±5 of any ref ['core/crates/runtime/application/src/services/core/ChatHistoryDelegate.rs:2498']
- agent-compaction.md:117 `reconcileSummaryPreparedHistory` not within ±5 of any ref ['core/crates/provider/services/src/chat/enhance/ConversationService.rs:960']
- agent-compaction.md:143 `inputTokens` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:616']
- agent-compaction.md:143 `outputTokens` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:616']
- agent-compaction.md:144 `UsageStatisticsStore` not within ±5 of any ref ['core/crates/runtime/application/src/services/ChatServiceCore.rs:2218']
- agent-compaction.md:191 `checkSummaryAfterReply` not within ±5 of any ref ['core/crates/runtime/application/src/services/core/ChatTurnTransport.rs:71', 'core/crates/runtime/application/src/services/ToolRuntimeSupportService.rs:1270']
- agent-compaction.md:193 `tokenUsageThreshold` not within ±5 of any ref ['core/crates/provider/services/src/chat/EnhancedAIService.rs:2712']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
