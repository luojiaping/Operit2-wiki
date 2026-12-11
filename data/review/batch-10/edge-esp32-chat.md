---
title: ESP32 聊天实现
module: edge
platforms: [esp32]
sources: 1
date: 2026-11-11
---

## 概述

- 本页讲设备聊天：独立直连聊天已移除，只剩远端 Core 聊天。`edge/boards/esp32/src/edge_chat.rs:1`
- 设备只做有界文本显示与转发，模型执行留在 Core。`edge/boards/esp32/src/edge_chat.rs:706`
- 聊天经已认证的 Core 会话进行，不再直连模型服务。`edge/boards/esp32/src/edge_chat.rs:1`
- 设备聊天 UI 的总览见 [[edge-overview|Edge 总览与产品形态]]。`edge/boards/esp32/src/edge_chat.rs:1`

## AI 速览

- 远端 Core 聊天 UI：订阅 Core 的消息窗口与状态流。`edge/boards/esp32/src/edge_chat.rs:607`
- `ChatSession` — 远端聊天的会话状态：显示行、流文本与错误。`edge/boards/esp32/src/edge_chat.rs:114`
- `ChatSnapshot` — 给 UI 的快照：连接、chatId、发送与生成标志、消息与错误。`edge/boards/esp32/src/edge_chat.rs:104`
- `SpaceChatRoute` — 同一 Space 的聊天路由，只保留选中的 chatId。`edge/boards/esp32/src/edge_chat.rs:170`
- `StreamText` — 流式回复文本。`edge/boards/esp32/src/edge_chat.rs:262`
- 主入口：用 `install` 安装会话。`edge/boards/esp32/src/edge_chat.rs:546`
- 主入口：用 `send` 发送消息。`edge/boards/esp32/src/edge_chat.rs:963`
- 主入口：用 `newChat` 在 Core 创建新对话。`edge/boards/esp32/src/edge_chat.rs:779`
- 数据流向：订阅 `chatMessagesWindowFlow` 接收消息窗口。`edge/boards/esp32/src/edge_chat.rs:236`
- 数据流向：订阅 `chatStateFlow` 接收远端聊天状态。`edge/boards/esp32/src/edge_chat.rs:663`

## 核心机制

### 独立直连已移除

- 旧独立直连的 endpoint、model、apiKey、systemPrompt 配置已移除，会话由 `install` 以 Core client、services 与 chatId 安装。`edge/boards/esp32/src/edge_chat.rs:546`
- 旧本地上下文与单条文本上限已移除，现显示窗口上限 `MAX_CHAT_MESSAGES` 是 12 行。`edge/boards/esp32/src/edge_chat.rs:462`
- 现显示文本预算 `MAX_CHAT_STRING_BYTES` 是 640 字节。`edge/boards/esp32/src/edge_chat.rs:464`
- 旧 SSE 按行解析已移除，消息窗口增量以 `intoIncrementalDelta` 合并。`edge/boards/esp32/src/edge_chat.rs:623`
- 旧流结束标记已移除，`Completed` 事件结束消息窗口循环。`edge/boards/esp32/src/edge_chat.rs:621`
- `send` 拒绝空消息。`edge/boards/esp32/src/edge_chat.rs:964`
- `send` 拒绝超过 16384 字节的消息。`edge/boards/esp32/src/edge_chat.rs:967`
- `beginSend` 在上一条仍在发送时拒绝新操作。`edge/boards/esp32/src/edge_chat.rs:148` `edge/boards/esp32/src/edge_chat.rs:161`
- 无当前会话时 `beginSend` 返回设备尚未连接。`edge/boards/esp32/src/edge_chat.rs:148`
- 发送结果由 `finishSend` 写回本会话并清除发送标志。`edge/boards/esp32/src/edge_chat.rs:134`
- `taskStatus` 在生成中时返回生成中。`edge/boards/esp32/src/edge_chat.rs:816` `edge/boards/esp32/src/edge_chat.rs:836`
- `taskStatus` 在有错误时返回错误。`edge/boards/esp32/src/edge_chat.rs:816`
- 无会话时 `snapshot` 报错等待同一 Space 的 Core 建立聊天连接。`edge/boards/esp32/src/edge_chat.rs:758` `edge/boards/esp32/src/edge_chat.rs:775`

