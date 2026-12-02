# app-flutter（batch-05）

事实总数：77，初测坏项：4，盲区 A 2 / B 1 / C 0（C 不动），纯中文无反引号 1。

## 初测坏项（机械核验 ±5 窗口未命中）
- app-flutter.md:28 `operit_flutter_bridge_ffi_connect` not within ±5 of any ref ['apps/flutter/native/operit-flutter-bridge/src/FfiTransport.rs:370']
- app-flutter.md:78 `reportFailure` not within ±5 of any ref ['apps/flutter/native/operit-flutter-bridge/src/FfiTransport.rs:405']
- app-flutter.md:130 `operit_flutter_bridge_ffi_connect` not within ±5 of any ref ['apps/flutter/native/operit-flutter-bridge/src/FfiTransport.rs:370']
- app-flutter.md:144 `WebWasmCoreProxy` not within ±5 of any ref ['apps/flutter/native/operit-flutter-bridge/FFI.md:153']

## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）
- #43 apps/flutter/native/operit-flutter-bridge/src/FfiTransport.rs:370 -> mapped 379 :: operit_flutter_bridge_ffi_connect 是 FFI 连接入口，位于 FfiTransport.rs | terms: ['FfiTransport.rs', 'operit_flutter_bridge_ffi_connect']
- #49 apps/flutter/native/operit-flutter-bridge/src/FfiTransport.rs:405 -> mapped 414 :: ABI v4 的连接描述符新增 reportFailure 字段 | terms: ['reportFailure']

## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）
- #47 apps/flutter/native/operit-flutter-bridge/src/FfiTransport.rs:392 -> mapped None :: FFI 描述符的 version 字段是整数 4 | terms: ['version']

## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）

## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）
- #48 apps/flutter/native/operit-flutter-bridge/src/FfiTransport.rs:2 :: ABI v4 新增同步失败上报，独立于 VM 投递会话
