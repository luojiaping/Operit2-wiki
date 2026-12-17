---
title: 跨边界测试集
module: tools
platforms: [all]
sources: 3
date: 2026-11-11
---

## 概述

- 本页是索引型页面：三个种子文件仅作示例，其余 268 个文件未逐个列出、未读内容。
- tools/tests/ 收纳跨语言、跨宿主契约检查：android_runtime_contracts.test.mjs 用 `source()` 读取生产文件做校验 `tools/tests/android_runtime_contracts.test.mjs:9`
- tools/tests/ 共 271 个文件，顶层 209 个文件，另有 fixtures、kotlin、support、web_local_inference_smoke 共 4 个子目录（2026-12-18 对基线 8d8e9a7 清点）
- 顶层 209 个文件中 .mjs 文件 130 个、.kt 文件 1 个，合计 131 个 `test` 文件（2026-12-18 对基线 8d8e9a7 清点）
- 顶层其余 78 个文件是 73 个 .py `test` 脚本、2 个 .ts 文件、2 个 .rb 文件与 1 个 .dart 文件（2026-12-18 对基线 8d8e9a7 清点）
- 4 个子目录共 62 个文件：fixtures/ 53 个、kotlin/ 3 个、support/ 2 个、web_local_inference_smoke/ 4 个（2026-12-18 对基线 8d8e9a7 清点）
- 相关页：[[tools-overview|tools 总览]]收纳 tools/ 下各类工具，[[tools-build-scripts|构建脚本入口]]覆盖 Android 发布脚本。

## AI 速览

- `source()` — 读取生产文件做跨语言宿主契约检查 `tools/tests/android_runtime_contracts.test.mjs:9`
- `test()` — node:test 用例定义 `tools/tests/android_runtime_contracts.test.mjs:51`
- `declaration()` — 抽取 Rust 提示声明 `tools/tests/builtin_tool_catalog.test.mjs:10`
- `toolNames()` — 从提示声明中读出工具名 `tools/tests/builtin_tool_catalog.test.mjs:18`
- `compileComposeModule()` — 构建 Compose 产物 `tools/tests/compose_dsl_artifact.test.mjs:29`
- `wrapComposeScript()` — 包装脚本做运行时注册，注册后 `__operit_render_compose_dsl` 为函数 `tools/tests/compose_dsl_artifact.test.mjs:125`
- 数据流向：测试文件读取生产文件，再断言契约 `tools/tests/android_runtime_contracts.test.mjs:9`

## 核心机制

### 组织维度

- android 前缀的顶层文件共 12 个（2026-12-18 对基线 8d8e9a7 清点）
- compose_dsl 前缀的顶层文件共 9 个（2026-12-18 对基线 8d8e9a7 清点）
- builtin_tool_catalog.test.mjs 校验 `SystemToolPrompts` 与 `SystemToolPromptsInternal` 组成的内置工具目录 `tools/tests/builtin_tool_catalog.test.mjs:7`

### Android 运行时契约（Android 平台）

- android_runtime_contracts.test.mjs 用 node:test 定义 26 个 `test` 用例（2026-12-18 对基线 8d8e9a7 清点）
- Android 设备信息由 Flutter owner 实现 `tools/tests/android_runtime_contracts.test.mjs:51`
- hosts/android 的 `getDeviceInfo` 要求 Android get_device_info 走 owner 通道 `tools/tests/android_runtime_contracts.test.mjs:54`
- OwnerSystemCapabilityChannel.kt 把 get_device_info 映射到 `AndroidHostDeviceInfo.read` `tools/tests/android_runtime_contracts.test.mjs:65`
- Android 系统设置在宿主组装时绑定 `settingReader` 与 `settingWriter` `tools/tests/android_runtime_contracts.test.mjs:82`
- 共享 owner 设置适配器用 get_system_setting 与 modify_system_setting 平台无关协议读写设置 `tools/tests/android_runtime_contracts.test.mjs:97`
- Owner 端设置读取按 system、secure、global 三命名空间分别走 Settings.System、Settings.Secure、Settings.Global 的 `getString` `tools/tests/android_runtime_contracts.test.mjs:113`
- `NativeCrashActivity` 以 :crash 进程运行 `tools/tests/android_runtime_contracts.test.mjs:266`
- Android 崩溃进程跳过重启动作与全部 Core 生命周期事件 `tools/tests/android_runtime_contracts.test.mjs:262`
- Android 运行时创建用独立的 `runtimeCreationLock`，与 `runtimeLock` 分离 `tools/tests/android_runtime_contracts.test.mjs:293`
- `runtimeLock` 只保护状态，不含 `prepareAndroidRuntimePaths`、`AndroidRuntimeAssets.prepare`、`OperitRuntimeNative.create` 与 destroy 等昂贵工作 `tools/tests/android_runtime_contracts.test.mjs:234`
- Android 宿主广播经 `HostEventBridge` 走非阻塞运行时事件槽 `tools/tests/android_runtime_contracts.test.mjs:356`
- 该测试断言 AndroidRuntimeHost.kt 内 `OperitRuntimeNative.emitRuntimeEvent` 只出现一次调用 `tools/tests/android_runtime_contracts.test.mjs:391`
- Android 发布先校验 APK 的运行时资产再复制到 dist：`verify_android_runtime_assets` 在 `publish_android_apk` 之前执行 `tools/tests/android_runtime_contracts.test.mjs:347`
- Android Rust profile 跟随构建变体：debug 对应 debug，profile 与 release 对应 release `tools/tests/android_runtime_contracts.test.mjs:402`
- ProGuard 保留 `AndroidRuntimeHost` 的 JNI 方法 `tools/tests/android_runtime_contracts.test.mjs:329`