### 远端 Core 模式

- `SpaceChatRoute` 在同一 Space 内只保留选中的 chatId，不保存会话记录副本。`edge/boards/esp32/src/edge_chat.rs:170`
- Space 变化时生成新的 chatId。`edge/boards/esp32/src/edge_chat.rs:194`
- 在会话结束且距上次尝试至少 3 秒时重试安装。`edge/boards/esp32/src/edge_chat.rs:199`
- `install` 在 chatId 为空时把会话标记为需要创建。`edge/boards/esp32/src/edge_chat.rs:551`
- `install` 为空 chatId 生成新的 UUID。`edge/boards/esp32/src/edge_chat.rs:552`
- 新会话通过 `ensureRoutedChat` 在 Core 显式创建。`edge/boards/esp32/src/edge_chat.rs:588`
- 通过 `edge-ui-messages` 订阅 `chatMessagesWindowFlow`。`edge/boards/esp32/src/edge_chat.rs:234`
- `windowArgs` 把显示页的 textBytes 与 textLines 预算发给 Core。`edge/boards/esp32/src/edge_chat.rs:252`
- 历史翻页已移除，`windowArgs` 的 beforeTimestamp 与 beforeTextOffset 固定为 Null。`edge/boards/esp32/src/edge_chat.rs:252`
- 消息窗口超过 `MAX_CHAT_MESSAGES` 行时返回行数超限错误。`edge/boards/esp32/src/edge_chat.rs:630`
- 640 字节与 15 行的预算对应约三个 320x240 聊天视口。`edge/boards/esp32/src/edge_chat.rs:464`
- `chatStateFlow` 订阅提供远端聊天状态。`edge/boards/esp32/src/edge_chat.rs:663`
- `executionStatus` 从 isLoading 读出是否正在生成。`edge/boards/esp32/src/edge_chat.rs:709`
- `executionStatus` 从 inputProcessingState 的 Error message 读出执行错误。`edge/boards/esp32/src/edge_chat.rs:710`
- 远端模式下只保留执行摘要，模型执行留在 Core。`edge/boards/esp32/src/edge_chat.rs:706`
- `ChatSession` 的 messages 是显示行缓存。`edge/boards/esp32/src/edge_chat.rs:114`
- 对话目录、对话切换与历史游标已移除，只保留选中的 chatId。`edge/boards/esp32/src/edge_chat.rs:170`
- 插件列表与插件状态调用已移除，远端状态只经 `chatStateFlow` 订阅。`edge/boards/esp32/src/edge_chat.rs:663`
- `sendImage` 仅在非 espidf 目标（编辑器模拟器）上提供，ESP32 固件无此函数；它只接受不超过 512 KiB 的 PNG 或 JPEG 图片。`edge/boards/esp32/src/edge_chat.rs:923`
- 仅在非 espidf 目标（编辑器模拟器）上提供时，`sendImage` 先调用 `registerChatImage` 向 Core 注册图片。`edge/boards/esp32/src/edge_chat.rs:923` `edge/boards/esp32/src/edge_chat.rs:943`
- `send` 只经 `beginSend` 取当前 Core 会话，不再转交独立聊天。`edge/boards/esp32/src/edge_chat.rs:963`
- 以 promptFunctionType CHAT 调用远端。`edge/boards/esp32/src/edge_chat.rs:985`
- persistTurn 固定为 true。`edge/boards/esp32/src/edge_chat.rs:989`
- 超过 2048 字节的消息用 `sendUserMessageStream` 分块上传。`edge/boards/esp32/src/edge_chat.rs:995`
- 2048 字节以内的消息用 `sendUserMessage` 一次调用发送。`edge/boards/esp32/src/edge_chat.rs:1015`
- Chunk 事件把增量文本追加到显示尾部并受 `MAX_CHAT_STRING_BYTES` 限制。`edge/boards/esp32/src/edge_chat.rs:277`
- Replace 事件先清空再追加。`edge/boards/esp32/src/edge_chat.rs:278`
- 只保留最后 `MAX_CHAT_LINES` 行。`edge/boards/esp32/src/edge_chat.rs:281`
- `projectMessages` 只取最近 `MAX_CHAT_MESSAGES` 条消息。`edge/boards/esp32/src/edge_chat.rs:864`
- 消息投影的 text 字段经 `boundedText` 截断。`edge/boards/esp32/src/edge_chat.rs:874`
- 消息投影保留 sender 与 streamId 字段。`edge/boards/esp32/src/edge_chat.rs:886`
- `renderMessages` 让快照与直播流共用一个总显示预算。`edge/boards/esp32/src/edge_chat.rs:892`
- 编码列表缓存已移除，消息窗口以 `CoreValue` 保存并合并增量。`edge/boards/esp32/src/edge_chat.rs:623`
- `boundCoreValue` 把超过显示预算的字符串截断。`edge/boards/esp32/src/edge_chat.rs:511`
- Core 二进制字段的保留上限是 `MAX_CORE_BYTES`（1024 字节），值嵌套深度上限是 `MAX_CORE_VALUE_DEPTH`（16 层）。`edge/boards/esp32/src/edge_chat.rs:466`
- 消息流扫描上限是 `MAX_STREAM_DESCRIPTORS`（8 个）、`MAX_STREAM_SCAN_DEPTH`（8 层）、`MAX_STREAM_SCAN_ITEMS`（每层 32 项）。`edge/boards/esp32/src/edge_chat.rs:288`
- `openUiSubscription` 用互斥锁串行化 watch 打开。`edge/boards/esp32/src/edge_chat.rs:58`
- 取消进行中的 watch 打开会污染共享通道，因此让它完成后再释放返回的流。`edge/boards/esp32/src/edge_chat.rs:33`
- `recordSubscriptionEnd` 只在未取消时把订阅标记为已关闭。`edge/boards/esp32/src/edge_chat.rs:721`
- `isConnected` 在当前会话存在、订阅未关闭且 Space 连接存在时返回 true。`edge/boards/esp32/src/edge_chat.rs:727`
- `clear` 丢弃本地聊天路由与显示状态，配对凭据由 Edge 配对方另外清除。`edge/boards/esp32/src/edge_chat.rs:740`
- `taskStatus` 为 320x240 任务栏提供紧凑状态标签。`edge/boards/esp32/src/edge_chat.rs:816`
- `snapshot` 从当前会话组装连接、chatId、初始化、发送与生成标志、消息与错误。`edge/boards/esp32/src/edge_chat.rs:758`

