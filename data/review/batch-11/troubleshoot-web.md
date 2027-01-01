---
title: 排障·Web 与 Web Access
module: dev
platforms: [all]
sources: 3
date: 2026-11-11
---

## 概述

- 本页回答三个问题：Web Access 如何部署与访问、浏览器 Host 与 WebAssembly 运行时的能力边界是什么、Web 端与桌面端渲染差异如何排查。 `apps/flutter/app/web/README.md:1`
- Web Access 前端边界由 apps/flutter/app/web/ 目录拥有，该目录是 `web.operit.app` 的标准 Flutter Web 入口目录。 `apps/flutter/app/web/README.md:49`
- 浏览器执行属于运行时宿主，会话是否存在不由工作区是否打开决定。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:20`
- Flutter 应用支持 Android、iOS、macOS、Windows、Linux、OHOS 与 Web，应用缩放与各浏览器的页面缩放相互独立。 `apps/flutter/app/.fvmrc:3`
- Web Access 部分引自存活的 apps/flutter/app/web/README.md；WebView 与浏览器会话部分已改锚现行源码。 `apps/flutter/app/web/README.md:1`

## AI 速览

- `web.operit.app` — Web Access 部署域名，部署服务器或反向代理必须发出三个跨域隔离头。 `apps/flutter/app/web/README.md:16`
- `web_dev_config.yaml` — Flutter 开发服务器配置，配置内置开发服务器 `http://127.0.0.1:4835` 并发送三个跨域隔离头。 `apps/flutter/app/web/README.md:20`
- `operit2 cli web open` — 打开 `https://web.operit.app/` 的入口，不启动本地服务器，不把凭据放进 URL。 `apps/flutter/app/web/README.md:58`
- `runtime/src/` — TypeScript 源码及其编译器配置。 `apps/flutter/app/web/README.md:52`
- `runtime/generated/` — 生成的 JavaScript/WASM 产物与 v86 客户机运行时。 `apps/flutter/app/web/README.md:53`
- `runtime/vendor/` — MessagePack 等第三方静态文件。 `apps/flutter/app/web/README.md:55`
- `WebViewScaleScope` — 在不改变宿主 DPR 的情况下提供应用缩放。 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- PlatformWebViewController.requiresNativeApplicationZoom — 按后端能力选择缩放策略。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- `NativeWebViewZoom` — 保留应用缩放与页面缩放两个因子，校验输入并序列化原生更新。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `OperitSafeWebView` — iOS 后端在 UIKit 布局前校验有限的 frame 与 bounds 值。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:21`
- `RuntimeBrowserOwnerSurfaceHost` — 为每个存活会话保留一个真实 WebView，始终位于全局宿主。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:13`
- `WorkspaceBrowserSurface` — 普通浏览器与临时网页访问共用的展示入口。 `apps/flutter/app/lib/ui/features/chat/components/workspace/browser/surface/WorkspaceBrowserSurface.dart:10`
- `RuntimeWebVisitSession` — 收到请求时直接创建会话并开始加载、检测与提取。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:15`
- `visit_web` — 总执行期限 45 秒的临时网页访问工具。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:66`
- 主入口：开发运行从 `apps/flutter/app` 执行 `fvm flutter run -d edge`；已部署访问走 https://web.operit.app/。 `apps/flutter/app/web/README.md:28`
- 数据流向：browser_* 工具 → `BrowserAutomationBridge` → `RuntimeBrowserOwnerHost` → `RuntimeBrowserOwner` 持有的 WebViewController。 `core/crates/tool/services/src/tools/defaultTool/standard/StandardBrowserAutomationTools.rs:13` `core/crates/runtime/application/src/services/RuntimeHostInteractionService.rs:1014` `apps/flutter/app/lib/core/host/RuntimeHostInteractionSubscriber.dart:56` `apps/flutter/app/lib/core/browser/BrowserAutomationBridge.dart:10` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerHost.dart:26` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart:148` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwner.dart:64`
- 数据流向：`visit_web` 工具 → WebVisitBridge → `RuntimeWebVisitSession` → `BrowserSessions` 协议。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:15`

## 核心机制

### Web Access 部署与访问

