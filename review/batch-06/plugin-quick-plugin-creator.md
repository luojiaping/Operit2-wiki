---
title: QuickPluginCreator（App 内现场生成插件）
module: plugins
platforms: [all]
sources: [apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart, apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart, apps/flutter/app/lib/l10n/app_zh.arb, plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md]
date: 2026-11-11
---

## 概述

`QuickPluginCreatorDialog` 是实现包管理里“快速创作你的插件”入口的 `StatefulWidget` 对话框（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:11`）。
该入口只做准备工作，不自动生成源码、不自动配置编译器，也不自动安装或发布成品（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:21`）。
准备完成后需求作为聊天草稿填入输入框，用户发送后才开始与 AI 协作开发（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:21`）。
现场开发出的插件按本文“首次安装与测试”“同 ID 的修改与更新”“发布与交付”三节的流程处理，步骤通过 `operit_editor` 工具执行（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:96`）。
相关条目：[[plugin-toolpkg-overview|ToolPkg 2.0.0 总览]]、[[plugin-skills|Skills 机制]]。

## AI 速览

- `QuickPluginCreatorDialog` — 需求对话框（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:11`）
- `show` — 打开需求对话框并返回确认后的开发需求（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:18`）
- `runQuickPluginCreatorSetup` — 准备创作资源并核验编辑器状态（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:23`）
- `QuickPluginCreatorSetupResult` — 准备结果（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:7`）
- `ensureQuickPluginCreatorSkillVisible` — 确保创作 Skill 对 AI 可见（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:29`）
- `enablePackage` — 启用 `operit_editor`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:32`）
- `isPackageEnabled` — 复核 `operit_editor` 的真实启用状态（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:35`）
- `operit_editor` — 平台编辑工具包，开发期执行包命令的入口（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）
- `Operit 插件开发套件` — 插件创作 Skill，随包携带当前版本 `types/`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:9`）
- `api_version` — 新建 ToolPkg 显式声明 `2.0.1`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:9`）
- 主入口函数是 `show`（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:18`）
- 数据流向：用户输入需求 → 确认时准备资源 → 需求填为聊天草稿 → 用户发送后开始与 AI 协作开发（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:21`）
- 准备成功后对话框返回需求字符串（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:74`）

## 核心机制

### 入口实际做什么

对话框标题经 l10n 键 `uiQuickPluginCreatorDialogTitle` 显示，中文原文（app_zh.arb 同名键）是“快速创作你的插件”（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:83`）。
需求输入框是多行文本框，最少 4 行、最多 8 行（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:102`）。
需求输入框的 `hintText` 经 l10n 键 `uiQuickPluginCreatorDialogHintText` 显示，中文原文（app_zh.arb 同名键）举例“例如：做一个可以批量整理下载目录图片并生成索引的工具”（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:106`）。
需求输入为空时，对话框把 `_requirementError` 置为 l10n 键 `uiQuickPluginCreatorDialogConfirm` 的文案并阻止确认，该键中文原文（app_zh.arb 同名键）是“请先输入插件需求”（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:55`）。
输入内容变化时若已有错误提示则清除 `_requirementError`（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:110`）。
确认时调用 `runQuickPluginCreatorSetup` 准备创作资源（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:63`）。
准备进行中确认按钮与取消按钮均被禁用，确认按钮显示 `M3LoadingIndicator`（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:134`）。
取消按钮点击后调用 `Navigator.of(context).pop()` 关闭对话框（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:130`）。
确认按钮文案经 l10n 键 `uiQuickPluginCreatorDialogChild` 显示，中文原文（app_zh.arb 同名键）是“准备并前往聊天”（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:137`）。
准备失败时对话框不关闭，停留在当前界面（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:67`）。
准备失败时对话框在输入框下方以错误色显示 `setupResult` 的 `error`（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:120`）。
准备成功后对话框返回需求字符串（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:74`）。
对话框正文经 l10n 键 `uiQuickPluginCreatorDialogChildren2` 显示，中文原文（app_zh.arb 同名键）写明确认后准备并开放“Operit 插件开发套件” Skill、启用“operit_editor”平台编辑工具包，然后跳转聊天并填入需求草稿（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:96`）。
同一正文键 `uiQuickPluginCreatorDialogChildren2` 的中文原文还写明发送草稿后才开始开发，本操作不会自动生成、安装或发布插件（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:96`）。

