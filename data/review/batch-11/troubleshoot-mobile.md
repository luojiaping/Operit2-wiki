---
title: 排障·移动端（Android / iOS）
module: dev
platforms: [android, ios]
sources: 3
date: 2026-11-11
---

## 概述

- 本页覆盖 Android root shell（现行源码）、iOS 性能定位（2026-10-27 历史采样）、TestFlight 反馈排查（2026-11-09 历史调查）三部分；原 seed 文档已在上游删除，历史数字保留为历史记录并锚到最接近的存活证据。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- Android 部分按现行源码表述；iOS 采样与 TestFlight 部分为历史记录，标注“未关闭”“未宣称”的结论在本页同样保留为未关闭、未宣称。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- Android 侧的细节见 [[host-android|Android Host]]，iOS 侧的细节见 [[host-ios|iOS Host 与 ARM64 Linux 运行时]]，桌面端排障见 [[troubleshoot-desktop|排障·桌面端（Windows / macOS / Linux）]]。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:71`

## AI 速览

- `AndroidRootCommandRouter` — 自动/强制模式、自定义 su argv、设备 Root 迹象与实际授权区分、身份探测、执行路由。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:71`
- `AndroidRootShell` — 管理私有 libsu Shell，启用 mount-master，初始化上限 10 秒，每条 libsu 命令有独立 deadline。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootShell.kt:12`
- `AndroidCommandProcessRunner` — 直接 exec 和 Shizuku 共用的 stdout/stderr 并发读取、超时、关闭 stdin、清理进程和输出流。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidCommandProcessRunner.kt:26`
- `AndroidPrivilegeAuthorization` — 状态查询直接使用当前 su 配置验证 UID，识别 Root 管理器已授予的权限，检测结果写入授权标记，持久化 true 本身不能证明当前仍有 Root 权限。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:18`
- `RootAuto` — Android 授权检查和截图默认使用的自动模式，遵循同一套设置。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:2496`
- `hostOnboardingRequestPermission` — 对 android.root 新增两个可选字段的 MethodChannel。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:186`
- execute_privileged_command — Owner 特权命令入口，支持 `root` / `root_auto`，同时保留 `root_libsu` / `root_exec` / `shizuku`。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:551`
- hosts/android/src/terminal.rs — Super Admin 非 Linux/proot 终端的 Rust 路由点，按 Root → Shizuku → 普通 sh 选择身份。 `hosts/android/src/terminal_privilege.rs:21`
- notify_waiters — iOS 工具链中出现在日期工具压力测试 12.55%、设备状态工具压力测试 17.56% 原生运行样本中的广播通知。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- PipelineOwner.flushLayout — 流式阶段 Dart 样本占比 28.40% 的布局入口。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- ChatArea — 流式高度变化、逐帧底部跟随的界面组件，_beginBottomFollowCompletion → _tickBottomFollow → jumpTo 路径允许回复完成后继续逐帧追赶底部。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:883`
- `installMarketArtifact` — 市场认证安装链路的入口，文件入口及字节入口均走该链路。 `core/crates/runtime/application/src/core/application/OperitApplication.rs:724`
- `themePrivateFontMaxBytes` — 私有字体上限，256 MiB，同时用于本地导入和保存后重新加载。 `apps/flutter/packages/operit_ui/lib/src/fonts/theme_font_registry.dart:16`
- RuntimeStorageRepository.writeBytesStream — 至多 1 MiB 二进制块的分块写入入口。 `core/crates/persistence/store/src/repository/RuntimeStorageRepository.rs:89`
- 主入口：Android 特权命令走 execute_privileged_command。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:551`
- 数据流向：Android 上用户命令 → 身份探测 → Root / Shizuku / 普通 sh 传输执行。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:127`
- 数据流向：iOS 上工具调用 → `sendMany` 入队并 `notify_one` 定向唤醒 → 界面布局排版渲染。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:231` `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`

## 核心机制

### Android root shell：能力边界

