---
title: 工具展示语义与 WebView 渲染
module: theme
platforms: [android, ios, macos, windows, linux, ohos, web]
sources: [36]
date: 2026-11-11
---

## 概述

- 本页讲工具调用在界面上如何展示，以及 WebView 里应用缩放与页面缩放如何分开工作。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:1`
- 工具的展示信息由工具所有者声明，Core 在消息展示投影中传递，Flutter 负责渲染。`core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs:262`
- 工具名称、参数名称、运行平台和结果的自然语言文案都不用于推断展示语义。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:6`
- Flutter 应用支持 Android、iOS、macOS、Windows、Linux、OHOS 与 Web。`apps/flutter/app/README.md:15`
- 应用缩放与各浏览器的页面缩放相互独立。`apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- 视觉上内容按应用缩放与页面缩放的乘积缩放。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:38`
- 应用缩放回到 1x 时不重置浏览器已选的页面缩放。`apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:31`

## AI 速览

- `ToolResultMap` — 内置工具名到结果类型的映射，展示声明与工具名和结果类型放在一起。`core/crates/plugin/sdk/src/js_sdk/tool_types.rs:7`
- `tool_display` — 过程宏属性，解析各字段的 `display` 属性。`core/crates/plugin/sdk-macros/src/lib.rs:58`
- `BuiltinToolName` 的 `display` — 按工具名字符串精确查找展示声明，未声明的工具返回 `None`。`core/crates/plugin/sdk-macros/src/lib.rs:118`
- `ToolDisplayDeclaration` — 展示声明，含本地化 `label`、语义 `icon`、可选 `target_parameter` 与 `result_renderer`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:22`
- `ToolResultRenderer` — 结果视图选择器，取值为 `Directory`、`FileDiff` 与默认的 `Text`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:10`
- `PackageTool` — 插件工具声明，`display` 为可选字段。`core/crates/plugin/sdk/src/package.rs:130`
- `WebViewScaleScope` — 提供应用缩放的 `InheritedWidget`。`apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- `requiresNativeApplicationZoom` — 按后端能力选择缩放策略的开关，默认 `false`。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- `NativeWebViewZoom` — 组合页面缩放与应用缩放，用于无原生绘制缩放的视图。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `OperitSafeWebView` — iOS 的 `WKWebView` 子类，布局前校验有限几何值。`apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/include/OperitSafeWebView.h:11`
- 数据流向：工具所有者声明展示 → Core 传递声明与原生结果 → Flutter 按声明选视图并校验结构后渲染；应用缩放与页面缩放各自独立进入原生页面 API。`core/crates/tool/services/src/ConversationMarkupManager.rs:45`

## 核心机制

### 展示声明由谁写

- 内置工具的展示声明写在 SDK 的 `ToolResultMap` 字段上。`core/crates/plugin/sdk/src/js_sdk/tool_types.rs:7`
- `list_files` 的声明为 `action = "list"`、`icon = "folder"`、`target = "path"`、`result = "directory"`。`core/crates/plugin/sdk/src/js_sdk/tool_types.rs:22`
- 其中十二个 UI 工具字段：`ui_capabilities`、`list_windows`、`capture_ui_frame`、`focus_window`、`get_page_info`、`tap`、`long_press`、`click_element`、`set_input_text`、`press_key`、`scroll`、`swipe`，均未标注展示声明。`core/crates/plugin/sdk/src/js_sdk/tool_types.rs:8` `core/crates/plugin/sdk/src/js_sdk/tool_types.rs:19`
- `tool_display` 是 `operit_plugin_sdk_macros` 的过程宏属性，标注在 `ToolResultMap` 上。`core/crates/plugin/sdk/src/js_sdk/tool_types.rs:6`
- 宏生成的 `BuiltinToolName` 的 `display` 方法按工具名字符串精确匹配，未声明展示的工具返回 `None`。`core/crates/plugin/sdk-macros/src/lib.rs:118`
- `tool_display` 宏遇到未知的 `result` 取值时返回编译错误 `unknown result renderer`。`core/crates/plugin/sdk-macros/src/lib.rs:106`
- 插件工具的 `display` 是 `PackageTool` 的可选字段，类型为 `Option<ToolDisplayDeclaration>`。`core/crates/plugin/sdk/src/package.rs:130`
- 条件状态 `ToolPackageState` 的工具列表同样是 `Vec<PackageTool>`，与普通工具共用同一 `display` 声明格式。`core/crates/plugin/sdk/src/package.rs:128` `core/crates/plugin/sdk/src/package.rs:118`
- 没有 `display` 的工具使用通用展示。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:482`
- 非法的 `display` 声明使元数据加载返回错误，不会静默丢弃对应工具。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:106`
- Core 从当前运行时的有效插件声明读取展示信息，不向其他身份、节点或 Host 查询展示信息。`core/crates/tool/services/src/tools/AIToolHandler.rs:687`

### 内置声明与本地化资源的配合

- `ToolDisplayDeclaration` 的 `builtin` 方法从 `tool_display_labels.json` 加载本地化资源，`action` 是该文件的键。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:35`
- tool_display_labels.json 为 `list` 提供英文 `List` 与中文 `列出`。`core/crates/plugin/sdk/src/js_sdk/tool_display_labels.json:22`
- `tool_display_labels.json` 缺少 `action` 对应的资源时触发 panic。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:45`
- 测试断言 `ReadFile` 的 `display()` 结果 `target_parameter` 为 `path`、`icon` 为 `file`、`result_renderer` 为 `Text`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:70`
- `ListFiles` 的 `display` 的 `result_renderer` 为 `Directory`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:76`
- `ApplyFile` 的 `display` 的 `result_renderer` 为 `FileDiff`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:83`