### 与 Operit 插件开发套件、operit_editor 的关系

`runQuickPluginCreatorSetup` 接收 `GeneratedCoreProxyClients` 并返回 `QuickPluginCreatorSetupResult`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:23`）。
`QuickPluginCreatorSetupResult` 承载准备结果，字段为 `success`、`skillName`、`packageResult`、`error`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:9`）。
准备流程先调用 `skillRepository` 的 `ensureQuickPluginCreatorSkillVisible`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:29`）。
准备流程接着调用 `packageManager` 的 `enablePackage` 启用 `operit_editor`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:32`）。
启用后调用 `packageManager` 的 `isPackageEnabled` 复核 `operit_editor` 的真实启用状态（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:35`）。
复核未启用时抛出 `StateError`，提示文案经 l10n 键 `uiQuickPluginCreatorSetupSupportMessage` 生成，中文原文（app_zh.arb 同名键）为“operit_editor 未启用，插件创作准备未完成”并附启用结果（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:37`）。
复核通过后调用 `ToolPkgCatalogChangeBus` 的 `notifyCatalogChanged` 通知目录变更（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:43`）。
成功结果的 `skillName` 取自 `skill` 的 `name`，`packageResult` 取自启用调用的返回值（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:46`）。
准备流程捕获异常并返回 `success` 为 `false`、`error` 为异常字符串的结果（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:51`）。
文档说明包管理中的“快速创作你的插件”会准备 `Operit 插件开发套件`、将它设为 AI 可见，并确认 `operit_editor` 已启用（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:21`）。
当前创作准备流程会复用已经安装的 `Operit 插件开发套件`，不会自动覆盖它的附件（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:39`）。
更新应用资源不会同步改写用户已安装的 `Skill`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:39`）。
要使用当前版本的内置资料，先用 `skill show PackageBuilder` 定位安装目录并备份本地修改（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:41`）。
在扩展管理中检查此 `Skill` 的可用更新，经用户确认后更新（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:41`）。
更新后再次查看安装目录，核对 `references/`、`types/` 和 AI 可见状态（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:41`）。
已有安装的资料更新须经扩展管理检查与用户确认，不由创作准备流程自动完成（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:41`）。
调用 `operit_editor:operit_editor` 时，`args` 每次传一条 Core 命令字符串，工具会将命令拆成参数数组并调用 `Tools.SoftwareSettings.exec(args)`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）。
该调用原样返回执行结果与错误（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）。
传入 `args` 是命令字符串，省略 `operit2` 可执行文件名；以空格分隔参数，`JSON` 参数用单引号包裹（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）。
`args` 传命令字符串而非自然语言，含空格的值用单引号或双引号包裹（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）。
命令由当前 Core 执行，不经过终端 shell，不要假定终端已安装 `operit2` 命令（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）。
空字符串读取命令帮助，需要包命令帮助时传入 `package help`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:25`）。
修改用户配置、启停包或 `MCP`、删除资源前取得用户确认，执行后重新读取状态核验（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:35`）。
不能把命令已调用当作修改成功（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:35`）。

### 按需通过 VFS 查阅已安装插件

本 `Skill` 不携带插件文件索引或 `examples/` 副本，`AI` 应自行列举设备与当前空间的安装目录挑选参考包，不受启用状态限制（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:45`）。
设备安装目录为 `/operitapp/data/extensions/device/packages/`，当前空间安装目录为 `/operitapp/data/extensions/space/packages/`，运行时按需解压缓存为 `/operitapp/data/cache/toolpkg/`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:49`）。
缓存目录名应实际列举，不自行推算；缓存缺失或过期时仍须与安装文件核验，不能用缓存判断安装或启用状态（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:53`）。
显式更新旧版 `Skill` 时，原先复制在 `Skill` 内的示例随目录替换一并移除；已安装插件仍从以上 `VFS` 入口读取（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:57`）。

### 确定开发目录与编写构建

开发前调用 `operit_editor` 并传入 `{"args":"skill show PackageBuilder"}` 读取 `Skill` 的真实目录与附件位置（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:61`）。
`get_terminal_info` 对应脚本内的 `Tools.System.terminal.info()`，根据 host 返回的 `terminalType` 和可用终端信息使用正确的 shell 语法（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:62`）。
`get_terminal_info` 不返回下载目录或开发目录（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:62`）。
在已选定的终端会话中查询实际工作目录及工具版本，确定用户同意使用的可写目录，记为 `<dev_root>`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:63`）。
路径或工具不可用时报告具体原因并停止，不猜目录、不改用另一套执行入口（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:63`）。
`Tools.Files` 接收 `VFS` 路径，终端和 `package import` 需要各自 host 可读的路径（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:64`）。
`VFS` 路径、终端路径与 `FileSystemHost` 路径不能仅凭相同字符串认定指向同一文件，核对真实文件内容与路径映射后再使用（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:64`）。
`package dir` 返回的是安装存储目录，不是源码开发目录（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:66`）。
host paths 和 host capabilities 当前并未通过 core command 暴露（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:66`）。
开发目录在 `<dev_root>/` 下组织 `types/` 与 `<package_id>/` 子目录（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:71`）。
成品放在 `artifacts/`，位于源码目录之外，避免打包包含自身（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:79`）。
包 id 确定后保持不变，继续开发时先定位原始源码，安装成品不能被当作完整源码项目（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:82`）。
确认包内的 `.ts`、`tsconfig.json`、资源与 `dist/` 是否齐全，说明缺失项，不凭空声称已经恢复项目（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:82`）。
完整复制 `Skill` 的 `types/`，不从旧仓库或云端下载另一版声明；仓库的 `plugins/types/v201/` 在打包时映射到 `PackageBuilder/types/`；复制后检查 `<dev_root>/types/index.d.ts` 和 `<dev_root>/types/quickjs-runtime.d.ts`，按脚本指南第 2.2 节配置 `include`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:88`）。
在 `tsconfig.json` 的 `include` 中加入 `../types/index.d.ts` 和 `../types/quickjs-runtime.d.ts`（`plugins/skills/buildin/PackageBuilder/SKILL.md:65`）。
`TypeScript` 输出可读的 `CommonJS` `JavaScript`，`Compose` UI 保留 `ctx.UI.*` 界面声明和回调，由运行时完成 `Compose` 编译与缓存（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:89`）。
按实际 shell 执行项目已声明的构建命令，检查退出码、超时状态和真实输出文件；没有可用编译器时说明环境未准备完成（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:89`）。
网络、文件与终端操作使用 `Tools.Net`、`Tools.Files`、`Tools.System.terminal` 及其 host API（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:90`）。
声明文件的存在不代表当前 host 实现了所有能力（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:90`）。
单文件脚本包保留 `METADATA` 与导出函数，`ToolPkg` 在归档根目录放置 `manifest`，并按清单路径包含编译后的入口、子包、UI、资源与二次开发源码（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:91`）。
用文件工具 `Tools.Files.zip(sourceVfsPath, artifactVfsPath, false)` 创建不含外层目录的归档，成品扩展名为 `.toolpkg`，`manifest` 位于 ZIP 根目录（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:92`）。
接口以本 `Skill` 的 `types/` 为准，教程中的 `<dev_root>`、`<artifact_host_path>`、`<package_id>`、`<runtime_package_name>` 和 `<tool_name>` 是需要用真实值替换的占位符（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:3`）。