### 迟到结果隔离

- `installSession` 先调用 `clear` 退役旧会话。`edge/boards/esp32/src/edge_chat.rs:560`
- 远端对话创建结果只有当前会话仍是活动会话时才生效。`edge/boards/esp32/src/edge_chat.rs:590`
- 创建新对话的回复只有当前会话仍是活动会话时才安装。`edge/boards/esp32/src/edge_chat.rs:796`
- Space 连接消失时路由清除会话并置为未安装。`edge/boards/esp32/src/edge_chat.rs:187`
- 迟到结果以 `currentSession` 的 Arc 指针相等判定是否仍属当前会话。`edge/boards/esp32/src/edge_chat.rs:209`
- 会话测试覆盖 provision、重连与恢复且不保留本地业务状态。`edge/boards/esp32/src/edge_chat_session_tests.rs:242`

## 关键符号

- `ChatSession` — 远端聊天的会话状态。`edge/boards/esp32/src/edge_chat.rs:114`
- `ChatSnapshot` — 给 UI 的聊天快照。`edge/boards/esp32/src/edge_chat.rs:104`
- `ChatMessage` — 显示行：sender、text 与内部 streamId。`edge/boards/esp32/src/edge_chat.rs:96`
- `SpaceChatRoute` — 同一 Space 的聊天路由。`edge/boards/esp32/src/edge_chat.rs:170`
- `StreamText` — 流式回复文本。`edge/boards/esp32/src/edge_chat.rs:262`
- `install` — 安装远端聊天会话。`edge/boards/esp32/src/edge_chat.rs:546`
- `installSession` — 创建会话并在需要时显式创建远端对话。`edge/boards/esp32/src/edge_chat.rs:556`
- `startSubscriptions` — 打开消息窗口与状态订阅。`edge/boards/esp32/src/edge_chat.rs:607`
- `watchChatMessages` — 订阅消息窗口流。`edge/boards/esp32/src/edge_chat.rs:229`
- `windowArgs` — 显示页预算参数。`edge/boards/esp32/src/edge_chat.rs:252`
- `executionStatus` — 从远端状态读生成标志与执行错误。`edge/boards/esp32/src/edge_chat.rs:707`
- `openUiSubscription` — 串行化打开 watch 订阅。`edge/boards/esp32/src/edge_chat.rs:58`
- `snapshot` — 远端聊天快照。`edge/boards/esp32/src/edge_chat.rs:758`
- `newChat` — 在 Core 创建新对话。`edge/boards/esp32/src/edge_chat.rs:779`
- `send` — 远端发送：用户消息到 Core。`edge/boards/esp32/src/edge_chat.rs:963`
- `sendMessageToCore` — 构造远端发送调用。`edge/boards/esp32/src/edge_chat.rs:977`
- `sendImage` — 仅在非 espidf 目标（编辑器模拟器）上提供，注册并发送图片；ESP32 固件无此函数。`edge/boards/esp32/src/edge_chat.rs:923`
- `beginSend` — 发送准入：连接、就绪与发送中检查。`edge/boards/esp32/src/edge_chat.rs:148`
- `takeSendResult` — 取走远端发送结果。`edge/boards/esp32/src/edge_chat.rs:1207`
- `clear` — 丢弃本地聊天路由与显示状态。`edge/boards/esp32/src/edge_chat.rs:740`
- `taskStatus` — 320x240 任务栏状态标签。`edge/boards/esp32/src/edge_chat.rs:816`
- `boundCoreValue` — 远端值的有界截断。`edge/boards/esp32/src/edge_chat.rs:511`
- `projectMessages` — 消息投影。`edge/boards/esp32/src/edge_chat.rs:864`
- `renderMessages` — 快照与直播流合并渲染。`edge/boards/esp32/src/edge_chat.rs:892`
- `currentSession` — 判定会话是否仍是当前会话。`edge/boards/esp32/src/edge_chat.rs:209`
- `revision` — 显示重绘用的单调版本号。`edge/boards/esp32/src/edge_chat.rs:734`