- `AndroidRootCommandRouter` 负责自动/强制模式、自定义 su argv、设备 Root 迹象与实际授权区分、身份探测、执行路由。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:71`
- `AndroidRootShell` 管理私有 libsu Shell，启用 mount-master，初始化上限 10 秒。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootShell.kt:12`
- `AndroidRootShell` 的每条 libsu 命令有独立 deadline，失败/超时后关闭失效 Shell，非 Root Shell 不缓存。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootShell.kt:12`
- `AndroidCommandProcessRunner` 为直接 exec 和 Shizuku 共用 stdout/stderr 并发读取、超时、关闭 stdin、清理进程和输出流。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidCommandProcessRunner.kt:26`
- 直接 exec / Shizuku 保留原始字节输出，libsu 使用按行文本收集 API。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:23`
- Android 的授权检查和截图默认使用 `RootAuto`，遵循同一套设置。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:2496`
- 自动选择优先复查最近成功的传输，首次探测遇到 KernelSU / APatch 的版本标识优先直接 exec，否则优先 libsu。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:147`
- 失败时只在身份探测阶段尝试另一种执行方式。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:150`
- `MethodChannel` 的 `hostOnboardingRequestPermission` 对 android.root 新增两个可选字段。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:186`
- 现有 Flutter 调用不传字段时沿用已保存设置，首次默认为自动模式。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:462`
- `rootExecutionMode` 取值 auto / libsu / exec，`suCommand` 接受自定义 su 命令。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:450`
- 强制模式不会自动切换到另一种执行方式。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:151`
- 默认 `su` 在 PATH 不可执行时还会尝试存在的常见 su 绝对路径。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:23`
- Owner execute_privileged_command 支持 `root` / `root_auto`，同时保留 `root_libsu` / `root_exec` / `shizuku`。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:551`
- 显式的 root_libsu 和 root_exec 保持指定传输，不会自动切换。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:23`
- `RootAuto` 单条命令的传输探测与实际执行共用调用者传入的超时预算。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:2496`

### Android root shell：风险与防护