### 首次安装与测试

首次安装与测试的每行都是一次 `operit_editor` 工具调用的参数，`args` 传命令字符串（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:96`）。
导入结果给出 `packageName`、`packageFormat` 和 `storedPath`，以实际解析结果确认身份，不根据文件名猜包 id（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:112`）。
`ToolPkg` 容器 id 与可执行子包名不同，从 `package list` 和 `package show` 读取实际工具名（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:111`）。
只注册 `UI`、`hook` 或 `provider` 的包不一定有可执行工具（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:111`）。
启用后重新读取 `package list` 的真实 `enabled` 状态，不能把启用命令自身的文字或请求参数当作状态证明（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:112`）。
`package exec` 会激活对应工具包并执行导出工具，根据该工具声明填写 `JSON` 参数并检查返回内容（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:111`）。
`UI`、`hook`、`provider` 在对应应用场景验证（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:111`）。
调试小片段时将它写成有 `METADATA` 和导出函数的独立测试包，按导入、启用、执行、查看日志的流程测试（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:112`）。
`operit_editor` 不提供脚本直跑工具（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:112`）。
每一步出现错误即停止并定位原因，不要根据“命令已调用”宣称安装、启用或测试成功（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:113`）。

### 同 ID 的修改与更新

普通本地外部 `.toolpkg` 可通过相同 `toolpkg_id` 再次执行 `package import` 原地更新，新归档完整校验通过后替换旧归档，保留安装位置、配置和既有容器及子包的启用状态，新增子包默认关闭（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:117`）。
同 ID 更新是用户明确授权后的替换操作，不是失败后的自动处理（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:117`）。
完成新版本构建与归档核验，保持原包 id，并在开发目录保留源码及所需旧版本成品（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:119`）。
用 `package list` 和 `package show` 核对目标是已安装的普通本地 `ToolPkg`，记录安装位置、容器及子包的真实名称和启用状态，取得更新授权（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:120`）。
同 ID 更新直接调用 `{"args":"package import '<artifact_host_path>'"}`，不先卸载；导入失败时核对旧归档和安装状态的回滚结果，保留错误并停止，恢复失败也如实报告，不自动改 id 或执行删除重装（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:121`）。
再次读取列表和包详情，确认新版本、原安装位置、配置及既有成员启用状态；新增子包保持关闭，需要时由用户单独启用（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:122`）。
重新测试工具、`UI` 与 `hook`，一次导入或函数执行成功不能代替对应场景验证（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:123`）。
创作入口仍只准备新建需求草稿，不宣称已有一键继续开发或合并开发功能（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:127`）。
继续开发需要明确定位原项目并按上述流程处理（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:127`）。

### 发布与交付

本地安装、执行和界面测试完成后，用户在 `Artifact` 市场的发布页面选择已安装的本地插件，填写资料和版本（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:131`）。
直接发布本地插件时，页面处理当前成品，在当前 `GitHub` 账号的 `OperitForge` 仓库保存 `Release` 资产并登记市场条目（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:133`）。
引用 `GitHub` `Release` 资产时，选择自己仓库的 `Release` 与资产；页面核对所选资产与当前本地成品，并提交登记（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:134`）。
发布需要登录、用户确认及真实服务响应，不是创作入口自动完成的动作（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:138`）。
交付时分别列出源码目录、成品路径、包 id、安装与启用状态、已执行的测试和结果，以及发布状态；未测试或未发布的环节明确标注（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:138`）。

