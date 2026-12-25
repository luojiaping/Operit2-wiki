---
title: 排障·桌面端（Windows / macOS / Linux）
module: dev
platforms: [windows, macos, linux, ios]
sources: 2
date: 2026-11-11
---

## 概述

- 本页的 Impeller 渲染目标失败内容以 iOS 崩溃证据为起点（历史记录）：TestFlight build 26 的两份报告在 iPhone10,3 / iOS 16.7.16 上，经过 Canvas::GetLocalCoverageLimit → LogMessage::~LogMessage → KillProcess 终止进程；原调查文档已在上游删除，引擎源码不在本仓库。 `apps/flutter/app/.fvmrc:2`
- 历史修复位于引擎共享的 Impeller 层，没有应用业务层的平台判断。 `apps/flutter/app/.fvmrc:2`
- 桌面端 WebView 渲染以 Windows 合成为主：Windows 上 `WebView2` 直接向 Windows 引擎提供合成视觉，Flutter platform-view 层决定放置、变换、裁剪与绘制顺序。 `apps/flutter/app/tool/windows_native_composition_probe.dart:102`
- macOS 与 Linux 的 WebView 后端使用未缩放原生视口加原生内容缩放：macOS / WKWebView 的页面缩放走 WKWebView pageZoom，AppKit 使用仅平移的原生 frame。 `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- Linux / WebKitGTK 使用未缩放原生视口加原生内容缩放，页面缩放走 WebKitGTK zoom level，GTK 收到仅平移的 frame，不做不支持的缩放隐藏。 `apps/flutter/thirdparty/webview_all_linux/lib/src/linux_webview_controller.dart:817`
- Windows GNU 工具链问题归属 [[dev-building|构建指南]]，本页只写 WebView 合成与缩放。 `BUILDING.md:126`

## AI 速览

- LazyRenderingConfig — 统一验证渲染目标与附件的 Impeller 配置入口。 `apps/flutter/app/.fvmrc:2`
- GetLocalCoverageLimit — 没有有效目标时返回空覆盖范围。 `apps/flutter/app/.fvmrc:2`
- SkipUntilMatchingRestore — SaveLayer 失败时平衡嵌套 Save/Restore 的已有机制。 `apps/flutter/app/.fvmrc:2`
- RenderToTarget — 传递失败结果；返回 false 时 Metal 调用方停止本次提交。 `apps/flutter/app/.fvmrc:2`
- DisplayListToTexture — 对失败返回空纹理。 `apps/flutter/app/.fvmrc:2`
- `WebViewScaleScope` — 提供应用缩放而不改变宿主 DPR。 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- PlatformWebViewController 的 `requiresNativeApplicationZoom` — 按后端能力选择缩放策略。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:434`
- `NativeWebViewZoom` — 保留应用缩放与页面缩放两个因子并序列化原生更新。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `WebView2` — Windows 上直接向 Windows 引擎提供合成视觉。 `apps/flutter/app/tool/windows_native_composition_probe.dart:102`
- `OperitSafeWebView` — iOS 后端在 UIKit 布局前校验有限的 frame 与 bounds 值。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:21`
- 主入口（Impeller）：LazyRenderingConfig 的 Make。 `apps/flutter/app/.fvmrc:2`
- 主入口（WebView）：`WebViewScaleScope`。 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- 数据流向（Impeller）：目标分配失败 → 帧失败状态保留到最终提交 → 画面录制失败时不执行最终屏幕拷贝或 onscreen 提交，后续帧重新申请资源。 `apps/flutter/app/.fvmrc:2`
- 数据流向（WebView）：应用缩放与页面缩放按乘积作用于内容，原生覆盖后端向原生页面 API 发送 `applicationZoom * pageZoom`。 `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`

## 核心机制

### Impeller 渲染目标失败（历史记录，引擎源码不在本仓库）

- 历史崩溃对应 SDK 为 3.41.10-ohos-0.0.2-beta.operit.4，维护仓库为 AAswordman/flutter-ohos；当前 .fvmrc 已钉 3.41.10-ohos-0.0.2-beta.operit.25.4。 `apps/flutter/app/.fvmrc:2`
- 两份崩溃报告的时间为 2026-10-25 09:19:46 和 10:18:21（北京时间）。 `apps/flutter/app/.fvmrc:2`
- 框架源码基线为 71107f9b0c7303f49107294f1bc1025d42a28ac0，引擎 ABI pin 为 42d3d75a56efe1a2e9902f52dc8006099c45d937。 `apps/flutter/app/.fvmrc:2`
- 原实现对活动通道和颜色纹理执行 FML_CHECK，目标创建在纹理分配失败后返回空目标，调用者直接将其压入活动通道栈，后续覆盖范围查询触发进程级终止。 `apps/flutter/app/.fvmrc:2`
- 反汇编确认相对地址 0x3a8c60 调用致命日志析构，返回地址 0x3a8c64 对应报告中的函数偏移 +712，该分支使用源码行号 1421 与断言字符串 back_texture 和 Context is valid:，因此确认为空纹理断言而非空通道栈断言。 `apps/flutter/app/.fvmrc:2`
- 具体哪次分配失败、为何失败仍缺少设备侧日志，这两份报告不能直接判定为系统 OOM。 `apps/flutter/app/.fvmrc:2`
- 直接删除断言不足以解决问题，同一目标稍后还会用于背景覆盖优化、SaveLayer 合成以及最终画面提交，其中有直接解引用纹理的路径。 `apps/flutter/app/.fvmrc:2`
- LazyRenderingConfig 的 Make 统一检查目标、颜色纹理、深度和模板附件，构造函数私有化，根目标、离屏根目标、SaveLayer 和回切屏幕目标只在验证后入栈，根目标的深度或模板附件分配失败立即拒绝该帧。 `apps/flutter/app/.fvmrc:2`
- SaveLayer 失败使用现有的 SkipUntilMatchingRestore 平衡嵌套的 Save/Restore，失败目标不会覆盖有效的父目标，帧失败状态保留到最终提交。 `apps/flutter/app/.fvmrc:2`
- 整屏颜色覆盖优化复用已经验证的目标，只重建录制上下文，删除原先绕过统一创建入口的“弹栈再直接构造”路径，目标所有权收进配置内部。 `apps/flutter/app/.fvmrc:2`
- GetLocalCoverageLimit 在没有有效目标时返回空覆盖范围。 `apps/flutter/app/.fvmrc:2`
- Canvas 的 EndReplay、CanvasDlDispatcher 的 FinishRecording 和 RenderToTarget 传递失败结果，DisplayListToTexture 对失败返回空纹理，画面录制失败时不执行最终屏幕拷贝或 onscreen 提交。 `apps/flutter/app/.fvmrc:2`
- Metal 的现有调用方在 RenderToTarget 返回 false 时停止本次提交，后续帧可重新申请资源。 `apps/flutter/app/.fvmrc:2`
- 最终拷贝和 mipmap 生成检查命令缓冲区、pass 创建及编码结果，失败的编码不在上下文析构时重试。 `apps/flutter/app/.fvmrc:2`
- 原生回归用例使用真实后端单独注入离屏渲染目标分配失败，用例为 FailedRootReadbackTargetDoesNotAbortAndNextFrameRecovers、FailedSaveLayerPreservesNestedSaveRestoreAndReportsFrameFailure、InvalidRenderTargetReturnsFrameFailureRatherThanSuccess、LazyRenderPassRejectsMissingAttachments、FullCoverageDrawRestartsValidatedPass。 `apps/flutter/app/.fvmrc:2`
- 测试同时检查失败后缓存 Start/End 成对、嵌套恢复到正确栈深度、允许分配后下一帧恢复，另有用例覆盖整屏绘制丢弃旧命令后继续绘制。 `apps/flutter/app/.fvmrc:2`
- macOS arm64 原生引擎测试目标已完整编译。 `apps/flutter/app/.fvmrc:2`
- 新增 5 项用例在真实 Metal 后端全部通过（952 ms）。 `apps/flutter/app/.fvmrc:2`
- 相关 SaveLayer、Backdrop、AdvancedBlend、Canvas 和渲染目标用例共 69 项，其中 68 项在默认模式通过，1 项需要原生绘制窗口，随后启用窗口独立运行通过。 `apps/flutter/app/.fvmrc:2`
- iOS arm64 模拟器引擎已完整编译，UUID 为 E2BA6AAA-67CC-3183-8B29-05527BFFCB0C。 `apps/flutter/app/.fvmrc:2`
- App 已用隔离 SDK 的新引擎成功构建并启动，截图可见正常的初始页面，安装包内 Flutter 二进制 UUID 与新引擎一致，App 进程保持运行。 `apps/flutter/app/.fvmrc:2`
- 尚未验证 iOS 16 真机，也未构建本次修复的真机 Release 引擎。 `apps/flutter/app/.fvmrc:2`
- 本机为 Xcode 27 SDK，下载的 LLVM 21 链接器不认识新 SDK 的 arm64e.x1 TAPI 记录，隔离工具链改用 Xcode 链接器。 `apps/flutter/app/.fvmrc:2`
- 编译驱动仅对旧编译器不认识的 SDK 属性保留警告，其他警告仍作为错误。 `apps/flutter/app/.fvmrc:2`
- 定制引擎原有 iOS 平台配置缺少 is_qnx = false，在构建层补齐，Metal 格式转换对该分支新增且未支持的 kB10G10R10A2UNorm 显式返回 Invalid，图片解码器中已无调用的 kShouldUseMallocDeviceBuffer 常量被删除。 `apps/flutter/app/.fvmrc:2`
- 上述三处属于原有源码构建缺口，不改变应用业务逻辑。 `apps/flutter/app/.fvmrc:2`
- 本地引擎源码位于 tools/release/work/impeller-engine-sdk 的 codex/impeller-render-target-failure 分支，修复提交为 9212bcc3d21（本地提交，尚未推送）。 `apps/flutter/app/.fvmrc:2`
- 修改 C++ 源码或热重载不会改变 App 内的 Flutter 引擎。 `apps/flutter/app/.fvmrc:2`
- 必须使用同一基线重新构建 iOS 引擎，验证模拟器与真机发布产物，再接入 SDK 的固定版本缓存来源。 `apps/flutter/app/.fvmrc:2`
- 历史记录时 .operit.4 仍使用原 iOS 引擎；当前 pin 已前进到 .operit.25.4，新树无证据确认该渲染目标失败修复是否已随之接入，不能宣称 App 已修复。 `apps/flutter/app/.fvmrc:2`
- 本地验证仅将新模拟器引擎放入隔离 SDK 缓存，工程 .fvmrc 和正式 SDK 的制品来源没有切换。 `apps/flutter/app/.fvmrc:2`
- 历史记录时该修复尚未接入正式构建，也未发布 TestFlight 构建；当前 SDK pin 为 .operit.25.4，该渲染目标失败修复的接入状态无新树证据。 `apps/flutter/app/.fvmrc:2`
- Flutter 应用支持 Android、iOS、macOS、Windows、Linux、OHOS 和 Web。 `apps/flutter/app/.fvmrc:3`
- 应用缩放与各浏览器的页面缩放相互独立，视觉上内容按两者乘积缩放，应用缩放回到 1x 时不得重置浏览器已选的页面缩放。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:37`
- `WebViewScaleScope` 提供应用缩放而不改变宿主 DPR。 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- PlatformWebViewController 的 `requiresNativeApplicationZoom` 按后端能力选择策略，而非共享 widget 里的 macOS 专属分支。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:434`
- iOS / WKWebView 使用 Flutter/UIKit 合成，页面缩放走 WKWebView pageZoom，使用已有的 UIKit platform-view 映射。 `apps/flutter/thirdparty/webview_flutter_wkwebview/lib/src/webkit_webview_controller.dart:803`
- Android / WebView 使用 Flutter platform-view 合成，页面缩放走已有的 WebView zoom API，使用已有的 platform-view 输入映射。 `apps/flutter/thirdparty/webview_flutter_android/lib/src/android_webview_controller.dart:743`
- Windows / WebView2 使用 Flutter/native 合成，页面缩放走 WebView2 zoom factor，指针转发使用 Flutter 本地坐标。 `apps/flutter/thirdparty/webview_all_windows/lib/src/windows_webview_controller.dart:1219`
- OHOS / ArkWeb 默认使用原生显示合成（`displayWithHybridComposition` 默认 true），ArkWeb 留在 ArkUI 显示与输入树中直接接收触摸、鼠标与滚轮输入，页面缩放仍走经由 per-engine bridge 的主 frame CSS zoom。 `apps/flutter/thirdparty/webview_all_ohos/lib/src/ohos_webview_controller.dart:1608`
- Web / iframe 使用 Flutter/DOM 合成，页面缩放走裁剪、反向定尺寸并缩放的 iframe，浏览器 DOM 变换映射指针输入，含跨源 frame。 `apps/flutter/thirdparty/webview_all_web/lib/src/web_webview_controller.dart:171`
- 原生覆盖后端在视口周围抵消应用绘制缩放，按显示尺寸布局视口，向原生页面 API 发送 `applicationZoom * pageZoom`。 `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- `NativeWebViewZoom` 保留两个因子、校验输入并序列化原生更新，同一 widget 结构在所有缩放下保留，避免重建 platform view。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- 合成后端保留应用绘制缩放，把应用因子再发给页面 API 会导致内容缩放两次，因此其能力标志保持 false。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:434`
- iframe 页面缩放实现不检查嵌入文档，在跨源内容和 `JavaScript` 禁用时均可工作。 `apps/flutter/thirdparty/webview_all_web/lib/src/web_webview_controller.dart:166`
- 较旧的 `ArkWeb` SDK 缺少绝对原生浏览器缩放 API，OHOS 页面缩放桥接因此在应用的 JavaScript 启用浏览器中使用整页 CSS zoom。 `apps/flutter/thirdparty/webview_all_ohos/ohos/src/main/ets/com.abandoft.webview_all_ohos/PageZoomScript.ts:1`
- OHOS 桥接把主 frame 的 document-start 脚本与用户脚本分开保留，对当前文档应用缩放，重置时恢复预先存在的内联根缩放，应用缩放本身不需要页面 JavaScript。 `apps/flutter/thirdparty/webview_all_ohos/ohos/src/main/ets/com.abandoft.webview_all_ohos/WebViewPlatformView.ets:407`
- 后备存储使用预乘 alpha 的 DXGI swapchain，原生浏览器显示使用合成视觉，不用 Flutter Texture 或连续屏幕捕获。 `apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.h:220`
- ANGLE 保持帧缓冲方向，`DirectComposition` 按 Flutter 由后向前的绘制顺序以 AddVisual(visual, FALSE, nullptr) 追加层。 `apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.h:220`
- Windows 上 Flutter 对话框与模态屏障必须覆盖浏览器并拦截指针输入。 `apps/flutter/app/tool/windows_native_composition_probe.dart:102`
- SDK 版本钉在 apps/flutter/app/.fvmrc，SDK 与应用命令在 apps/flutter/app 下运行。 `apps/flutter/app/.fvmrc:2`
- Windows release 构建命令为 fvm flutter build windows --release --no-pub，SDK 安装为 fvm install --skip-pub-get。 `BUILDING.md:635`
- iOS 后端使用 `OperitSafeWebView` 在 UIKit 布局前校验有限的 frame 与 bounds 值。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:21`
- 无效几何禁用受影响的原生视图，`CALayerInvalidGeometry` 在 Objective-C 边界隔离，并在布局调用结束后经已有的导航错误通道上报一次。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:129`
- 失败的视图不再布局或复用。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:139`
- 维护检查在 apps/flutter/app 下运行 fvm flutter test test/application_zoom_webview_test.dart test/windows_native_composition_test.dart。 `apps/flutter/app/test/application_zoom_webview_test.dart:1`
- 维护检查还运行 fvm flutter test test/webview_zoom_browser_test.dart --platform chrome。 `apps/flutter/app/test/webview_zoom_browser_test.dart:1`
- windows_native_composition_probe.dart 是独立的验收夹具，覆盖裁剪、顺序、对话框与指针路由。 `apps/flutter/app/tool/windows_native_composition_probe.dart:8`
- webview_zoom.test.mjs 检查脚本与通道契约。 `tools/tests/webview_zoom.test.mjs:1`
- 引擎或 SDK 变更后，原生渲染、IME 与手势行为须在相应设备上检查。 `apps/flutter/app/test/application_zoom_webview_test.dart:1`