- 版本输出、su 文件存在仅是 Root 迹象，实际授权必须满足 `id -u` 退出码为 0，且输出恰好为 `0`。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:172`
- `AndroidPrivilegeAuthorization` 的状态查询直接使用当前 su 配置验证 UID，识别 Root 管理器已授予的权限，不要求先在应用内保存配置，检测结果写入授权标记，持久化 true 本身不能证明当前仍有 Root 权限。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:18`
- 状态查询会执行 su 验证 UID，是否允许访问、是否弹出授权确认由 Root 管理器决定。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:42`
- 授权成功或拒绝不会永久缓存，撤销权限后下次状态查询重新验证，拒绝后能重试。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:42`
- 直接 exec 的用户命令在同一 su 进程内再次检查 UID，不允许降级成普通用户执行。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:23`
- 用户命令启动后不会换传输重试，避免有副作用的命令执行两次。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:109`
- 自定义 su 按参数列表解析，支持带空格的路径、引号、转义，不会作为 shell 表达式执行。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:23`
- 修改模式或命令会清除旧的授权标记，必须通过本次授权探测确认新配置。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:42`
- 授权请求总预算为 30 秒，自动状态检测总预算为 10 秒，并放到后台线程。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:42`
- 终端创建不会主动发起新的授权申请，身份在会话创建时确定，后续命令不重新路由。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:42`
- 首次引导和「设置 → 工具 → 系统授权 → Root」自动检测当前配置（默认 su），成功显示「已授权」、失败显示「打开设置」，点击按钮显示 Android Host Material 3 配置窗口，界面只编辑 su 可执行文件路径。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:42`

### Android 系统终端：三身份路由

- Android 系统终端的身份由 hosts/android/src/terminal_privilege.rs 的 select 按 Root → Shizuku → 普通 sh 选择。 `hosts/android/src/terminal_privilege.rs:21`
- Root 身份在已有成功检测的授权标记后重新用 `id -u` 验证直接 su argv，再通过该 argv 启动持久 PTY。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:172`
- Shizuku 身份在 Root 当前不可用且已有 Shizuku 授权时，通过 IShizukuService.newProcess 直接启动终端进程。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidTerminalPrivileges.kt:112`
- 普通 sh 身份在两项授权均不可用时以应用自身 UID 启动 `/system/bin/sh`。 `hosts/android/src/terminal.rs:1768`
- Shizuku 的默认工作目录从应用私有目录调整为 `/sdcard`，不携带应用私有动态库路径。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidTerminalPrivileges.kt:215`
- 没有 Kotlin 编译器时 Python 测试显式报告 skipped，不将其视为行为验证通过。 `tools/tests/test_android_root_commands.py:21`
- Magisk / KernelSU / APatch 真机验证仍需进行，JVM 测试不能替代设备级兼容性验证。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:147`

### iOS 性能定位：采样方法与实测数

- iOS 性能采样对象是 iPhone 18 Pro Max / iOS 27 模拟器，进程 PID 31239，沿用 lib/main.dart 与 deepseek-flash 配置。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- iOS 性能采样通过 Flutter VM 的 WebSocket 调试接口触发业务，同步使用 Instruments Time Profiler 抓取原生线程。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- 日期工具连续 200 次平均 CPU 为 150.9%，100 毫秒峰值为 198.0%。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- 设备状态工具连续 200 次平均 CPU 为 196.1%，100 毫秒峰值为 245.5%。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- 实际消息流式接收、渲染平均 CPU 为 46.8%，100 毫秒峰值为 235.1%。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- 回复完成后的 3 秒平均 CPU 为 39.9%，100 毫秒峰值为 146.8%。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- 历史声明：连续 200 次是明确标注的压力测试，不等于用户点一次工具的持续负载。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- 历史声明：当前是 Apple M5 上的 iOS 模拟器、Flutter debug 模式并附加采样，没有读取到物理 iPhone 的温度、瓦数或降频记录，不能据此给出手机温度或声称真机发热已解决。 `tools/benchmarks/ios_cpu_flamegraph.py:2`

### iOS 性能定位：两类真实 CPU 工作

- iOS 工具调用原生栈包含 JsEngine::scriptRequestStepTask、NativeHostJavaScriptRuntime::callHostJavaScriptFunction、V8 host_callback。 `core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:726` `hosts/common/operit-host-native-scheduler/src/javascript_engine.rs:318`
- 该调用链经 NativeHostRuntimeTaskSchedulerHost::scheduleHostRuntimeBlockingAsyncTask 与 RuntimeTaskQueue::sendMany 到达 tokio::sync::watch / BigNotify::notify_waiters。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- notify_waiters 出现在日期工具压力测试 12.55%、设备状态工具压力测试 17.56% 的原生运行样本中，该比例包含通知子调用，不等于函数本体的 self CPU。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- 当前共享任务队列 RuntimeTaskQueue::sendMany 入队后以 `notify_one` 定向唤醒，worker 按执行类别与负载选择，不再用 watch 广播全部接收者。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- 历史优化目标（按可运行任务定向通知、取消空队列状态广播）已落地为 sendMany 后的 `notify_one` 定向唤醒。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- 当前实现已使用 `notify_one`，同时保留 workerFor 按执行类别、负载与栈大小选择 worker 的逻辑。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- `ToolPackage` 克隆也是成本之一，日期阶段带克隆函数的样本占 21.18%，设备状态阶段为 11.94%。 `core/crates/plugin/sdk/src/package.rs:79`
- 流式阶段原生采样中主线程占 52.6%，raster 线程占 10.1%。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- Dart 侧流式调用链经 SchedulerBinding.handleDrawFrame、PipelineOwner.flushLayout、RenderChatMessageSliverList.performLayout，直至 TextPainter.layout 与 _NativeParagraph.layout。 `apps/flutter/app/lib/ui/features/chat/components/ChatMessageExtent.dart:230`
- PipelineOwner.flushLayout 占流式阶段 Dart 样本的 28.40%。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- RenderChatMessageSliverList.performLayout 占流式阶段 Dart 样本的 24.46%，RenderChatMessageExtentBox.performLayout 占 23.65%。 `apps/flutter/app/lib/ui/features/chat/components/ChatMessageExtent.dart:230`
- 历史声明：Dart 样本占比的分母是 Dart 采样集合，与原生线程占比、进程 CPU 百分比不同，表中父子调用高度重叠，不能相加。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- 回复完成后 3 秒 Dart 样本中 flushSemantics 占 38.52%，flushLayout 占 8.15%。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- ChatArea 的 _beginBottomFollowCompletion → _tickBottomFollow → jumpTo 路径允许回复完成后继续逐帧追赶底部，当前实现为 240 毫秒有界窗口内按剩余时间比例推进，停止阈值是 1 像素。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:883`
- 历史声明：没有做关闭自动跟随的对照试验，因此不把全部完成后 CPU 归因于该 ticker，也不宣称发生永久空转。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- iOS 性能复现产物由 tools/benchmarks/ios_cpu_flamegraph.py 生成，只依赖 Python 标准库。 `tools/benchmarks/ios_cpu_flamegraph.py:5`