### API 版本与跨平台要求

`Operit2` 的 `ToolPkg` API 支持版本为 `2.0.0` 和 `2.0.1`，对 `1.0.0` 和 `1.0.1` 的加载支持并不完整（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:7`）。
`Operit1` 完整支持 `ToolPkg` API `1.0.0` 和 `1.0.1`，这两个版本主要面向 `Android`，是旧版 API 形式（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:7`）。
为 `Operit2` 新建 `ToolPkg` 时，在 `manifest` 中显式声明 `"api_version": "2.0.1"`，并使用 `Operit 插件开发套件` 随包携带的当前版本 `types/`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:9`）。
解析器接受旧版本号不等于完整实现旧接口，旧包需要逐项验证所用能力，不能仅凭导入成功宣称兼容（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:9`）。
`schema_version` 表示清单格式版本，`api_version` 表示 `ToolPkg` API 契约，`version` 表示插件自身的发布版本，三者不能混用（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:17`）。
插件运行时优先使用当前版本的统一宿主 API，文件读写、解压和下载用 `Tools.Files` 与 `VFS`，网络请求用 `Tools.Net`，应用操作用 `Tools.SoftwareSettings`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:13`）。
作者遇到平台特异接口时须明确其适用范围，考虑并验证其他平台的安装、界面与核心功能；不能把某个平台的专用能力当作所有平台都具备的接口（`plugins/docs/package_builder/TOOLPKG_FORMAT_GUIDE.md:40`）。

## 关键符号