### 标签、图标与结果视图的选择

- 客户端解析 `label` 时依次选择完整语言标签、语言代码、`default`、`en`、首个声明文本。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:166`
- 没有声明文本时显示原始工具名。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:482`
- Rust 侧 `ToolResultRenderer` 用 `#[serde(other)]` 把未知值反序列化为 `Text`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:13`
- `resultRenderer` 缺省或未知值时，Flutter 侧回退为通用文本视图 `ToolResultRenderer.text`。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:157`
- Flutter 一般不根据工具名、返回值的 __type 或对象是否含有某些字段自动选择结果视图，只按声明的 `resultRenderer` 选择；例外是 `read_file` 成功且结果为完整图片链接时，展开时按 `readFileImage` 显示图片预览。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:335` `apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:343`
- 目录视图读取含 `path` 与 `entries` 数组的结构，条目含 `name`、`isDirectory`、`size`。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:438`
- 文件差异视图读取含 `operation` 与 `diffContent` 的结构，`operation` 含 `path` 与 `details`。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:418`
- `icon` 支持 `file`、`folder`、`edit`、`image`、`delete`、`search`、`terminal`、`web`、`download`、`package`、`time`、`notification`、`clipboard`、`audio`。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:363` `apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:372`
- Flutter 侧图标映射新增 `info`、`screen`、`tap`、`double_tap`、`long_press`、`swipe`、`keyboard` 七个图标。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:376`
- `icon` 缺省时 Flutter 侧解析为通用工具图标 `tool`。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:152`
- `icon` 不改变执行行为或权限。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:358`

### 结果与消息链路

- Core 保留原生 `ToolResultData`，仅当声明的 `result_renderer` 非 `Text` 时附加结构化结果载荷；Flutter 按声明的 `resultRenderer` 选择结果视图并校验数据结构。`core/crates/tool/services/src/ConversationMarkupManager.rs:45` `apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:343`
- 目录数据来自执行 Host 返回的数据，不扫描 Flutter 所在设备。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:404`
- 声明为文件差异视图的工具还可以使用显式 `<file-diff>` 协议。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:430`
- 实时工具调用的展示声明附加在 Markdown XML 事件的 `display` 属性中。`core/crates/tool/services/src/tools/AIToolHandler.rs:744`
- `proxy` / `package_proxy` 只按其明确的 `tool_name`、`params` 协议解析目标。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:929`
- `proxy` / `package_proxy` 的目标尚未完整到达时使用通用展示；`package_proxy` 行标题优先显示已到达的目标工具名，`detailsStatus` 在流式中为等待工具详情、结束后为工具详情暂不可用。`apps/flutter/app/lib/ui/features/chat/components/part/StructuredMessagePartRenderer.dart:609` `apps/flutter/app/lib/ui/features/chat/components/part/StructuredMessagePartRenderer.dart:617` `apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:210`
- 展示声明和结果载荷分别保存在消息部件属性的 `display`、`result_data` 中。`core/crates/tool/services/src/ConversationMarkupManager.rs:45`
- 通用文本视图不额外附加重复的结构化结果。`core/crates/tool/services/src/ConversationMarkupManager.rs:44`
- 完整结构化结果仅在现有单条工具结果预算内附加，超过预算时仍保留原有的有界文本结果。`core/crates/tool/services/src/ConversationMarkupManager.rs:48`
- 提供给模型的工具结果及历史序列化排除 `display`、`result_data` 和 `model_content`。`core/crates/foundation/model/src/MessagePartCodec.rs:227`
- 工具分组继续使用既有 `ThinkToolsXmlNodeGrouper` / `ToolCallResultMergeRender` 机制。`apps/flutter/app/test/stream_markdown_merge_reuse_test.dart:11`