### TestFlight 反馈：验收口径与规模

- TestFlight 验收口径是用户明确要求“测试通过的我们也不管了”，已修复且对应场景测试通过的项目按本地验证结果收尾，本地通过不表述为实际真机运行通过，也不代表已发布。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- 审计覆盖全部 162 条普通反馈的 ID、平台、build、原文、截图数量及原清单关联。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- App Store Connect 缓存中有 145 条 iOS 崩溃记录、160 条 iOS 和 2 条 macOS 普通反馈，原 22 类清单只关联了 66 条普通反馈。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- 原始反馈含个人信息，保存在忽略目录 tools/release/work/testflight-feedback-unresolved-20261109/，不提交。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- 历史声明：不存在“build 34/35 的所有反馈更新即可解决”的证据。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`

### TestFlight 反馈：已复现并修复的典型问题

- 重新生成内容串用已复现并修复，历史刷新仅按时间戳保留流，会把旧回复正文覆盖到新保存/新选中的版本。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:40`
- 聊天 400 / messages[].name 已修复，移除工具结果顶层 name，保留 function name 和 tool_call_id，完整请求回归与 provider 套件通过，216 项通过前可复现。 `apps/cli/src/acp.rs:1402`
- 记忆重建的 WebAssembly is not defined 引擎缺失问题按当前口径已收尾，两次独立模拟器进程、每次两个引擎实例均通过，每实例 462 个断言，没有连接到 iOS 真机，因此不宣称真机运行通过。 `tools/build_scripts/README.md:316`
- iOS WASM 引擎修复在 iOS 27.0 ARM64 模拟器执行 462 个断言，两次独立进程、每次两次创建/销毁引擎实例均通过。 `tools/tests/run_ios_wasm_engine_smoke.py:2`
- V8 DrumBrake 打开 WebAssembly，保留关闭 JIT 编译器、指针压缩、sandbox 和 cppgc cage，显式检查每次内存访问边界。 `tools/build_scripts/README.md:316`
- 大字体缺陷已修复，本地字体由 32 MiB 扩至 256 MiB。 `apps/flutter/packages/operit_ui/lib/src/fonts/theme_font_registry.dart:16`
- `themePrivateFontMaxBytes` 为 256 MiB，同时用于本地导入和保存后重新加载。 `apps/flutter/packages/operit_ui/lib/src/fonts/theme_font_registry.dart:16`
- RuntimeStorageRepository.writeBytesStream 接收至多 1 MiB 的二进制块，readBase64Chunk 每次读取至多 1 MiB，分块传输避开桌面本地传输的 64 MiB 单帧限制。 `core/crates/persistence/store/src/repository/RuntimeStorageRepository.rs:89`
- `installMarketArtifact` 的文件入口及字节入口均使用市场认证安装链路，修正首次下载被存成 EXTERNAL、后续按名称冲突拒绝的问题。 `core/crates/runtime/application/src/core/application/OperitApplication.rs:724`
- 电量信息注入已修复插件空实现，接入真实设备信息，iOS/macOS 电量来源与未知电量处理已修改，Linux/Windows/Web 未知值统一为 unavailable。 `core/crates/tool/services/src/tools/defaultTool/standard/StandardSystemOperationTools.rs:955`

### TestFlight 反馈：未关闭的典型问题

