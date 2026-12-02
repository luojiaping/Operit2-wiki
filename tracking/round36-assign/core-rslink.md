# core-rslink（batch-03）

事实总数：87，初测坏项：12，盲区 A 3 / B 0 / C 2（C 不动），纯中文无反引号 1。

## 初测坏项（机械核验 ±5 窗口未命中）
- core-rslink.md:22 `core_route_call_response` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:344']
- core-rslink.md:29 `core_route_call_response` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:344']
- core-rslink.md:39 `to_core_arg_value` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:239']
- core-rslink.md:39 `INVALID_ARGS` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:239']
- core-rslink.md:55 `core_route_call_response` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:344']
- core-rslink.md:67 `send_core_watch_value_with_attachments` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:415']
- core-rslink.md:118 `routed_state_flow_embedded_stream_opens_through_route_runtime` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:1707']
- core-rslink.md:119 `stream_pool_keeps_one_source_for_duplicate_logical_stream_id` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:1754']
- core-rslink.md:119 `streamId` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:1754']
- core-rslink.md:160 `core_route_call_response` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:344']
- core-rslink.md:183 `core_route_call_response` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:344']
- core-rslink.md:190 `routed_core_stream_source_for_descriptor` not within ±5 of any ref ['core/crates/rslink/runtime/src/lib.rs:931']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #71 core/crates/rslink/runtime/src/lib.rs:1114 -> mapped 1113 :: core_route_embedded_stream_open_args 在打开参数不是 map 时返回 INVALID_ARGS 错误。 | terms: ['INVALID_ARGS', 'core_route_embedded_stream_open_args']
- #86 core/crates/rslink/runtime/src/lib.rs:1707 -> mapped 1693 :: routed_state_flow_embedded_stream_opens_through_route_runtime 测试验证路由 StateFlow 值在重序列化时保留内嵌流源。 | terms: ['StateFlow', 'routed_state_flow_embedded_stream_opens_through_route_runtime']
- #87 core/crates/rslink/runtime/src/lib.rs:1754 -> mapped 1740 :: stream_pool_keeps_one_source_for_duplicate_logical_stream_id 测试验证同一逻辑 streamId 的重复附件只保留第一个源。 | terms: ['streamId', 'stream_pool_keeps_one_source_for_duplicate_logical_stream_id']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）
- #19 core/crates/rslink/runtime/src/lib.rs:51 :: openCoreStreamWatch 从请求参数中解出 streamId 字符串。
- #85 core/crates/rslink/runtime/src/lib.rs:1476 :: 测试验证 watch 首次发送快照、变化后发送增量，且增量可还原为新值。

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #70 core/crates/rslink/runtime/src/lib.rs:1128 :: 内嵌流打开参数写入源方法、源模式与源参数三项。