### 应用缩放与页面缩放为何独立

- `WebViewScaleScope` 是 `InheritedWidget`，其 `scale` 必须是祖先总缩放而非屏幕 DPR。`apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- `requiresNativeApplicationZoom` 按后端能力选择策略，共享 widget 不含 macOS-only 分支。`tools/tests/webview_zoom.test.mjs:88`
- `requiresNativeApplicationZoom` 的默认值为 `false`。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- 需要原生内容缩放的后端返回 `true` 并实现 `setApplicationZoomFactor`，复合平台视图保持默认。`apps/flutter/thirdparty/webview_all_linux/lib/src/linux_webview_controller.dart:831`
- `_WebViewWidgetState` 的 `build` 在 `requiresNativeApplicationZoom` 为真时包一层 `_NativeZoomWebViewViewport`，否则直接返回原生视图。`apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:167` `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:210`
- `NativeWebViewZoom` 组合页面缩放与应用缩放，用于无原生绘制缩放的视图。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `_apply` 把页面缩放因子与应用缩放因子相乘后交给 `_applyZoom` 发给原生。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:39`
- `_queue` 把原生缩放更新串行化。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:40`
- `_validate` 拒绝非有限或小于等于 0 的缩放因子，抛 `ArgumentError`。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:45`
- 原生覆盖后端在视口周围取消应用绘制缩放、按显示尺寸布局视口，并把 `applicationZoom * pageZoom` 发给原生页面 API。`apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`
- 同一 widget 结构在所有缩放级别下保持不变，避免重建 platform view。`apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:318`
- 复合后端保留应用绘制缩放，把应用因子再发给页面 API 会使内容缩放两次，因此其 capability flag 保持 `false`。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- iframe 页面缩放实现不检查嵌入文档，支持跨域内容与禁用 JavaScript。`apps/flutter/thirdparty/webview_all_web/lib/src/web_webview_controller.dart:161`

### 各后端页面缩放方式