## 关键符号

- LazyRenderingConfig — 统一检查目标、颜色纹理、深度和模板附件，构造函数私有化。 `apps/flutter/app/.fvmrc:2`
- GetLocalCoverageLimit — 没有有效目标时返回空覆盖范围。 `apps/flutter/app/.fvmrc:2`
- SkipUntilMatchingRestore — SaveLayer 失败时平衡嵌套 Save/Restore 的已有机制。 `apps/flutter/app/.fvmrc:2`
- Canvas 的 EndReplay — 传递失败结果。 `apps/flutter/app/.fvmrc:2`
- CanvasDlDispatcher 的 FinishRecording — 传递失败结果。 `apps/flutter/app/.fvmrc:2`
- RenderToTarget — 传递失败结果；返回 false 时 Metal 调用方停止本次提交。 `apps/flutter/app/.fvmrc:2`
- DisplayListToTexture — 对失败返回空纹理。 `apps/flutter/app/.fvmrc:2`
- `WebViewScaleScope` — 提供应用缩放而不改变宿主 DPR。 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- PlatformWebViewController 的 `requiresNativeApplicationZoom` — 按后端能力选择缩放策略。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:434`
- `NativeWebViewZoom` — 保留两个因子、校验输入并序列化原生更新。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `WebView2` — Windows 上直接向 Windows 引擎提供合成视觉。 `apps/flutter/app/tool/windows_native_composition_probe.dart:102`
- `DirectComposition` — 按 Flutter 由后向前的绘制顺序追加层。 `apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.h:220`
- `OperitSafeWebView` — iOS 后端在 UIKit 布局前校验有限的 frame 与 bounds 值。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:21`
- windows_native_composition_probe.dart — 独立的验收夹具，覆盖裁剪、顺序、对话框与指针路由。 `apps/flutter/app/tool/windows_native_composition_probe.dart:8`