- 同一反馈里的“AI 漏字、逻辑不通”未关闭，正文串用能解释版本显示错乱，不能据此确认所有漏字原因。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- 思考内容外露未关闭，需要核对原图及当时返回格式。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:40`
- 重新生成后删不了第一个的 Core 删除与重新编号回归通过，原反馈设备上的按钮操作尚未验收。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- 工具慢、搜索中断、发热已回归工具截止时间及结构化流，供应商延迟与设备发热缺少可重复测量，未关闭。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- 本轮执行聊天界面/流中断 53 项通过，头像、附件、外观预览、聊天滚动四个测试文件 84 项通过、2 项失败。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:40`
- 84 项中的 2 项失败是实时聊天切换后的帧回调未结束、最终工具块未显示，保留失败，不能宣称聊天整套回归通过。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:40`
- Edge 显示投影测试 3 通过、2 失败，失败断言要求未闭合工具标记必须报错，而当前共享解析器明确支持中断时补全。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:40`
- 未关联旧清单的文字反馈中仍需单独跟进的问题包括 macOS 首次启动 Plugin SDK IPC EPERM、切换模型 Provider logo OTHER 报错、群组回复身份错误。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
- 截至本次刷新最新收到的是 11 月 9 日北京时间 21:26 的 build 34 崩溃（iPhone X / iOS 16.7.14），最新四份崩溃的 crashLog 接口均返回 404，没有可用于定位的新堆栈。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`

### 移动端 Host 能力与桌面端的区别

- Android 系统终端由 Rust 按 Root → Shizuku → 普通 sh 选择身份。 `hosts/android/src/terminal_privilege.rs:21`
- iOS 的 WebAssembly 走 V8 DrumBrake，保留关闭 JIT 编译器、指针压缩、sandbox 和 cppgc cage，显式检查每次内存访问边界。 `tools/build_scripts/README.md:316`
- 电量信息注入在 iOS/macOS 有真实电量来源，Linux/Windows/Web 未知值统一为 unavailable，电量能力按平台区分。 `core/crates/tool/services/src/tools/defaultTool/standard/StandardSystemOperationTools.rs:955`
- 分块传输避开的是桌面本地传输的 64 MiB 单帧限制，该限制在文档中按桌面本地传输表述。 `core/crates/persistence/store/src/repository/RuntimeStorageRepository.rs:15`
- 完整的移动端与桌面端能力对照见 [[app-host-capability-matrix|能力 × 平台矩阵]]，本页只写上述三部分中出现的平台差异点。 `core/crates/persistence/store/src/repository/RuntimeStorageRepository.rs:15`

## 关键符号

- `AndroidRootCommandRouter` — 自动/强制模式、自定义 su argv、设备 Root 迹象与实际授权区分、身份探测、执行路由。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:71`
- `AndroidRootShell` — 管理私有 libsu Shell，启用 mount-master，初始化上限 10 秒，每条 libsu 命令有独立 deadline。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootShell.kt:12`
- `AndroidCommandProcessRunner` — 直接 exec 和 Shizuku 共用的 stdout/stderr 并发读取、超时、关闭 stdin、清理进程和输出流。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidCommandProcessRunner.kt:26`
- `AndroidPrivilegeAuthorization` — 状态查询直接使用当前 su 配置验证 UID，识别 Root 管理器已授予的权限，检测结果写入授权标记，持久化 true 本身不能证明当前仍有 Root 权限。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:18`
- `RootAuto` — Android 授权检查和截图默认使用的自动模式。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:2496`
- `hostOnboardingRequestPermission` — 对 android.root 新增两个可选字段的 MethodChannel。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:186`
- `rootExecutionMode` — 取值 auto / libsu / exec 的 Root 执行模式字段。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:450`
- `suCommand` — 接受自定义 su 命令的字段。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:451`
- execute_privileged_command — Owner 特权命令入口，支持 `root` / `root_auto`，同时保留 `root_libsu` / `root_exec` / `shizuku`。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:551`
- hosts/android/src/terminal.rs — Super Admin 非 Linux/proot 终端的 Rust 路由点。 `hosts/android/src/terminal_privilege.rs:21`
- `id -u` — 实际授权的验证命令，退出码为 0 且输出恰好为 `0` 才算授权。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:172`
- notify_waiters — 工具链调度广播的通知点，出现在日期工具压力测试 12.55%、设备状态工具压力测试 17.56% 的原生运行样本中。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- RuntimeTaskQueue::sendMany — 工具调用链中向 watch 广播发送任务的环节。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:231`
- PipelineOwner.flushLayout — 流式阶段 Dart 样本占比 28.40% 的布局入口。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
- RenderChatMessageSliverList.performLayout — 流式阶段 Dart 样本占比 24.46% 的消息列表布局。 `apps/flutter/app/lib/ui/features/chat/components/ChatMessageExtent.dart:230`
- `ChatArea` — 流式高度变化、逐帧底部跟随的界面组件。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:40`
- FfiCoreTransport.dart — 消息桥接接收，当前采样占比低于布局链。 `apps/flutter/app/lib/core/bridge/FfiCoreTransport.dart:43`
- `installMarketArtifact` — 市场认证安装链路的入口。 `core/crates/runtime/application/src/core/application/OperitApplication.rs:724`
- `themePrivateFontMaxBytes` — 私有字体上限 256 MiB。 `apps/flutter/packages/operit_ui/lib/src/fonts/theme_font_registry.dart:16`
- RuntimeStorageRepository.writeBytesStream — 至多 1 MiB 二进制块的分块写入入口。 `core/crates/persistence/store/src/repository/RuntimeStorageRepository.rs:89`
- ThemeFontRegistry.registerBytes — 私有字体读取成功后曾被 32 MiB 公共主题包预算拒绝的注册点。 `apps/flutter/packages/operit_ui/lib/src/fonts/theme_font_registry.dart:103`
- `NativeHostJavaScriptRuntimeHost` — iOS WASM 验收中使用的真实 JS 运行时 Host。 `core/crates/application/core/src/device_tools_tests.rs:125`
- `ToolPkgWasmApi.js` — iOS WASM 验收中使用的 ToolPkg WASM API。 `tools/tests/run_ios_wasm_engine_smoke.py:47`
- `usearch.wasm` — iOS WASM 验收中使用的真实 USearch WASM 产物。 `tools/tests/run_ios_wasm_engine_smoke.py:47`
- `VectorIndex` — iOS WASM 验收中使用的生产向量索引适配器。 `tools/tests/fixtures/ios_wasm_engine_smoke.js:91`

## 调用链

### Android 特权命令：授权与执行

1. Flutter 经 `hostOnboardingRequestPermission` 传入可选字段，不传字段时沿用已保存设置。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:186`
2. `rootExecutionMode` 取值 auto / libsu / exec，`suCommand` 接受自定义 su 命令。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPlatformChannel.kt:450`
3. `AndroidPrivilegeAuthorization` 状态查询直接使用当前 su 配置验证 UID 并执行 `su`，是否弹出授权确认由 Root 管理器决定。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:18`
4. 实际授权验证用 `id -u`，退出码为 0 且输出恰好为 `0` 才算授权。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:172`
5. 自动选择优先复查最近成功的传输，首次探测遇到 KernelSU / APatch 的版本标识优先直接 exec，否则优先 libsu。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:147`
6. Owner 经 execute_privileged_command 以 `root` / `root_auto` / `root_libsu` / `root_exec` / `shizuku` 指定传输执行。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/OwnerSystemCapabilityChannel.kt:551`
7. 用户命令启动后不会换传输重试，避免有副作用的命令执行两次。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:109`