### 内置工具目录

- 内置工具目录由 `SystemToolPrompts` 的公开提示与 `SystemToolPromptsInternal` 的内部提示共同组成 `tools/tests/builtin_tool_catalog.test.mjs:7`
- 公开目录分 basic_tools、file_system_tools、http_tools 三类 `tools/tests/builtin_tool_catalog.test.mjs:36`
- 内部目录由 `internalToolCategoriesEnSource` 与 `internalToolCategoriesCnSource` 提供 tools/tests/builtin_tool_catalog.test.mjs:27 `core/crates/provider/services/src/chat/config/SystemToolPromptsInternal.rs:45` `core/crates/provider/services/src/chat/config/SystemToolPromptsInternal.rs:1302`
- 英文与中文两套目录各自断言每个内置工具恰好出现一次 `tools/tests/builtin_tool_catalog.test.mjs:35`
- builtin_tool_catalog.test.mjs 定义 3 个 `test`，在 En 与 Cn 双语下各跑一次，共 6 个用例（2026-12-18 对基线 8d8e9a7 清点）
- `write_file` 保持 AI 可见，公开 schema 含 path 与 content 必填参数和 append 可选参数 `tools/tests/builtin_tool_catalog.test.mjs:52`
- `write_file` 不在内部目录中，内部目录对应项是 `write_file_binary` `tools/tests/builtin_tool_catalog.test.mjs:59`

### Compose DSL 产物

- compose_dsl_artifact.test.mjs 定义 9 个 `test` 用例（2026-12-18 对基线 8d8e9a7 清点）
- compose_dsl_artifact.test.mjs 用 `compileComposeModule` 构建 Compose 产物 `tools/tests/compose_dsl_artifact.test.mjs:29`
- Compose 产物头为 // @operit-compose-artifact 4，产物包含 `OperitComposeReactive.frame` `tools/tests/compose_dsl_artifact.test.mjs:30`
- Compose 产物确定且幂等：同一源码两次编译结果相等，编译产物再编译结果不变 `tools/tests/compose_dsl_artifact.test.mjs:32`
- 构建期编译不执行顶层插件代码 `tools/tests/compose_dsl_artifact.test.mjs:40`
- 运行时加载产物不走 parser 与 lowering：`OperitComposeCompiler.compile` 被替换为抛错后 prepare 仍返回产物 `tools/tests/compose_dsl_artifact.test.mjs:36`
- 版本 999 与版本 1 的产物在 prepare、compile、artifact 三方法下均抛 Unsupported Compose artifact version `tools/tests/compose_dsl_artifact.test.mjs:44`
- 旧产物版本 1、2、3 须用程序 ABI 重建 `tools/tests/compose_dsl_artifact.test.mjs:131`
- 预编译页面不初始化解析器，`parserInitializations` 保持为 0 `tools/tests/compose_dsl_artifact.test.mjs:86`
- 旧源码首次 prepare 后 `parserInitializations` 为 1，语法错误不使已初始化的解析器失效 `tools/tests/compose_dsl_artifact.test.mjs:92`
- 解析器初始化失败保留原错误，不重试，不留部分全局变量 `tools/tests/compose_dsl_artifact.test.mjs:102`
- 运行时从 `wrapComposeScript` 注册，`__operit_render_compose_dsl` 为函数 `tools/tests/compose_dsl_artifact.test.mjs:125`
- 产物正文与同一 SDK 编译器的运行时 lowering 完全一致 `tools/tests/compose_dsl_artifact.test.mjs:66`
- 运行时用 vm 加载 SDK 的 compose/Artifact.js 与 compose/Compiler.js `tools/tests/compose_dsl_artifact.test.mjs:12`
- 测试源码示例用 ctx.`useState` 管理 count 状态并用 ctx.UI.Button 渲染 `tools/tests/compose_dsl_artifact.test.mjs:18`

## 关键符号