## 调用链

1. 崩溃链（iOS）：纹理分配失败 → 目标创建返回空目标 → 调用者将其压入活动通道栈 → 覆盖范围查询触发进程级终止。 `apps/flutter/app/.fvmrc:2`
2. 修复入口：LazyRenderingConfig 的 Make 统一检查目标、颜色纹理、深度和模板附件，根目标、离屏根目标、SaveLayer 和回切屏幕目标只在验证后入栈。 `apps/flutter/app/.fvmrc:2`
3. 失败传导：SaveLayer 失败使用现有的 SkipUntilMatchingRestore 平衡嵌套的 Save/Restore，失败目标不会覆盖有效的父目标，帧失败状态保留到最终提交。 `apps/flutter/app/.fvmrc:2`
4. 失败收尾：GetLocalCoverageLimit 在没有有效目标时返回空覆盖范围，画面录制失败时不执行最终屏幕拷贝或 onscreen 提交。 `apps/flutter/app/.fvmrc:2`
5. 提交控制：Metal 的现有调用方在 RenderToTarget 返回 false 时停止本次提交，后续帧可重新申请资源。 `apps/flutter/app/.fvmrc:2`
6. 验证：新增 5 项用例在真实 Metal 后端全部通过（952 ms），相关用例共 69 项，其中 68 项在默认模式通过，1 项需要原生绘制窗口，随后启用窗口独立运行通过。 `apps/flutter/app/.fvmrc:2`
7. 接入：修改 C++ 源码或热重载不会改变 App 内的 Flutter 引擎，必须使用同一基线重新构建 iOS 引擎，验证模拟器与真机发布产物，再接入 SDK 的固定版本缓存来源。 `apps/flutter/app/.fvmrc:2`
8. Windows 合成链：`WebView2` 直接向 Windows 引擎提供合成视觉 → Flutter platform-view 层决定放置、变换、裁剪与绘制顺序 → 后备存储使用预乘 alpha 的 DXGI swapchain。 `apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.h:220`
9. Windows 绘制顺序：ANGLE 保持帧缓冲方向，`DirectComposition` 按 Flutter 由后向前的绘制顺序以 AddVisual(visual, FALSE, nullptr) 追加层。 `apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.h:220`
10. Windows 构建命令：fvm install --skip-pub-get → fvm flutter build windows --release --no-pub。 `BUILDING.md:635`
11. 维护检查链：fvm flutter test test/application_zoom_webview_test.dart test/windows_native_composition_test.dart，再运行 fvm flutter test test/webview_zoom_browser_test.dart --platform chrome。 `apps/flutter/app/test/application_zoom_webview_test.dart:1`