- `QuickPluginCreatorDialog` — 需求对话框（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:11`）
- `show` — 打开需求对话框并返回确认后的开发需求（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:18`）
- `_QuickPluginCreatorDialogState` — 对话框状态，持有需求输入控制器、进行中标志、准备结果与错误提示（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:35`）
- `_confirm` — 校验需求并准备创作资源，成功时返回需求（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:48`）
- `runQuickPluginCreatorSetup` — 准备函数（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:23`）
- `QuickPluginCreatorSetupResult` — 准备结果（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:7`）
- `ensureQuickPluginCreatorSkillVisible` — 确保创作 Skill 对 AI 可见（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:29`）
- `enablePackage` — 启用 `operit_editor`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:32`）
- `isPackageEnabled` — 复核 `operit_editor` 的真实启用状态（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:35`）
- `ToolPkgCatalogChangeBus` — 目录变更通知总线，`notifyCatalogChanged` 通知目录变更（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:43`）
- `Operit 插件开发套件` — 插件创作 Skill（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:21`）
- `operit_editor` — 平台编辑工具包（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）
- `Tools.SoftwareSettings.exec(args)` — `operit_editor` 工具实际调用的执行入口（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:23`）
- `api_version` — ToolPkg API 契约版本（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:9`）
- `schema_version` — 清单格式版本（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:17`）
- `version` — 插件自身的发布版本（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:17`）
- `METADATA` — 单文件脚本包与调试测试包保留的注释块（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:89`）
- `Tools.Files.zip` — 创建不含外层目录的归档（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:92`）

## 调用链

1. 用户在包管理打开“快速创作你的插件”，`QuickPluginCreatorDialog` 的 `show` 打开需求对话框（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:18`）。
2. 用户输入需求并点击“准备并前往聊天”，`_confirm` 校验需求非空（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:48`）。
3. 确认处理调用 `runQuickPluginCreatorSetup` 准备创作资源（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:63`）。
4. `runQuickPluginCreatorSetup` 先调用 `skillRepository` 的 `ensureQuickPluginCreatorSkillVisible`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:23`）（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:29`）。
5. 再调用 `packageManager` 的 `enablePackage` 启用 `operit_editor`，并用 `isPackageEnabled` 复核真实启用状态（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:32`）。
6. 复核未通过时抛出 `StateError`（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:37`）。
7. 准备流程捕获异常并返回 `success` 为 `false` 的结果（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:51`）。
8. 复核通过后调用 `ToolPkgCatalogChangeBus` 的 `notifyCatalogChanged` 通知目录变更（`apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart:43`）。
9. 准备成功后对话框返回需求字符串（`apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart:74`）。
10. 需求作为聊天草稿填入输入框，用户发送后才开始与 AI 协作开发（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:21`）。
11. 开发前调用 `operit_editor` 并传入 `{"args":"skill show PackageBuilder"}` 读取 `Skill` 的真实目录与附件位置（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:61`）。
12. 在已选定的终端会话中确定用户同意使用的可写目录，记为 `<dev_root>`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:63`）。
13. 完整复制 `Skill` 的 `types/`，不从旧仓库或云端下载另一版声明，复制后检查 `<dev_root>/types/index.d.ts` 和 `<dev_root>/types/quickjs-runtime.d.ts` 并配置 `include`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:88`）。
14. 按实际 shell 执行项目已声明的构建命令，检查退出码、超时状态和真实输出文件（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:89`）。
15. 用文件工具 `Tools.Files.zip(sourceVfsPath, artifactVfsPath, false)` 创建不含外层目录的 `.toolpkg` 归档，`manifest` 位于 ZIP 根目录（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:92`）。
16. 首次安装与测试按 package list、导入、启用、再查列表、查看包、执行工具、查看日志的顺序执行（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:99`）。
17. 同 ID 更新直接调用 `{"args":"package import '<artifact_host_path>'"}` 原地更新，不先卸载（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:121`）。
18. 再次读取列表和包详情确认新版本与启用状态，并重新测试工具、`UI` 与 `hook`（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:122`）。
19. 本地测试完成后，用户在 `Artifact` 市场的发布页面选择已安装的本地插件（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:131`）。
20. 直接发布本地插件时，页面处理当前成品，在当前 `GitHub` 账号的 `OperitForge` 仓库保存 `Release` 资产并登记市场条目（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:133`）。
21. 引用 `GitHub` `Release` 资产时，选择自己仓库的 `Release` 与资产，页面核对所选资产与当前本地成品并提交登记（`plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md:134`）。

## 来源

- apps/flutter/app/lib/ui/features/packages/dialogs/QuickPluginCreatorDialog.dart
- apps/flutter/app/lib/ui/features/packages/screens/QuickPluginCreatorSetupSupport.dart
- plugins/docs/package_builder/PLUGIN_CREATION_WORKFLOW.md
- apps/flutter/app/lib/l10n/app_zh.arb（对话框中文文案原文，键 uiQuickPluginCreatorDialog*）

seed 清单见 tracking/read-batch-06/plugin-quick-plugin-creator.txt。