- 部署服务器必须为每个应用资产发送三个跨域隔离头。 `apps/flutter/app/web/README.md:8`
- 运行时的同步 Host 通道与插件工作线程需要在安全的跨域隔离浏览器上下文中使用 `SharedArrayBuffer`，启动时在取得运行时所有权前检查这些前提条件。 `apps/flutter/app/web/README.md:6`
- 三个头是 `Cross-Origin-Opener-Policy: same-origin`、`Cross-Origin-Embedder-Policy: require-corp`、`Cross-Origin-Resource-Policy: same-origin`。 `apps/flutter/app/web/README.md:11`
- `web.operit.app` 的部署服务器或反向代理必须发出这三个头。 `apps/flutter/app/web/README.md:16`
- CLI 对外暴露的 Link Access 服务器不提供 Web 前端。 `apps/flutter/app/web/README.md:16`
- 跨域隔离头只启用跨域隔离，不开放对远程 API 的无限制 CORS 访问，远程 API 服务器仍须通过自身 CORS 策略授权开发源。 `apps/flutter/app/web/README.md:42`
- `web_dev_config.yaml` 只配置 Flutter 开发服务器，已部署的托管须独立发送这些头。 `apps/flutter/app/web/README.md:44`
- FVM 锁定的 Flutter SDK 原生读取 Flutter 应用根目录的 `web_dev_config.yaml`。 `apps/flutter/app/web/README.md:20`
- `web_dev_config.yaml` 配置内置开发服务器 `http://127.0.0.1:4835`，并发送三个跨域隔离头。 `apps/flutter/app/web/README.md:21`
- Flutter Web 开发不需要单独的 Node 进程或代理端口。 `apps/flutter/app/web/README.md:23`
- 从 `apps/flutter/app` 运行 `fvm flutter run -d edge` 启动 Edge 开发运行。 `apps/flutter/app/web/README.md:28`
- Chrome 开发运行使用 `fvm flutter run -d chrome`。 `apps/flutter/app/web/README.md:31`
- 手动打开浏览器时使用 `fvm flutter run -d web-server`，然后打开 `http://127.0.0.1:4835`。 `apps/flutter/app/web/README.md:32`
- edge、chrome、web-server 三种设备共享同一原生服务器配置，Flutter 调试连接与热重载直接使用该源。 `apps/flutter/app/web/README.md:33`
- VS Code 里从 Run and Debug 选择 `Operit2 Debug: Web (isolated)` 并按 F5，经 FVM Flutter SDK 启动 Edge，无需预启动代理任务。 `apps/flutter/app/web/README.md:36`
- 原生应用与 CLI 不打包、不提供 apps/flutter/app/web/ 目录。 `apps/flutter/app/web/README.md:57`
- 设置入口与 `operit2 cli web open` 打开 `https://web.operit.app/`，不启动本地服务器，不把凭据放进 URL。 `apps/flutter/app/web/README.md:58`
- 连接另一台设备是独立的节点监听/配对操作，不是 Web Access 服务器生命周期。 `apps/flutter/app/web/README.md:59`
- 独立浏览器运行时保存在 `runtime/` 下并按用途拆分：`runtime/src/` 含 TypeScript 源码及编译器配置，`runtime/generated/` 含生成的 JavaScript/WASM 产物与 v86 客户机运行时，`runtime/vendor/` 含 MessagePack 等第三方静态文件。 `apps/flutter/app/web/README.md:52`

### 浏览器 Host 与 WebAssembly 运行时能力边界