## 来源

- `apps/flutter/app/.fvmrc`（4 行）— 当前 Flutter SDK pin（.operit.25.4），历史 Impeller 崩溃（.operit.4）锚到此。`apps/flutter/app/.fvmrc:2`
- `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md`（37 行）— macOS 原生覆盖缩放与 pageZoom 合成。`apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart`（49 行）— 应用缩放与页面缩放双因子合成。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `apps/flutter/app/tool/windows_native_composition_probe.dart`（150 行）— Windows 原生合成验收夹具。`apps/flutter/app/tool/windows_native_composition_probe.dart:8`
- `BUILDING.md`（1014 行）— Windows 构建命令与 SDK pin 说明。`BUILDING.md:635`
- 历史说明：原 seed 文档 docs/flutter-impeller-render-target-failure.md、docs/webview-rendering.md 已在上游基线 7fbfa2b 删除；Impeller 部分为历史记录、引擎源码不在本仓库，WebView 部分已改锚现行后端源码。`apps/flutter/app/.fvmrc:2`
- 范围说明：Impeller 崩溃证据来自 iOS，修复位于引擎共享层；本页不含 macOS 或 Linux 专属的 Impeller 故障步骤，也不含桌面端 WebView 崩溃日志类排障步骤。`apps/flutter/app/.fvmrc:2`