- macOS 的 WKWebView 后端使用未缩放原生视口加原生内容缩放，页面缩放走 WKWebView `pageZoom`。`apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:25`
- Linux 的 WebKitGTK 后端使用未缩放原生视口加原生内容缩放，页面缩放走 WebKitGTK zoom level。`apps/flutter/thirdparty/webview_all_linux/lib/src/linux_webview_controller.dart:831`
- iOS 的 WKWebView 后端使用 Flutter/UIKit 复合，页面缩放走 WKWebView pageZoom。`apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:36`
- Android 的 WebView 后端使用 Flutter 平台视图复合，页面缩放走既有 WebView zoom API。`apps/flutter/thirdparty/webview_flutter_android/lib/src/android_webview_controller.dart:767` `apps/flutter/thirdparty/webview_flutter_android/lib/src/android_webview_controller.dart:1344`
- Windows 的 WebView2 后端使用 Flutter/原生复合，页面缩放走 WebView2 zoom factor，指针转发使用 Flutter 本地坐标。`apps/flutter/thirdparty/webview_all_windows/lib/src/windows_webview_controller.dart:1276` `apps/flutter/thirdparty/webview_all_windows/lib/src/windows_webview_native.dart:1304`
- OHOS 的 ArkWeb 后端使用 Flutter/OHOS 平台视图复合，页面缩放走主帧 CSS zoom 的每引擎桥接。`apps/flutter/thirdparty/webview_all_ohos/OPERIT_CHANGES.md:15` `apps/flutter/thirdparty/webview_all_ohos/lib/src/ohos_webview_controller.dart:1140`
- Web 的 iframe 后端使用 Flutter/DOM 复合，页面缩放走裁剪、反向尺寸与缩放的 iframe。`apps/flutter/thirdparty/webview_all_web/lib/src/web_webview_controller.dart:171`
- 旧版 ArkWeb SDK 缺乏绝对原生浏览器缩放 API。`apps/flutter/thirdparty/webview_all_ohos/OPERIT_CHANGES.md:16`
- OHOS 页面缩放桥接使用页面级 CSS zoom，运行在应用的 JavaScript 已启用浏览器上。`apps/flutter/thirdparty/webview_all_ohos/OPERIT_CHANGES.md:20`
- OHOS 桥接在重置时恢复先前已有的内联根缩放。`apps/flutter/thirdparty/webview_all_ohos/ohos/src/main/ets/com.abandoft.webview_all_ohos/PageZoomScript.ts:22`
- 应用缩放本身不需要页面 JavaScript。`apps/flutter/thirdparty/webview_all_ohos/OPERIT_CHANGES.md:14`
- OHOS 控制器用 `NativeWebViewZoom` 只发页面缩放，因为平台视图已复合应用绘制缩放，再乘应用缩放会翻倍。`apps/flutter/thirdparty/webview_all_ohos/lib/src/ohos_webview_controller.dart:1140`

### Windows 复合与 iOS 几何

- Windows 上引擎所有的 composition visual 直接赋给浏览器控制器，原生浏览器显示不经 Flutter Texture 或连续截屏。`apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.cc:328`
- Windows 后端存储使用预乘 alpha 的 DXGI swapchain。`apps/flutter/thirdparty/webview_all_windows/windows/src/webview/surface_capture.cc:89`
- DirectComposition 用 AddVisual(visual, FALSE, nullptr) 按 Flutter 由后向前的绘制顺序追加图层。`apps/flutter/thirdparty/webview_all_windows/windows/src/plugin/windows_host_api.cc:271`
- Flutter 对话框与模态屏障必须覆盖浏览器并拦截指针输入。`apps/flutter/app/test/windows_native_composition_test.dart:30`
- SDK 版本钉在 `apps/flutter/app/.fvmrc`。`.github/workflows/ios-flutter-build.yml:79`
- iOS 后端用 `OperitSafeWebView` 在 UIKit 布局前校验有限的 frame 与 bounds 值。`apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/include/OperitSafeWebView.h:11`
- `OperitSafeWebView` 是 `WKWebView` 的子类。`apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/include/OperitSafeWebView.h:11`
- 非法几何停用受影响的原生视图，`CALayerInvalidGeometry` 在 Objective-C 边界隔离，布局调用结束后经现有导航错误通道上报一次。`apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/Tests/WebViewGeometryTests.m:138`
- 失败的视图不再布局或复用。`apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m:140`

### 维护检查

- 维护检查覆盖 application_zoom_webview_test.dart 与 windows_native_composition_test.dart 两个测试文件。`apps/flutter/app/test/application_zoom_webview_test.dart:10` `apps/flutter/app/test/windows_native_composition_test.dart:7`
- `NativeCompositionProbe` 是裁剪、排序、对话框与指针路由的独立验收夹具。`apps/flutter/app/tool/windows_native_composition_probe.dart:11`
- webview_zoom.test.mjs 检查 OHOS 页面缩放脚本与 operit/webview_zoom 通道契约。`tools/tests/webview_zoom.test.mjs:103`