- `source()` — 读取生产文件做跨语言宿主契约检查 `tools/tests/android_runtime_contracts.test.mjs:9`
- `test()` — node:test 用例定义 `tools/tests/android_runtime_contracts.test.mjs:51`
- `settingReader` / `settingWriter` — Android 系统设置在宿主组装时绑定的读写回调 `tools/tests/android_runtime_contracts.test.mjs:82`
- get_system_setting / modify_system_setting — 共享 owner 设置适配器的平台无关协议 `tools/tests/android_runtime_contracts.test.mjs:97`
- `HostEventBridge` — Android 宿主广播的非阻塞运行时事件槽入口 `tools/tests/android_runtime_contracts.test.mjs:356`
- `runtimeCreationLock` / `runtimeLock` — 运行时创建锁与状态锁，二者分离 `tools/tests/android_runtime_contracts.test.mjs:293`
- `verify_android_runtime_assets` — Android 发布前校验 APK 运行时资产 `tools/tests/android_runtime_contracts.test.mjs:347`
- `declaration()` — 抽取 Rust 提示声明 `tools/tests/builtin_tool_catalog.test.mjs:10`
- `toolNames()` — 从提示声明中读出工具名 `tools/tests/builtin_tool_catalog.test.mjs:18`
- `write_file` / `write_file_binary` — 公开写文件工具与内部二进制写文件工具 `tools/tests/builtin_tool_catalog.test.mjs:59`
- `compileComposeModule()` — 构建 Compose 产物 `tools/tests/compose_dsl_artifact.test.mjs:29`
- `OperitComposeCompiler` — 运行时编译器，加载产物时不走 lowering `tools/tests/compose_dsl_artifact.test.mjs:37`
- `__operit_render_compose_dsl` — 运行时注册后为函数 `tools/tests/compose_dsl_artifact.test.mjs:125`
- `parserInitializations` — 解析器初始化计数，预编译页面保持为 0 `tools/tests/compose_dsl_artifact.test.mjs:86`

## 调用链

### Android 运行时契约检查

1. `source()` 读取生产文件做跨语言宿主契约检查 `tools/tests/android_runtime_contracts.test.mjs:9`
2. hosts/android 的 `getDeviceInfo` 要求 Android get_device_info 走 owner 通道 `tools/tests/android_runtime_contracts.test.mjs:54`
3. OwnerSystemCapabilityChannel.kt 把 get_device_info 映射到 `AndroidHostDeviceInfo.read` `tools/tests/android_runtime_contracts.test.mjs:65`
4. Android 宿主广播经 `HostEventBridge` 走非阻塞运行时事件槽 `tools/tests/android_runtime_contracts.test.mjs:356`
5. Android 发布先校验 APK 的运行时资产再复制到 dist `tools/tests/android_runtime_contracts.test.mjs:347`

### 内置工具目录检查

1. 内置工具目录由 `SystemToolPrompts` 的公开提示与 `SystemToolPromptsInternal` 的内部提示共同组成 `tools/tests/builtin_tool_catalog.test.mjs:7`
2. `declaration()` 抽取 Rust 提示声明 `tools/tests/builtin_tool_catalog.test.mjs:10`
3. `toolNames()` 从提示声明中读出工具名 `tools/tests/builtin_tool_catalog.test.mjs:18`
4. 英文与中文两套目录各自断言每个内置工具恰好出现一次 `tools/tests/builtin_tool_catalog.test.mjs:35`
5. `write_file` 保持 AI 可见，公开 schema 含 path 与 content 必填参数和 append 可选参数 `tools/tests/builtin_tool_catalog.test.mjs:52`

### Compose DSL 产物检查

1. `compileComposeModule()` 构建 Compose 产物 `tools/tests/compose_dsl_artifact.test.mjs:29`
2. Compose 产物头为 // @operit-compose-artifact 4，产物包含 `OperitComposeReactive.frame` `tools/tests/compose_dsl_artifact.test.mjs:30`
3. 运行时加载产物不走 parser 与 lowering：`OperitComposeCompiler.compile` 被替换为抛错后 prepare 仍返回产物 `tools/tests/compose_dsl_artifact.test.mjs:36`
4. 预编译页面不初始化解析器，`parserInitializations` 保持为 0 `tools/tests/compose_dsl_artifact.test.mjs:86`
5. 版本 999 与版本 1 的产物在 prepare、compile、artifact 三方法下均抛 Unsupported Compose artifact version `tools/tests/compose_dsl_artifact.test.mjs:44`

## 来源

- 种子文件（3 个，均已读全文）：
  - tools/tests/android_runtime_contracts.test.mjs（434 行，26 个 test 用例）
  - tools/tests/builtin_tool_catalog.test.mjs（61 行，3 个 test 定义 × En/Cn 双语 = 6 个用例）
  - tools/tests/compose_dsl_artifact.test.mjs（136 行，9 个 test 用例）
- 文件总数与分类核验方法：2026-12-18 对上游 AAswordman/Operit2 @ 8d8e9a7 的只读树清点 tools/tests/ 全树得 271 个文件、顶层 209 个文件，顶层扩展名与文件名前缀、子目录文件数一并清点，用例数用 grep -c '^test(' 计数（android_runtime_contracts 26、compose_dsl_artifact 9、builtin_tool_catalog 3×En/Cn 双语）；聚合总数与单文件用例总数只保留在正文，不再以无依据的引用出现在 facts.json 里。
- 范围限定：本页三个种子文件仅作示例，其余 268 个文件未逐个列出、未读内容；android 前缀 12 个文件、compose_dsl 前缀 9 个文件按文件名前缀归类，内容只核对了三个种子文件。