## 调用链

1. 远端聊天安装：路由 poll 按连接状态安装或重装会话。`edge/boards/esp32/src/edge_chat.rs:179`
2. 空 chatId 时先以 `ensureRoutedChat` 在 Core 显式创建对话。`edge/boards/esp32/src/edge_chat.rs:588`
3. 安装后打开消息窗口与状态订阅。`edge/boards/esp32/src/edge_chat.rs:607`
4. 远端聊天发送：用户文本经 `send` 发往远端。`edge/boards/esp32/src/edge_chat.rs:963`
5. 超过 2048 字节的消息用 `sendUserMessageStream` 分块上传。`edge/boards/esp32/src/edge_chat.rs:995`
6. 2048 字节以内的消息用 `sendUserMessage` 一次调用发送。`edge/boards/esp32/src/edge_chat.rs:1015`
7. 发送结果经 `takeSendResult` 取走确认。`edge/boards/esp32/src/edge_chat.rs:1207`
8. 迟到结果隔离：安装新会话时 `installSession` 先调用 `clear` 退役旧会话。`edge/boards/esp32/src/edge_chat.rs:560`

## 来源

- seed 文件：`edge/boards/esp32/src/edge_chat.rs`（1215 行）；旧独立直连模块已删除，不再是 seed。
- 本页事实见同名 `.facts.json`，每条事实带文件行号引用。
- 本页没有全仓零命中类断言；“独立直连已移除”以新基线文件清单与本页锚点为准。
- 本页全部数字来自 seed 文件内的常量与代码逻辑；测试用例中的断言已标注为测试用例确认。