- 浏览器执行属于运行时宿主，会话是否存在不由工作区是否打开决定。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:20`
- 通用浏览器使用现有会话协议；Android 的 `visit_web` 由进程级原生 Host 执行，工作区通过平台能力接口直接展示同一个 WebView；其他宿主继续使用运行时浏览器会话。 `hosts/android/src/web_visit.rs:6` `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:66`
- Core 会话及事件协议没有添加 Android 专用操作。 `core/crates/runtime/application/src/services/RuntimeBrowserService.rs:147`
- `RuntimeBrowserOwnerSurfaceHost` 为每个存活会话保留一个真实 WebView，始终位于全局宿主，打开、隐藏、切换工作区不迁移它的 Element，不重建平台视图。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:13`
- `WorkspaceBrowserSurface` 是普通浏览器与临时网页访问共用的展示入口，原生展示提供 RuntimeBrowserSurfaceTarget 锚点，Web 展示继续使用已有的合成画面传输。 `apps/flutter/app/lib/ui/features/chat/components/workspace/browser/surface/WorkspaceBrowserSurface.dart:10`
- 锚点通过 RenderObject 的 attach、layout、detach 发布展示位置与大小，RetainedPage 隐藏嵌套页面时即使 widget 未 dispose 也释放锚点，恢复时重新提供锚点，不依赖休眠子树完成构建。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSurfaceRegistry.dart:7`
- `RuntimeBrowserSurface` 在相同挂载位置跟随锚点，没有锚点时禁用绘制、触摸与语义，但保留 WebView 及最后的非零视口，首次后台创建使用宿主视口，不使用屏幕外 1×1 布局。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSurface.dart:8`
- 锚点只表达展示权，不表达会话存活权，显式关闭会话才销毁浏览器，多个展示锚点使用最后注册的存活锚点，释放后可回到先前锚点。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSurfaceRegistry.dart:19`
- TTS 与运行时浮层位于浏览器宿主之上，避免全局浏览器展示覆盖应用浮层。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:13`
- 创建浏览器会话时，宿主打开标签的操作直接返回该标签的会话 ID，运行时按这个 ID 返回对应会话。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart:241`
- 并发创建与宿主尚未挂载时排队的创建各自保留返回值与错误。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart:247`
- 请求归属不得通过全局新增会话列表或当前活动标签推断，否则两个访问会绑定到同一会话，并在其中一个完成清理时影响另一个。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart:241`
- `RuntimeWebVisitSession` 在收到请求时直接创建会话并开始加载、检测与提取，工作区展示回调尚未注册或已被移除时执行仍可完成，后注册的工作区可以展示仍在执行的访问，展示失败只记录日志。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:15`
- 工作区观察任务状态并提供手动提取、取消等操作，不拥有定时器、加载过程或工具返回的 Completer，工作区销毁不取消任务。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitRegistry.dart:13`
- 用户明确关闭访问标签才取消该请求，正常完成、失败与取消都会关闭临时会话，创建请求迟到时也会关闭已经失去任务所有者的会话。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:108`
- `visit_web` 总执行期限为 45 秒，单次脚本与清理分别最多 10 秒，为 Rust 宿主现有的 60 秒请求期限留出返回时间。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:66`
- 脚本等待同时观察任务完成，取消时释放本地超时，事件订阅取消与会话关闭同时发起，避免互相等待。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:88`
- `browser_wait_for` 的文本条件由宿主进行限时轮询，不依赖页面内定时器或原生 WebView 对 Promise 返回值的处理。 `hosts/common/chromium_browser.rs:674`
- 宿主交互订阅并发处理请求，`visit_web` 等待期间仍可处理它发起的浏览器会话命令。 `core/crates/runtime/application/src/services/RuntimeHostInteractionService.rs:1014` `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:66`
- Web Host 的完整实现见 [[host-web|Web/WASM Host]]，桌面端排障见 [[troubleshoot-desktop|排障·桌面端（Windows / macOS / Linux）]]。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:13`

### Web 端与桌面端渲染差异排查

- 应用缩放与各浏览器的页面缩放相互独立，视觉上内容按两者乘积缩放，应用缩放回到 1x 时不得重置浏览器已选的页面缩放。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:37`
- `WebViewScaleScope` 在不改变宿主 DPR 的情况下提供应用缩放。 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- PlatformWebViewController.requiresNativeApplicationZoom 按后端能力选择策略，不是共享 widget 里的 macOS 专属分支。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- macOS / WKWebView 后端使用未缩放原生视口加原生内容缩放，页面缩放用 WKWebView pageZoom，AppKit 使用仅平移的原生帧。 `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- Linux / WebKitGTK 后端使用未缩放原生视口加原生内容缩放，页面缩放用 WebKitGTK zoom level，GTK 收到仅平移的帧，不做不支持的缩放隐藏。 `apps/flutter/thirdparty/webview_all_linux/lib/src/linux_webview_controller.dart:831`
- iOS / WKWebView 后端使用 Flutter/UIKit 合成，页面缩放用 WKWebView pageZoom，输入映射沿用已有 UIKit 平台视图映射。 `apps/flutter/thirdparty/webview_flutter_wkwebview/lib/src/webkit_webview_controller.dart:828`
- Android / WebView 后端使用 Flutter 平台视图合成，页面缩放用已有 WebView zoom API，输入映射沿用已有平台视图输入映射。 `apps/flutter/thirdparty/webview_flutter_android/lib/src/android_webview_controller.dart:767`
- Windows / WebView2 后端使用 Flutter/原生合成，页面缩放用 WebView2 zoom factor，指针转发使用 Flutter 本地坐标。 `apps/flutter/thirdparty/webview_all_windows/lib/src/windows_webview_controller.dart:1276`
- OHOS / ArkWeb 后端默认使用纹理合成（`displayWithHybridComposition` 默认 false），由 Flutter 合成 WebView 纹理、内容可位于 Flutter 浮层之下；原生显示合成仍可经 `displayWithHybridComposition` 启用，启用时 ArkWeb 留在 ArkUI 显示与输入树中直接接收触摸、鼠标与滚轮输入。页面缩放仍经每引擎桥接用主帧 CSS zoom。 `apps/flutter/thirdparty/webview_all_ohos/lib/src/ohos_webview_controller.dart:1623`
- Web / iframe 后端使用 Flutter/DOM 合成，页面缩放用裁剪、反向定尺寸并缩放的 iframe，浏览器 DOM 变换映射指针输入，含跨域帧。 `apps/flutter/thirdparty/webview_all_web/lib/src/web_webview_controller.dart:171`
- 原生覆盖后端在视口周围抵消应用绘制缩放，按显示尺寸布局视口，并把 `applicationZoom * pageZoom` 发给原生页面 API。 `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- `NativeWebViewZoom` 保留应用缩放与页面缩放两个因子，校验输入并序列化原生更新，同一 widget 结构在所有缩放下保持不变，避免重建平台视图。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- 合成后端保留应用绘制缩放，把应用因子再发给页面 API 会导致内容缩放两次，因此其能力标志保持 false。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- iframe 页面缩放实现不检查嵌入文档，支持跨域内容与禁用 JavaScript 的页面。 `apps/flutter/thirdparty/webview_all_web/lib/src/web_webview_controller.dart:166`
- 较旧的 ArkWeb SDK 缺少绝对原生浏览器缩放 API，OHOS 页面缩放桥因此对应用的 JavaScript 已启用浏览器使用整页 CSS zoom。 `apps/flutter/thirdparty/webview_all_ohos/ohos/src/main/ets/com.abandoft.webview_all_ohos/PageZoomScript.ts:1`
- OHOS 页面缩放桥把主帧 document-start 脚本与用户脚本分开保留，对当前文档应用缩放，重置时恢复已有的内联根缩放。 `apps/flutter/thirdparty/webview_all_ohos/ohos/src/main/ets/com.abandoft.webview_all_ohos/WebViewPlatformView.ets:407`
- 应用缩放本身不要求页面 JavaScript。 `apps/flutter/thirdparty/webview_all_ohos/ohos/src/main/ets/com.abandoft.webview_all_ohos/WebViewPlatformView.ets:407`
- WebView2 直接向 Windows 引擎提供合成视觉，Flutter 平台视图层决定放置、变换、裁剪与绘制顺序。 `apps/flutter/app/tool/windows_native_composition_probe.dart:102`
- Windows 后备存储使用预乘 alpha 的 DXGI 交换链，原生浏览器显示使用合成视觉，不用 Flutter Texture，不做连续屏幕捕获。 `apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.h:220`
- ANGLE 保持帧缓冲方向，DirectComposition 按 Flutter 由后向前的绘制顺序用 AddVisual(visual, FALSE, nullptr) 追加图层。 `apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.h:220`
- Flutter 对话框与模态屏障必须覆盖浏览器并拦截指针输入。 `apps/flutter/app/tool/windows_native_composition_probe.dart:102`
- iOS 后端用 `OperitSafeWebView` 在 UIKit 布局前校验有限的 frame 与 bounds 值。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:21`
- 无效几何尺寸会禁用受影响的原生视图，`CALayerInvalidGeometry` 在 Objective-C 边界隔离，并在布局调用结束后经已有导航错误通道上报一次。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:129`
- 失败的 iOS 视图不再布局、不再复用。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:139`
- 引擎或 SDK 变更后，原生渲染、IME 与手势行为必须在对应设备上检查。 `apps/flutter/app/test/application_zoom_webview_test.dart:1`
- Flutter 测试验证共享生命周期与控制器契约，各平台真实 WebView 的渲染、输入与后台行为仍需设备验证。 `apps/flutter/app/test/core/browser/runtime_browser_session_creation_test.dart:1`

### 维护检查命令

- SDK 版本锁定在 apps/flutter/app/.fvmrc（`3.41.10-ohos-0.0.2-beta.operit.25.12`），SDK 与应用命令从 apps/flutter/app 运行。 `apps/flutter/app/.fvmrc:2`
- Windows release 构建命令为 fvm flutter build windows --release --no-pub，SDK 安装为 fvm install --skip-pub-get。 `BUILDING.md:635`
- 维护检查命令是 fvm flutter test test/application_zoom_webview_test.dart test/windows_native_composition_test.dart，从 apps/flutter/app 运行。 `apps/flutter/app/test/application_zoom_webview_test.dart:1`
- 浏览器端缩放检查命令是 fvm flutter test test/webview_zoom_browser_test.dart --platform chrome。 `apps/flutter/app/test/webview_zoom_browser_test.dart:1`
- windows_native_composition_probe.dart 是裁剪、排序、对话框与指针路由的独立验收夹具。 `apps/flutter/app/tool/windows_native_composition_probe.dart:8`
- webview_zoom.test.mjs 检查脚本与通道契约。 `tools/tests/webview_zoom.test.mjs:1`
- Flutter 测试覆盖并发创建的正序与逆序返回、排队创建及错误传播、未打开工作区的访问、延迟展示、展示异常、并发完成与取消、迟到创建、脚本无响应、嵌套休眠、视图实例保持和偏移后的触摸命中。 `apps/flutter/app/test/core/browser/runtime_browser_session_creation_test.dart:1`

## 关键符号

- `web.operit.app` — Web Access 部署域名。 `apps/flutter/app/web/README.md:16`
- `web_dev_config.yaml` — Flutter 开发服务器配置。 `apps/flutter/app/web/README.md:20`
- `operit2 cli web open` — 打开 `https://web.operit.app/` 的入口。 `apps/flutter/app/web/README.md:58`
- `runtime/src/` — TypeScript 源码及其编译器配置。 `apps/flutter/app/web/README.md:52`
- `runtime/generated/` — 生成的 JavaScript/WASM 产物与 v86 客户机运行时。 `apps/flutter/app/web/README.md:53`
- `runtime/vendor/` — MessagePack 等第三方静态文件。 `apps/flutter/app/web/README.md:55`
- `WebViewScaleScope` — 在不改变宿主 DPR 的情况下提供应用缩放。 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- PlatformWebViewController.requiresNativeApplicationZoom — 按后端能力选择缩放策略。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- `NativeWebViewZoom` — 保留两个缩放因子，校验输入并序列化原生更新。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `OperitSafeWebView` — iOS 后端校验有限 frame 与 bounds 值的视图。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:21`
- `CALayerInvalidGeometry` — iOS 几何异常，在 Objective-C 边界隔离并经导航错误通道上报一次。 `apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:129`
- `RuntimeBrowserOwnerSurfaceHost` — 为每个存活会话保留一个真实 WebView。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:13`
- `WorkspaceBrowserSurface` — 普通浏览器与临时网页访问共用的展示入口。 `apps/flutter/app/lib/ui/features/chat/components/workspace/browser/surface/WorkspaceBrowserSurface.dart:10`
- `RuntimeBrowserSurfaceTarget` — 原生展示提供的展示锚点。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSurfaceRegistry.dart:69`
- `RuntimeBrowserSurface` — 在相同挂载位置跟随锚点的展示面。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSurface.dart:8`
- `RuntimeWebVisitSession` — 收到请求时直接创建会话并开始加载、检测与提取。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:15`
- `RuntimeBrowserSessionRegistry` — browser_* 链路中的会话注册表。 `core/crates/tool/services/src/tools/defaultTool/standard/StandardBrowserAutomationTools.rs:13` `core/crates/runtime/application/src/services/RuntimeHostInteractionService.rs:1014` `apps/flutter/app/lib/core/host/RuntimeHostInteractionSubscriber.dart:56` `apps/flutter/app/lib/core/browser/BrowserAutomationBridge.dart:10` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerHost.dart:26` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart:148` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwner.dart:64`
- `RuntimeWebVisitRegistry` — visit_web 链路中的临时访问注册表。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitRegistry.dart:14`
- `BrowserSessions` — create / evaluate / events / close 协议。 `apps/flutter/app/lib/core/browser/BrowserSessions.dart:26`
- `browser_wait_for` — 文本条件由宿主限时轮询的等待工具。 `hosts/common/chromium_browser.rs:674`

## 调用链

1. 部署访问：部署服务器或反向代理为每个应用资产发送三个跨域隔离头 → 浏览器打开 https://web.operit.app/ → 启动时检查跨域隔离前提条件，取得运行时所有权后同步 Host 通道与插件工作线程使用 SharedArrayBuffer。 `apps/flutter/app/web/README.md:8`
2. 开发运行：从 `apps/flutter/app` 执行 fvm flutter run -d edge（或 -d chrome、-d web-server）→ `web_dev_config.yaml` 配置的内置服务器在 `http://127.0.0.1:4835` 发送三个跨域隔离头 → Flutter 调试连接与热重载使用该源。 `apps/flutter/app/web/README.md:21`
3. browser_* 工具 → `StandardBrowserAutomationTools` / `BrowserAutomationHost` → OwnerBrowserHosts / OwnerViewHosts → `RuntimeHostInteractionService` → `RuntimeHostInteractionSubscriber` → `BrowserAutomationBridge` → `RuntimeBrowserOwnerHost` → `RuntimeBrowserSessionRegistry` → `RuntimeBrowserOwner` 持有的 WebViewController。 `core/crates/tool/services/src/tools/defaultTool/standard/StandardBrowserAutomationTools.rs:13` `core/crates/runtime/application/src/services/RuntimeHostInteractionService.rs:1014` `apps/flutter/app/lib/core/host/RuntimeHostInteractionSubscriber.dart:56` `apps/flutter/app/lib/core/browser/BrowserAutomationBridge.dart:10` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerHost.dart:26` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart:148` `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwner.dart:64`
4. 其他宿主及 Android 独立模块发起的 `visit_web` → OwnerBrowserHosts / OwnerViewHosts → RuntimeHostInteractionService → RuntimeHostInteractionSubscriber → `WebVisitBridge` → RuntimeBrowserOwnerHost → `RuntimeWebVisitRegistry` / `RuntimeWebVisitSession` → `BrowserSessions`（create / evaluate / events / close 协议）→ `RuntimeBrowserService` → 同一个 RuntimeBrowserOwner；Android 通用 `visit_web` 改走 `AndroidWebVisitHost` → HostWebVisitManager 原生执行，PlatformWebVisitHost 观察状态并借用同一个 WebView 给工作区。 `core/crates/runtime/application/src/services/OwnerViewHosts.rs:30` `apps/flutter/app/lib/core/web_visit/WebVisitBridge.dart:8` `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitRegistry.dart:14` `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:15` `apps/flutter/app/lib/core/browser/BrowserSessions.dart:26` `core/crates/runtime/application/src/services/RuntimeBrowserService.rs:147` `hosts/android/src/web_visit.rs:6`
5. 展示链路：`RuntimeBrowserOwnerSurfaceHost` 为存活会话保留真实 WebView → WorkspaceBrowserSurface 经 RuntimeBrowserSurfaceTarget 锚点展示，原生展示用锚点，Web 展示用已有合成画面传输。 `apps/flutter/app/lib/core/host/browser/RuntimeBrowserOwnerSurfaceHost.dart:13`
6. 缩放链路（原生覆盖后端）：视口周围抵消应用绘制缩放，按显示尺寸布局视口 → `NativeWebViewZoom` 把 applicationZoom * pageZoom 发给原生页面 API。 `apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
7. 超时链路：`visit_web` 总期限 45 秒，单次脚本与清理分别最多 10 秒，为 Rust 宿主现有的 60 秒请求期限留出返回时间。 `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:66`

## 来源

- `apps/flutter/app/web/README.md`（78 行）：Web Access 部署、开发运行、运行时布局。`apps/flutter/app/web/README.md:1`
- `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md`（37 行）— macOS 原生覆盖缩放与 pageZoom 合成。`apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- `apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart`（634 行）— visit_web 执行、45 秒总期限与清理。`apps/flutter/app/lib/core/web_visit/RuntimeWebVisitSession.dart:15`
- `apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart`（1113 行）— 浏览器会话注册、排队创建与展示锚点。`apps/flutter/app/lib/core/host/browser/RuntimeBrowserSessionRegistry.dart:148`
- 历史说明：原 seed 文档 docs/webview-rendering.md、docs/browser-session-lifecycle.md 已在上游基线 7fbfa2b 删除，相关事实已改锚现行后端与会话源码。`apps/flutter/app/web/README.md:1`