## 关键符号

- `ToolResultMap` — 内置工具名到结果类型的映射，展示声明写在字段的 `display` 属性上。`core/crates/plugin/sdk/src/js_sdk/tool_types.rs:7`
- `tool_display` — 过程宏属性，解析各字段的 `display` 属性。`core/crates/plugin/sdk-macros/src/lib.rs:58`
- `BuiltinToolName` 的 `display` — 精确查找展示声明，未声明者返回 `None`。`core/crates/plugin/sdk-macros/src/lib.rs:118`
- `ToolDisplayDeclaration` — 展示声明，含本地化 `label`、语义 `icon`、可选 `target_parameter` 与 `result_renderer`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:22`
- `ToolResultRenderer` — 结果视图枚举，`Directory` / `FileDiff` / 默认 `Text`。`core/crates/plugin/sdk/src/js_sdk/tool_display.rs:10`
- `PackageTool` 的 `display` — 插件工具的可选展示声明。`core/crates/plugin/sdk/src/package.rs:130`
- `labelFor` — Flutter 侧标签回退解析，依次试完整语言标签、语言代码、`default`、`en`、首个声明文本。`apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:166`
- `WebViewScaleScope` — 应用缩放作用域，不改变 host DPR。`apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24`
- `requiresNativeApplicationZoom` — 后端能力开关，默认 `false`。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart:463`
- `NativeWebViewZoom` — 双因子缩放组合器，校验输入并串行化原生更新。`apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart:6`
- `OperitSafeWebView` — iOS 安全 WebView，布局前校验几何值。`apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/include/OperitSafeWebView.h:11`

## 调用链

1. 内置工具：`ToolResultMap` 字段的 `display` 属性 `core/crates/plugin/sdk/src/js_sdk/tool_types.rs:7` → `tool_display` 宏生成 `BuiltinToolName` 的 `display` 方法 `core/crates/plugin/sdk-macros/src/lib.rs:118` → `ToolDisplayDeclaration` 的 `builtin` 方法按 `action` 从 `tool_display_labels.json` 取本地化文本 `core/crates/plugin/sdk/src/js_sdk/tool_display.rs:35`
2. 插件工具：插件元数据的工具声明带可选 `display` → `PackageTool` 的 `display` 字段解析为 `ToolDisplayDeclaration` → Core 从当前运行时声明读取，不跨身份、节点或 Host 查询。`core/crates/plugin/sdk/src/package.rs:130`
3. 展示：Core 在消息展示投影中传递声明并保留原生 `ToolResultData` → Flutter 按声明的 `resultRenderer` 选视图并校验数据结构 → 实时调用的声明附加在 Markdown XML 事件的 `display` 属性中。`core/crates/tool/services/src/ConversationMarkupManager.rs:45` `apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart:343` `core/crates/tool/services/src/tools/AIToolHandler.rs:744`
4. 模型侧：提供给模型的工具结果及历史序列化排除 `display`、`result_data` 和 `model_content`。`core/crates/foundation/model/src/MessagePartCodec.rs:227`
5. WebView 缩放：`WebViewScaleScope` 提供应用缩放 `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:24` → `WebViewWidget` `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:67`（现为 `StatefulWidget`，`build` 位于其 state `_WebViewWidgetState` `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:167`）按 `requiresNativeApplicationZoom` 决定是否包 `_NativeZoomWebViewViewport` `apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart:210`。
6. 乘积发给原生页面 API：原生覆盖后端经 `NativeWebViewZoom` 把 `applicationZoom * pageZoom` 发给原生页面 API `apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md:30`，复合后端保留应用绘制缩放。
7. iOS 几何：`OperitSafeWebView` 在 UIKit 布局前校验 frame 与 bounds → 非法几何停用原生视图，`CALayerInvalidGeometry` 经导航错误通道上报一次。`apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/Tests/WebViewGeometryTests.m:138`

## 来源