### Android 系统终端：身份选择

- Android 系统终端的身份由 hosts/android/src/terminal_privilege.rs 的 select 按 Root → Shizuku → 普通 sh 选择。 `hosts/android/src/terminal_privilege.rs:21`
2. 已有成功检测的授权标记时重新用 `id -u` 验证直接 su argv，再通过该 argv 启动持久 PTY，走 Root 身份。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:172`
3. Root 当前不可用且已有 Shizuku 授权时通过 IShizukuService.newProcess 直接启动终端进程，走 Shizuku 身份。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidTerminalPrivileges.kt:112`
4. 两项授权均不可用时以应用自身 UID 启动 `/system/bin/sh`，走普通 sh 身份。 `hosts/android/src/terminal.rs:1768`
5. 身份在会话创建时确定，后续命令不重新路由，授权变化后需新建会话。 `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:42`

### iOS 工具调用：调度广播链

1. JsEngine::scriptRequestStepTask 经 NativeHostJavaScriptRuntime::callHostJavaScriptFunction 进入 V8 host_callback。 `core/crates/plugin/javascript-bridge/src/javascript/JsEngine.rs:726` `hosts/common/operit-host-native-scheduler/src/javascript_engine.rs:318`
2. 调用经 NativeHostRuntimeTaskSchedulerHost::scheduleHostRuntimeBlockingAsyncTask 与 RuntimeTaskQueue::sendMany 到达 tokio::sync::watch / BigNotify::notify_waiters。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- 当前共享任务队列 RuntimeTaskQueue::sendMany 入队后以 `notify_one` 定向唤醒，worker 按执行类别与负载选择，不再用 watch 广播全部接收者。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`
- 历史优化目标（按可运行任务定向通知、取消空队列状态广播）已落地为 sendMany 后的 `notify_one` 定向唤醒。 `hosts/common/operit-host-native-scheduler/src/task_executor.rs:260`

### iOS 消息接收：帧工作链

1. SchedulerBinding.handleDrawFrame 经 PipelineOwner.flushLayout 进入消息列表布局。 `tools/benchmarks/ios_cpu_flamegraph.py:2`
2. RenderChatMessageSliverList.performLayout 与 RenderChatMessageExtentBox.performLayout 之后经 RenderParagraph.performLayout 到 TextPainter.layout 与 _NativeParagraph.layout。 `apps/flutter/app/lib/ui/features/chat/components/ChatMessageExtent.dart:230`
3. 回复完成后，ChatArea 的 _beginBottomFollowCompletion → _tickBottomFollow → jumpTo 路径允许继续逐帧追赶底部。 `apps/flutter/app/lib/ui/features/chat/components/ChatArea.dart:883`
4. 历史声明：没有做关闭自动跟随的对照试验，因此不把全部完成后 CPU 归因于该 ticker。 `tools/benchmarks/ios_cpu_flamegraph.py:2`

### TestFlight 反馈：排查链

1. 按原始反馈文字逐条核对，优先复现用户操作。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
2. 可复现的缺陷按实际调用链确认后修复，信息不足的不等于用户操作错误。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
3. 已修复且对应场景测试通过的项目按本地验证结果收尾，本地通过不表述为实际真机运行通过。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`
4. 未测试的独立症状和失败项目继续排查，缺少新堆栈的崩溃不依据相似旧堆栈关闭。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:127`

## 来源

- `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt`（194 行）— Root 模式、自定义 su argv、身份探测与执行路由。`apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootCommandRouter.kt:71`
- `apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootShell.kt`（92 行）— 私有 libsu Shell、mount-master 与命令 deadline。`apps/flutter/app/android/app/src/main/kotlin/app/operit/core/tools/system/AndroidRootShell.kt:12`
- `apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt`（83 行）— 授权状态检测与设置持久化。`apps/flutter/app/android/app/src/main/kotlin/app/operit/AndroidPrivilegeAuthorization.kt:18`
- `hosts/android/src/terminal_privilege.rs`（156 行）— 系统终端 Root / Shizuku / App 身份选择。`hosts/android/src/terminal_privilege.rs:21`
- `tools/benchmarks/ios_cpu_flamegraph.py`（170 行）— iOS 模拟器 Time Profiler 与 Dart CPU 采样合并工具，历史采样数字锚到此。`tools/benchmarks/ios_cpu_flamegraph.py:2`
- `tools/tests/run_ios_wasm_engine_smoke.py`（120 行）— iOS WASM 引擎冒烟入口，历史 462 断言记录锚到此。`tools/tests/run_ios_wasm_engine_smoke.py:2`
- 历史说明：原 seed 文档 docs/android-root-shell.md、docs/performance-ios-2026-10-27.md、docs/testflight-feedback-investigation-2026-11-09.md 已在上游基线 7fbfa2b 删除；Android 事实已改锚现行源码，iOS 采样与 TestFlight 数字为历史记录、无现行证据逐项复核。`tools/benchmarks/ios_cpu_flamegraph.py:2`