- .github/workflows/ios-flutter-build.yml（178 行）
- apps/flutter/app/.fvmrc（5 行）
- apps/flutter/app/README.md（27 行）
- apps/flutter/app/lib/ui/features/chat/components/part/StructuredMessagePartRenderer.dart（873 行）
- apps/flutter/app/lib/ui/features/chat/components/part/ToolDisplayComponents.dart（1097 行）
- apps/flutter/app/test/application_zoom_webview_test.dart（279 行）
- apps/flutter/app/test/stream_markdown_merge_reuse_test.dart（263 行）
- apps/flutter/app/test/windows_native_composition_test.dart（72 行）
- apps/flutter/app/tool/windows_native_composition_probe.dart（150 行）
- apps/flutter/thirdparty/webview_all/lib/src/webview_widget.dart（331 行）
- apps/flutter/thirdparty/webview_all_linux/lib/src/linux_webview_controller.dart（1039 行）
- apps/flutter/thirdparty/webview_all_ohos/OPERIT_CHANGES.md（31 行）
- apps/flutter/thirdparty/webview_all_ohos/lib/src/ohos_webview_controller.dart（2457 行）
- apps/flutter/thirdparty/webview_all_ohos/ohos/src/main/ets/com.abandoft.webview_all_ohos/PageZoomScript.ts（37 行）
- apps/flutter/thirdparty/webview_all_web/lib/src/web_webview_controller.dart（1653 行）
- apps/flutter/thirdparty/webview_all_windows/lib/src/windows_webview_controller.dart（1719 行）
- apps/flutter/thirdparty/webview_all_windows/lib/src/windows_webview_native.dart（1449 行）
- apps/flutter/thirdparty/webview_all_windows/windows/src/plugin/windows_host_api.cc（874 行）
- apps/flutter/thirdparty/webview_all_windows/windows/src/webview/webview.cc（1869 行）
- apps/flutter/thirdparty/webview_flutter_android/lib/src/android_webview_controller.dart（1948 行）
- apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/native_webview_zoom.dart（49 行）
- apps/flutter/thirdparty/webview_flutter_platform_interface/lib/src/platform_webview_controller.dart（592 行）
- apps/flutter/thirdparty/webview_flutter_wkwebview/OPERIT_CHANGES.md（37 行）
- apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/Tests/WebViewGeometryTests.m（183 行）
- apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/OperitSafeWebView.m（166 行）
- apps/flutter/thirdparty/webview_flutter_wkwebview/darwin/webview_flutter_wkwebview/Sources/OperitWebViewSafety/include/OperitSafeWebView.h（15 行）
- core/crates/foundation/model/src/MessagePartCodec.rs（1198 行）
- core/crates/plugin/sdk-macros/src/lib.rs（124 行）
- core/crates/plugin/sdk/src/js_sdk/tool_display.rs（137 行）
- core/crates/plugin/sdk/src/js_sdk/tool_display_labels.json（118 行）
- core/crates/plugin/sdk/src/js_sdk/tool_types.rs（344 行）
- core/crates/plugin/sdk/src/package.rs（169 行）
- core/crates/runtime/application/src/services/core/MessageProcessingDelegate.rs（3987 行）
- core/crates/tool/services/src/ConversationMarkupManager.rs（160 行）
- core/crates/tool/services/src/tools/AIToolHandler.rs（4780 行）
- tools/tests/webview_zoom.test.mjs（109 行）
- 本页不涉及主题快照字段数，未写任何快照字段数字；大纲问的三个问题（展示信息由谁声明、内置声明与 tool_display_labels.json 如何配合、应用缩放与页面缩放为何独立）均在正文回答。
- 原 seed 文档 docs/tool-display-semantics.md 与 docs/webview-rendering.md 已在基线 7fbfa2b 删除，本轮锚点全部迁到上列存活源码与 OPERIT_CHANGES 说明；Windows 后端预乘 alpha 的 DXGI swapchain 已锚到 surface_capture.cc 的 AlphaMode 设置行；DirectComposition 图层追加锚到 windows_host_api.cc 的 AddVisual 调用行。
